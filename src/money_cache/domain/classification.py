from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from money_cache.domain.enums import AutomationDecision, OpportunitySourceKind

if TYPE_CHECKING:
    from money_cache.connectors.base import CandidateInput

SENSOR_KEYWORDS = ("만보기", "걸음", "위치", "gps", "location", "센서")
SECURITY_KEYWORDS = ("otp", "2차 인증", "생체인증", "얼굴인증", "지문", "캡차", "captcha")
ALREADY_CLAIMED_KEYWORDS = ("이미 참여", "이미 적립", "already claimed")
EXPIRED_KEYWORDS = ("종료", "만료", "expired")


@dataclass(slots=True)
class ClassificationDecision:
    decision: AutomationDecision
    reason: str


class OpportunityClassifier:
    def classify(self, candidate: CandidateInput) -> ClassificationDecision:
        haystack = " ".join(
            [
                candidate.title,
                candidate.entrypoint,
                str(candidate.metadata.get("summary", "")),
                str(candidate.metadata.get("title", "")),
            ]
        ).lower()

        if any(keyword in haystack for keyword in ALREADY_CLAIMED_KEYWORDS):
            return ClassificationDecision(AutomationDecision.ALREADY_CLAIMED, "already-claimed")
        if any(keyword in haystack for keyword in EXPIRED_KEYWORDS):
            return ClassificationDecision(AutomationDecision.EXPIRED, "expired")
        if any(keyword in haystack for keyword in SENSOR_KEYWORDS):
            return ClassificationDecision(AutomationDecision.UNSUPPORTED, "sensor-dependent")
        if any(keyword in haystack for keyword in SECURITY_KEYWORDS):
            return ClassificationDecision(AutomationDecision.MANUAL_REQUIRED, "security-gate")
        if candidate.source_kind is OpportunitySourceKind.OFFICIAL_WEB:
            return ClassificationDecision(AutomationDecision.READY, "official-web")
        if candidate.source_kind is OpportunitySourceKind.OFFICIAL_APP:
            return ClassificationDecision(AutomationDecision.MANUAL_REQUIRED, "app-review")
        return ClassificationDecision(AutomationDecision.MANUAL_REQUIRED, "needs-review")
