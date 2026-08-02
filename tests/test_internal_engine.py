"""Internal promoted envelope engine coverage (_canonicalize_request)."""

from __future__ import annotations

import math

from stablejson import (
    FAILURE_MESSAGES,
    INVALID_REQUEST,
    MALFORMED_JSON,
    UNSUPPORTED_VALUE,
)
from stablejson.canonicalize import SCHEMA_VERSION, _canonicalize_request

SCHEMA = SCHEMA_VERSION


def _req(*, content, input_kind: str = "value", **extra):
    body = {
        "schema_version": SCHEMA,
        "input_kind": input_kind,
        "content": content,
    }
    body.update(extra)
    return body


def _assert_success(result, *, canonical: str, sha256: str, kind: str) -> None:
    assert result == {
        "ok": True,
        "canonical": canonical,
        "sha256": sha256,
        "observed_input_kind": kind,
    }


def _assert_failure(result, code: str) -> None:
    assert result == {
        "ok": False,
        "canonical": None,
        "sha256": None,
        "failure": {"code": code, "message": FAILURE_MESSAGES[code]},
    }


def test_key_order_equal() -> None:
    a = _canonicalize_request(_req(content={"a": 2, "b": 1}))
    b = _canonicalize_request(_req(content={"b": 1, "a": 2}))
    assert a["canonical"] == b["canonical"] == '{"a":2,"b":1}'
    assert (
        a["sha256"]
        == b["sha256"]
        == "d3626ac30a87e6f7a6428233b3c68299976865fa5508e4267c5415c76af7a772"
    )


def test_array_order_unequal() -> None:
    a = _canonicalize_request(_req(content=[1, 2, 3]))
    b = _canonicalize_request(_req(content=[3, 2, 1]))
    assert a["sha256"] == (
        "a615eeaee21de5179de080de8c3052c8da901138406ba71c38c032845f7d54f4"
    )
    assert b["sha256"] == (
        "30c8681f9b840aceee56b737f3b126ae67ec4eb71d2881db831f86014fba016d"
    )
    assert a["sha256"] != b["sha256"]


def test_nested_sorted() -> None:
    result = _canonicalize_request(_req(content={"y": True, "z": [{"a": 2, "b": 1}]}))
    _assert_success(
        result,
        canonical='{"y":true,"z":[{"a":2,"b":1}]}',
        sha256="3da606065c93c4b0d3c5d6c53056bae9a95c771fa6ef49119dfe0df4df9e3c4e",
        kind="value",
    )


def test_bool_true() -> None:
    _assert_success(
        _canonicalize_request(_req(content=True)),
        canonical="true",
        sha256="b5bea41b6c623f7c09f1bf24dcae58ebab3c0cdd90ad966bc43a45b44867e12b",
        kind="value",
    )


def test_bool_false() -> None:
    _assert_success(
        _canonicalize_request(_req(content=False)),
        canonical="false",
        sha256="fcbcf165908dd18a9e49f7ff27810176db8e9f63b4352213741664245224f8aa",
        kind="value",
    )


def test_null() -> None:
    _assert_success(
        _canonicalize_request(_req(content=None)),
        canonical="null",
        sha256="74234e98afe7498fb5daf1f36ac2d78acc339464f950703b8c019892f982b90b",
        kind="value",
    )


def test_unicode_cafe() -> None:
    _assert_success(
        _canonicalize_request(_req(content="café")),
        canonical='"café"',
        sha256="28380feb8724d669bc8d4cf5b5a5bb1adbdc61b81ebd06f3fabc567b4f3b0fc5",
        kind="value",
    )


def test_empty_object() -> None:
    _assert_success(
        _canonicalize_request(_req(content={})),
        canonical="{}",
        sha256="44136fa355b3678a1146ad16f7e8649e94fb4fc21fe77e8310c060f61caaff8a",
        kind="value",
    )


def test_empty_array() -> None:
    _assert_success(
        _canonicalize_request(_req(content=[])),
        canonical="[]",
        sha256="4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945",
        kind="value",
    )


def test_int_one() -> None:
    _assert_success(
        _canonicalize_request(_req(content=1)),
        canonical="1",
        sha256="6b86b273ff34fce19d6b804eff5a3f5747ada4eaa22f1d49c01e52ddb7875b4b",
        kind="value",
    )


def test_document_key_order() -> None:
    result = _canonicalize_request(
        _req(content='{"b": 1, "a": 2}', input_kind="document")
    )
    _assert_success(
        result,
        canonical='{"a":2,"b":1}',
        sha256="d3626ac30a87e6f7a6428233b3c68299976865fa5508e4267c5415c76af7a772",
        kind="document",
    )


def test_repeatable() -> None:
    payload = {"y": True, "z": [{"a": 2, "b": 1}]}
    a = _canonicalize_request(_req(content=payload))
    b = _canonicalize_request(_req(content=payload))
    assert a == b
    assert a["canonical"] == '{"y":true,"z":[{"a":2,"b":1}]}'
    assert a["sha256"] == (
        "3da606065c93c4b0d3c5d6c53056bae9a95c771fa6ef49119dfe0df4df9e3c4e"
    )


def test_finite_float_rejected() -> None:
    _assert_failure(_canonicalize_request(_req(content=1.0)), UNSUPPORTED_VALUE)


def test_nested_float_rejected() -> None:
    _assert_failure(
        _canonicalize_request(_req(content={"a": [1.0]})), UNSUPPORTED_VALUE
    )


def test_nan_rejected() -> None:
    _assert_failure(
        _canonicalize_request(_req(content=float("nan"))), UNSUPPORTED_VALUE
    )


def test_inf_rejected() -> None:
    _assert_failure(
        _canonicalize_request(_req(content=float("inf"))), UNSUPPORTED_VALUE
    )
    assert math.isinf(float("inf"))


def test_document_nan_rejected() -> None:
    _assert_failure(
        _canonicalize_request(_req(content='{"x": NaN}', input_kind="document")),
        MALFORMED_JSON,
    )


def test_document_inf_rejected() -> None:
    _assert_failure(
        _canonicalize_request(_req(content='{"x": Infinity}', input_kind="document")),
        MALFORMED_JSON,
    )


def test_non_string_key_rejected() -> None:
    _assert_failure(
        _canonicalize_request(_req(content={1: "value"})), UNSUPPORTED_VALUE
    )


def test_unknown_request_field_rejected() -> None:
    _assert_failure(
        _canonicalize_request(_req(content={"a": 1}, extra=True)),
        INVALID_REQUEST,
    )


def test_bad_document() -> None:
    _assert_failure(
        _canonicalize_request(_req(content="{not json", input_kind="document")),
        MALFORMED_JSON,
    )


def test_bad_schema_version() -> None:
    _assert_failure(
        _canonicalize_request(
            {
                "schema_version": "wrong",
                "input_kind": "value",
                "content": {"a": 1},
            }
        ),
        INVALID_REQUEST,
    )


def test_bytes_rejected() -> None:
    _assert_failure(_canonicalize_request(_req(content=b"x")), UNSUPPORTED_VALUE)


def test_locked_failure_messages() -> None:
    assert FAILURE_MESSAGES == {
        INVALID_REQUEST: "invalid canonicalize request",
        MALFORMED_JSON: "malformed JSON document",
        UNSUPPORTED_VALUE: "unsupported value",
    }


def test_max_depth_128_ok_129_rejected() -> None:
    node: object = 1
    for _ in range(127):
        node = [node]
    ok = _canonicalize_request(_req(content=node))
    assert ok["ok"] is True

    too_deep: object = 1
    for _ in range(128):
        too_deep = [too_deep]
    _assert_failure(
        _canonicalize_request(_req(content=too_deep)), UNSUPPORTED_VALUE
    )


def test_internal_provenance_constants() -> None:
    from stablejson.canonicalize import (
        _CAPABILITY_ID,
        _CAPABILITY_VERSION,
        _PRODUCT_FAMILY,
    )

    assert _PRODUCT_FAMILY == "Scorby"
    assert _CAPABILITY_ID == "scorby-canonicalize"
    assert _CAPABILITY_VERSION == "0.1.0"
    assert SCHEMA_VERSION == "scorby.canonicalize.request.v0.1"
