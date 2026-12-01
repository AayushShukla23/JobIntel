"""Hybrid retrieval: a full-text leg and a dense leg, fused with reciprocal rank fusion.

Only active jobs are candidates. Hard exclusions and personalisation are not applied here.
They are added in later steps as predicates on this same query path.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from uuid import UUID

from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.models.job import Job
from app.retrieval.embedder import Embedder
from app.retrieval.rrf import fuse

DEFAULT_LIMIT = 20
LEG_LIMIT = 50
MAX_QUERY_CHARS = 500

FTS_SQL = text(
    """
    SELECT id
    FROM jobs
    WHERE status = 'active'
      AND search_tsv @@ websearch_to_tsquery('english', :query)
    ORDER BY ts_rank_cd(search_tsv, websearch_to_tsquery('english', :query)) DESC, id
    LIMIT :limit
    """
)

DENSE_SQL = text(
    """
    SELECT id
    FROM jobs
    WHERE status = 'active'
      AND embedding IS NOT NULL
    ORDER BY embedding <=> CAST(:vector AS vector)
    LIMIT :limit
    """
)


class QueryError(ValueError):
    """The search query is empty or longer than MAX_QUERY_CHARS."""


@dataclass(frozen=True, slots=True)
class SearchHit:
    job_id: UUID
    title: str
    location_raw: str
    source_url: str
    score: float
    ranks: Mapping[str, int]


def normalise_query(raw: str) -> str:
    query = " ".join(raw.split())
    if not query:
        raise QueryError("query must not be empty")
    if len(query) > MAX_QUERY_CHARS:
        raise QueryError(f"query must be at most {MAX_QUERY_CHARS} characters")
    return query


def to_vector_literal(values: Sequence[float]) -> str:
    """Format a vector for pgvector's text input, for example '[0.50000000,-0.25000000]'."""
    return "[" + ",".join(f"{value:.8f}" for value in values) + "]"


def _fts_ids(session: Session, query: str, limit: int) -> list[UUID]:
    rows = session.execute(FTS_SQL, {"query": query, "limit": limit}).scalars().all()
    return list(rows)


def _dense_ids(session: Session, vector: Sequence[float], limit: int) -> list[UUID]:
    rows = (
        session.execute(DENSE_SQL, {"vector": to_vector_literal(vector), "limit": limit})
        .scalars()
        .all()
    )
    return list(rows)


def search_jobs(
    session: Session,
    embedder: Embedder,
    raw_query: str,
    *,
    limit: int = DEFAULT_LIMIT,
    leg_limit: int = LEG_LIMIT,
) -> list[SearchHit]:
    if limit < 1:
        raise ValueError("limit must be at least 1")
    query = normalise_query(raw_query)
    fts_ids = _fts_ids(session, query, leg_limit)
    dense_ids = _dense_ids(session, embedder.embed_query(query), leg_limit)
    fused = fuse({"fts": fts_ids, "dense": dense_ids})[:limit]
    if not fused:
        return []
    rows = session.execute(
        select(Job.id, Job.title, Job.location_raw, Job.source_url).where(
            Job.id.in_([hit.job_id for hit in fused])
        )
    ).all()
    details = {job_id: (title, location, url) for job_id, title, location, url in rows}
    hits: list[SearchHit] = []
    for hit in fused:
        # A job missing here was expired or removed between the two queries. Skip it on purpose.
        if hit.job_id not in details:
            continue
        title, location, url = details[hit.job_id]
        hits.append(
            SearchHit(
                job_id=hit.job_id,
                title=title,
                location_raw=location,
                source_url=url,
                score=hit.score,
                ranks=hit.ranks,
            )
        )
    return hits
