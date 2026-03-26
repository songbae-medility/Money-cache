from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from money_cache.api.app import create_app
from money_cache.infra.settings import Settings


def _make_client(tmp_path: Path) -> TestClient:
    settings = Settings(
        database_url=f"sqlite:///{tmp_path / 'money-cache.db'}",
        artifact_root=tmp_path / "artifacts",
        admin_token="test-token",
    )
    return TestClient(create_app(settings))


def _admin_headers() -> dict[str, str]:
    return {"X-Admin-Token": "test-token"}


def test_register_source_feed_and_list_it(tmp_path: Path) -> None:
    client = _make_client(tmp_path)

    create_response = client.post(
        "/api/admin/source-feeds",
        headers=_admin_headers(),
        json={
            "platform_slug": "naver_pay",
            "source_kind": "official_web",
            "name": "네이버페이 공식 혜택",
            "locator": "HTTPS://PAY.NAVER.COM/event?id=42&utm_source=test",
            "official": True,
        },
    )

    assert create_response.status_code == 201
    created = create_response.json()
    assert created["platform_slug"] == "naver_pay"
    assert created["locator"] == "https://pay.naver.com/event?id=42"
    assert created["official"] is True

    list_response = client.get("/api/admin/source-feeds", headers=_admin_headers())

    assert list_response.status_code == 200
    assert list_response.json()["items"] == [created]


def test_discovery_from_feed_creates_pending_opportunity_without_duplicates(tmp_path: Path) -> None:
    client = _make_client(tmp_path)

    feed = client.post(
        "/api/admin/source-feeds",
        headers=_admin_headers(),
        json={
            "platform_slug": "naver_pay",
            "source_kind": "official_web",
            "name": "네이버페이 5초 광고 보고 포인트 받기",
            "locator": "HTTPS://PAY.NAVER.COM/event?id=42&utm_source=test",
            "official": True,
        },
    ).json()

    first_run = client.post(
        "/api/admin/discovery",
        headers=_admin_headers(),
        json={"source_feed_ids": [feed["id"]]},
    )

    assert first_run.status_code == 200
    first_item = first_run.json()["items"][0]
    assert first_item["source_feed_id"] == feed["id"]
    assert first_item["result_state"] == "ready"
    assert first_item["approval_status"] == "pending"
    assert first_item["entrypoint"] == "https://pay.naver.com/event?id=42"

    second_run = client.post(
        "/api/admin/discovery",
        headers=_admin_headers(),
        json={"source_feed_ids": [feed["id"]]},
    )

    assert second_run.status_code == 200
    assert len(second_run.json()["items"]) == 1

    opportunities = client.get("/api/admin/opportunities", headers=_admin_headers())

    assert opportunities.status_code == 200
    assert len(opportunities.json()["items"]) == 1
    assert opportunities.json()["items"][0]["id"] == first_item["id"]


def test_update_opportunity_approval_exposes_updated_status_in_api(tmp_path: Path) -> None:
    client = _make_client(tmp_path)

    feed = client.post(
        "/api/admin/source-feeds",
        headers=_admin_headers(),
        json={
            "platform_slug": "naver_pay",
            "source_kind": "official_web",
            "name": "네이버페이 5초 광고 보고 포인트 받기",
            "locator": "https://pay.naver.com/event?id=42",
            "official": True,
        },
    ).json()
    discovered = client.post(
        "/api/admin/discovery",
        headers=_admin_headers(),
        json={"source_feed_ids": [feed["id"]]},
    ).json()["items"][0]

    approval_response = client.post(
        f"/api/admin/opportunities/{discovered['id']}/approval",
        headers=_admin_headers(),
        json={
            "status": "approved",
            "approved_by": "ops-user",
            "notes": "공식 이벤트 확인",
        },
    )

    assert approval_response.status_code == 200
    approved = approval_response.json()
    assert approved["approval_status"] == "approved"
    assert approved["approved_by"] == "ops-user"
    assert approved["notes"] == "공식 이벤트 확인"

    opportunities = client.get("/api/admin/opportunities", headers=_admin_headers())

    assert opportunities.status_code == 200
    assert opportunities.json()["items"][0]["approval_status"] == "approved"


def test_create_pattern_for_app_opportunity_and_list_patterns(tmp_path: Path) -> None:
    client = _make_client(tmp_path)

    feed = client.post(
        "/api/admin/source-feeds",
        headers=_admin_headers(),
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
        headers=_admin_headers(),
        json={"source_feed_ids": [feed["id"]]},
    ).json()["items"][0]

    pattern_response = client.post(
        f"/api/admin/opportunities/{opportunity['id']}/patterns",
        headers=_admin_headers(),
        json={
            "name": "토스 혜택 포인트 받기",
            "app_package": "viva.republica.toss",
            "activity_hint": "viva.republica.toss/.benefit.BenefitActivity",
            "trigger_source": "official_app",
            "screen_expectations": [
                {"resource_id": "viva.republica.toss:id/reward_button", "text": "포인트 받기"}
            ],
            "action_script": [
                {"action": "launch"},
                {"action": "tap", "target": {"resource_id": "viva.republica.toss:id/reward_button"}},
            ],
            "cooldown_policy": {"daily_max_attempts": 1},
            "manual_escalation_rules": ["security-gate", "screen-drift"],
            "takeover_policy": {"mode": "pause"},
        },
    )

    assert pattern_response.status_code == 201
    created = pattern_response.json()
    assert created["app_package"] == "viva.republica.toss"
    assert created["opportunity_id"] == opportunity["id"]

    patterns_response = client.get("/api/admin/patterns", headers=_admin_headers())

    assert patterns_response.status_code == 200
    assert patterns_response.json()["items"][0]["fingerprint"] == created["fingerprint"]


def test_admin_dashboard_renders_source_feeds_and_approval_status(tmp_path: Path) -> None:
    client = _make_client(tmp_path)

    feed = client.post(
        "/api/admin/source-feeds",
        headers=_admin_headers(),
        json={
            "platform_slug": "naver_pay",
            "source_kind": "official_web",
            "name": "네이버페이 공식 혜택",
            "locator": "https://pay.naver.com/event?id=42",
            "official": True,
        },
    ).json()
    opportunity = client.post(
        "/api/admin/discovery",
        headers=_admin_headers(),
        json={"source_feed_ids": [feed["id"]]},
    ).json()["items"][0]
    client.post(
        f"/api/admin/opportunities/{opportunity['id']}/approval",
        headers=_admin_headers(),
        json={
            "status": "approved",
            "approved_by": "ops-user",
            "notes": "공식 이벤트 확인",
        },
    )

    response = client.get("/admin", headers=_admin_headers())

    assert response.status_code == 200
    assert "네이버페이 공식 혜택" in response.text
    assert "네이버페이 5초 광고 보고 포인트 받기" in response.text
    assert "approved" in response.text
