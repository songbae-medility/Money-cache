from __future__ import annotations

from abc import ABC
from dataclasses import dataclass, field

from money_cache.domain.classification import ClassificationDecision, OpportunityClassifier
from money_cache.domain.enums import AutomationDecision, OpportunitySourceKind, PlatformSlug


@dataclass(slots=True)
class CandidateInput:
    platform: PlatformSlug
    source_kind: OpportunitySourceKind
    title: str
    entrypoint: str
    metadata: dict[str, object] = field(default_factory=dict)


@dataclass(slots=True)
class ConnectorCapabilities:
    supports_automation: bool
    supports_manual_takeover: bool
    discovery_only: bool = False


@dataclass(slots=True)
class ConnectorResult:
    decision: AutomationDecision
    reason: str
    claimed: bool = False
    evidence: dict[str, object] = field(default_factory=dict)

    @classmethod
    def from_classification(cls, decision: ClassificationDecision) -> "ConnectorResult":
        return cls(decision=decision.decision, reason=decision.reason)


class BaseConnector(ABC):
    slug: PlatformSlug
    capabilities: ConnectorCapabilities

    async def discover(self, seeds: list[str]) -> list[CandidateInput]:
        candidates: list[CandidateInput] = []
        for seed in seeds:
            candidates.append(
                CandidateInput(
                    platform=self.slug,
                    source_kind=OpportunitySourceKind.MANUAL_SEED,
                    title=f"{self.slug.label} 수동 시드",
                    entrypoint=seed,
                    metadata={"official": False},
                )
            )
        return candidates

    async def classify(self, candidate: CandidateInput) -> ConnectorResult:
        return ConnectorResult.from_classification(OpportunityClassifier().classify(candidate))

    async def preflight(
        self,
        *,
        source_kind: OpportunitySourceKind,
        metadata: dict[str, object],
        **_: object,
    ) -> ConnectorResult:
        candidate = CandidateInput(
            platform=self.slug,
            source_kind=source_kind,
            title=str(metadata.get("title", self.slug.label)),
            entrypoint=str(metadata.get("entrypoint", "")),
            metadata=metadata,
        )
        return await self.classify(candidate)

    async def execute(
        self,
        *,
        entrypoint: str,
        source_kind: OpportunitySourceKind,
        metadata: dict[str, object],
        **_: object,
    ) -> ConnectorResult:
        candidate = CandidateInput(
            platform=self.slug,
            source_kind=source_kind,
            title=str(metadata.get("title", self.slug.label)),
            entrypoint=entrypoint,
            metadata=metadata,
        )
        return await self.classify(candidate)
