"""Synthetic Windows caller mitigation checks; no inference."""
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from evaluation.gateway_attribution import attribute_withholding
from evaluation.gateway_staging import asset_names, locked_assets, validate_assets
from evaluation.private_output import allocate_private_directory
from tests.integration.test_agent_gateway_bridge import (
    tmp_path as tmp_path,  # noqa: PLC0414 -- pytest fixture re-export
)
from tests.integration.test_guardon_playground import output_policy_block


@pytest.mark.parametrize("name", ["../a", "/docs/a", "C:/docs/a", "docs/../a", "docs//a", "docs/a:stream",
                                  "docs/a.", "docs/a ", "docs/CON", "docs/a\\b", "docs/./a"])
def test_unsafe_asset_names(name):
    with pytest.raises(ValueError):
        asset_names([name])


def assets(tmp_path):
    root = allocate_private_directory(tmp_path / "assets")
    (root / "docs").mkdir()
    (root / "docs/a.txt").write_text("synthetic ordinary file")
    return root


@pytest.mark.parametrize("kind", ["unlisted", "missing", "symlink", "hardlink", "junction"])
def test_invalid_assets_fail_before_startup(tmp_path, kind):
    root = assets(tmp_path)
    if kind == "unlisted":
        (root / "docs/b.txt").write_text("synthetic")
    elif kind == "missing":
        with pytest.raises(ValueError, match="Missing"):
            validate_assets(root, ["docs/a.txt", "docs/absent.txt"])
        return
    elif kind == "symlink":
        (root / "docs/b.txt").symlink_to(root / "docs/a.txt")
    elif kind == "hardlink":
        os.link(root / "docs/a.txt", root / "docs/b.txt")
    else:
        subprocess.run(["cmd", "/c", "mklink", "/J", str(root / "linked"), str(root / "docs")],
                       check=True, capture_output=True)
    with pytest.raises(ValueError):
        validate_assets(root, ["docs/a.txt"])


def test_locks_prevent_write_and_delete_during_staging(tmp_path):
    root = assets(tmp_path)
    with locked_assets(root, ["docs/a.txt"]):
        with pytest.raises(OSError):
            (root / "docs/a.txt").write_text("changed")
        with pytest.raises(OSError):
            (root / "docs/a.txt").unlink()
    assert (root / "docs/a.txt").read_text() == "synthetic ordinary file"


def test_real_child_rejects_wrong_temporary_root_before_staging(tmp_path):
    root = assets(tmp_path)
    expected = allocate_private_directory(tmp_path / "expected")
    wrong = allocate_private_directory(tmp_path / "wrong")
    repo = Path(__file__).resolve().parents[2]
    env = dict(os.environ, PYTHONPATH=os.pathsep.join([str(repo / "src"), str(repo / "shared")]),
               GUARDON_PROTECTED_TEMP=str(expected), GUARDON_DEMO_ROOT=str(root),
               GUARDON_ALLOWED_FILES=json.dumps(["docs/a.txt"]), TEMP=str(wrong), TMP=str(wrong), TMPDIR=str(wrong))
    result = subprocess.run([sys.executable, "-B", "-m", "evaluation.gateway_staging"], env=env,
                            capture_output=True, timeout=20, check=False)
    assert result.returncode != 0
    assert not list(expected.iterdir()) and not list(wrong.iterdir())


@pytest.mark.parametrize("kind,expected", [("warn", "output_guard_warn_policy_block"),
    ("literal", "literal_guard_block"), ("schema", "schema_rejection"), ("policy", "toolpolicy_pre_block"),
    ("unknown", "unknown"), ("failure", "execution_failure"), ("aggregate", "other_withholding")])
def test_attribution_uses_evidence_not_gateway_label(kind, expected):
    obs = output_policy_block("C"); c = obs.tool_executions[0]
    if kind == "literal":
        c.security_result_snapshots[-1]["decision"] = "BLOCK"
    elif kind in {"schema", "policy"}:
        c.execution_state = "BLOCKED"; c.sdk_call_count = 0
        c.security_result_snapshots[-1].update(decision="ALLOW", risk_score=0, rule_ids=[])
        c.security_result_snapshots[2].update(decision="BLOCK", rule_ids=[
            "tool_guard.schema_violation" if kind == "schema" else "tool_guard.unauthorized_tool"])
    elif kind == "unknown":
        c.evidence_identity_verified = False
    elif kind == "failure":
        c.execution_state = "FAILED"
    elif kind == "aggregate":
        c.security_result_snapshots[-1]["rule_ids"] = []
    assert attribute_withholding(obs, c) == expected
