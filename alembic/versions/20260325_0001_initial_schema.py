"""initial schema

Revision ID: 20260325_0001
Revises:
Create Date: 2026-03-25 21:40:00
"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa


revision = "20260325_0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    platform_enum = sa.Enum("NAVER_PAY", "TOSS", "KAKAOPAY", "KB", name="platformslug")
    source_kind_enum = sa.Enum("OFFICIAL_WEB", "OFFICIAL_APP", "MANUAL_SEED", "COMMUNITY_HINT", name="opportunitysourcekind")
    decision_enum = sa.Enum("READY", "MANUAL_REQUIRED", "UNSUPPORTED", "EXPIRED", "ALREADY_CLAIMED", name="automationdecision")
    approval_enum = sa.Enum("PENDING", "APPROVED", "REJECTED", name="approvalstatus")
    run_status_enum = sa.Enum("LEASED", "RUNNING", "COMPLETED", "FAILED", "PAUSED", name="runstatus")

    bind = op.get_bind()
    platform_enum.create(bind, checkfirst=True)
    source_kind_enum.create(bind, checkfirst=True)
    decision_enum.create(bind, checkfirst=True)
    approval_enum.create(bind, checkfirst=True)
    run_status_enum.create(bind, checkfirst=True)

    op.create_table(
        "platforms",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("slug", platform_enum, nullable=False, unique=True),
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.Column("enabled", sa.Boolean(), nullable=False, server_default=sa.true()),
    )
    op.create_table(
        "accounts",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("platform_slug", platform_enum, nullable=False),
        sa.Column("label", sa.String(length=120), nullable=False),
        sa.Column("session_ref", sa.String(length=255), nullable=True),
        sa.Column("status", sa.String(length=50), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_table(
        "devices",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(length=120), nullable=False, unique=True),
        sa.Column("device_kind", sa.String(length=40), nullable=False),
        sa.Column("status", sa.String(length=40), nullable=False),
        sa.Column("last_seen_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_table(
        "source_feeds",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("platform_slug", platform_enum, nullable=False),
        sa.Column("source_kind", source_kind_enum, nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("locator", sa.Text(), nullable=False),
        sa.Column("official", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("enabled", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_table(
        "opportunities",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("source_feed_id", sa.Integer(), nullable=True),
        sa.Column("platform_slug", platform_enum, nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("entrypoint", sa.Text(), nullable=False),
        sa.Column("fingerprint", sa.String(length=255), nullable=False),
        sa.Column("source_kind", source_kind_enum, nullable=False),
        sa.Column("result_state", decision_enum, nullable=False),
        sa.Column("official", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("metadata_json", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["source_feed_id"], ["source_feeds.id"]),
        sa.UniqueConstraint("fingerprint", name="uq_opportunity_fingerprint"),
    )
    op.create_table(
        "approvals",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("opportunity_id", sa.Integer(), nullable=False),
        sa.Column("status", approval_enum, nullable=False),
        sa.Column("approved_by", sa.String(length=120), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("approved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["opportunity_id"], ["opportunities.id"]),
        sa.UniqueConstraint("opportunity_id"),
    )
    op.create_table(
        "runs",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("opportunity_id", sa.Integer(), nullable=False),
        sa.Column("account_id", sa.Integer(), nullable=False),
        sa.Column("device_id", sa.Integer(), nullable=False),
        sa.Column("run_key", sa.String(length=255), nullable=False),
        sa.Column("status", run_status_enum, nullable=False),
        sa.Column("result_state", decision_enum, nullable=False),
        sa.Column("manual_reason", sa.Text(), nullable=True),
        sa.Column("leased_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["account_id"], ["accounts.id"]),
        sa.ForeignKeyConstraint(["device_id"], ["devices.id"]),
        sa.ForeignKeyConstraint(["opportunity_id"], ["opportunities.id"]),
        sa.UniqueConstraint("run_key", name="uq_run_key"),
    )
    op.create_table(
        "run_steps",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("run_id", sa.Integer(), nullable=False),
        sa.Column("level", sa.String(length=20), nullable=False),
        sa.Column("event", sa.String(length=100), nullable=False),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column("payload_json", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["run_id"], ["runs.id"]),
    )
    op.create_table(
        "artifacts",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("run_id", sa.Integer(), nullable=False),
        sa.Column("artifact_kind", sa.String(length=40), nullable=False),
        sa.Column("path", sa.Text(), nullable=False),
        sa.Column("metadata_json", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["run_id"], ["runs.id"]),
    )
    op.create_table(
        "secrets_refs",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("account_id", sa.Integer(), nullable=True),
        sa.Column("device_id", sa.Integer(), nullable=True),
        sa.Column("provider", sa.String(length=40), nullable=False),
        sa.Column("secret_name", sa.String(length=120), nullable=False),
        sa.Column("reference", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["account_id"], ["accounts.id"]),
        sa.ForeignKeyConstraint(["device_id"], ["devices.id"]),
    )


def downgrade() -> None:
    op.drop_table("secrets_refs")
    op.drop_table("artifacts")
    op.drop_table("run_steps")
    op.drop_table("runs")
    op.drop_table("approvals")
    op.drop_table("opportunities")
    op.drop_table("source_feeds")
    op.drop_table("devices")
    op.drop_table("accounts")
    op.drop_table("platforms")

