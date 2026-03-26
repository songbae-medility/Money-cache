from __future__ import annotations

import pytest

from money_cache.domain.approvals import ApprovalStateMachine
from money_cache.domain.enums import ApprovalStatus


def test_approval_state_machine_allows_pending_to_approved() -> None:
    next_status = ApprovalStateMachine().transition(
        current=ApprovalStatus.PENDING,
        target=ApprovalStatus.APPROVED,
    )

    assert next_status is ApprovalStatus.APPROVED


def test_approval_state_machine_rejects_invalid_transition() -> None:
    with pytest.raises(ValueError):
        ApprovalStateMachine().transition(
            current=ApprovalStatus.REJECTED,
            target=ApprovalStatus.APPROVED,
        )

