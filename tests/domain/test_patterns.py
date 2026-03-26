from __future__ import annotations

from money_cache.domain.enums import PlatformSlug
from money_cache.domain.patterns import fingerprint_pattern


def test_fingerprint_pattern_is_stable_and_changes_with_steps() -> None:
    base = fingerprint_pattern(
        platform=PlatformSlug.TOSS,
        app_package="viva.republica.toss",
        screen_expectations=[
            {"resource_id": "viva.republica.toss:id/reward_button", "text": "포인트 받기"},
        ],
        action_script=[
            {"action": "launch"},
            {"action": "tap", "target": {"resource_id": "viva.republica.toss:id/reward_button"}},
        ],
    )
    same = fingerprint_pattern(
        platform=PlatformSlug.TOSS,
        app_package="viva.republica.toss",
        screen_expectations=[
            {"resource_id": "viva.republica.toss:id/reward_button", "text": "포인트 받기"},
        ],
        action_script=[
            {"action": "launch"},
            {"action": "tap", "target": {"resource_id": "viva.republica.toss:id/reward_button"}},
        ],
    )
    changed = fingerprint_pattern(
        platform=PlatformSlug.TOSS,
        app_package="viva.republica.toss",
        screen_expectations=[
            {"resource_id": "viva.republica.toss:id/reward_button", "text": "포인트 받기"},
        ],
        action_script=[
            {"action": "launch"},
            {"action": "tap", "target": {"resource_id": "viva.republica.toss:id/reward_button"}},
            {"action": "keyevent", "keycode": "BACK"},
        ],
    )

    assert base == same
    assert base != changed
