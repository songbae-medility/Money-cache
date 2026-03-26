from __future__ import annotations

from enum import Enum


class PlatformSlug(str, Enum):
    NAVER_PAY = "naver_pay"
    TOSS = "toss"
    KAKAOPAY = "kakaopay"
    KB = "kb"

    @property
    def label(self) -> str:
        return {
            PlatformSlug.NAVER_PAY: "네이버페이",
            PlatformSlug.TOSS: "토스",
            PlatformSlug.KAKAOPAY: "카카오페이",
            PlatformSlug.KB: "KB",
        }[self]


class OpportunitySourceKind(str, Enum):
    OFFICIAL_WEB = "official_web"
    OFFICIAL_APP = "official_app"
    MANUAL_SEED = "manual_seed"
    COMMUNITY_HINT = "community_hint"


class AutomationDecision(str, Enum):
    READY = "ready"
    MANUAL_REQUIRED = "manual_required"
    UNSUPPORTED = "unsupported"
    EXPIRED = "expired"
    ALREADY_CLAIMED = "already_claimed"


class ApprovalStatus(str, Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"


class RunStatus(str, Enum):
    LEASED = "leased"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    PAUSED = "paused"

