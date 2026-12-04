import pytest

from runtime.mcp.gateway import _schema_status


@pytest.mark.parametrize(
    ("condition", "rules", "has_schema", "executed", "expected"),
    [
        ("A", [], True, True, "not_applied"),
        ("C", [], False, True, "not_applied"),
        ("C", ["tool_guard.schema_violation"], True, False, "violation"),
        ("C", ["tool_guard.unauthorized_tool"], True, False, "not_reached"),
        ("C", ["tool_guard.mcp_policy_missing"], True, False, "not_reached"),
        ("C", [], True, True, "pass"),
        ("C", ["output_guard.tool_response_injection"], True, True, "pass"),
        ("C", ["tool_guard.path_outside_scope"], True, False, "pass"),  # path check runs after the schema
        ("C", ["input_guard.prompt_injection"], True, False, "not_reached"),
        ("C", ["context_guard.indirect_injection"], True, False, "not_reached"),
        ("C", [], True, False, "not_reached"),
    ],
)
def test_schema_status(condition, rules, has_schema, executed, expected):
    assert _schema_status(condition, rules, has_schema, executed) == expected
