from __future__ import annotations

import asyncio
from pathlib import Path
from urllib.parse import urlparse

from bs4 import BeautifulSoup

from money_cache.connectors.base import BaseConnector, CandidateInput, ConnectorCapabilities, ConnectorResult
from money_cache.domain.enums import AutomationDecision, OpportunitySourceKind, PlatformSlug


class NaverPayWebConnector(BaseConnector):
    slug = PlatformSlug.NAVER_PAY
    capabilities = ConnectorCapabilities(
        supports_automation=True,
        supports_manual_takeover=True,
        discovery_only=False,
    )

    def __init__(self, *, watch_seconds: float = 5.0) -> None:
        self.watch_seconds = watch_seconds

    async def discover(self, seeds: list[str]) -> list[CandidateInput]:
        candidates: list[CandidateInput] = []
        for seed in seeds:
            candidates.append(
                CandidateInput(
                    platform=self.slug,
                    source_kind=OpportunitySourceKind.OFFICIAL_WEB,
                    title="네이버페이 5초 광고 보고 포인트 받기",
                    entrypoint=seed,
                    metadata={"official": True},
                )
            )
        return candidates

    async def execute(
        self,
        *,
        entrypoint: str,
        source_kind: OpportunitySourceKind,
        metadata: dict[str, object],
    ) -> ConnectorResult:
        base = await super().execute(
            entrypoint=entrypoint,
            source_kind=source_kind,
            metadata=metadata,
        )
        if base.decision is not AutomationDecision.READY:
            return base

        if self.watch_seconds:
            await asyncio.sleep(self.watch_seconds)

        html = self._load_html(entrypoint)
        soup = BeautifulSoup(html, "html.parser")
        claim_button = soup.select_one("#claim")
        if claim_button is None:
            return ConnectorResult(
                decision=AutomationDecision.MANUAL_REQUIRED,
                reason="claim-button-missing",
                claimed=False,
            )
        return ConnectorResult(
            decision=AutomationDecision.READY,
            reason="claim-clicked",
            claimed=True,
            evidence={"button_text": claim_button.get_text(strip=True)},
        )

    def _load_html(self, entrypoint: str) -> str:
        parsed = urlparse(entrypoint)
        if parsed.scheme != "file":
            raise ValueError("v1 connector currently supports file:// mock execution only")
        return Path(parsed.path).read_text(encoding="utf-8")
