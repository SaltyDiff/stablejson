"""stablejson canonicalize — deterministic JSON + bare SHA-256."""

from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping
from typing import Any

# Internal promoted-engine request identity (not part of the public API).
SCHEMA_VERSION = "scorby.canonicalize.request.v0.1"
_PRODUCT_FAMILY = "Scorby"
_CAPABILITY_ID = "scorby-canonicalize"
_CAPABILITY_VERSION = "0.1.0"

MAX_DEPTH = 128
_ALLOWED_REQUEST_KEYS = frozenset({"schema_version", "input_kind", "content"})
_ALLOWED_INPUT_KINDS = frozenset({"value", "document"})

INVALID_REQUEST = "INVALID_REQUEST"
MALFORMED_JSON = "MALFORMED_JSON"
UNSUPPORTED_VALUE = "UNSUPPORTED_VALUE"

# Locked deterministic failure messages (one per code).
FAILURE_MESSAGES: dict[str, str] = {
    INVALID_REQUEST: "invalid canonicalize request",
    MALFORMED_JSON: "malformed JSON document",
    UNSUPPORTED_VALUE: "unsupported value",
}


class _CanonError(Exception):
    def __init__(self, code: str) -> None:
        self.code = code
        super().__init__(code)


def _fail(code: str) -> dict[str, Any]:
    return {
        "ok": False,
        "canonical": None,
        "sha256": None,
        "failure": {
            "code": code,
            "message": FAILURE_MESSAGES[code],
        },
    }


def _success(
    *,
    canonical: str,
    sha256: str,
    observed_input_kind: str,
) -> dict[str, Any]:
    return {
        "ok": True,
        "canonical": canonical,
        "sha256": sha256,
        "observed_input_kind": observed_input_kind,
    }


def _reject_parse_constant(name: str) -> None:
    raise _CanonError(MALFORMED_JSON)


def _walk(value: Any, depth: int) -> Any:
    if depth > MAX_DEPTH:
        raise _CanonError(UNSUPPORTED_VALUE)

    if value is None:
        return None
    if isinstance(value, bool):
        return value
    if isinstance(value, int):
        return value
    if isinstance(value, str):
        return value
    if isinstance(value, float):
        raise _CanonError(UNSUPPORTED_VALUE)
    if isinstance(value, dict):
        out: dict[str, Any] = {}
        for key, item in value.items():
            if not isinstance(key, str):
                raise _CanonError(UNSUPPORTED_VALUE)
            out[key] = _walk(item, depth + 1)
        return out
    if isinstance(value, list):
        return [_walk(item, depth + 1) for item in value]
    raise _CanonError(UNSUPPORTED_VALUE)


def _dumps(value: Any) -> str:
    return json.dumps(
        value,
        ensure_ascii=False,
        separators=(",", ":"),
        sort_keys=True,
        allow_nan=False,
    )


def _resolve_content(*, input_kind: str, content: Any) -> Any:
    if input_kind != "document":
        return _walk(content, 1)
    if not isinstance(content, str):
        raise _CanonError(INVALID_REQUEST)
    try:
        parsed = json.loads(content, parse_constant=_reject_parse_constant)
    except _CanonError:
        raise
    except (json.JSONDecodeError, TypeError, ValueError):
        raise _CanonError(MALFORMED_JSON) from None
    return _walk(parsed, 1)


def _canonicalize_request(request: Mapping[str, Any]) -> dict[str, Any]:
    """Promoted envelope engine: canonicalize a tagged JSON value or document."""
    if not isinstance(request, Mapping):
        return _fail(INVALID_REQUEST)

    keys = set(request.keys())
    if keys != _ALLOWED_REQUEST_KEYS:
        return _fail(INVALID_REQUEST)

    schema_version = request.get("schema_version")
    input_kind = request.get("input_kind")
    content = request.get("content")

    if schema_version != SCHEMA_VERSION:
        return _fail(INVALID_REQUEST)
    if input_kind not in _ALLOWED_INPUT_KINDS:
        return _fail(INVALID_REQUEST)

    try:
        walked = _resolve_content(input_kind=input_kind, content=content)
        canonical = _dumps(walked)
    except _CanonError as exc:
        return _fail(exc.code)

    digest = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
    return _success(
        canonical=canonical,
        sha256=digest,
        observed_input_kind=input_kind,
    )


def canonicalize(content: Any, *, input_kind: str = "value") -> dict[str, Any]:
    """Canonicalize JSON-compatible content; return a plain result mapping."""
    return _canonicalize_request(
        {
            "schema_version": SCHEMA_VERSION,
            "input_kind": input_kind,
            "content": content,
        }
    )
