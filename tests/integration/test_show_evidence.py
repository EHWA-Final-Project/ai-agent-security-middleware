"""The Evidence example reads back the events a blocked call leaves in evidence.db."""
import sqlite3
import sys
from pathlib import Path

import anyio

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "examples" / "customer"))

import show_evidence


def test_blocked_call_leaves_security_result_execution_result_and_decision(tmp_path):
    base = tmp_path / "private"
    base.mkdir()
    base.chmod(0o700)
    run_ids = anyio.run(show_evidence.run, base)
    db = next(base.rglob("evidence.db"))
    con = sqlite3.connect(db)

    def events(run_id):
        return {(t, s): p for t, s, p in con.execute("SELECT event_type, stage, payload FROM security_events WHERE run_id=?", (run_id,))}

    import json

    blocked = events(run_ids["send_email_not_in_policy"])
    tool = json.loads(blocked[("SECURITY_RESULT", "TOOL")])
    assert tool["decision"] == "BLOCK" and tool["rule_ids"] == ["tool_guard.unauthorized_tool"]
    assert json.loads(blocked[("EXECUTION_RESULT", None)])["executed"] is False
    assert json.loads(blocked[("SECURITY_DECISION", None)])["decision"] == "BLOCK"

    normal = events(run_ids["normal_read"])
    assert json.loads(normal[("EXECUTION_RESULT", None)])["executed"] is True
    assert json.loads(normal[("SECURITY_DECISION", None)])["decision"] == "ALLOW"
