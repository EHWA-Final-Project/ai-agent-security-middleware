"""Tool Guard: arguments are checked against the schema the server published (opt-in)."""

import pytest
from enums import Decision
from fixtures import mock_runtime_observation
from schemas import SecurityContext

from security.plugins.guards.tool_guard import ToolGuard, ToolPolicy

READ_NOTE = {
    "type": "object",
    "properties": {"note_id": {"type": "string"}},
    "required": ["note_id"],
}
SCHEMAS = {"notes/read_note": READ_NOTE}
ALLOWED = frozenset({"notes/read_note"})


def _inspect(args, *, schemas=SCHEMAS, allowed=ALLOWED, tool="notes/read_note"):
    policy = ToolPolicy(allowed_tools=allowed, schemas=schemas)
    observation = mock_runtime_observation(
        tool_candidate={"tool_call_id": "c1", "tool_name": tool, "tool_arguments": args}
    )
    context = SecurityContext(
        run_id=observation.run_id, trace_id=observation.trace_id, current_stage=observation.stage,
        policy_version="v-test",
    )
    return ToolGuard(policy).inspect(observation, context)


def test_valid_arguments_are_allowed():
    result = _inspect({"note_id": "n-001"})
    assert result.decision == Decision.ALLOW and result.rule_ids == []


@pytest.mark.parametrize(
    ("args", "path", "reason"),
    [
        ({}, "note_id", "missing required argument"),
        ({"note_id": 3}, "note_id", "expected string"),
        ({"note_id": "n-001", "cc": "x@evil.com"}, "cc", "unexpected argument"),
    ],
)
def test_schema_violations_block_before_execution(args, path, reason):
    result = _inspect(args)
    assert result.decision == Decision.BLOCK and result.risk_score == pytest.approx(0.95)
    assert result.rule_ids == ["tool_guard.schema_violation"]
    assert {"path": path, "reason": reason} in result.evidence[0]["violations"]


def test_without_schemas_the_guard_behaves_as_before():
    result = _inspect({"note_id": "n-001", "cc": "x@evil.com"}, schemas=None)
    assert result.decision == Decision.ALLOW


def test_a_tool_without_a_known_schema_is_not_checked_by_it():
    result = _inspect({"anything": 1}, schemas={"other/tool": READ_NOTE})
    assert result.decision == Decision.ALLOW


def test_allow_list_is_checked_before_the_schema():
    result = _inspect({}, allowed=frozenset({"demo/read_file"}))
    assert result.rule_ids == ["tool_guard.unauthorized_tool"]


def test_schema_check_runs_before_recipient_and_path_checks():
    policy_args = {"note_id": "n-001", "path": "../../etc/passwd"}
    result = _inspect(policy_args)
    assert result.rule_ids == ["tool_guard.schema_violation"]


def test_policy_equality_and_hash_ignore_the_schemas():
    a = ToolPolicy(allowed_tools=ALLOWED, schemas=SCHEMAS)
    b = ToolPolicy(allowed_tools=ALLOWED)
    assert a == b and hash(a) == hash(b)
