from __future__ import annotations

from money_cache.connectors.android import PatternDrivenAndroidConnector
from money_cache.domain.enums import PlatformSlug


class TossAndroidConnector(PatternDrivenAndroidConnector):
    slug = PlatformSlug.TOSS
