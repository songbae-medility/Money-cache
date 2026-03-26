from __future__ import annotations

import pytest

from money_cache.connectors.android import AndroidViewSnapshot
from money_cache.connectors.kakaopay_android import KakaopayAndroidConnector
from money_cache.connectors.kb_android import KbAndroidConnector
from money_cache.connectors.toss_android import TossAndroidConnector
from money_cache.domain.enums import AutomationDecision, OpportunitySourceKind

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


@pytest.mark.asyncio
async def test_android_connectors_pause_on_security_gate() -> None:
    snapshot = AndroidViewSnapshot(text_blocks=["생체인증 후 참여 가능"])

    for connector in [TossAndroidConnector(), KakaopayAndroidConnector(), KbAndroidConnector()]:
        result = await connector.preflight(
            source_kind=OpportunitySourceKind.OFFICIAL_APP,
            snapshot=snapshot,
            metadata={"title": "리워드 참여"},
        )
        assert result.decision is AutomationDecision.MANUAL_REQUIRED


@pytest.mark.asyncio
async def test_kakaopay_android_marks_sensor_reward_as_unsupported() -> None:
    snapshot = AndroidViewSnapshot(text_blocks=["만보기", "하루 1만보 달성"])
    connector = KakaopayAndroidConnector()

    result = await connector.preflight(
        source_kind=OpportunitySourceKind.OFFICIAL_APP,
        snapshot=snapshot,
        metadata={"title": "만보기 챌린지"},
    )

    assert result.decision is AutomationDecision.UNSUPPORTED


def test_android_view_snapshot_parses_uiautomator_dump_and_matches_expectations() -> None:
    snapshot = AndroidViewSnapshot.from_uiautomator_dump(UI_XML)

    assert snapshot.package_name == "viva.republica.toss"
    assert snapshot.find_anchor(resource_id="viva.republica.toss:id/reward_button") is not None
    assert snapshot.matches_expectations(
        [{"resource_id": "viva.republica.toss:id/reward_button", "text": "포인트 받기"}]
    )


@pytest.mark.asyncio
async def test_toss_android_connector_becomes_ready_for_approved_pattern() -> None:
    snapshot = AndroidViewSnapshot.from_uiautomator_dump(UI_XML)
    connector = TossAndroidConnector()

    result = await connector.preflight(
        source_kind=OpportunitySourceKind.OFFICIAL_APP,
        snapshot=snapshot,
        metadata={
            "title": "혜택 탭 미션",
            "app_package": "viva.republica.toss",
            "pattern_id": 7,
            "screen_expectations": [
                {"resource_id": "viva.republica.toss:id/reward_button", "text": "포인트 받기"}
            ],
            "action_script": [
                {"action": "launch"},
                {"action": "tap", "target": {"resource_id": "viva.republica.toss:id/reward_button"}},
            ],
        },
    )

    assert result.decision is AutomationDecision.READY
