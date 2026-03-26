from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from subprocess import PIPE, Popen, run
from typing import Protocol


class AndroidCommandError(RuntimeError):
    pass


class AndroidControlBackend(Protocol):
    def ensure_device(self) -> str: ...
    def start_scrcpy(self) -> None: ...
    def focus_app(self, app_package: str, activity_hint: str | None = None) -> None: ...
    def tap(self, x: int, y: int) -> None: ...
    def swipe(self, start_x: int, start_y: int, end_x: int, end_y: int, duration_ms: int = 300) -> None: ...
    def type_text(self, text: str) -> None: ...
    def keyevent(self, keycode: str) -> None: ...
    def screenshot(self, path: Path) -> None: ...
    def dump_ui(self) -> str: ...
    def stop_scrcpy(self) -> None: ...


@dataclass(slots=True)
class ScrcpyAdbBackend:
    adb_serial: str | None = None
    adb_path: str = "adb"
    scrcpy_path: str = "scrcpy"
    scrcpy_args_profile: list[str] = field(default_factory=list)
    ui_dump_path: str = "/sdcard/money-cache-ui.xml"
    _selected_serial: str | None = field(default=None, init=False, repr=False)
    _scrcpy_process: object | None = field(default=None, init=False, repr=False)

    def ensure_device(self) -> str:
        result = run(
            [self.adb_path, "devices"],
            capture_output=True,
            check=True,
            text=True,
        )
        devices = self._parse_devices(result.stdout)
        if self.adb_serial:
            state = devices.get(self.adb_serial)
            if state != "device":
                raise AndroidCommandError(f"adb device {self.adb_serial!r} is unavailable")
            self._selected_serial = self.adb_serial
            return self._selected_serial

        available = [serial for serial, state in devices.items() if state == "device"]
        if not available:
            raise AndroidCommandError("No adb devices detected")
        if len(available) > 1:
            raise AndroidCommandError("Multiple adb devices detected; specify --adb-serial")
        self._selected_serial = available[0]
        return self._selected_serial

    def start_scrcpy(self) -> None:
        serial = self._require_serial()
        cmd = [self.scrcpy_path, "-s", serial, *self.scrcpy_args_profile]
        self._scrcpy_process = Popen(cmd)

    def focus_app(self, app_package: str, activity_hint: str | None = None) -> None:
        if activity_hint:
            self._run_adb("shell", "am", "start", "-n", activity_hint)
            return
        self._run_adb("shell", "monkey", "-p", app_package, "-c", "android.intent.category.LAUNCHER", "1")

    def tap(self, x: int, y: int) -> None:
        self._run_adb("shell", "input", "tap", str(x), str(y))

    def swipe(
        self,
        start_x: int,
        start_y: int,
        end_x: int,
        end_y: int,
        duration_ms: int = 300,
    ) -> None:
        self._run_adb(
            "shell",
            "input",
            "swipe",
            str(start_x),
            str(start_y),
            str(end_x),
            str(end_y),
            str(duration_ms),
        )

    def type_text(self, text: str) -> None:
        escaped = text.replace(" ", "%s")
        self._run_adb("shell", "input", "text", escaped)

    def keyevent(self, keycode: str) -> None:
        self._run_adb("shell", "input", "keyevent", keycode)

    def screenshot(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        result = self._run_adb("exec-out", "screencap", "-p", text=False)
        path.write_bytes(result.stdout)

    def dump_ui(self) -> str:
        self._run_adb("shell", "uiautomator", "dump", self.ui_dump_path)
        result = self._run_adb("exec-out", "cat", self.ui_dump_path)
        return result.stdout

    def stop_scrcpy(self) -> None:
        process = self._scrcpy_process
        if process is None:
            return
        process.terminate()
        process.wait(timeout=2.0)
        self._scrcpy_process = None

    def _run_adb(self, *args: str, text: bool = True):
        serial = self._require_serial()
        return run(
            [self.adb_path, "-s", serial, *args],
            capture_output=True,
            check=True,
            text=text,
        )

    def _require_serial(self) -> str:
        if self._selected_serial is None:
            return self.ensure_device()
        return self._selected_serial

    @staticmethod
    def _parse_devices(stdout: str) -> dict[str, str]:
        devices: dict[str, str] = {}
        for line in stdout.splitlines():
            if not line or line.startswith("List of devices attached"):
                continue
            serial, _, state = line.partition("\t")
            if serial and state:
                devices[serial.strip()] = state.strip()
        return devices
