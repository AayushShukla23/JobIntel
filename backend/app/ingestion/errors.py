"""Expected per-company ingestion failures. Each one skips the company without expiring jobs."""


class IngestionError(Exception):
    """Base class for failures that are expected and handled per company."""


class BoardNotFoundError(IngestionError):
    """The board token does not exist at the source (HTTP 404)."""


class FetchError(IngestionError):
    """A transient or upstream failure remained after retries."""


class ParseError(IngestionError):
    """The upstream response did not match the recorded shape. The whole board is rejected."""
