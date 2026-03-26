"""add scrcpy runner metadata and approved patterns

Revision ID: 9e9202a627df
Revises: 20260325_0001
Create Date: 2026-03-25 23:29:13.334944
"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa



revision = '9e9202a627df'
down_revision = '20260325_0001'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "approved_patterns",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("platform_slug", sa.Enum("NAVER_PAY", "TOSS", "KAKAOPAY", "KB", name="platformslug"), nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("fingerprint", sa.String(length=255), nullable=False),
        sa.Column("app_package", sa.String(length=255), nullable=False),
        sa.Column("activity_hint", sa.String(length=255), nullable=True),
        sa.Column("trigger_source", sa.String(length=60), nullable=False),
        sa.Column("screen_expectations", sa.JSON(), nullable=False),
        sa.Column("action_script", sa.JSON(), nullable=False),
        sa.Column("cooldown_policy", sa.JSON(), nullable=False),
        sa.Column("manual_escalation_rules", sa.JSON(), nullable=False),
        sa.Column("takeover_policy", sa.JSON(), nullable=False),
        sa.Column("enabled", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("fingerprint", name="uq_approved_pattern_fingerprint"),
    )
    with op.batch_alter_table("devices") as batch_op:
        batch_op.add_column(sa.Column("adb_serial", sa.String(length=120), nullable=True))
        batch_op.add_column(sa.Column("control_backend", sa.String(length=40), nullable=True))
        batch_op.add_column(sa.Column("scrcpy_path", sa.String(length=255), nullable=True))
        batch_op.add_column(
            sa.Column(
                "scrcpy_args_profile",
                sa.JSON(),
                nullable=False,
                server_default=sa.text("'[]'"),
            )
        )
        batch_op.add_column(sa.Column("usb_debugging_ready", sa.Boolean(), nullable=True))
    with op.batch_alter_table("opportunities") as batch_op:
        batch_op.add_column(sa.Column("approved_pattern_id", sa.Integer(), nullable=True))
        batch_op.create_foreign_key(
            "fk_opportunities_approved_pattern_id",
            "approved_patterns",
            ["approved_pattern_id"],
            ["id"],
        )
    with op.batch_alter_table("runs") as batch_op:
        batch_op.add_column(sa.Column("approved_pattern_id", sa.Integer(), nullable=True))
        batch_op.create_foreign_key(
            "fk_runs_approved_pattern_id",
            "approved_patterns",
            ["approved_pattern_id"],
            ["id"],
        )


def downgrade() -> None:
    with op.batch_alter_table("runs") as batch_op:
        batch_op.drop_constraint("fk_runs_approved_pattern_id", type_="foreignkey")
        batch_op.drop_column("approved_pattern_id")
    with op.batch_alter_table("opportunities") as batch_op:
        batch_op.drop_constraint("fk_opportunities_approved_pattern_id", type_="foreignkey")
        batch_op.drop_column("approved_pattern_id")
    with op.batch_alter_table("devices") as batch_op:
        batch_op.drop_column("usb_debugging_ready")
        batch_op.drop_column("scrcpy_args_profile")
        batch_op.drop_column("scrcpy_path")
        batch_op.drop_column("control_backend")
        batch_op.drop_column("adb_serial")
    op.drop_table("approved_patterns")
