from __future__ import annotations

from typing import Any

import httpx


class RunnerClient:
    def __init__(
        self,
        *,
        base_url: str,
        admin_token: str,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        self._client = httpx.Client(
            base_url=base_url,
            transport=transport,
            headers={"X-Admin-Token": admin_token},
        )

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
    ) -> dict[str, Any]:
        response = self._client.post(
            "/api/runner/register",
            json={
                "name": name,
                "device_kind": device_kind,
                "adb_serial": adb_serial,
                "control_backend": control_backend,
                "scrcpy_path": scrcpy_path,
                "scrcpy_args_profile": scrcpy_args_profile or [],
                "usb_debugging_ready": usb_debugging_ready,
            },
        )
        response.raise_for_status()
        return response.json()

    def lease(self, *, device_id: int) -> dict[str, Any]:
        response = self._client.post("/api/runner/lease", json={"device_id": device_id})
        response.raise_for_status()
        return response.json()

    def heartbeat(self, *, device_id: int) -> dict[str, Any]:
        response = self._client.post("/api/runner/heartbeat", json={"device_id": device_id})
        response.raise_for_status()
        return response.json()

    def append_step(self, *, run_id: int, level: str, event: str, message: str) -> dict[str, Any]:
        response = self._client.post(
            f"/api/runs/{run_id}/steps",
            json={"level": level, "event": event, "message": message},
        )
        response.raise_for_status()
        return response.json()

    def append_artifact(self, *, run_id: int, artifact_kind: str, path: str) -> dict[str, Any]:
        response = self._client.post(
            f"/api/runs/{run_id}/artifacts",
            json={"artifact_kind": artifact_kind, "path": path},
        )
        response.raise_for_status()
        return response.json()

    def complete(
        self,
        *,
        run_id: int,
        status: str,
        result_state: str,
        manual_reason: str | None = None,
    ) -> dict[str, Any]:
        response = self._client.post(
            f"/api/runs/{run_id}/complete",
            json={"status": status, "result_state": result_state, "manual_reason": manual_reason},
        )
        response.raise_for_status()
        return response.json()

    def close(self) -> None:
        self._client.close()
