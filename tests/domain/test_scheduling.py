from __future__ import annotations

from datetime import UTC, datetime, timedelta

from money_cache.domain.scheduling import DailyAttemptPolicy, next_eligible_at


def test_next_eligible_at_blocks_after_daily_limit() -> None:
    now = datetime(2026, 3, 25, 12, 0, tzinfo=UTC)
    attempts = [now - timedelta(hours=2), now - timedelta(minutes=30)]
    policy = DailyAttemptPolicy(cooldown_minutes=15, daily_max_attempts=2)

    eligible_at = next_eligible_at(now=now, attempts=attempts, policy=policy)

    assert eligible_at == datetime(2026, 3, 26, 0, 0, tzinfo=UTC)


def test_next_eligible_at_respects_cooldown() -> None:
    now = datetime(2026, 3, 25, 12, 0, tzinfo=UTC)
    attempts = [now - timedelta(minutes=10)]
    policy = DailyAttemptPolicy(cooldown_minutes=30, daily_max_attempts=3)

    eligible_at = next_eligible_at(now=now, attempts=attempts, policy=policy)

    assert eligible_at == datetime(2026, 3, 25, 12, 20, tzinfo=UTC)

