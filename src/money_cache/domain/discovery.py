from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha1

from money_cache.connectors.base import CandidateInput
from money_cache.domain.enums import OpportunitySourceKind, PlatformSlug
from money_cache.domain.normalization import normalize_url


@dataclass(slots=True, frozen=True)
class SourceFeedSeed:
    platform: PlatformSlug
    source_kind: OpportunitySourceKind
    name: str
    locator: str
    official: bool


def build_candidate_from_feed(seed: SourceFeedSeed) -> CandidateInput:
    normalized_locator = normalize_url(seed.locator) if "://" in seed.locator else seed.locator
    return CandidateInput(
        platform=seed.platform,
        source_kind=seed.source_kind,
        title=seed.name,
        entrypoint=normalized_locator,
        metadata={"official": seed.official},
    )


def fingerprint_candidate(candidate: CandidateInput) -> str:
    normalized_entrypoint = normalize_url(candidate.entrypoint) if "://" in candidate.entrypoint else candidate.entrypoint
    return sha1(f"{candidate.platform.value}:{normalized_entrypoint}".encode("utf-8")).hexdigest()
