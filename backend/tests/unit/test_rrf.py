from uuid import UUID

import pytest

from app.retrieval.rrf import RRF_K, fuse

A = UUID(int=1)
B = UUID(int=2)
C = UUID(int=3)


def test_single_leg_keeps_order_and_scores_by_rank() -> None:
    hits = fuse({"fts": [A, B]})
    assert [hit.job_id for hit in hits] == [A, B]
    assert hits[0].score == pytest.approx(1 / (RRF_K + 1))
    assert hits[1].score == pytest.approx(1 / (RRF_K + 2))
    assert dict(hits[0].ranks) == {"fts": 1}


def test_item_in_both_legs_scores_highest_and_ties_break_by_id() -> None:
    hits = fuse({"fts": [A, B], "dense": [A, C]})
    assert [hit.job_id for hit in hits] == [A, B, C]
    assert hits[0].score == pytest.approx(2 / (RRF_K + 1))
    assert hits[1].score == hits[2].score == pytest.approx(1 / (RRF_K + 2))
    assert dict(hits[0].ranks) == {"fts": 1, "dense": 1}


def test_duplicates_within_a_leg_are_ignored() -> None:
    hits = fuse({"fts": [A, A, B]})
    assert [hit.job_id for hit in hits] == [A, B]
    assert dict(hits[1].ranks) == {"fts": 2}


def test_dense_only_hit_records_its_rank() -> None:
    hits = fuse({"fts": [A], "dense": [B, C, A]})
    by_id = {hit.job_id: hit for hit in hits}
    assert dict(by_id[C].ranks) == {"dense": 2}


def test_empty_legs_return_nothing() -> None:
    assert fuse({}) == []
    assert fuse({"fts": [], "dense": []}) == []


def test_k_must_be_positive() -> None:
    with pytest.raises(ValueError, match="k must be at least 1"):
        fuse({"fts": [A]}, k=0)
