from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from typer.testing import CliRunner

from money_cache import cli


class FakeRunnerClient:
    def __init__(self, *, base_url: str, admin_token: str) -> None:
        self.base_url = base_url
        self.admin_token = admin_token
        self.closed = False

    def close(self) -> None:
        self.closed = True


class FakePollingRunner:
    def __init__(
        self,
        *,
        client,
        device_name: str,
        device_kind: str,
        execution_engine,
        adb_serial: str | None = None,
        control_backend: str | None = None,
        scrcpy_path: str | None = None,
        scrcpy_args_profile: list[str] | None = None,
        usb_debugging_ready: bool | None = None,
    ) -> None:
        self.client = client
        self.device_name = device_name
        self.device_kind = device_kind
        self.execution_engine = execution_engine
        self.adb_serial = adb_serial
        self.control_backend = control_backend
        self.scrcpy_path = scrcpy_path
        self.scrcpy_args_profile = scrcpy_args_profile
        self.usb_debugging_ready = usb_debugging_ready
        self.processed = False

    def process_once(self) -> None:
        self.processed = True


class FakeBackend:
    def __init__(self) -> None:
        self.checked = False

    def ensure_device(self) -> str:
        self.checked = True
        return "emulator-5554"


def test_run_once_command_executes_polling_runner(monkeypatch) -> None:
    captured: dict[str, object] = {}

    def fake_client_factory(*, base_url: str, admin_token: str):
        client = FakeRunnerClient(base_url=base_url, admin_token=admin_token)
        captured["client"] = client
        return client

    def fake_backend_factory(**_: object):
        backend = FakeBackend()
        captured["backend"] = backend
        return backend

    def fake_runner_factory(
        *,
        client,
        device_name: str,
        device_kind: str,
        execution_engine,
        adb_serial: str | None = None,
        control_backend: str | None = None,
        scrcpy_path: str | None = None,
        scrcpy_args_profile: list[str] | None = None,
        usb_debugging_ready: bool | None = None,
    ):
        runner = FakePollingRunner(
            client=client,
            device_name=device_name,
            device_kind=device_kind,
            execution_engine=execution_engine,
            adb_serial=adb_serial,
            control_backend=control_backend,
            scrcpy_path=scrcpy_path,
            scrcpy_args_profile=scrcpy_args_profile,
            usb_debugging_ready=usb_debugging_ready,
        )
        captured["runner"] = runner
        return runner

    monkeypatch.setattr(cli, "RunnerClient", fake_client_factory)
    monkeypatch.setattr(cli, "PollingRunner", fake_runner_factory)
    monkeypatch.setattr(cli, "build_android_backend", fake_backend_factory)

    result = CliRunner().invoke(
        cli.app,
        [
            "run-once",
            "--base-url",
            "http://localhost:8000",
            "--admin-token",
            "test-token",
            "--device-name",
            "pixel-01",
            "--adb-serial",
            "emulator-5554",
            "--scrcpy-path",
            "/usr/local/bin/scrcpy",
            "--scrcpy-arg",
            "--stay-awake",
        ],
    )

    assert result.exit_code == 0
    assert captured["client"].base_url == "http://localhost:8000"
    assert captured["backend"].checked is True
    assert captured["runner"].processed is True
    assert captured["runner"].adb_serial == "emulator-5554"
    assert captured["runner"].control_backend == "scrcpy_adb"
    assert captured["client"].closed is True


def test_module_entrypoint_prints_help() -> None:
    package_root = Path(__file__).resolve().parents[1]
    result = subprocess.run(
        [sys.executable, "-m", "money_cache", "--help"],
        cwd=package_root,
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0
    assert "Money-cache control plane and local runner helpers." in result.stdout
