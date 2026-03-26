from __future__ import annotations

from pathlib import Path
from fastapi.testclient import TestClient

from money_cache.api.app import create_app
from money_cache.infra.settings import Settings
from money_cache.runner.client import RunnerClient


def test_runner_client_can_register_and_lease(tmp_path: Path) -> None:
    settings = Settings(
        database_url=f"sqlite:///{tmp_path / 'runner-client.db'}",
        artifact_root=tmp_path / "artifacts",
        admin_token="test-token",
    )
    app = create_app(settings)

    with TestClient(app) as client:
        client.post("/api/admin/bootstrap-demo", headers={"X-Admin-Token": "test-token"})
        runner = RunnerClient(
            base_url=str(client.base_url),
            admin_token="test-token",
            transport=client._transport,  # noqa: SLF001
        )

        device = runner.register(name="pixel-01", device_kind="android")
        leased = runner.lease(device_id=device["device_id"])

        assert leased["run"] is not None
        assert leased["run"]["result_state"] == "ready"
