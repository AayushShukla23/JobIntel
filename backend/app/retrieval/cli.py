"""Command line for retrieval.

embed   backfills embeddings for active jobs that are missing or stale.
search  runs a hybrid query and prints the fused ranking.
"""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence

from app.db import create_session_factory, get_engine
from app.retrieval.backfill import backfill_embeddings
from app.retrieval.embedder import EmbeddingError, FastEmbedEmbedder
from app.retrieval.search import DEFAULT_LIMIT, QueryError, search_jobs


def _positive_int(value: str) -> int:
    try:
        parsed = int(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(f"expected an integer, got {value!r}") from exc
    if parsed < 1:
        raise argparse.ArgumentTypeError("must be at least 1")
    return parsed


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="app.retrieval.cli")
    commands = parser.add_subparsers(dest="command", required=True)

    embed = commands.add_parser("embed", help="backfill embeddings for active jobs")
    embed.add_argument("--batch-size", type=_positive_int, default=64)
    embed.add_argument("--max-jobs", type=_positive_int, default=None)

    search = commands.add_parser("search", help="hybrid search over active jobs")
    search.add_argument("query")
    search.add_argument("--limit", type=_positive_int, default=DEFAULT_LIMIT)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    session_factory = create_session_factory(get_engine())
    try:
        embedder = FastEmbedEmbedder()
        if args.command == "embed":
            report = backfill_embeddings(
                session_factory,
                embedder,
                batch_size=args.batch_size,
                max_jobs=args.max_jobs,
            )
            print(
                f"embed: model={report.model_name} examined={report.examined} "
                f"selected={report.selected} written={report.written}"
            )
            return 0
        with session_factory() as session:
            hits = search_jobs(session, embedder, args.query, limit=args.limit)
        if not hits:
            print("search: no results")
            return 0
        for rank, hit in enumerate(hits, start=1):
            print(
                f"{rank:>2}. score={hit.score:.4f} ranks={dict(hit.ranks)} "
                f"{hit.title} | {hit.location_raw} | {hit.source_url}"
            )
        return 0
    except QueryError as exc:
        print(f"search: {exc}", file=sys.stderr)
        return 2
    except EmbeddingError as exc:
        print(
            f"{args.command}: embedding failed: {exc}. "
            "Committed batches are kept. Rerun to resume.",
            file=sys.stderr,
        )
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
