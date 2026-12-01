"""Embedding backfill. Embeds active jobs whose embedding is missing or stale.

A job is skipped when its stored model name and text hash both match. A second run
therefore selects 0. Each batch commits in its own transaction, so a failed run resumes
where it stopped. An embedding failure stops the run with an error. Nothing is swallowed.
"""

from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from app.models.job import Job
from app.retrieval.embedder import Embedder
from app.retrieval.embedding_text import build_embedding_text, embedding_text_hash
from app.schemas.enums import JobStatus


@dataclass(frozen=True, slots=True)
class BackfillReport:
    model_name: str
    examined: int
    selected: int
    written: int


def _is_stale(job: Job, model_name: str, text_hash: str) -> bool:
    return (
        job.embedding is None
        or job.embedding_model != model_name
        or job.embedding_text_hash != text_hash
    )


def backfill_embeddings(
    session_factory: sessionmaker[Session],
    embedder: Embedder,
    *,
    batch_size: int = 64,
    max_jobs: int | None = None,
) -> BackfillReport:
    if batch_size < 1:
        raise ValueError("batch_size must be at least 1")
    examined = 0
    selected = 0
    written = 0
    last_id: UUID | None = None
    while max_jobs is None or examined < max_jobs:
        remaining = batch_size if max_jobs is None else min(batch_size, max_jobs - examined)
        stmt = select(Job).where(Job.status == JobStatus.ACTIVE).order_by(Job.id).limit(remaining)
        if last_id is not None:
            stmt = stmt.where(Job.id > last_id)
        with session_factory() as session, session.begin():
            batch = list(session.scalars(stmt))
            if not batch:
                break
            examined += len(batch)
            last_id = batch[-1].id
            pending: list[tuple[Job, str, str]] = []
            for job in batch:
                text = build_embedding_text(job.title, job.location_raw, job.description_text)
                text_hash = embedding_text_hash(text)
                if _is_stale(job, embedder.model_name, text_hash):
                    pending.append((job, text, text_hash))
            if pending:
                vectors = embedder.embed_documents([text for _, text, _ in pending])
                for (job, _, text_hash), vector in zip(pending, vectors, strict=True):
                    job.embedding = vector
                    job.embedding_model = embedder.model_name
                    job.embedding_text_hash = text_hash
                selected += len(pending)
                written += len(pending)
    return BackfillReport(
        model_name=embedder.model_name,
        examined=examined,
        selected=selected,
        written=written,
    )
