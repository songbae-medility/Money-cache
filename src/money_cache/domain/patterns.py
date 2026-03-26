from __future__ import annotations

import json
from hashlib import sha1

from money_cache.domain.enums import PlatformSlug


def fingerprint_pattern(
    *,
    platform: PlatformSlug,
    app_package: str,
    screen_expectations: list[dict[str, object]],
    action_script: list[dict[str, object]],
) -> str:
    anchors = [
        {
            "resource_id": expectation.get("resource_id"),
            "text": expectation.get("text"),
            "content_desc": expectation.get("content_desc"),
        }
        for expectation in screen_expectations
    ]
    payload = {
        "platform": platform.value,
        "app_package": app_package,
        "anchors": anchors,
        "step_count": len(action_script),
    }
    encoded = json.dumps(payload, ensure_ascii=False, sort_keys=True).encode("utf-8")
    return sha1(encoded).hexdigest()
