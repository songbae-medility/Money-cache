from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from money_cache.api.app import create_app
from money_cache.infra.settings import Settings


def test_runner_lifecycle(tmp_path: Path) -> None:
    settings = Settings(
        database_url=f"sqlite:///{tmp_path / 'money-cache.db'}",
        artifact_root=tmp_path / "artifacts",
        admin_token="test-token",
    )
    app = create_app(settings)
    client = TestClient(app)

    register_response = client.post(
        "/api/runner/register",
        json={"name": "pixel-01", "device_kind": "android"},
        headers={"X-Admin-Token": "test-token"},
    )
    assert register_response.status_code == 200
    device_id = register_response.json()["device_id"]

    seed_response = client.post(
        "/api/admin/bootstrap-demo",
        headers={"X-Admin-Token": "test-token"},
    )
    assert seed_response.status_code == 200

    lease_response = client.post(
        "/api/runner/lease",
        json={"device_id": device_id},
        headers={"X-Admin-Token": "test-token"},
    )
    assert lease_response.status_code == 200
    run_id = lease_response.json()["run"]["id"]
    assert lease_response.json()["run"]["result_state"] == "ready"
    assert lease_response.json()["run"]["platform"] == "naver_pay"
    assert lease_response.json()["run"]["source_kind"] == "official_web"
    assert lease_response.json()["run"]["entrypoint"] == "https://pay.naver.com/mock-reward"

    heartbeat_response = client.post(
        "/api/runner/heartbeat",
        json={"device_id": device_id},
        headers={"X-Admin-Token": "test-token"},
    )
    assert heartbeat_response.status_code == 200

    step_response = client.post(
        f"/api/runs/{run_id}/steps",
        json={"level": "info", "event": "claim-clicked", "message": "포인트 받기 클릭"},
        headers={"X-Admin-Token": "test-token"},
    )
    assert step_response.status_code == 200

    artifact_response = client.post(
        f"/api/runs/{run_id}/artifacts",
        json={"artifact_kind": "screenshot", "path": "run-1.png"},
        headers={"X-Admin-Token": "test-token"},
    )
    assert artifact_response.status_code == 200

    complete_response = client.post(
        f"/api/runs/{run_id}/complete",
        json={"status": "completed", "result_state": "ready"},
        headers={"X-Admin-Token": "test-token"},
    )
    assert complete_response.status_code == 200


def test_runner_registration_and_lease_expose_scrcpy_pattern_context(tmp_path: Path) -> None:
    settings = Settings(
        database_url=f"sqlite:///{tmp_path / 'money-cache.db'}",
        artifact_root=tmp_path / "artifacts",
        admin_token="test-token",
    )
    client = TestClient(create_app(settings))

    register_response = client.post(
        "/api/runner/register",
        json={
            "name": "pixel-01",
            "device_kind": "android",
            "adb_serial": "emulator-5554",
            "control_backend": "scrcpy_adb",
            "scrcpy_path": "/usr/local/bin/scrcpy",
            "scrcpy_args_profile": ["--stay-awake"],
            "usb_debugging_ready": True,
        },
        headers={"X-Admin-Token": "test-token"},
    )
    assert register_response.status_code == 200
    assert register_response.json()["control_backend"] == "scrcpy_adb"
    device_id = register_response.json()["device_id"]

    feed = client.post(
        "/api/admin/source-feeds",
        headers={"X-Admin-Token": "test-token"},
        json={
            "platform_slug": "toss",
            "source_kind": "official_app",
            "name": "토스 혜택 탭",
            "locator": "toss://benefit",
            "official": True,
        },
    ).json()
    opportunity = client.post(
        "/api/admin/discovery",
        headers={"X-Admin-Token": "test-token"},
        json={"source_feed_ids": [feed["id"]]},
    ).json()["items"][0]
    client.post(
        f"/api/admin/opportunities/{opportunity['id']}/patterns",
        headers={"X-Admin-Token": "test-token"},
        json={
            "name": "토스 혜택 포인트 받기",
            "app_package": "viva.republica.toss",
            "activity_hint": "viva.republica.toss/.benefit.BenefitActivity",
            "screen_expectations": [
                {"resource_id": "viva.republica.toss:id/reward_button", "text": "포인트 받기"}
            ],
            "action_script": [
                {"action": "launch"},
                {"action": "tap", "target": {"resource_id": "viva.republica.toss:id/reward_button"}},
            ],
            "takeover_policy": {"mode": "pause"},
        },
    )
    client.post(
        f"/api/admin/opportunities/{opportunity['id']}/approval",
        headers={"X-Admin-Token": "test-token"},
        json={"status": "approved", "approved_by": "ops-user"},
    )

    lease_response = client.post(
        "/api/runner/lease",
        json={"device_id": device_id},
        headers={"X-Admin-Token": "test-token"},
    )

    assert lease_response.status_code == 200
    run = lease_response.json()["run"]
    assert run["platform"] == "toss"
    assert run["result_state"] == "ready"
    assert run["app_package"] == "viva.republica.toss"
    assert run["pattern_id"] is not None
    assert run["action_script"][1]["action"] == "tap"


def test_runner_lease_skips_already_run_opportunity_for_same_day(tmp_path: Path) -> None:
    settings = Settings(
        database_url=f"sqlite:///{tmp_path / 'money-cache.db'}",
        artifact_root=tmp_path / "artifacts",
        admin_token="test-token",
    )
    client = TestClient(create_app(settings))

    register_response = client.post(
        "/api/runner/register",
        json={"name": "pixel-01", "device_kind": "android"},
        headers={"X-Admin-Token": "test-token"},
    )
    device_id = register_response.json()["device_id"]

    def create_approved(locator: str) -> tuple[int, str]:
        feed = client.post(
            "/api/admin/source-feeds",
            headers={"X-Admin-Token": "test-token"},
            json={
                "platform_slug": "toss",
                "source_kind": "official_app",
                "name": locator,
                "locator": locator,
                "official": True,
            },
        ).json()
        opportunity = client.post(
            "/api/admin/discovery",
            headers={"X-Admin-Token": "test-token"},
            json={"source_feed_ids": [feed["id"]]},
        ).json()["items"][0]
        client.post(
            f"/api/admin/opportunities/{opportunity['id']}/patterns",
            headers={"X-Admin-Token": "test-token"},
            json={
                "name": f"pattern-{locator}",
                "app_package": "com.android.settings",
                "activity_hint": "com.android.settings/.Settings",
                "screen_expectations": [{"content_desc": "설정 검색"}],
                "action_script": [{"action": "launch"}],
            },
        )
        client.post(
            f"/api/admin/opportunities/{opportunity['id']}/approval",
            headers={"X-Admin-Token": "test-token"},
            json={"status": "approved", "approved_by": "ops-user"},
        )
        return opportunity["id"], locator

    _first_opportunity_id, first_locator = create_approved("toss://benefit-first")
    _second_opportunity_id, second_locator = create_approved("toss://benefit-second")

    first_lease = client.post(
        "/api/runner/lease",
        json={"device_id": device_id},
        headers={"X-Admin-Token": "test-token"},
    )
    assert first_lease.status_code == 200
    assert first_lease.json()["run"]["entrypoint"] == f"{first_locator}/"
    run_id = first_lease.json()["run"]["id"]

    complete_response = client.post(
        f"/api/runs/{run_id}/complete",
        json={"status": "completed", "result_state": "ready"},
        headers={"X-Admin-Token": "test-token"},
    )
    assert complete_response.status_code == 200

    second_lease = client.post(
        "/api/runner/lease",
        json={"device_id": device_id},
        headers={"X-Admin-Token": "test-token"},
    )

    assert second_lease.status_code == 200
    assert second_lease.json()["run"]["entrypoint"] == f"{second_locator}/"
