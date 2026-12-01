from __future__ import annotations

from dataclasses import replace

from app.ingestion.hashing import content_hash, normalize_title
from app.ingestion.models import NormalizedJob

BASE = NormalizedJob(
    source_job_id="1",
    source_url="https://example.test/jobs/1",
    apply_url="https://example.test/jobs/1/apply",
    title="Backend Engineer",
    description_html="<p>Build APIs</p>",
    description_text="Build APIs",
    location_raw="Remote",
    posted_at=None,
)


def test_whitespace_noise_does_not_change_hash() -> None:
    noisy = replace(BASE, title="  Backend   Engineer ", description_text="Build   APIs\n")
    assert content_hash(noisy) == content_hash(BASE)


def test_capitalisation_change_changes_hash() -> None:
    assert content_hash(replace(BASE, title="BACKEND ENGINEER")) != content_hash(BASE)


def test_title_change_changes_hash() -> None:
    assert content_hash(replace(BASE, title="Senior Backend Engineer")) != content_hash(BASE)


def test_markup_only_change_does_not_change_hash() -> None:
    assert content_hash(replace(BASE, description_html="<div>Build APIs</div>")) == content_hash(
        BASE
    )


def test_normalize_title_folds_case_and_spaces() -> None:
    assert normalize_title("  Senior   ENGINEER ") == "senior engineer"


def test_build_dedup_key_uses_company_title_and_location() -> None:
    from app.ingestion.hashing import build_dedup_key

    assert (
        build_dedup_key("Acme", "Senior Python Engineer", "Remote")
        == "acme|senior python engineer|remote"
    )


def test_build_dedup_key_normalizes_whitespace_and_case() -> None:
    from app.ingestion.hashing import build_dedup_key

    assert build_dedup_key(" ACME ", "Senior   ENGINEER", " New   York ") == (
        "acme|senior engineer|new york"
    )


def test_build_dedup_key_handles_unknown_location() -> None:
    from app.ingestion.hashing import build_dedup_key

    assert build_dedup_key("Acme", "Engineer", None) == "acme|engineer|"
