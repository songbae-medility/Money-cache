from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import select

from money_cache.api.app import create_app
from money_cache.connectors.registry import build_connector_registry
from money_cache.infra.db import Database
from money_cache.infra.models import Opportunity, Run
from money_cache.infra.settings import Settings
from money_cache.runner.client import RunnerClient
from money_cache.runner.execution import ConnectorExecutionEngine
from money_cache.runner.service import PollingRunner


def test_polling_runner_completes_demo_run_against_app(tmp_path: Path) -> None:
    settings = Settings(
        database_url=f"sqlite:///{tmp_path / 'integration.db'}",
        artifact_root=tmp_path / "artifacts",
        admin_token="test-token",
    )
    app = create_app(settings)

    mock_html = tmp_path / "reward.html"
    mock_html.write_text(
        """
        <html>
          <body>
            <button id="claim">포인트 받기</button>
          </body>
        </html>
        """.strip(),
        encoding="utf-8",
    )

    with TestClient(app) as client:
        client.post("/api/admin/bootstrap-demo", headers={"X-Admin-Token": "test-token"})
        db = Database(settings.database_url)
        with db.session() as session:
            run_opportunity = session.query(Run).first()
            assert run_opportunity is None
        with db.session() as session:
            opportunity = session.scalar(
                select(Opportunity).where(Opportunity.fingerprint == "demo-naver-reward")
            )
            assert opportunity is not None
            opportunity.entrypoint = mock_html.as_uri()

        runner_client = RunnerClient(
            base_url=str(client.base_url),
            admin_token="test-token",
            transport=client._transport,  # noqa: SLF001
        )
        runner = PollingRunner(
            client=runner_client,
            device_name="pixel-01",
            device_kind="android",
            execution_engine=ConnectorExecutionEngine(build_connector_registry()),
        )

        runner.process_once()

        with db.session() as session:
            run = session.query(Run).first()
            assert run is not None
            assert run.status.value == "completed"
            assert run.result_state.value == "ready"
