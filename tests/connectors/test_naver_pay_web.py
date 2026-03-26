from __future__ import annotations

from pathlib import Path

import pytest

from money_cache.connectors.naver_pay_web import NaverPayWebConnector
from money_cache.domain.enums import AutomationDecision, OpportunitySourceKind


@pytest.mark.asyncio
async def test_naver_pay_web_connector_executes_mock_reward_page(
    mock_html_file: Path,
) -> None:
    connector = NaverPayWebConnector(watch_seconds=0)

    result = await connector.execute(
        entrypoint=mock_html_file.as_uri(),
        source_kind=OpportunitySourceKind.OFFICIAL_WEB,
        metadata={"title": "광고 보고 포인트 받기"},
    )

    assert result.decision is AutomationDecision.READY
    assert result.claimed is True

