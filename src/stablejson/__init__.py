"""stablejson — deterministic JSON serialization and bare SHA-256 digests."""

from stablejson.canonicalize import (
    FAILURE_MESSAGES,
    INVALID_REQUEST,
    MALFORMED_JSON,
    UNSUPPORTED_VALUE,
    canonicalize,
)

__version__ = "0.1.1"

__all__ = [
    "FAILURE_MESSAGES",
    "INVALID_REQUEST",
    "MALFORMED_JSON",
    "UNSUPPORTED_VALUE",
    "__version__",
    "canonicalize",
]
