from __future__ import annotations

from money_cache.connectors.registry import build_connector_registry
from money_cache.domain.enums import PlatformSlug


def test_registry_exposes_v1_connectors() -> None:
    registry = build_connector_registry()

    assert set(registry) == {
        PlatformSlug.NAVER_PAY,
        PlatformSlug.TOSS,
        PlatformSlug.KAKAOPAY,
        PlatformSlug.KB,
    }

    assert registry[PlatformSlug.NAVER_PAY].capabilities.supports_automation is True
    assert registry[PlatformSlug.TOSS].capabilities.supports_manual_takeover is True
    assert registry[PlatformSlug.KAKAOPAY].capabilities.supports_automation is True
