from __future__ import annotations

from money_cache.connectors.base import BaseConnector, ConnectorCapabilities, ConnectorResult
from money_cache.connectors.toss_android import TossAndroidConnector
from money_cache.domain.enums import AutomationDecision, OpportunitySourceKind, PlatformSlug
from money_cache.runner.execution import ConnectorExecutionEngine

UI_XML = """
<?xml version='1.0' encoding='UTF-8' standalone='yes' ?>
<hierarchy rotation="0">
  <node
    index="0"
    text="포인트 받기"
    resource-id="viva.republica.toss:id/reward_button"
    class="android.widget.Button"
    package="viva.republica.toss"
    content-desc="포인트 받기"
    bounds="[10,20][110,220]" />
</hierarchy>
""".strip()

HOME_XML = """
<?xml version='1.0' encoding='UTF-8' standalone='yes' ?>
<hierarchy rotation="0">
  <node
    index="0"
    text=""
    resource-id="com.sec.android.app.launcher:id/home_root"
    class="android.widget.FrameLayout"
    package="com.sec.android.app.launcher"
    content-desc=""
    bounds="[0,0][1080,2340]" />
</hierarchy>
""".strip()


class ReadyConnector(BaseConnector):
    slug = PlatformSlug.NAVER_PAY
    capabilities = ConnectorCapabilities(
        supports_automation=True,
        supports_manual_takeover=True,
    )

    async def preflight(self, *, source_kind: OpportunitySourceKind, metadata: dict[str, object], **_: object) -> ConnectorResult:
        return ConnectorResult(AutomationDecision.READY, "preflight-ok")

    async def execute(self, *, entrypoint: str, source_kind: OpportunitySourceKind, metadata: dict[str, object]) -> ConnectorResult:
        return ConnectorResult(
            AutomationDecision.READY,
            "executed",
            claimed=True,
            evidence={"entrypoint": entrypoint},
        )


class ManualConnector(BaseConnector):
    slug = PlatformSlug.TOSS
    capabilities = ConnectorCapabilities(
        supports_automation=False,
        supports_manual_takeover=True,
        discovery_only=True,
    )

    async def preflight(self, *, source_kind: OpportunitySourceKind, metadata: dict[str, object], **_: object) -> ConnectorResult:
        return ConnectorResult(AutomationDecision.MANUAL_REQUIRED, "biometric-gate")


class FakeAndroidBackend:
    def __init__(self, xml: str = UI_XML) -> None:
        self.xml = xml
        self.calls: list[tuple[str, object]] = []

    def ensure_device(self) -> str:
        self.calls.append(("ensure_device", None))
        return "emulator-5554"

    def start_scrcpy(self) -> None:
        self.calls.append(("start_scrcpy", None))

    def focus_app(self, app_package: str, activity_hint: str | None = None) -> None:
        self.calls.append(("focus_app", (app_package, activity_hint)))

    def tap(self, x: int, y: int) -> None:
        self.calls.append(("tap", (x, y)))

    def swipe(self, start_x: int, start_y: int, end_x: int, end_y: int, duration_ms: int = 300) -> None:
        self.calls.append(("swipe", (start_x, start_y, end_x, end_y, duration_ms)))

    def type_text(self, text: str) -> None:
        self.calls.append(("type_text", text))

    def keyevent(self, keycode: str) -> None:
        self.calls.append(("keyevent", keycode))

    def screenshot(self, path) -> None:
        self.calls.append(("screenshot", path))

    def dump_ui(self) -> str:
        self.calls.append(("dump_ui", None))
        return self.xml

    def stop_scrcpy(self) -> None:
        self.calls.append(("stop_scrcpy", None))


class FocusAwareAndroidBackend(FakeAndroidBackend):
    def __init__(self) -> None:
        super().__init__(xml=HOME_XML)
        self.current_package = "com.sec.android.app.launcher"

    def focus_app(self, app_package: str, activity_hint: str | None = None) -> None:
        super().focus_app(app_package, activity_hint)
        self.current_package = app_package

    def dump_ui(self) -> str:
        self.calls.append(("dump_ui", None))
        if self.current_package == "com.android.settings":
            return """
<?xml version='1.0' encoding='UTF-8' standalone='yes' ?>
<hierarchy rotation="0">
  <node
    index="0"
    text=""
    resource-id="com.android.settings:id/action_bar_root"
    class="android.widget.FrameLayout"
    package="com.android.settings"
    content-desc="설정 검색"
    bounds="[0,0][1080,240]" />
</hierarchy>
""".strip()
        return HOME_XML


def test_execution_engine_executes_ready_connector() -> None:
    engine = ConnectorExecutionEngine({PlatformSlug.NAVER_PAY: ReadyConnector()})

    result = engine.resolve(
        {
            "platform": "naver_pay",
            "entrypoint": "https://pay.naver.com/reward",
            "source_kind": "official_web",
            "metadata": {"title": "광고 보고 포인트 받기"},
        }
    )

    assert result.decision is AutomationDecision.READY
    assert result.claimed is True
    assert result.evidence["entrypoint"] == "https://pay.naver.com/reward"


def test_execution_engine_stops_when_connector_requires_manual_takeover() -> None:
    backend = FakeAndroidBackend()
    engine = ConnectorExecutionEngine(
        {PlatformSlug.TOSS: ManualConnector()},
        android_backend=backend,
    )

    result = engine.resolve(
        {
            "platform": "toss",
            "entrypoint": "toss://benefit",
            "source_kind": "official_app",
            "metadata": {"title": "혜택 탭 미션"},
        }
    )

    assert result.decision is AutomationDecision.MANUAL_REQUIRED
    assert result.reason == "biometric-gate"
    assert ("start_scrcpy", None) in backend.calls


def test_execution_engine_returns_unsupported_for_unknown_connector() -> None:
    engine = ConnectorExecutionEngine({})

    result = engine.resolve(
        {
            "platform": "kb",
            "entrypoint": "kb://event",
            "source_kind": "official_app",
            "metadata": {"title": "KB 이벤트"},
        }
    )

    assert result.decision is AutomationDecision.UNSUPPORTED
    assert result.reason == "connector-missing"


def test_execution_engine_executes_approved_android_pattern_with_backend() -> None:
    backend = FakeAndroidBackend()
    engine = ConnectorExecutionEngine(
        {PlatformSlug.TOSS: TossAndroidConnector()},
        android_backend=backend,
    )

    result = engine.resolve(
        {
            "platform": "toss",
            "entrypoint": "toss://benefit",
            "source_kind": "official_app",
            "metadata": {
                "title": "혜택 탭 미션",
                "app_package": "viva.republica.toss",
                "activity_hint": "viva.republica.toss/.benefit.BenefitActivity",
                "pattern_id": 7,
                "screen_expectations": [
                    {"resource_id": "viva.republica.toss:id/reward_button", "text": "포인트 받기"}
                ],
                "action_script": [
                    {"action": "launch"},
                    {"action": "tap", "target": {"resource_id": "viva.republica.toss:id/reward_button"}},
                ],
                "takeover_policy": {"mode": "pause"},
            },
        }
    )

    assert result.decision is AutomationDecision.READY
    assert result.claimed is True
    assert ("ensure_device", None) in backend.calls
    assert ("start_scrcpy", None) in backend.calls
    assert ("focus_app", ("viva.republica.toss", "viva.republica.toss/.benefit.BenefitActivity")) in backend.calls
    assert ("tap", (60, 120)) in backend.calls


def test_execution_engine_focuses_target_app_before_android_preflight() -> None:
    backend = FocusAwareAndroidBackend()
    engine = ConnectorExecutionEngine(
        {PlatformSlug.TOSS: TossAndroidConnector()},
        android_backend=backend,
    )

    result = engine.resolve(
        {
            "platform": "toss",
            "entrypoint": "toss://benefit",
            "source_kind": "official_app",
            "metadata": {
                "title": "혜택 탭 미션",
                "app_package": "com.android.settings",
                "activity_hint": "com.android.settings/.Settings",
                "pattern_id": 8,
                "screen_expectations": [{"content_desc": "설정 검색"}],
                "action_script": [{"action": "launch"}, {"action": "keyevent", "keycode": "BACK"}],
                "takeover_policy": {"mode": "pause"},
            },
        }
    )

    assert result.decision is AutomationDecision.READY
    assert ("focus_app", ("com.android.settings", "com.android.settings/.Settings")) in backend.calls
