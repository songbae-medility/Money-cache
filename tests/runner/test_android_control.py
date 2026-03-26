from __future__ import annotations

from pathlib import Path
from subprocess import CompletedProcess

import pytest

from money_cache.runner.android_control import AndroidCommandError, ScrcpyAdbBackend


UI_XML = """
<?xml version='1.0' encoding='UTF-8' standalone='yes' ?>
<hierarchy rotation="0">
  <node
    index="0"
    text="포인트 받기"
    resource-id="viva.republica.toss:id/reward_button"
    class="android.widget.Button"
    package="viva.republica.toss"
    content-desc="포인트 받기"
    bounds="[10,20][110,220]" />
</hierarchy>
""".strip()


class FakePopen:
    def __init__(self, cmd: list[str]) -> None:
        self.cmd = cmd
        self.terminated = False

    def terminate(self) -> None:
        self.terminated = True

    def wait(self, timeout: float | None = None) -> int:
        return 0


def test_scrcpy_backend_selects_device_and_builds_commands(monkeypatch, tmp_path: Path) -> None:
    commands: list[list[str]] = []
    popens: list[FakePopen] = []

    def fake_run(cmd: list[str], *, capture_output: bool, check: bool, text: bool = False, input: bytes | None = None):
        del capture_output, check, text, input
        commands.append(cmd)
        if cmd == ["adb", "devices"]:
            return CompletedProcess(cmd, 0, stdout="List of devices attached\nemulator-5554\tdevice\n", stderr="")
        if cmd[:5] == ["adb", "-s", "emulator-5554", "shell", "uiautomator"]:
            return CompletedProcess(cmd, 0, stdout="", stderr="")
        if cmd[:5] == ["adb", "-s", "emulator-5554", "exec-out", "cat"]:
            return CompletedProcess(cmd, 0, stdout=UI_XML, stderr="")
        if cmd[:5] == ["adb", "-s", "emulator-5554", "exec-out", "screencap"]:
            return CompletedProcess(cmd, 0, stdout=b"png-bytes", stderr=b"")
        return CompletedProcess(cmd, 0, stdout="", stderr="")

    def fake_popen(cmd: list[str]) -> FakePopen:
        process = FakePopen(cmd)
        popens.append(process)
        return process

    monkeypatch.setattr("money_cache.runner.android_control.run", fake_run)
    monkeypatch.setattr("money_cache.runner.android_control.Popen", fake_popen)

    backend = ScrcpyAdbBackend(
        adb_serial=None,
        scrcpy_path="scrcpy",
        scrcpy_args_profile=["--stay-awake"],
    )

    device = backend.ensure_device()
    backend.start_scrcpy()
    xml = backend.dump_ui()
    screenshot_path = tmp_path / "screen.png"
    backend.screenshot(screenshot_path)
    backend.tap(10, 20)
    backend.keyevent("BACK")
    backend.stop_scrcpy()

    assert device == "emulator-5554"
    assert popens[0].cmd == ["scrcpy", "-s", "emulator-5554", "--stay-awake"]
    assert xml == UI_XML
    assert screenshot_path.read_bytes() == b"png-bytes"
    assert ["adb", "-s", "emulator-5554", "shell", "input", "tap", "10", "20"] in commands
    assert ["adb", "-s", "emulator-5554", "shell", "input", "keyevent", "BACK"] in commands
    assert popens[0].terminated is True


def test_scrcpy_backend_requires_single_or_explicit_device(monkeypatch) -> None:
    def fake_run(cmd: list[str], *, capture_output: bool, check: bool, text: bool = False, input: bytes | None = None):
        del capture_output, check, text, input
        return CompletedProcess(
            cmd,
            0,
            stdout="List of devices attached\nemulator-5554\tdevice\nemulator-5556\tdevice\n",
            stderr="",
        )

    monkeypatch.setattr("money_cache.runner.android_control.run", fake_run)

    backend = ScrcpyAdbBackend(adb_serial=None, scrcpy_path="scrcpy")

    with pytest.raises(AndroidCommandError, match="Multiple adb devices detected"):
        backend.ensure_device()
