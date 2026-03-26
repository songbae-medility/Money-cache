from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta


@dataclass(slots=True, frozen=True)
class DailyAttemptPolicy:
    cooldown_minutes: int
    daily_max_attempts: int


def next_eligible_at(
    *,
    now: datetime,
    attempts: list[datetime],
    policy: DailyAttemptPolicy,
) -> datetime:
    today_attempts = [attempt for attempt in attempts if attempt.astimezone(UTC).date() == now.astimezone(UTC).date()]
    if len(today_attempts) >= policy.daily_max_attempts:
        tomorrow = now.astimezone(UTC).date() + timedelta(days=1)
        return datetime.combine(tomorrow, datetime.min.time(), tzinfo=UTC)
    if not attempts:
        return now
    last_attempt = max(attempts)
    eligible_at = last_attempt + timedelta(minutes=policy.cooldown_minutes)
    return eligible_at if eligible_at > now else now

