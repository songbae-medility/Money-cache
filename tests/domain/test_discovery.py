from __future__ import annotations

from money_cache.domain.discovery import SourceFeedSeed, build_candidate_from_feed, fingerprint_candidate
from money_cache.domain.enums import OpportunitySourceKind, PlatformSlug


def test_build_candidate_from_feed_normalizes_locator_and_preserves_source_kind() -> None:
    candidate = build_candidate_from_feed(
        SourceFeedSeed(
            platform=PlatformSlug.NAVER_PAY,
            source_kind=OpportunitySourceKind.OFFICIAL_WEB,
            name="네이버페이 5초 광고 보고 포인트 받기",
            locator="HTTPS://PAY.NAVER.COM/event?id=42&utm_source=test",
            official=True,
        )
    )

    assert candidate.platform is PlatformSlug.NAVER_PAY
    assert candidate.source_kind is OpportunitySourceKind.OFFICIAL_WEB
    assert candidate.entrypoint == "https://pay.naver.com/event?id=42"
    assert candidate.metadata["official"] is True


def test_fingerprint_candidate_ignores_tracking_query_values() -> None:
    seed = SourceFeedSeed(
        platform=PlatformSlug.NAVER_PAY,
        source_kind=OpportunitySourceKind.OFFICIAL_WEB,
        name="네이버페이 5초 광고 보고 포인트 받기",
        locator="https://pay.naver.com/event?id=42&utm_source=test",
        official=True,
    )

    first = fingerprint_candidate(build_candidate_from_feed(seed))
    second = fingerprint_candidate(
        build_candidate_from_feed(
            SourceFeedSeed(
                platform=PlatformSlug.NAVER_PAY,
                source_kind=OpportunitySourceKind.OFFICIAL_WEB,
                name="네이버페이 5초 광고 보고 포인트 받기",
                locator="https://pay.naver.com/event?id=42&utm_medium=display",
                official=True,
            )
        )
    )

    assert first == second
