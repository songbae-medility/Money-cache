from __future__ import annotations

from typing import Protocol

from money_cache.domain.enums import AutomationDecision


class RunnerProtocol(Protocol):
    def register(
        self,
        *,
        name: str,
        device_kind: str,
        adb_serial: str | None = None,
        control_backend: str | None = None,
        scrcpy_path: str | None = None,
        scrcpy_args_profile: list[str] | None = None,
        usb_debugging_ready: bool | None = None,
    ) -> dict[str, object]: ...
    def heartbeat(self, *, device_id: int) -> dict[str, object]: ...
    def lease(self, *, device_id: int) -> dict[str, object]: ...
    def append_step(self, *, run_id: int, level: str, event: str, message: str) -> dict[str, object]: ...
    def complete(
        self,
        *,
        run_id: int,
        status: str,
        result_state: str,
        manual_reason: str | None = None,
    ) -> dict[str, object]: ...


class PollingRunner:
    def __init__(
        self,
        *,
        client: RunnerProtocol,
        device_name: str,
        device_kind: str,
        execution_engine: object | None = None,
        adb_serial: str | None = None,
        control_backend: str | None = None,
        scrcpy_path: str | None = None,
        scrcpy_args_profile: list[str] | None = None,
        usb_debugging_ready: bool | None = None,
    ) -> None:
        self.client = client
        self.device_name = device_name
        self.device_kind = device_kind
        self.device_id: int | None = None
        self.execution_engine = execution_engine
        self.adb_serial = adb_serial
        self.control_backend = control_backend
        self.scrcpy_path = scrcpy_path
        self.scrcpy_args_profile = scrcpy_args_profile or []
        self.usb_debugging_ready = usb_debugging_ready

    def process_once(self) -> None:
        if self.device_id is None:
            registered = self.client.register(
                name=self.device_name,
                device_kind=self.device_kind,
                adb_serial=self.adb_serial,
                control_backend=self.control_backend,
                scrcpy_path=self.scrcpy_path,
                scrcpy_args_profile=self.scrcpy_args_profile,
                usb_debugging_ready=self.usb_debugging_ready,
            )
            self.device_id = int(registered["device_id"])

        self.client.heartbeat(device_id=self.device_id)
        leased = self.client.lease(device_id=self.device_id)
        run = leased.get("run")
        if not run:
            return

        run_id = int(run["id"])
        result_state = str(run["result_state"])
        self.client.append_step(
            run_id=run_id,
            level="info",
            event="run-leased",
            message=f"Leased run {run_id} with state {result_state}",
        )
        if self.execution_engine is None or "platform" not in run:
            self.client.complete(
                run_id=run_id,
                status="completed",
                result_state=result_state,
                manual_reason=None,
            )
            return

        resolution = self.execution_engine.resolve(run)
        if resolution.decision is AutomationDecision.MANUAL_REQUIRED:
            self.client.append_step(
                run_id=run_id,
                level="warning",
                event="manual-takeover-required",
                message=resolution.reason,
            )
            self.client.complete(
                run_id=run_id,
                status="paused",
                result_state=resolution.decision.value,
                manual_reason=resolution.reason,
            )
            return

        if resolution.decision is AutomationDecision.UNSUPPORTED:
            self.client.complete(
                run_id=run_id,
                status="failed",
                result_state=resolution.decision.value,
                manual_reason=resolution.reason,
            )
            return

        self.client.complete(
            run_id=run_id,
            status="completed",
            result_state=resolution.decision.value,
            manual_reason=None,
        )
