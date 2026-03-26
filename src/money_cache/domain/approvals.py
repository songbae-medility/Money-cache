from __future__ import annotations

from money_cache.domain.enums import ApprovalStatus


class ApprovalStateMachine:
    _ALLOWED = {
        ApprovalStatus.PENDING: {ApprovalStatus.APPROVED, ApprovalStatus.REJECTED},
        ApprovalStatus.APPROVED: set(),
        ApprovalStatus.REJECTED: set(),
    }

    def transition(self, *, current: ApprovalStatus, target: ApprovalStatus) -> ApprovalStatus:
        if target not in self._ALLOWED[current]:
            raise ValueError(f"invalid approval transition: {current} -> {target}")
        return target

