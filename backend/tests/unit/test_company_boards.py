from __future__ import annotations

from pathlib import Path

import pytest
from pydantic import ValidationError

from app.ingestion.company_boards import load_company_boards
from app.schemas.enums import Source


def _write(tmp_path: Path, text: str) -> Path:
    path = tmp_path / "companies.yaml"
    path.write_text(text, encoding="utf-8")
    return path


def test_empty_file_means_no_boards(tmp_path: Path) -> None:
    boards = load_company_boards(_write(tmp_path, ""))
    assert boards.entries_for(Source.GREENHOUSE) == []


def test_valid_entries_load(tmp_path: Path) -> None:
    text = "greenhouse:\n  - slug: example-co\n    name: Example Co\n"
    boards = load_company_boards(_write(tmp_path, text))
    entries = boards.entries_for(Source.GREENHOUSE)
    assert [(e.slug, e.name) for e in entries] == [("example-co", "Example Co")]


@pytest.mark.parametrize(
    "text",
    [
        "greenhouse:\n  - slug: Bad Slug\n    name: X\n",
        "greenhouse:\n  - slug: ok\n    name: X\n    extra: 1\n",
        "greenhouse:\n  - slug: ok\n    name: X\n  - slug: ok\n    name: Y\n",
        "unknown_ats:\n  - slug: ok\n    name: X\n",
    ],
    ids=["bad-slug", "unknown-key", "duplicate-slug", "unknown-source"],
)
def test_invalid_config_is_rejected(tmp_path: Path, text: str) -> None:
    with pytest.raises(ValidationError):
        load_company_boards(_write(tmp_path, text))
