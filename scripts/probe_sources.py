"""Probe public Greenhouse job-board endpoints and save raw responses as fixtures.

Run from backend/:
    uv run python ../scripts/probe_sources.py --slugs <slug> [<slug> ...]

For each slug this script:
  * requests https://boards-api.greenhouse.io/v1/boards/<slug>/jobs?content=true
  * prints a shape summary (status, top-level keys, first job's keys)
  * saves the raw response bytes unchanged under tests/fixtures/greenhouse/

It does not parse jobs for ingestion. Its purpose is to observe real responses
so that parsing code is written against recorded facts, not memory.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import time
from pathlib import Path
from typing import Any

import httpx

BOARD_URL = "https://boards-api.greenhouse.io/v1/boards/{slug}/jobs"
USER_AGENT = "JobIntel-probe/0.1 (+https://github.com/AayushShukla23/JobIntel)"
TIMEOUT_SECONDS = 30.0
DELAY_SECONDS = 2.0
SLUG_PATTERN = re.compile(r"[a-z0-9][a-z0-9_-]{0,99}")
DEFAULT_OUT = Path("tests/fixtures/greenhouse")


def print_rate_limit_headers(response: httpx.Response) -> None:
    """Print any rate-limit or retry headers so we learn the real limits."""
    for name, value in response.headers.items():
        lowered = name.lower()
        if "ratelimit" in lowered or "rate-limit" in lowered or "retry" in lowered:
            print(f"   header {name}: {value}")


def summarise_success(payload: Any) -> None:
    """Print the shape of a successful response without dumping job content."""
    if not isinstance(payload, dict):
        print(f"   top-level type: {type(payload).__name__} (expected object)")
        return
    print(f"   top-level keys: {sorted(payload.keys())}")
    jobs = payload.get("jobs")
    if not isinstance(jobs, list):
        print("   'jobs' is missing or not a list")
        return
    print(f"   job count: {len(jobs)}")
    if not jobs or not isinstance(jobs[0], dict):
        return
    first = jobs[0]
    print(f"   first job keys: {sorted(first.keys())}")
    for key in ("id", "title", "updated_at", "absolute_url"):
        print(f"   first job {key}: {first.get(key)!r}")
    print(f"   first job location: {first.get('location')!r}")


def probe(client: httpx.Client, slug: str, out_dir: Path) -> bool:
    """Fetch one board and save the raw body. Returns False on transport failure."""
    url = BOARD_URL.format(slug=slug)
    try:
        response = client.get(url, params={"content": "true"})
    except httpx.HTTPError as exc:
        print(f"\n== {slug}: transport error: {type(exc).__name__}: {exc}")
        return False

    print(f"\n== {slug}: HTTP {response.status_code}")
    print(f"   content-type: {response.headers.get('content-type')}")
    print_rate_limit_headers(response)

    if response.status_code == 200:
        target = out_dir / f"{slug}.json"
        target.write_bytes(response.content)
        try:
            summarise_success(response.json())
        except json.JSONDecodeError as exc:
            print(f"   body is not valid JSON: {exc}")
    else:
        target = out_dir / f"{slug}.status-{response.status_code}.txt"
        target.write_bytes(response.content)
        print(f"   body (first 300 chars): {response.text[:300]!r}")
    print(f"   saved: {target}")
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description="Probe Greenhouse board endpoints.")
    parser.add_argument(
        "--slugs", nargs="+", required=True, help="Greenhouse board tokens to probe."
    )
    parser.add_argument(
        "--out", type=Path, default=DEFAULT_OUT, help="Fixture output directory."
    )
    args = parser.parse_args()

    slugs: list[str] = args.slugs
    invalid = [slug for slug in slugs if not SLUG_PATTERN.fullmatch(slug)]
    if invalid:
        print(f"Invalid slug(s), expected lowercase letters, digits, '-' or '_': {invalid}")
        return 2

    out_dir: Path = args.out
    out_dir.mkdir(parents=True, exist_ok=True)

    transport_failures = 0
    headers = {"User-Agent": USER_AGENT, "Accept": "application/json"}
    with httpx.Client(headers=headers, timeout=TIMEOUT_SECONDS) as client:
        for position, slug in enumerate(slugs):
            if position > 0:
                time.sleep(DELAY_SECONDS)
            if not probe(client, slug, out_dir):
                transport_failures += 1

    if transport_failures:
        print(f"\n{transport_failures} request(s) failed at transport level.")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
