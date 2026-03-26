from __future__ import annotations

from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect


def test_alembic_upgrade_creates_core_tables(tmp_path: Path, monkeypatch) -> None:
    database_path = tmp_path / "migration.db"
    monkeypatch.setenv("MONEY_CACHE_DATABASE_URL", f"sqlite:///{database_path}")

    config = Config("alembic.ini")
    command.upgrade(config, "head")

    inspector = inspect(create_engine(f"sqlite:///{database_path}"))
    table_names = set(inspector.get_table_names())

    assert {"platforms", "opportunities", "approvals", "runs", "artifacts", "approved_patterns"} <= table_names
    device_columns = {column["name"] for column in inspector.get_columns("devices")}

    assert {"adb_serial", "control_backend", "scrcpy_path", "scrcpy_args_profile", "usb_debugging_ready"} <= device_columns
