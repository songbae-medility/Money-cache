from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
import re
from typing import TYPE_CHECKING
from xml.etree import ElementTree

from money_cache.connectors.base import BaseConnector, ConnectorCapabilities, ConnectorResult
from money_cache.domain.enums import AutomationDecision, OpportunitySourceKind

if TYPE_CHECKING:
    from money_cache.runner.android_control import AndroidControlBackend

SECURITY_KEYWORDS = ("생체인증", "지문", "얼굴인증", "otp", "captcha", "캡차")
SENSOR_KEYWORDS = ("만보기", "걸음", "위치", "gps", "location", "센서")
_BOUNDS_PATTERN = re.compile(r"\[(?P<left>\d+),(?P<top>\d+)\]\[(?P<right>\d+),(?P<bottom>\d+)\]")


@dataclass(slots=True)
class Bounds:
    left: int
    top: int
    right: int
    bottom: int

    @property
    def center(self) -> tuple[int, int]:
        return ((self.left + self.right) // 2, (self.top + self.bottom) // 2)


@dataclass(slots=True)
class AndroidNode:
    resource_id: str = ""
    text: str = ""
    content_desc: str = ""
    class_name: str = ""
    package_name: str = ""
    bounds: Bounds | None = None

    def matches(
        self,
        *,
        resource_id: str | None = None,
        text: str | None = None,
        content_desc: str | None = None,
    ) -> bool:
        if resource_id and self.resource_id != resource_id:
            return False
        if text and self.text != text:
            return False
        if content_desc and self.content_desc != content_desc:
            return False
        return True


@dataclass(slots=True)
class AndroidViewSnapshot:
    text_blocks: list[str] = field(default_factory=list)
    package_name: str | None = None
    nodes: list[AndroidNode] = field(default_factory=list)

    def to_searchable_text(self) -> str:
        collected = list(self.text_blocks)
        for node in self.nodes:
            collected.extend([node.text, node.content_desc, node.resource_id])
        return " ".join(block for block in collected if block).lower()

    def find_anchor(
        self,
        *,
        resource_id: str | None = None,
        text: str | None = None,
        content_desc: str | None = None,
    ) -> AndroidNode | None:
        for node in self.nodes:
            if node.matches(resource_id=resource_id, text=text, content_desc=content_desc):
                return node
        return None

    def matches_expectations(self, expectations: list[dict[str, object]]) -> bool:
        return all(
            self.find_anchor(
                resource_id=_coerce_optional_string(expectation.get("resource_id")),
                text=_coerce_optional_string(expectation.get("text")),
                content_desc=_coerce_optional_string(expectation.get("content_desc")),
            )
            is not None
            for expectation in expectations
        )

    @classmethod
    def from_uiautomator_dump(cls, xml: str) -> "AndroidViewSnapshot":
        root = ElementTree.fromstring(xml)
        nodes: list[AndroidNode] = []
        text_blocks: list[str] = []
        package_name: str | None = None
        for element in root.iter("node"):
            node = AndroidNode(
                resource_id=element.attrib.get("resource-id", ""),
                text=element.attrib.get("text", ""),
                content_desc=element.attrib.get("content-desc", ""),
                class_name=element.attrib.get("class", ""),
                package_name=element.attrib.get("package", ""),
                bounds=_parse_bounds(element.attrib.get("bounds", "")),
            )
            if package_name is None and node.package_name:
                package_name = node.package_name
            text_blocks.extend([node.text, node.content_desc])
            nodes.append(node)
        return cls(text_blocks=text_blocks, package_name=package_name, nodes=nodes)


class PatternDrivenAndroidConnector(BaseConnector):
    capabilities = ConnectorCapabilities(
        supports_automation=True,
        supports_manual_takeover=True,
        discovery_only=False,
    )

    async def preflight(
        self,
        *,
        source_kind: OpportunitySourceKind,
        snapshot: AndroidViewSnapshot,
        metadata: dict[str, object],
        **_: object,
    ) -> ConnectorResult:
        return assess_android_pattern(snapshot=snapshot, metadata=metadata)

    async def execute(
        self,
        *,
        entrypoint: str,
        source_kind: OpportunitySourceKind,
        metadata: dict[str, object],
        snapshot: AndroidViewSnapshot,
        backend: AndroidControlBackend | None = None,
        **_: object,
    ) -> ConnectorResult:
        readiness = assess_android_pattern(snapshot=snapshot, metadata=metadata)
        if readiness.decision is not AutomationDecision.READY:
            return readiness
        if backend is None:
            return ConnectorResult(AutomationDecision.MANUAL_REQUIRED, "backend-missing")
        try:
            evidence = run_action_script(
                backend=backend,
                snapshot=snapshot,
                app_package=str(metadata.get("app_package", "")),
                activity_hint=_coerce_optional_string(metadata.get("activity_hint")),
                action_script=_coerce_list_of_dicts(metadata.get("action_script")),
            )
        except LookupError:
            return ConnectorResult(AutomationDecision.MANUAL_REQUIRED, "screen-drift")
        return ConnectorResult(
            AutomationDecision.READY,
            "pattern-executed",
            claimed=True,
            evidence=evidence,
        )


def assess_android_pattern(
    *,
    snapshot: AndroidViewSnapshot,
    metadata: dict[str, object],
) -> ConnectorResult:
    haystack = snapshot.to_searchable_text()
    if any(keyword in haystack for keyword in SENSOR_KEYWORDS):
        return ConnectorResult(AutomationDecision.UNSUPPORTED, "sensor-dependent")
    if any(keyword in haystack for keyword in SECURITY_KEYWORDS):
        return ConnectorResult(AutomationDecision.MANUAL_REQUIRED, "security-gate")

    pattern_id = metadata.get("pattern_id")
    action_script = _coerce_list_of_dicts(metadata.get("action_script"))
    if not pattern_id or not action_script:
        return ConnectorResult(AutomationDecision.MANUAL_REQUIRED, "pattern-approval-required")

    expectations = _coerce_list_of_dicts(metadata.get("screen_expectations"))
    if expectations and not snapshot.matches_expectations(expectations):
        return ConnectorResult(AutomationDecision.MANUAL_REQUIRED, "screen-drift")
    return ConnectorResult(AutomationDecision.READY, "pattern-ready")


def run_action_script(
    *,
    backend: AndroidControlBackend,
    snapshot: AndroidViewSnapshot,
    app_package: str,
    activity_hint: str | None,
    action_script: list[dict[str, object]],
) -> dict[str, object]:
    active_snapshot = snapshot
    for step in action_script:
        action = str(step.get("action", "")).lower()
        if action == "launch":
            backend.focus_app(
                str(step.get("app_package", app_package)),
                _coerce_optional_string(step.get("activity_hint")) or activity_hint,
            )
            active_snapshot = AndroidViewSnapshot.from_uiautomator_dump(backend.dump_ui())
            continue
        if action == "tap":
            target = step.get("target", {})
            active_snapshot = AndroidViewSnapshot.from_uiautomator_dump(backend.dump_ui())
            x, y = _resolve_target_center(active_snapshot, target)
            backend.tap(x, y)
            continue
        if action == "swipe":
            backend.swipe(
                int(step["start_x"]),
                int(step["start_y"]),
                int(step["end_x"]),
                int(step["end_y"]),
                int(step.get("duration_ms", 300)),
            )
            continue
        if action == "type_text":
            backend.type_text(str(step["text"]))
            continue
        if action == "keyevent":
            backend.keyevent(str(step["keycode"]))
            continue
        if action == "screenshot":
            backend.screenshot(Path(str(step["path"])))
            continue
    return {"package_name": app_package, "step_count": len(action_script)}


def _resolve_target_center(snapshot: AndroidViewSnapshot, target: object) -> tuple[int, int]:
    if isinstance(target, dict):
        if "x" in target and "y" in target:
            return (int(target["x"]), int(target["y"]))
        node = snapshot.find_anchor(
            resource_id=_coerce_optional_string(target.get("resource_id")),
            text=_coerce_optional_string(target.get("text")),
            content_desc=_coerce_optional_string(target.get("content_desc")),
        )
        if node and node.bounds:
            return node.bounds.center
    raise LookupError("target-not-found")


def _parse_bounds(raw: str) -> Bounds | None:
    match = _BOUNDS_PATTERN.fullmatch(raw)
    if match is None:
        return None
    return Bounds(
        left=int(match.group("left")),
        top=int(match.group("top")),
        right=int(match.group("right")),
        bottom=int(match.group("bottom")),
    )


def _coerce_optional_string(value: object) -> str | None:
    if value in (None, ""):
        return None
    return str(value)


def _coerce_list_of_dicts(value: object) -> list[dict[str, object]]:
    if not isinstance(value, list):
        return []
    return [item for item in value if isinstance(item, dict)]
