from __future__ import annotations

from money_cache.connectors.base import BaseConnector
from money_cache.connectors.kakaopay_android import KakaopayAndroidConnector
from money_cache.connectors.kb_android import KbAndroidConnector
from money_cache.connectors.naver_pay_web import NaverPayWebConnector
from money_cache.connectors.toss_android import TossAndroidConnector
from money_cache.domain.enums import PlatformSlug


def build_connector_registry() -> dict[PlatformSlug, BaseConnector]:
    return {
        PlatformSlug.NAVER_PAY: NaverPayWebConnector(),
        PlatformSlug.TOSS: TossAndroidConnector(),
        PlatformSlug.KAKAOPAY: KakaopayAndroidConnector(),
        PlatformSlug.KB: KbAndroidConnector(),
    }

