"""Command-line entry point for ATS job ingestion."""

from __future__ import annotations

import argparse
import sys
from datetime import UTC, datetime
from pathlib import Path

from app.config import get_settings
from app.db import create_db_engine, create_session_factory
from app.ingestion.company_boards import load_company_boards
from app.ingestion.service import run_source
from app.schemas.enums import Source


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="JobIntel job ingestion")
    subparsers = parser.add_subparsers(dest="command", required=True)

    sync_parser = subparsers.add_parser("sync", help="Sync jobs from an ATS source")
    sync_parser.add_argument(
        "--source",
        required=True,
        choices=[source.value for source in Source],
    )
    sync_parser.add_argument(
        "--company",
        help="Sync only this configured company board slug",
    )

    return parser


def main() -> int:
    args = build_parser().parse_args()
    source = Source(args.source)

    if source not in {Source.GREENHOUSE, Source.LEVER}:
        print(f"Source not implemented yet: {source.value}", file=sys.stderr)
        return 2

    config_path = Path(__file__).with_name("companies.yaml")

    try:
        boards = load_company_boards(config_path)
    except Exception as exc:
        print(f"Could not load company configuration: {exc}", file=sys.stderr)
        return 2

    entries = boards.entries_for(source)

    if args.company:
        entries = [entry for entry in entries if entry.slug == args.company]
        if not entries:
            print(
                f"Company slug is not configured for {source.value}: {args.company}",
                file=sys.stderr,
            )
            return 2

    if not entries:
        print(f"No {source.value} company boards are configured.", file=sys.stderr)
        return 2

    engine = None

    try:
        settings = get_settings()
        engine = create_db_engine(settings.database_url)
        session_factory = create_session_factory(engine)

        from app.ingestion.sources.greenhouse import GreenhouseSource
        from app.ingestion.sources.lever import LeverSource

        source_client: GreenhouseSource | LeverSource = (
            GreenhouseSource() if source == Source.GREENHOUSE else LeverSource()
        )

        with source_client:
            results = run_source(
                session_factory=session_factory,
                source=source,
                entries=entries,
                fetch=source_client.fetch_board,
                now=datetime.now(UTC),
            )

        failed = False
        for result in results:
            if result.error:
                failed = True
                print(f"FAILED {result.slug}: {result.error}")
            else:
                print(
                    f"OK {result.slug}: fetched={result.fetched} "
                    f"inserted={result.inserted} changed={result.changed} "
                    f"unchanged={result.unchanged} "
                    f"reactivated={result.reactivated} expired={result.expired}"
                )

        return 1 if failed else 0

    except Exception as exc:
        print(f"Ingestion command failed: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1

    finally:
        if engine is not None:
            engine.dispose()


if __name__ == "__main__":
    raise SystemExit(main())
