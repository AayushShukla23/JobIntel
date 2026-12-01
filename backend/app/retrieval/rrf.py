"""Reciprocal rank fusion: score = sum over legs of 1 / (k + rank), ranks starting at 1.

Pure function, no database access. Ties are broken by job id so output is deterministic.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from uuid import UUID

RRF_K = 60


@dataclass(frozen=True, slots=True)
class FusedHit:
    job_id: UUID
    score: float
    ranks: Mapping[str, int]


def fuse(legs: Mapping[str, Sequence[UUID]], k: int = RRF_K) -> list[FusedHit]:
    """Fuse ranked id lists.

    Each list is ordered best first. Duplicates within a leg are ignored.
    """
    if k < 1:
        raise ValueError("k must be at least 1")
    scores: dict[UUID, float] = {}
    ranks: dict[UUID, dict[str, int]] = {}
    for leg_name, job_ids in legs.items():
        seen: set[UUID] = set()
        rank = 0
        for job_id in job_ids:
            if job_id in seen:
                continue
            seen.add(job_id)
            rank += 1
            scores[job_id] = scores.get(job_id, 0.0) + 1.0 / (k + rank)
            ranks.setdefault(job_id, {})[leg_name] = rank
    hits = [
        FusedHit(job_id=job_id, score=score, ranks=ranks[job_id])
        for job_id, score in scores.items()
    ]
    hits.sort(key=lambda hit: (-hit.score, str(hit.job_id)))
    return hits
