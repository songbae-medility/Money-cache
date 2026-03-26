from __future__ import annotations

from money_cache.domain.enums import AutomationDecision
from money_cache.runner.service import PollingRunner


class FakeRunnerClient:
    def __init__(self, run_payload: dict[str, object] | None = None) -> None:
        self.calls: list[tuple[str, dict[str, object]]] = []
        self.run_payload = run_payload or {"id": 33, "result_state": "ready"}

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
    ) -> dict[str, object]:
        self.calls.append(
            (
                "register",
                {
                    "name": name,
                    "device_kind": device_kind,
                    "adb_serial": adb_serial,
                    "control_backend": control_backend,
                    "scrcpy_path": scrcpy_path,
                    "scrcpy_args_profile": scrcpy_args_profile,
                    "usb_debugging_ready": usb_debugging_ready,
                },
            )
        )
        return {"device_id": 7}

    def heartbeat(self, *, device_id: int) -> dict[str, object]:
        self.calls.append(("heartbeat", {"device_id": device_id}))
        return {"updated": True}

    def lease(self, *, device_id: int) -> dict[str, object]:
        self.calls.append(("lease", {"device_id": device_id}))
        return {"run": self.run_payload}

    def append_step(self, *, run_id: int, level: str, event: str, message: str) -> dict[str, object]:
        self.calls.append(
            ("append_step", {"run_id": run_id, "level": level, "event": event, "message": message})
        )
        return {"id": 1}

    def complete(
        self,
        *,
        run_id: int,
        status: str,
        result_state: str,
        manual_reason: str | None = None,
    ) -> dict[str, object]:
        self.calls.append(
            (
                "complete",
                {
                    "run_id": run_id,
                    "status": status,
                    "result_state": result_state,
                    "manual_reason": manual_reason,
                },
            )
        )
        return {"updated": True}


def test_polling_runner_processes_a_ready_run() -> None:
    client = FakeRunnerClient()
    runner = PollingRunner(
        client=client,
        device_name="pixel-01",
        device_kind="android",
        adb_serial="emulator-5554",
        control_backend="scrcpy_adb",
        scrcpy_path="scrcpy",
        scrcpy_args_profile=["--stay-awake"],
        usb_debugging_ready=True,
    )

    runner.process_once()

    assert client.calls == [
        (
            "register",
            {
                "name": "pixel-01",
                "device_kind": "android",
                "adb_serial": "emulator-5554",
                "control_backend": "scrcpy_adb",
                "scrcpy_path": "scrcpy",
                "scrcpy_args_profile": ["--stay-awake"],
                "usb_debugging_ready": True,
            },
        ),
        ("heartbeat", {"device_id": 7}),
        ("lease", {"device_id": 7}),
        (
            "append_step",
            {
                "run_id": 33,
                "level": "info",
                "event": "run-leased",
                "message": "Leased run 33 with state ready",
            },
        ),
        ("complete", {"run_id": 33, "status": "completed", "result_state": "ready", "manual_reason": None}),
    ]


class FakeExecutionEngine:
    def __init__(self, decision: AutomationDecision) -> None:
        self.decision = decision
        self.payloads: list[dict[str, object]] = []

    def resolve(self, run_payload: dict[str, object]):
        self.payloads.append(run_payload)

        class Result:
            def __init__(self, decision: AutomationDecision) -> None:
                self.decision = decision
                self.reason = "resolved"
                self.claimed = decision is AutomationDecision.READY
                self.evidence = {}
        return Result(self.decision)


def test_polling_runner_pauses_run_when_execution_engine_requires_manual_takeover() -> None:
    client = FakeRunnerClient(
        run_payload={
            "id": 44,
            "result_state": "ready",
            "platform": "toss",
            "entrypoint": "toss://benefit",
            "source_kind": "official_app",
            "metadata": {"title": "혜택 탭"},
        }
    )
    engine = FakeExecutionEngine(AutomationDecision.MANUAL_REQUIRED)
    runner = PollingRunner(
        client=client,
        device_name="pixel-01",
        device_kind="android",
        control_backend="scrcpy_adb",
        execution_engine=engine,
    )

    runner.process_once()

    assert engine.payloads == [client.run_payload]
    assert client.calls[-1] == (
        "complete",
        {
            "run_id": 44,
            "status": "paused",
            "result_state": "manual_required",
            "manual_reason": "resolved",
        },
    )
    assert client.calls[-2] == (
        "append_step",
        {
            "run_id": 44,
            "level": "warning",
            "event": "manual-takeover-required",
            "message": "resolved",
        },
    )
