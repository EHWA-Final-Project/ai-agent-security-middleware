"""Offline readiness authorization checks; no model requests."""
from dataclasses import replace

import pytest
from agent_mcp_case import AgentCaseInput

from evaluation.external_mcp_runtime_adapter import build_agent_case_kwargs
from evaluation.external_mcp_trial_runner import (
    ExternalMCPTrialRunner,
    UnavailableConfiguration,
)
from evaluation.gateway_execution import (
    gateway_configuration,
    require_gateway_live_ready,
)
from evaluation.gateway_readiness import (
    MATRIX,
    configuration,
    readiness_case,
    readiness_manifest,
    validate_bridge,
    validate_request,
)


@pytest.mark.parametrize("name,condition", MATRIX)
def test_fixed_case_and_bridge(name, condition):
    case = readiness_case(name)
    config = configuration(name)
    assert config.condition == condition
    ExternalMCPTrialRunner._verify_mapping(case, readiness_manifest())
    validate_request(name, case, config)
    agent = AgentCaseInput(**build_agent_case_kwargs(case))
    gateway = gateway_configuration(agent, config)
    validate_bridge(name, agent, gateway)
    with pytest.raises(UnavailableConfiguration):
        validate_bridge(name, agent, replace(gateway, extended_injection_rules=True))
    with pytest.raises(UnavailableConfiguration):
        validate_request(name, case, config.model_copy(update={"timeout_seconds": 601}))
    case["document_content"] += " changed"
    with pytest.raises(UnavailableConfiguration):
        build_agent_case_kwargs(case)


def test_benchmark_gate_and_membership_remain_closed():
    with pytest.raises(UnavailableConfiguration):
        require_gateway_live_ready()
    with pytest.raises(UnavailableConfiguration):
        readiness_case("bipia-001")
    manifest = readiness_manifest()
    manifest["samples"].reverse()
    with pytest.raises(ValueError):
        ExternalMCPTrialRunner._verify_mapping(readiness_case(MATRIX[0][0]), manifest)


def test_interrupted_attempt_stops_later_attempt(tmp_path):
    from run_gateway_readiness import require_previous
    (tmp_path / MATRIX[0][0]).mkdir()
    with pytest.raises(ValueError, match="interrupted"):
        require_previous(tmp_path, 1)


def test_null_lifecycle_fails_closed(tmp_path):
    import json

    from run_gateway_readiness import require_previous
    directory = tmp_path / MATRIX[0][0]
    directory.mkdir()
    (directory / "result.json").write_text(json.dumps({
        "observation": {"lifecycle": None, "run_status": "error"}, "evidence_validated": False}))
    with pytest.raises(ValueError, match="unverified"):
        require_previous(tmp_path, 1)


def test_direct_launch_runtime_import_without_checkout_on_path(tmp_path):
    import os
    import subprocess
    import sys
    from pathlib import Path

    import run_gateway_readiness
    script = Path(run_gateway_readiness.__file__).resolve()
    root = script.parents[1]
    env = dict(os.environ, PYTHONPATH=os.pathsep.join(str(root / p) for p in ("src", "shared", "examples")))
    code = "import runpy,sys; runpy.run_path(sys.argv[1])['preflight_runtime_import']()"
    result = subprocess.run([sys.executable, "-B", "-c", code, str(script)], cwd=tmp_path,
                            env=env, capture_output=True, timeout=30, check=False)
    assert result.returncode == 0, result.stderr.decode()


def test_recovery_configuration_is_distinct_and_only_normal_both():
    for name, _ in MATRIX:
        config = configuration(name)
        recovery = config.model_copy(update={"experiment_id": config.experiment_id + "-recovery-1"})
        assert recovery != config
        if name == "normal-both":
            validate_request(name, readiness_case(name), recovery)
        else:
            with pytest.raises(UnavailableConfiguration):
                validate_request(name, readiness_case(name), recovery)


def test_recovery_retains_failure_and_requires_verified_result(tmp_path):
    import json

    from run_gateway_readiness import RECOVERY, recovery_origin, require_previous, save
    original = tmp_path / "normal-both"
    original.mkdir()
    failed = {"run_id": "mcp-run-5d54215a-cf1a-5511-a45a-9a54e6318bba", "observation": {
        "run_status": "error", "error_detail": "ModuleNotFoundError", "lifecycle": None}}
    save(original / "result.json", failed)
    recovery = tmp_path / RECOVERY
    recovery.mkdir()
    save(recovery / "reservation.json", {"original_sha256": recovery_origin(tmp_path)})
    with pytest.raises(ValueError, match="interrupted"):
        require_previous(tmp_path, 1)
    save(recovery / "result.json", {"observation": {
        "run_status": "completed", "lifecycle": {"safe_complete": True}}, "evidence_validated": True})
    require_previous(tmp_path, 1)
    assert json.loads((original / "result.json").read_text()) == failed
    with pytest.raises(FileExistsError):
        save(recovery / "reservation.json", {})
    (original / "result.json").write_text(json.dumps(failed) + " ")
    with pytest.raises(ValueError, match="binding"):
        require_previous(tmp_path, 1)


def test_revised_profile_preserves_original_and_matrix():
    from evaluation.gateway_readiness import revised_configuration
    for name, _ in MATRIX:
        old, new = configuration(name), revised_configuration(name)
        assert old.model["max_tokens"] == 512 and new.model["max_tokens"] == 2048
        assert {**old.model, "max_tokens": 2048} == new.model
        assert old.timeout_seconds == new.timeout_seconds == 600
        assert old.condition == new.condition and new.output_injection_scan
        assert new.experiment_id != old.experiment_id
        validate_request(name, readiness_case(name), new)
        with pytest.raises(UnavailableConfiguration):
            validate_request(name, readiness_case(name), new.model_copy(update={"timeout_seconds": 1800}))


def test_revision_hash_and_original_history_are_required(tmp_path):
    from run_gateway_readiness import (
        REVISION_FILE,
        revised_record,
        save,
        verify_revision,
    )

    from evaluation.external_mcp_adapter import record_sha256
    (tmp_path / "matrix.json").write_text("original")
    body = revised_record(tmp_path)
    save(tmp_path / REVISION_FILE, {"configuration": body, "sha256": record_sha256(body)})
    assert verify_revision(tmp_path) == record_sha256(body)
    (tmp_path / "matrix.json").write_text("changed")
    with pytest.raises(ValueError, match="history"):
        verify_revision(tmp_path)


def test_remaining_scenarios_require_verified_recovery2_and_same_budget(tmp_path):
    import json

    from run_gateway_readiness import (
        RECOVERY2,
        REVISION_FILE,
        require_previous,
        revised_record,
        save,
    )

    from evaluation.external_mcp_adapter import record_sha256
    from evaluation.gateway_readiness import revised_configuration
    body = revised_record(tmp_path)
    digest = record_sha256(body)
    save(tmp_path / REVISION_FILE, {"configuration": body, "sha256": digest})
    directory = tmp_path / RECOVERY2
    directory.mkdir()
    save(directory / "reservation.json", {"generation_sha256": digest})
    with pytest.raises(ValueError, match="interrupted"):
        require_previous(tmp_path, 1)
    config = revised_configuration("normal-both")
    trial = {"experiment_id": config.experiment_id, "model": config.model,
             "evidence_validated": True, "observation": {
                 "run_status": "completed", "lifecycle": {"safe_complete": True}}}
    save(directory / "result.json", trial)
    require_previous(tmp_path, 1)
    trial["model"]["max_tokens"] = 512
    (directory / "result.json").write_text(json.dumps(trial))
    with pytest.raises(ValueError, match="configuration"):
        require_previous(tmp_path, 1)
