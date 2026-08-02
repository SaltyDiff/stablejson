"""Smoke tests that documented README examples stay accurate."""

from __future__ import annotations

from stablejson import canonicalize


def test_readme_default_value_mode_example() -> None:
    result = canonicalize({"b": 1, "a": 2})
    assert result == {
        "ok": True,
        "canonical": '{"a":2,"b":1}',
        "sha256": "d3626ac30a87e6f7a6428233b3c68299976865fa5508e4267c5415c76af7a772",
        "observed_input_kind": "value",
    }


def test_readme_document_mode_example() -> None:
    result = canonicalize('{"b": 1, "a": 2}', input_kind="document")
    assert result["ok"] is True
    assert result["canonical"] == '{"a":2,"b":1}'
    assert result["sha256"] == (
        "d3626ac30a87e6f7a6428233b3c68299976865fa5508e4267c5415c76af7a772"
    )
    assert result["observed_input_kind"] == "document"


def test_readme_failure_example() -> None:
    result = canonicalize(1.0)
    assert result == {
        "ok": False,
        "canonical": None,
        "sha256": None,
        "failure": {
            "code": "UNSUPPORTED_VALUE",
            "message": "unsupported value",
        },
    }
