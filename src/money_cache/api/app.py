from __future__ import annotations

from datetime import UTC, datetime
from hashlib import sha1
from pathlib import Path

from fastapi import APIRouter, Depends, FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from pydantic import AliasChoices, BaseModel, Field
from sqlalchemy import select

from money_cache.connectors.base import CandidateInput
from money_cache.connectors.registry import build_connector_registry
from money_cache.domain.approvals import ApprovalStateMachine
from money_cache.domain.discovery import SourceFeedSeed, build_candidate_from_feed, fingerprint_candidate
from money_cache.domain.enums import ApprovalStatus, AutomationDecision, OpportunitySourceKind, PlatformSlug, RunStatus
from money_cache.domain.normalization import normalize_url
from money_cache.domain.patterns import fingerprint_pattern
from money_cache.infra.db import Database, ensure_artifact_root
from money_cache.infra.models import (
    Account,
    Approval,
    ApprovedPattern,
    Artifact,
    Device,
    Opportunity,
    Platform,
    Run,
    RunStep,
    SourceFeed,
)
from money_cache.infra.settings import Settings, get_settings
from money_cache.api.deps import get_db, require_admin_token

TEMPLATES = Jinja2Templates(directory=str(Path(__file__).resolve().parents[1] / "templates"))


class RegisterRunnerRequest(BaseModel):
    name: str
    device_kind: str
    adb_serial: str | None = None
    control_backend: str | None = None
    scrcpy_path: str | None = None
    scrcpy_args_profile: list[str] = Field(default_factory=list)
    usb_debugging_ready: bool | None = None


class LeaseRunnerRequest(BaseModel):
    device_id: int


class HeartbeatRequest(BaseModel):
    device_id: int


class StepRequest(BaseModel):
    level: str
    event: str
    message: str
    payload: dict[str, object] = Field(default_factory=dict)


class ArtifactRequest(BaseModel):
    artifact_kind: str
    path: str
    metadata: dict[str, object] = Field(default_factory=dict)


class CompleteRunRequest(BaseModel):
    status: RunStatus
    result_state: AutomationDecision
    manual_reason: str | None = None


class CreateSourceFeedRequest(BaseModel):
    platform_slug: PlatformSlug = Field(
        validation_alias=AliasChoices("platform_slug", "platform")
    )
    source_kind: OpportunitySourceKind
    name: str
    locator: str
    official: bool = False


class DiscoverFeedsRequest(BaseModel):
    source_feed_ids: list[int] = Field(
        validation_alias=AliasChoices("source_feed_ids", "feed_ids")
    )


class UpdateApprovalRequest(BaseModel):
    status: ApprovalStatus
    approved_by: str | None = None
    notes: str | None = None


class CreatePatternRequest(BaseModel):
    name: str
    app_package: str
    activity_hint: str | None = None
    trigger_source: str | None = None
    screen_expectations: list[dict[str, object]] = Field(default_factory=list)
    action_script: list[dict[str, object]] = Field(default_factory=list)
    cooldown_policy: dict[str, object] = Field(default_factory=dict)
    manual_escalation_rules: list[str] = Field(default_factory=list)
    takeover_policy: dict[str, object] = Field(default_factory=dict)
    enabled: bool = True


def _run_key(account_id: int, opportunity_id: int, day: datetime) -> str:
    base = f"{account_id}:{opportunity_id}:{day.astimezone(UTC).date().isoformat()}"
    return sha1(base.encode("utf-8")).hexdigest()


def _seed_demo_data(db: Database) -> dict[str, int]:
    with db.session() as session:
        platform = session.scalar(select(Platform).where(Platform.slug == PlatformSlug.NAVER_PAY))
        if platform is None:
            platform = Platform(slug=PlatformSlug.NAVER_PAY, name=PlatformSlug.NAVER_PAY.label)
            session.add(platform)
            session.flush()

        account = session.scalar(select(Account).where(Account.platform_slug == PlatformSlug.NAVER_PAY))
        if account is None:
            account = Account(platform_slug=PlatformSlug.NAVER_PAY, label="기본 계정", session_ref="naver/default")
            session.add(account)
            session.flush()

        feed = session.scalar(select(SourceFeed).where(SourceFeed.name == "네이버페이 공식 혜택"))
        if feed is None:
            feed = SourceFeed(
                platform_slug=PlatformSlug.NAVER_PAY,
                source_kind=OpportunitySourceKind.OFFICIAL_WEB,
                name="네이버페이 공식 혜택",
                locator="https://pay.naver.com/",
                official=True,
            )
            session.add(feed)
            session.flush()

        opportunity = session.scalar(select(Opportunity).where(Opportunity.fingerprint == "demo-naver-reward"))
        if opportunity is None:
            opportunity = Opportunity(
                source_feed_id=feed.id,
                platform_slug=PlatformSlug.NAVER_PAY,
                title="네이버페이 5초 광고 보고 포인트 받기",
                entrypoint="https://pay.naver.com/mock-reward",
                fingerprint="demo-naver-reward",
                source_kind=OpportunitySourceKind.OFFICIAL_WEB,
                result_state=AutomationDecision.READY,
                official=True,
                metadata_json={"official": True},
            )
            session.add(opportunity)
            session.flush()

        approval = session.scalar(select(Approval).where(Approval.opportunity_id == opportunity.id))
        if approval is None:
            approval = Approval(
                opportunity_id=opportunity.id,
                status=ApprovalStatus.APPROVED,
                approved_by="system",
                approved_at=datetime.now(UTC),
            )
            session.add(approval)
            session.flush()

        return {
            "platform_id": platform.id,
            "account_id": account.id,
            "feed_id": feed.id,
            "opportunity_id": opportunity.id,
            "approval_id": approval.id,
        }


def _serialize_source_feed(feed: SourceFeed) -> dict[str, object]:
    return {
        "id": feed.id,
        "platform_slug": feed.platform_slug.value,
        "source_kind": feed.source_kind.value,
        "name": feed.name,
        "locator": feed.locator,
        "official": feed.official,
    }


def _serialize_device(device: Device) -> dict[str, object]:
    return {
        "id": device.id,
        "name": device.name,
        "device_kind": device.device_kind,
        "adb_serial": device.adb_serial,
        "control_backend": device.control_backend,
        "scrcpy_path": device.scrcpy_path,
        "scrcpy_args_profile": device.scrcpy_args_profile,
        "usb_debugging_ready": device.usb_debugging_ready,
        "status": device.status,
    }


def _serialize_pattern(
    pattern: ApprovedPattern,
    *,
    opportunity_id: int | None = None,
) -> dict[str, object]:
    return {
        "id": pattern.id,
        "platform_slug": pattern.platform_slug.value,
        "name": pattern.name,
        "fingerprint": pattern.fingerprint,
        "app_package": pattern.app_package,
        "activity_hint": pattern.activity_hint,
        "trigger_source": pattern.trigger_source,
        "screen_expectations": pattern.screen_expectations,
        "action_script": pattern.action_script,
        "cooldown_policy": pattern.cooldown_policy,
        "manual_escalation_rules": pattern.manual_escalation_rules,
        "takeover_policy": pattern.takeover_policy,
        "enabled": pattern.enabled,
        "opportunity_id": opportunity_id,
    }


def _serialize_opportunity(
    opportunity: Opportunity,
    approval: Approval | None,
    pattern: ApprovedPattern | None = None,
) -> dict[str, object]:
    return {
        "id": opportunity.id,
        "source_feed_id": opportunity.source_feed_id,
        "platform_slug": opportunity.platform_slug.value,
        "title": opportunity.title,
        "entrypoint": opportunity.entrypoint,
        "result_state": opportunity.result_state.value,
        "approval_status": approval.status.value if approval else ApprovalStatus.PENDING.value,
        "status": approval.status.value if approval else ApprovalStatus.PENDING.value,
        "approved_by": approval.approved_by if approval else None,
        "notes": approval.notes if approval else None,
        "approved_pattern_id": pattern.id if pattern else opportunity.approved_pattern_id,
    }


def _create_run(db: Database, *, device_id: int) -> dict[str, object] | None:
    with db.session() as session:
        approvals = session.scalars(
            select(Approval)
            .where(Approval.status == ApprovalStatus.APPROVED)
            .order_by(Approval.id.asc())
        ).all()
        for approval in approvals:
            opportunity = session.get(Opportunity, approval.opportunity_id)
            if opportunity is None:
                continue
            pattern = (
                session.get(ApprovedPattern, opportunity.approved_pattern_id)
                if opportunity.approved_pattern_id is not None
                else None
            )
            if opportunity.source_kind is OpportunitySourceKind.OFFICIAL_APP and pattern is None:
                continue

            account = session.scalar(
                select(Account).where(Account.platform_slug == opportunity.platform_slug).order_by(Account.id.asc())
            )
            if account is None:
                account = Account(
                    platform_slug=opportunity.platform_slug,
                    label=f"{opportunity.platform_slug.label} 기본 계정",
                    session_ref=f"{opportunity.platform_slug.value}/default",
                )
                session.add(account)
                session.flush()

            now = datetime.now(UTC)
            run_key = _run_key(account.id, opportunity.id, now)
            existing_run = session.scalar(select(Run).where(Run.run_key == run_key))
            if existing_run is not None:
                continue
            effective_result = AutomationDecision.READY if pattern is not None else opportunity.result_state
            run = Run(
                opportunity_id=opportunity.id,
                approved_pattern_id=pattern.id if pattern else None,
                account_id=account.id,
                device_id=device_id,
                run_key=run_key,
                result_state=effective_result,
                status=RunStatus.LEASED,
            )
            session.add(run)
            session.flush()
            session.refresh(run)

            metadata = dict(opportunity.metadata_json)
            if pattern is not None:
                metadata.update(
                    {
                        "pattern_id": pattern.id,
                        "app_package": pattern.app_package,
                        "activity_hint": pattern.activity_hint,
                        "action_script": pattern.action_script,
                        "screen_expectations": pattern.screen_expectations,
                        "takeover_policy": pattern.takeover_policy,
                    }
                )
            return {
                "id": run.id,
                "status": run.status.value,
                "result_state": run.result_state.value,
                "manual_reason": run.manual_reason,
                "platform": opportunity.platform_slug.value,
                "entrypoint": opportunity.entrypoint,
                "source_kind": opportunity.source_kind.value,
                "metadata": metadata,
                "pattern_id": pattern.id if pattern else None,
                "app_package": pattern.app_package if pattern else None,
                "activity_hint": pattern.activity_hint if pattern else None,
                "action_script": pattern.action_script if pattern else [],
                "screen_expectations": pattern.screen_expectations if pattern else [],
                "takeover_policy": pattern.takeover_policy if pattern else {},
            }
        return None


def _serialize_run(run: Run) -> dict[str, object]:
    return {
        "id": run.id,
        "status": run.status.value,
        "result_state": run.result_state.value,
        "manual_reason": run.manual_reason,
    }


def create_app(settings: Settings | None = None) -> FastAPI:
    resolved_settings = settings or get_settings()
    db = Database(resolved_settings.database_url)
    db.create_all()
    ensure_artifact_root(resolved_settings.artifact_root)

    app = FastAPI(title="Money-cache")
    app.state.db = db
    app.state.settings = resolved_settings

    admin_router = APIRouter(prefix="/api/admin", tags=["admin"])
    runner_router = APIRouter(prefix="/api/runner", tags=["runner"])
    runs_router = APIRouter(prefix="/api/runs", tags=["runs"])

    @admin_router.post("/bootstrap-demo")
    def bootstrap_demo(
        _: str = Depends(require_admin_token),
        db: Database = Depends(get_db),
    ) -> dict[str, int]:
        return _seed_demo_data(db)

    @admin_router.post("/source-feeds", status_code=201)
    def create_source_feed(
        payload: CreateSourceFeedRequest,
        _: str = Depends(require_admin_token),
        db: Database = Depends(get_db),
    ) -> dict[str, object]:
        with db.session() as session:
            feed = SourceFeed(
                platform_slug=payload.platform_slug,
                source_kind=payload.source_kind,
                name=payload.name,
                locator=normalize_url(payload.locator) if "://" in payload.locator else payload.locator,
                official=payload.official,
            )
            session.add(feed)
            session.flush()
            return _serialize_source_feed(feed)

    @admin_router.get("/source-feeds")
    def list_source_feeds(
        _: str = Depends(require_admin_token),
        db: Database = Depends(get_db),
    ) -> dict[str, object]:
        with db.session() as session:
            feeds = session.scalars(select(SourceFeed).order_by(SourceFeed.id.asc())).all()
            return {"items": [_serialize_source_feed(feed) for feed in feeds]}

    @admin_router.post("/discover")
    @admin_router.post("/discovery")
    def discover_from_feeds(
        payload: DiscoverFeedsRequest,
        _: str = Depends(require_admin_token),
        db: Database = Depends(get_db),
    ) -> dict[str, object]:
        registry = build_connector_registry()
        created_rows: list[dict[str, object]] = []
        with db.session() as session:
            feeds = session.scalars(select(SourceFeed).where(SourceFeed.id.in_(payload.source_feed_ids))).all()
            for feed in feeds:
                connector = registry.get(feed.platform_slug)
                if connector is None:
                    continue
                discovered = __import__("asyncio").run(connector.discover([feed.locator]))
                for candidate in discovered:
                    seed_candidate = build_candidate_from_feed(
                        SourceFeedSeed(
                            platform=feed.platform_slug,
                            source_kind=feed.source_kind,
                            name=candidate.title,
                            locator=candidate.entrypoint,
                            official=feed.official,
                        )
                    )
                    candidate = CandidateInput(
                        platform=seed_candidate.platform,
                        source_kind=seed_candidate.source_kind,
                        title=seed_candidate.title,
                        entrypoint=seed_candidate.entrypoint,
                        metadata={**candidate.metadata, **seed_candidate.metadata},
                    )
                    classification = __import__("asyncio").run(connector.classify(candidate))
                    fingerprint = fingerprint_candidate(candidate)
                    opportunity = session.scalar(
                        select(Opportunity).where(Opportunity.fingerprint == fingerprint)
                    )
                    if opportunity is None:
                        opportunity = Opportunity(
                            source_feed_id=feed.id,
                            platform_slug=feed.platform_slug,
                            title=candidate.title,
                            entrypoint=candidate.entrypoint,
                            fingerprint=fingerprint,
                            source_kind=feed.source_kind,
                            result_state=classification.decision,
                            official=feed.official,
                            metadata_json=candidate.metadata,
                        )
                        session.add(opportunity)
                        session.flush()
                    approval = session.scalar(
                        select(Approval).where(Approval.opportunity_id == opportunity.id)
                    )
                    if approval is None:
                        approval = Approval(
                            opportunity_id=opportunity.id,
                            status=ApprovalStatus.PENDING,
                        )
                        session.add(approval)
                        session.flush()
                    created_rows.append(_serialize_opportunity(opportunity, approval))
            return {"created": len(created_rows), "items": created_rows, "opportunities": created_rows}

    @admin_router.get("/opportunities")
    def list_opportunities(
        _: str = Depends(require_admin_token),
        db: Database = Depends(get_db),
    ) -> dict[str, object]:
        with db.session() as session:
            opportunities = session.scalars(select(Opportunity).order_by(Opportunity.id.asc())).all()
            items = []
            for opportunity in opportunities:
                approval = session.scalar(
                    select(Approval).where(Approval.opportunity_id == opportunity.id)
                )
                pattern = (
                    session.get(ApprovedPattern, opportunity.approved_pattern_id)
                    if opportunity.approved_pattern_id is not None
                    else None
                )
                items.append(_serialize_opportunity(opportunity, approval, pattern))
            return {"items": items}

    @admin_router.get("/devices")
    def list_devices(
        _: str = Depends(require_admin_token),
        db: Database = Depends(get_db),
    ) -> dict[str, object]:
        with db.session() as session:
            devices = session.scalars(select(Device).order_by(Device.id.asc())).all()
            return {"items": [_serialize_device(device) for device in devices]}

    @admin_router.get("/patterns")
    def list_patterns(
        _: str = Depends(require_admin_token),
        db: Database = Depends(get_db),
    ) -> dict[str, object]:
        with db.session() as session:
            patterns = session.scalars(select(ApprovedPattern).order_by(ApprovedPattern.id.asc())).all()
            return {"items": [_serialize_pattern(pattern) for pattern in patterns]}

    @admin_router.post("/opportunities/{opportunity_id}/approval")
    def update_approval(
        opportunity_id: int,
        payload: UpdateApprovalRequest,
        _: str = Depends(require_admin_token),
        db: Database = Depends(get_db),
    ) -> dict[str, object]:
        with db.session() as session:
            approval = session.scalar(select(Approval).where(Approval.opportunity_id == opportunity_id))
            if approval is None:
                approval = Approval(opportunity_id=opportunity_id, status=ApprovalStatus.PENDING)
                session.add(approval)
                session.flush()
            approval.status = ApprovalStateMachine().transition(
                current=approval.status,
                target=payload.status,
            )
            approval.notes = payload.notes
            approval.approved_by = payload.approved_by if payload.status is ApprovalStatus.APPROVED else None
            approval.approved_at = datetime.now(UTC) if payload.status is ApprovalStatus.APPROVED else None
            opportunity = session.get(Opportunity, opportunity_id)
            pattern = (
                session.get(ApprovedPattern, opportunity.approved_pattern_id)
                if opportunity and opportunity.approved_pattern_id is not None
                else None
            )
            return _serialize_opportunity(opportunity, approval, pattern)

    @admin_router.post("/opportunities/{opportunity_id}/patterns", status_code=201)
    def create_approved_pattern(
        opportunity_id: int,
        payload: CreatePatternRequest,
        _: str = Depends(require_admin_token),
        db: Database = Depends(get_db),
    ) -> dict[str, object]:
        with db.session() as session:
            opportunity = session.get(Opportunity, opportunity_id)
            if opportunity is None:
                raise HTTPException(status_code=404, detail="opportunity-not-found")
            pattern_fingerprint = fingerprint_pattern(
                platform=opportunity.platform_slug,
                app_package=payload.app_package,
                screen_expectations=payload.screen_expectations,
                action_script=payload.action_script,
            )
            pattern = session.scalar(
                select(ApprovedPattern).where(ApprovedPattern.fingerprint == pattern_fingerprint)
            )
            if pattern is None:
                pattern = ApprovedPattern(
                    platform_slug=opportunity.platform_slug,
                    name=payload.name,
                    fingerprint=pattern_fingerprint,
                    app_package=payload.app_package,
                    activity_hint=payload.activity_hint,
                    trigger_source=payload.trigger_source or opportunity.source_kind.value,
                    screen_expectations=payload.screen_expectations,
                    action_script=payload.action_script,
                    cooldown_policy=payload.cooldown_policy,
                    manual_escalation_rules=payload.manual_escalation_rules,
                    takeover_policy=payload.takeover_policy,
                    enabled=payload.enabled,
                )
                session.add(pattern)
                session.flush()
            opportunity.approved_pattern_id = pattern.id
            session.flush()
            return _serialize_pattern(pattern, opportunity_id=opportunity.id)

    @runner_router.post("/register")
    def register_runner(
        payload: RegisterRunnerRequest,
        _: str = Depends(require_admin_token),
        db: Database = Depends(get_db),
    ) -> dict[str, object]:
        with db.session() as session:
            device = session.scalar(select(Device).where(Device.name == payload.name))
            if device is None:
                device = Device(
                    name=payload.name,
                    device_kind=payload.device_kind,
                    adb_serial=payload.adb_serial,
                    control_backend=payload.control_backend,
                    scrcpy_path=payload.scrcpy_path,
                    scrcpy_args_profile=payload.scrcpy_args_profile,
                    usb_debugging_ready=payload.usb_debugging_ready,
                    last_seen_at=datetime.now(UTC),
                )
                session.add(device)
                session.flush()
            else:
                device.device_kind = payload.device_kind
                device.adb_serial = payload.adb_serial
                device.control_backend = payload.control_backend
                device.scrcpy_path = payload.scrcpy_path
                device.scrcpy_args_profile = payload.scrcpy_args_profile
                device.usb_debugging_ready = payload.usb_debugging_ready
                device.last_seen_at = datetime.now(UTC)
                session.flush()
            return {
                "device_id": device.id,
                "device_kind": device.device_kind,
                "control_backend": device.control_backend,
                "adb_serial": device.adb_serial,
            }

    @runner_router.post("/lease")
    def lease_runner(
        payload: LeaseRunnerRequest,
        _: str = Depends(require_admin_token),
        db: Database = Depends(get_db),
    ) -> dict[str, object]:
        run = _create_run(db, device_id=payload.device_id)
        if run is None:
            return {"run": None}
        return {"run": run}

    @runner_router.post("/heartbeat")
    def heartbeat(
        payload: HeartbeatRequest,
        _: str = Depends(require_admin_token),
        db: Database = Depends(get_db),
    ) -> dict[str, object]:
        with db.session() as session:
            device = session.get(Device, payload.device_id)
            if device is None:
                return {"updated": False}
            device.last_seen_at = datetime.now(UTC)
            device.status = "online"
            return {"updated": True}

    @runs_router.post("/{run_id}/steps")
    def append_step(
        run_id: int,
        payload: StepRequest,
        _: str = Depends(require_admin_token),
        db: Database = Depends(get_db),
    ) -> dict[str, object]:
        with db.session() as session:
            step = RunStep(
                run_id=run_id,
                level=payload.level,
                event=payload.event,
                message=payload.message,
                payload_json=payload.payload,
            )
            session.add(step)
            session.flush()
            return {"id": step.id}

    @runs_router.post("/{run_id}/artifacts")
    def append_artifact(
        run_id: int,
        payload: ArtifactRequest,
        _: str = Depends(require_admin_token),
        db: Database = Depends(get_db),
    ) -> dict[str, object]:
        with db.session() as session:
            artifact = Artifact(
                run_id=run_id,
                artifact_kind=payload.artifact_kind,
                path=payload.path,
                metadata_json=payload.metadata,
            )
            session.add(artifact)
            session.flush()
            return {"id": artifact.id}

    @runs_router.post("/{run_id}/complete")
    def complete_run(
        run_id: int,
        payload: CompleteRunRequest,
        _: str = Depends(require_admin_token),
        db: Database = Depends(get_db),
    ) -> dict[str, object]:
        with db.session() as session:
            run = session.get(Run, run_id)
            if run is None:
                return {"updated": False}
            run.status = payload.status
            run.result_state = payload.result_state
            run.manual_reason = payload.manual_reason
            run.completed_at = datetime.now(UTC)
            return {"updated": True}

    @app.get("/admin", response_class=HTMLResponse, tags=["admin"])
    def admin_dashboard(
        request: Request,
        _: str = Depends(require_admin_token),
        db: Database = Depends(get_db),
    ) -> HTMLResponse:
        with db.session() as session:
            opportunities = session.scalars(select(Opportunity).order_by(Opportunity.id.asc())).all()
            rows = []
            for opportunity in opportunities:
                approval = session.scalar(select(Approval).where(Approval.opportunity_id == opportunity.id))
                rows.append(
                    {
                        "feed_name": session.get(SourceFeed, opportunity.source_feed_id).name if opportunity.source_feed_id else "-",
                        "platform": opportunity.platform_slug.label,
                        "title": opportunity.title,
                        "state": opportunity.result_state.value,
                        "approval": approval.status.value if approval else ApprovalStatus.PENDING.value,
                        "official": opportunity.official,
                        "pattern": "linked" if opportunity.approved_pattern_id else "-",
                    }
                )
            devices = session.scalars(select(Device).order_by(Device.id.asc())).all()
            patterns = session.scalars(select(ApprovedPattern).order_by(ApprovedPattern.id.asc())).all()
        return TEMPLATES.TemplateResponse(
            request,
            "admin_dashboard.html",
            {
                "title": "Money-cache Admin",
                "rows": rows,
                "devices": [_serialize_device(device) for device in devices],
                "patterns": [_serialize_pattern(pattern) for pattern in patterns],
            },
        )

    app.include_router(admin_router)
    app.include_router(runner_router)
    app.include_router(runs_router)

    return app
