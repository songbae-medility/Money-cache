from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from sqlalchemy import Boolean, JSON, DateTime, Enum, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

from money_cache.domain.enums import ApprovalStatus, AutomationDecision, OpportunitySourceKind, PlatformSlug, RunStatus


def utc_now() -> datetime:
    return datetime.now(UTC)


class Base(DeclarativeBase):
    pass


class Platform(Base):
    __tablename__ = "platforms"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    slug: Mapped[PlatformSlug] = mapped_column(Enum(PlatformSlug), unique=True)
    name: Mapped[str] = mapped_column(String(100))
    enabled: Mapped[bool] = mapped_column(default=True)


class Account(Base):
    __tablename__ = "accounts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    platform_slug: Mapped[PlatformSlug] = mapped_column(Enum(PlatformSlug))
    label: Mapped[str] = mapped_column(String(120))
    session_ref: Mapped[str | None] = mapped_column(String(255), nullable=True)
    status: Mapped[str] = mapped_column(String(50), default="active")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)


class Device(Base):
    __tablename__ = "devices"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(120), unique=True)
    device_kind: Mapped[str] = mapped_column(String(40))
    adb_serial: Mapped[str | None] = mapped_column(String(120), nullable=True)
    control_backend: Mapped[str | None] = mapped_column(String(40), nullable=True)
    scrcpy_path: Mapped[str | None] = mapped_column(String(255), nullable=True)
    scrcpy_args_profile: Mapped[list[str]] = mapped_column(JSON, default=list)
    usb_debugging_ready: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    status: Mapped[str] = mapped_column(String(40), default="online")
    last_seen_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)


class ApprovedPattern(Base):
    __tablename__ = "approved_patterns"
    __table_args__ = (UniqueConstraint("fingerprint", name="uq_approved_pattern_fingerprint"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    platform_slug: Mapped[PlatformSlug] = mapped_column(Enum(PlatformSlug))
    name: Mapped[str] = mapped_column(String(120))
    fingerprint: Mapped[str] = mapped_column(String(255))
    app_package: Mapped[str] = mapped_column(String(255))
    activity_hint: Mapped[str | None] = mapped_column(String(255), nullable=True)
    trigger_source: Mapped[str] = mapped_column(String(60))
    screen_expectations: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list)
    action_script: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list)
    cooldown_policy: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    manual_escalation_rules: Mapped[list[str]] = mapped_column(JSON, default=list)
    takeover_policy: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)


class SourceFeed(Base):
    __tablename__ = "source_feeds"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    platform_slug: Mapped[PlatformSlug] = mapped_column(Enum(PlatformSlug))
    source_kind: Mapped[OpportunitySourceKind] = mapped_column(Enum(OpportunitySourceKind))
    name: Mapped[str] = mapped_column(String(120))
    locator: Mapped[str] = mapped_column(Text)
    official: Mapped[bool] = mapped_column(default=False)
    enabled: Mapped[bool] = mapped_column(default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)


class Opportunity(Base):
    __tablename__ = "opportunities"
    __table_args__ = (UniqueConstraint("fingerprint", name="uq_opportunity_fingerprint"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    source_feed_id: Mapped[int | None] = mapped_column(ForeignKey("source_feeds.id"), nullable=True)
    approved_pattern_id: Mapped[int | None] = mapped_column(ForeignKey("approved_patterns.id"), nullable=True)
    platform_slug: Mapped[PlatformSlug] = mapped_column(Enum(PlatformSlug))
    title: Mapped[str] = mapped_column(String(255))
    entrypoint: Mapped[str] = mapped_column(Text)
    fingerprint: Mapped[str] = mapped_column(String(255))
    source_kind: Mapped[OpportunitySourceKind] = mapped_column(Enum(OpportunitySourceKind))
    result_state: Mapped[AutomationDecision] = mapped_column(Enum(AutomationDecision))
    official: Mapped[bool] = mapped_column(default=False)
    metadata_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    approval: Mapped["Approval | None"] = relationship(back_populates="opportunity", uselist=False)
    approved_pattern: Mapped["ApprovedPattern | None"] = relationship()


class Approval(Base):
    __tablename__ = "approvals"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    opportunity_id: Mapped[int] = mapped_column(ForeignKey("opportunities.id"), unique=True)
    status: Mapped[ApprovalStatus] = mapped_column(Enum(ApprovalStatus), default=ApprovalStatus.PENDING)
    approved_by: Mapped[str | None] = mapped_column(String(120), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    opportunity: Mapped[Opportunity] = relationship(back_populates="approval")


class Run(Base):
    __tablename__ = "runs"
    __table_args__ = (UniqueConstraint("run_key", name="uq_run_key"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    opportunity_id: Mapped[int] = mapped_column(ForeignKey("opportunities.id"))
    approved_pattern_id: Mapped[int | None] = mapped_column(ForeignKey("approved_patterns.id"), nullable=True)
    account_id: Mapped[int] = mapped_column(ForeignKey("accounts.id"))
    device_id: Mapped[int] = mapped_column(ForeignKey("devices.id"))
    run_key: Mapped[str] = mapped_column(String(255))
    status: Mapped[RunStatus] = mapped_column(Enum(RunStatus), default=RunStatus.LEASED)
    result_state: Mapped[AutomationDecision] = mapped_column(Enum(AutomationDecision))
    manual_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    leased_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)


class RunStep(Base):
    __tablename__ = "run_steps"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    run_id: Mapped[int] = mapped_column(ForeignKey("runs.id"))
    level: Mapped[str] = mapped_column(String(20))
    event: Mapped[str] = mapped_column(String(100))
    message: Mapped[str] = mapped_column(Text)
    payload_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)


class Artifact(Base):
    __tablename__ = "artifacts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    run_id: Mapped[int] = mapped_column(ForeignKey("runs.id"))
    artifact_kind: Mapped[str] = mapped_column(String(40))
    path: Mapped[str] = mapped_column(Text)
    metadata_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)


class SecretRef(Base):
    __tablename__ = "secrets_refs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    account_id: Mapped[int | None] = mapped_column(ForeignKey("accounts.id"), nullable=True)
    device_id: Mapped[int | None] = mapped_column(ForeignKey("devices.id"), nullable=True)
    provider: Mapped[str] = mapped_column(String(40))
    secret_name: Mapped[str] = mapped_column(String(120))
    reference: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
