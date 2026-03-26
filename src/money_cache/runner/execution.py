from __future__ import annotations

import asyncio
from typing import Mapping

from money_cache.connectors.android import AndroidViewSnapshot
from money_cache.connectors.base import BaseConnector, ConnectorResult
from money_cache.domain.enums import AutomationDecision, OpportunitySourceKind, PlatformSlug


class ConnectorExecutionEngine:
    def __init__(
        self,
        registry: Mapping[PlatformSlug, BaseConnector],
        *,
        android_backend: object | None = None,
    ) -> None:
        self.registry = dict(registry)
        self.android_backend = android_backend

    def resolve(self, run_payload: dict[str, object]) -> ConnectorResult:
        platform_raw = str(run_payload["platform"])
        platform = PlatformSlug(platform_raw)
        connector = self.registry.get(platform)
        if connector is None:
            return ConnectorResult(AutomationDecision.UNSUPPORTED, "connector-missing")

        source_kind = OpportunitySourceKind(str(run_payload["source_kind"]))
        metadata = dict(run_payload.get("metadata", {}))
        metadata.setdefault("entrypoint", str(run_payload["entrypoint"]))
        extra: dict[str, object] = {}
        teardown_backend = False

        if source_kind is OpportunitySourceKind.OFFICIAL_APP:
            if self.android_backend is None:
                return ConnectorResult(AutomationDecision.MANUAL_REQUIRED, "backend-missing")
            self.android_backend.ensure_device()
            self.android_backend.start_scrcpy()
            teardown_backend = True
            app_package = metadata.get("app_package")
            if app_package:
                self.android_backend.focus_app(
                    str(app_package),
                    str(metadata["activity_hint"]) if metadata.get("activity_hint") else None,
                )
            snapshot = AndroidViewSnapshot.from_uiautomator_dump(self.android_backend.dump_ui())
            extra = {"snapshot": snapshot, "backend": self.android_backend}

        try:
            preflight = asyncio.run(
                connector.preflight(
                    source_kind=source_kind,
                    metadata=metadata,
                    **extra,
                )
            )
            if preflight.decision is not AutomationDecision.READY:
                if preflight.decision is not AutomationDecision.MANUAL_REQUIRED and teardown_backend:
                    self.android_backend.stop_scrcpy()
                return preflight

            result = asyncio.run(
                connector.execute(
                    entrypoint=str(run_payload["entrypoint"]),
                    source_kind=source_kind,
                    metadata=metadata,
                    **extra,
                )
            )
        except Exception:
            if teardown_backend:
                self.android_backend.stop_scrcpy()
            raise

        if teardown_backend and result.decision is not AutomationDecision.MANUAL_REQUIRED:
            self.android_backend.stop_scrcpy()
        return result
