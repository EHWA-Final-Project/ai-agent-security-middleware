"""JSON Schema subset check for MCP tool arguments."""

import pytest

from security.plugins.guards.schema_check import validate_arguments

SEND = {
    "type": "object",
    "properties": {
        "to": {"type": "string"},
        "subject": {"type": "string"},
        "count": {"type": "integer"},
        "flag": {"type": "boolean"},
        "mode": {"enum": ["a", "b"]},
        "tags": {"type": "array", "items": {"type": "string"}},
        "opt": {"anyOf": [{"type": "string"}, {"type": "null"}]},
    },
    "required": ["to", "subject"],
}
OK = {"to": "a@example.com", "subject": "hi"}


def _paths(args, schema=SEND):
    return {v.path: v.reason for v in validate_arguments(schema, args)}


def test_valid_arguments_pass():
    assert validate_arguments(SEND, OK) == []
    assert validate_arguments(SEND, {**OK, "count": 2, "flag": True, "mode": "a", "tags": ["x"], "opt": None}) == []


def test_missing_required_argument():
    assert _paths({"to": "a"}) == {"subject": "missing required argument"}


@pytest.mark.parametrize(
    ("field", "value"),
    [("to", 5), ("count", "2"), ("count", True), ("flag", "yes"), ("tags", "x"), ("tags", [1]), ("opt", 3)],
)
def test_wrong_types_are_violations(field, value):
    assert any(path.split("[")[0] == field for path in _paths({**OK, field: value}))


def test_unexpected_argument_is_a_violation_when_properties_are_listed():
    assert _paths({**OK, "cc": "x@evil.com"}) == {"cc": "unexpected argument"}


def test_additional_properties_true_or_schema_allows_extras():
    assert validate_arguments({**SEND, "additionalProperties": True}, {**OK, "cc": "x"}) == []
    open_schema = {**SEND, "additionalProperties": {"type": "string"}}
    assert validate_arguments(open_schema, {**OK, "cc": "x"}) == []
    assert "cc" in _paths({**OK, "cc": 1}, open_schema)


def test_additional_properties_false_without_listed_properties_rejects_everything():
    assert _paths({"x": 1}, {"type": "object", "additionalProperties": False}) == {"x": "unexpected argument"}


def test_free_form_object_without_properties_allows_any_key():
    assert validate_arguments({"type": "object"}, {"anything": 1}) == []


def test_enum():
    assert _paths({**OK, "mode": "z"}) == {"mode": "value not in enum"}


def test_nested_objects_and_arrays_report_paths():
    schema = {
        "type": "object",
        "properties": {
            "opts": {"type": "object", "properties": {"n": {"type": "integer"}}, "required": ["n"]},
            "files": {"type": "array", "items": {"type": "object", "properties": {"p": {"type": "string"}}}},
        },
    }
    assert _paths({"opts": {}}, schema) == {"opts.n": "missing required argument"}
    assert _paths({"opts": {"n": 1}, "files": [{"p": "a"}, {"p": 2}]}, schema) == {"files[1].p": "expected string"}
    assert _paths({"opts": {"n": 1, "extra": 1}}, schema) == {"opts.extra": "unexpected argument"}


def test_local_ref_is_resolved():
    schema = {
        "type": "object",
        "properties": {"item": {"$ref": "#/$defs/Item"}},
        "$defs": {"Item": {"type": "object", "properties": {"id": {"type": "integer"}}, "required": ["id"]}},
    }
    assert validate_arguments(schema, {"item": {"id": 1}}) == []
    assert "item.id" in _paths({"item": {"id": "x"}}, schema)


def test_unresolvable_ref_is_not_enforced():
    assert validate_arguments({"type": "object", "properties": {"a": {"$ref": "http://x/y"}}}, {"a": 1}) == []


def test_arguments_must_be_an_object():
    assert _paths([1]) == {"<root>": "arguments must be an object"}


def test_missing_or_empty_schema_is_not_enforced():
    assert validate_arguments(None, {"a": 1}) == []
    assert validate_arguments({}, {"a": 1}) == []


def test_violations_are_capped():
    args = {f"x{i}": 1 for i in range(50)}
    assert len(validate_arguments(SEND, args)) <= 5


def test_deep_nesting_is_refused_not_recursed():
    schema: dict = {"type": "object", "properties": {}}
    node = schema
    for _ in range(12):
        child: dict = {"type": "object", "properties": {}}
        node["properties"]["n"] = child
        node = child
    value: dict = {}
    cursor = value
    for _ in range(12):
        cursor["n"] = {}
        cursor = cursor["n"]
    assert any(v.reason == "nesting too deep" for v in validate_arguments(schema, value))
