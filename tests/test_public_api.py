"""Public stablejson API: canonicalize(content, *, input_kind='value')."""

from __future__ import annotations

import stablejson
from stablejson import (
    FAILURE_MESSAGES,
    INVALID_REQUEST,
    MALFORMED_JSON,
    UNSUPPORTED_VALUE,
    __version__,
    canonicalize,
)
from stablejson.canonicalize import SCHEMA_VERSION, _canonicalize_request


def test_public_exports_only() -> None:
    assert set(stablejson.__all__) == {
        "FAILURE_MESSAGES",
        "INVALID_REQUEST",
        "MALFORMED_JSON",
        "UNSUPPORTED_VALUE",
        "__version__",
        "canonicalize",
    }
    assert __version__ == "0.1.1"
    assert not hasattr(stablejson, "PRODUCT_FAMILY")
    assert not hasattr(stablejson, "CAPABILITY_ID")
    assert not hasattr(stablejson, "CAPABILITY_VERSION")
    assert not hasattr(stablejson, "SCHEMA_VERSION")


def test_default_value_mode() -> None:
    result = canonicalize({"b": 1, "a": 2})
    assert result == {
        "ok": True,
        "canonical": '{"a":2,"b":1}',
        "sha256": "d3626ac30a87e6f7a6428233b3c68299976865fa5508e4267c5415c76af7a772",
        "observed_input_kind": "value",
    }


def test_explicit_value_mode() -> None:
    result = canonicalize({"b": 1, "a": 2}, input_kind="value")
    assert result["ok"] is True
    assert result["observed_input_kind"] == "value"
    assert result["canonical"] == '{"a":2,"b":1}'


def test_document_mode() -> None:
    result = canonicalize('{"b": 1, "a": 2}', input_kind="document")
    assert result == {
        "ok": True,
        "canonical": '{"a":2,"b":1}',
        "sha256": "d3626ac30a87e6f7a6428233b3c68299976865fa5508e4267c5415c76af7a772",
        "observed_input_kind": "document",
    }


def test_invalid_input_kind_fail_closed() -> None:
    result = canonicalize({"a": 1}, input_kind="nope")
    assert result == {
        "ok": False,
        "canonical": None,
        "sha256": None,
        "failure": {
            "code": INVALID_REQUEST,
            "message": FAILURE_MESSAGES[INVALID_REQUEST],
        },
    }


def test_malformed_document() -> None:
    result = canonicalize("{not json", input_kind="document")
    assert result["ok"] is False
    assert result["failure"]["code"] == MALFORMED_JSON


def test_unsupported_float() -> None:
    result = canonicalize(1.0)
    assert result == {
        "ok": False,
        "canonical": None,
        "sha256": None,
        "failure": {
            "code": UNSUPPORTED_VALUE,
            "message": FAILURE_MESSAGES[UNSUPPORTED_VALUE],
        },
    }


def test_wrapper_parity_with_internal_engine() -> None:
    samples: list[tuple[object, str]] = [
        ({"b": 1, "a": 2}, "value"),
        ([1, 2, 3], "value"),
        (True, "value"),
        (None, "value"),
        ("café", "value"),
        ('{"b": 1, "a": 2}', "document"),
        (1.0, "value"),
        ("{bad", "document"),
        ({"a": 1}, "nope"),
    ]
    for content, input_kind in samples:
        public = canonicalize(content, input_kind=input_kind)
        internal = _canonicalize_request(
            {
                "schema_version": SCHEMA_VERSION,
                "input_kind": input_kind,
                "content": content,
            }
        )
        assert public == internal
