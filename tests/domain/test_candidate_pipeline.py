from __future__ import annotations

from money_cache.connectors.base import CandidateInput
from money_cache.domain.classification import OpportunityClassifier
from money_cache.domain.enums import AutomationDecision, OpportunitySourceKind, PlatformSlug
from money_cache.domain.normalization import normalize_url


def test_normalize_url_drops_tracking_query_values() -> None:
    normalized = normalize_url(
        "HTTPS://PAY.NAVER.COM/event?id=42&utm_source=test&fbclid=abc#section"
    )

    assert normalized == "https://pay.naver.com/event?id=42"


def test_classifier_marks_official_web_candidate_as_ready() -> None:
    decision = OpportunityClassifier().classify(
        CandidateInput(
            platform=PlatformSlug.NAVER_PAY,
            source_kind=OpportunitySourceKind.OFFICIAL_WEB,
            title="네이버페이 5초 광고 보고 포인트 받기",
            entrypoint="https://pay.naver.com/benefit?id=11",
            metadata={"official": True},
        )
    )

    assert decision.decision is AutomationDecision.READY
    assert decision.reason == "official-web"


def test_classifier_blocks_sensor_dependent_candidates() -> None:
    decision = OpportunityClassifier().classify(
        CandidateInput(
            platform=PlatformSlug.KAKAOPAY,
            source_kind=OpportunitySourceKind.OFFICIAL_APP,
            title="카카오페이 만보기로 포인트 받기",
            entrypoint="kakaopay://open/walk",
            metadata={"official": True, "summary": "걷고 포인트 받기"},
        )
    )

    assert decision.decision is AutomationDecision.UNSUPPORTED
    assert "sensor" in decision.reason

