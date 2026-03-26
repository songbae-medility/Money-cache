from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from money_cache.api.app import create_app
from money_cache.infra.settings import Settings


def test_admin_dashboard_renders_candidate_summary(tmp_path: Path) -> None:
    settings = Settings(
        database_url=f"sqlite:///{tmp_path / 'money-cache.db'}",
        artifact_root=tmp_path / "artifacts",
        admin_token="test-token",
    )
    app = create_app(settings)
    client = TestClient(app)

    bootstrap_response = client.post(
        "/api/admin/bootstrap-demo",
        headers={"X-Admin-Token": "test-token"},
    )
    assert bootstrap_response.status_code == 200

    response = client.get("/admin", headers={"X-Admin-Token": "test-token"})

    assert response.status_code == 200
    assert "Money-cache Admin" in response.text
    assert "네이버페이" in response.text


def test_admin_can_register_feed_discover_candidate_and_update_approval(tmp_path: Path) -> None:
    settings = Settings(
        database_url=f"sqlite:///{tmp_path / 'admin-discovery.db'}",
        artifact_root=tmp_path / "artifacts",
        admin_token="test-token",
    )
    app = create_app(settings)
    client = TestClient(app)

    create_feed = client.post(
        "/api/admin/source-feeds",
        json={
            "platform": "naver_pay",
            "source_kind": "official_web",
            "name": "네이버페이 공식 피드",
            "locator": "https://pay.naver.com/benefit",
            "official": True,
        },
        headers={"X-Admin-Token": "test-token"},
    )
    assert create_feed.status_code == 201
    feed_id = create_feed.json()["id"]

    discover = client.post(
        "/api/admin/discover",
        json={"feed_ids": [feed_id]},
        headers={"X-Admin-Token": "test-token"},
    )
    assert discover.status_code == 200
    assert discover.json()["created"] == 1
    opportunity_id = discover.json()["opportunities"][0]["id"]
    assert discover.json()["opportunities"][0]["result_state"] == "ready"
    assert discover.json()["opportunities"][0]["approval_status"] == "pending"

    approve = client.post(
        f"/api/admin/opportunities/{opportunity_id}/approval",
        json={"status": "approved", "notes": "실행 허용"},
        headers={"X-Admin-Token": "test-token"},
    )
    assert approve.status_code == 200
    assert approve.json()["status"] == "approved"
