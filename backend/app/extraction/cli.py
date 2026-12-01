"""Command-line entry point for extraction.

    uv run python -m app.extraction.cli extract [--limit N]

Exit codes: 0 when every selected job was written, 1 when any job failed.
"""

from __future__ import annotations

import argparse
import sys

from app.db import create_session_factory, get_engine
from app.extraction.service import EXTRACTION_VERSION, run_extraction


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="extract", description="Apply rule-based extraction to active jobs."
    )
    subcommands = parser.add_subparsers(dest="command", required=True)
    run = subcommands.add_parser("extract", help="Extract structured fields for pending jobs.")
    run.add_argument(
        "--limit", type=int, default=None, help="Maximum number of jobs to process this run."
    )
    args = parser.parse_args(argv)
    limit: int | None = args.limit
    if limit is not None and limit < 1:
        parser.error("--limit must be at least 1")

    factory = create_session_factory(get_engine())
    report = run_extraction(factory, version=EXTRACTION_VERSION, limit=limit)
    print(
        f"extract: version={EXTRACTION_VERSION} selected={report.selected} "
        f"written={report.written} failed={report.failed}"
    )
    for job_id in report.failed_job_ids:
        print(f"  failed job: {job_id}")
    return 1 if report.failed else 0


if __name__ == "__main__":
    sys.exit(main())
