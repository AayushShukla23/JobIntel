from __future__ import annotations

from collections.abc import Sequence
from uuid import UUID

from sqlalchemy import update
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session

from app.db import create_session_factory
from app.models import Company, Job
from app.retrieval.backfill import backfill_embeddings
from app.retrieval.search import _dense_ids, _fts_ids, search_jobs
from app.schemas.enums import JobStatus, Source

DIMENSION = 384


class FakeEmbedder:
    model_name = "test-embedder"
    dimension = DIMENSION

    @staticmethod
    def _vector(text: str) -> list[float]:
        index = 0 if "Senior Backend Engineer" in text or text == "backend engineer" else 1
        return [1.0 if i == index else 0.0 for i in range(DIMENSION)]

    def embed_documents(self, texts: Sequence[str]) -> list[list[float]]:
        return [self._vector(text) for text in texts]

    def embed_query(self, text: str) -> list[float]:
        return self._vector(text)


def _seed_jobs(engine: Engine) -> tuple[UUID, UUID, UUID]:
    with Session(engine) as session, session.begin():
        company = Company(
            source=Source.GREENHOUSE,
            source_slug="retrieval-test",
            name="Retrieval Test Company",
        )
        session.add(company)
        session.flush()

        active_a = Job(
            company_id=company.id,
            source=Source.GREENHOUSE,
            source_job_id="retrieval-a",
            source_url="https://example.test/jobs/a",
            title="Senior Backend Engineer",
            title_normalized="senior backend engineer",
            description_text="Build backend services.",
            location_raw="Remote",
            content_hash="a" * 64,
            dedup_key="retrieval|senior backend engineer|remote",
            status=JobStatus.ACTIVE,
        )
        active_b = Job(
            company_id=company.id,
            source=Source.GREENHOUSE,
            source_job_id="retrieval-b",
            source_url="https://example.test/jobs/b",
            title="Python Platform Engineer",
            title_normalized="python platform engineer",
            description_text="Build Python platform services.",
            location_raw="Berlin",
            content_hash="b" * 64,
            dedup_key="retrieval|python platform engineer|berlin",
            status=JobStatus.ACTIVE,
        )
        inactive = Job(
            company_id=company.id,
            source=Source.GREENHOUSE,
            source_job_id="retrieval-inactive",
            source_url="https://example.test/jobs/inactive",
            title="Backend Engineer Intern",
            title_normalized="backend engineer intern",
            description_text="An inactive backend role.",
            location_raw="Remote",
            content_hash="c" * 64,
            dedup_key="retrieval|backend engineer intern|remote",
            status=JobStatus.EXPIRED,
        )

        session.add_all([active_a, active_b, inactive])
        session.flush()

        return active_a.id, active_b.id, inactive.id


def test_backfill_is_idempotent_and_detects_stale_description(
    migrated_db: Engine,
) -> None:
    factory = create_session_factory(migrated_db)
    embedder = FakeEmbedder()
    active_a_id, _, _ = _seed_jobs(migrated_db)

    first = backfill_embeddings(factory, embedder)
    assert (first.examined, first.selected, first.written) == (2, 2, 2)

    with Session(migrated_db) as session:
        job = session.get(Job, active_a_id)
        assert job is not None
        original_hash = job.embedding_text_hash
        assert job.embedding_model == embedder.model_name
        assert job.embedding is not None

    second = backfill_embeddings(factory, embedder)
    assert (second.examined, second.selected, second.written) == (2, 0, 0)

    with Session(migrated_db) as session, session.begin():
        session.execute(
            update(Job)
            .where(Job.id == active_a_id)
            .values(description_text="Build distributed backend systems.")
        )

    third = backfill_embeddings(factory, embedder)
    assert (third.examined, third.selected, third.written) == (2, 1, 1)

    with Session(migrated_db) as session:
        updated_job = session.get(Job, active_a_id)
        assert updated_job is not None
        assert updated_job.embedding_text_hash != original_hash


def test_hybrid_search_uses_active_fts_and_dense_legs(
    migrated_db: Engine,
) -> None:
    factory = create_session_factory(migrated_db)
    embedder = FakeEmbedder()
    active_a_id, active_b_id, inactive_id = _seed_jobs(migrated_db)

    report = backfill_embeddings(factory, embedder)
    assert (report.examined, report.selected, report.written) == (2, 2, 2)

    with Session(migrated_db) as session:
        fts_ids = _fts_ids(session, "backend engineer", 50)
        assert active_a_id in fts_ids
        assert inactive_id not in fts_ids

        dense_ids = _dense_ids(
            session,
            embedder.embed_query("backend engineer"),
            50,
        )
        assert dense_ids[:2] == [active_a_id, active_b_id]
        assert inactive_id not in dense_ids

        hits = search_jobs(session, embedder, "backend engineer", limit=10)

    hits_by_id = {hit.job_id: hit for hit in hits}

    assert active_a_id in hits_by_id
    assert active_b_id in hits_by_id
    assert inactive_id not in hits_by_id

    assert hits_by_id[active_a_id].ranks == {"fts": 1, "dense": 1}
