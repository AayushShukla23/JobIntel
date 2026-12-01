"""The text embedded for each job, and the hash that detects when it changes.

Changing this module changes the hashes, so every job is re-embedded on the next run.
Change it deliberately.
"""

from __future__ import annotations

import hashlib

MAX_DESCRIPTION_CHARS = 2000


def collapse_whitespace(value: str) -> str:
    return " ".join(value.split())


def build_embedding_text(title: str, location_raw: str, description_text: str) -> str:
    parts = [collapse_whitespace(title)]
    location = collapse_whitespace(location_raw)
    if location:
        parts.append(location)
    description = collapse_whitespace(description_text)[:MAX_DESCRIPTION_CHARS]
    if description:
        parts.append(description)
    return "\n".join(parts)


def embedding_text_hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()
