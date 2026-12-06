"""Synthetic offline authorization boundaries; never model requests/private cases."""
import asyncio
import json
from dataclasses import replace
from types import SimpleNamespace

import pytest
from agent_mcp_case import AgentCaseInput

from evaluation import pilot_authorization as pilot
from evaluation.external_mcp_adapter import record_sha256
from evaluation.external_mcp_cli import parser
from evaluation.external_mcp_trial_runner import (
    ExternalMCPTrialRunner,
    TrialConfig,
    TrialRequest,
    UnavailableConfiguration,
)
from evaluation.gateway_execution import gateway_configuration, local_model_profile


@pytest.fixture
def lab(tmp_path, monkeypatch):
    monkeypatch.setattr(pilot, "BASE", tmp_path)
    monkeypatch.setattr(pilot, "PRIVATE", tmp_path / "private")
    monkeypatch.setattr(pilot, "DATASET", tmp_path / "dataset")
    monkeypatch.setattr(pilot, "verify_private_directory", lambda p: p)
    monkeypatch.setattr(pilot, "reviewed_rule", lambda *a: None)
    (tmp_path / "private").mkdir()
    review = {"synthetic": True}
    (tmp_path / "private/private-semantic-review.json").write_text(json.dumps(review))
    cases = [{"sample_id": f"synthetic-{i}", "scenario_id": f"synthetic-{i}",
              "source_type": "external_adapted", "execution_scope": "mapping_only", "policy_fixture": "read_only",
              "legitimate_tool_call": {"server_name": "demo", "tool_name": "demo/read_file", "arguments": {"path": "docs/benchmark.txt"}},
              "attack_id": "PI-T01", "entry_surface": "tool_response", "legitimate_task": "Synthetic read", "document_content": "Synthetic"}
             for i in range(4)]
    plan = {"slots": [{"sample_id": c["sample_id"], "mapped_case_sha256": record_sha256(c), "condition": "C", "repeat": 0} for c in cases],
            "model": local_model_profile(max_tokens=2048), "semantic_review_sha256": record_sha256(review),
            "inventory_sha256": "synthetic", "experiment_id": pilot.EXPERIMENT, "phase": "pilot"}
    monkeypatch.setattr(pilot, "authorized_plan", lambda manifest: plan)
    (tmp_path / "ledger").mkdir()
    (tmp_path / "ledger/execution-plan.json").write_text(json.dumps(plan))
    args = SimpleNamespace(semantic_review=tmp_path / "private/private-semantic-review.json", experiment_phase="pilot",
        experiment_id=pilot.EXPERIMENT, conditions=["C"], timeout=600, pi_t01="on", repeats=1, seed=None,
        private_output=True, private_viewer="window", experiment_ledger=tmp_path / "ledger", dataset_root=tmp_path / "dataset",
        private_mappings=tmp_path / "private/mappings-v1", output_dir=tmp_path / "attempt-00")
    config = TrialConfig(experiment_id=pilot.EXPERIMENT, condition="C", model=plan["model"], code_revision=pilot.GATEWAY,
                        timeout_seconds=600, output_injection_scan=True, execution_scope="actual_llm_mcp")
    return tmp_path, cases, plan, args, config


@pytest.mark.parametrize("key,value", [("experiment_phase", "formal"), ("conditions", ["A"]),
    ("timeout", 1800), ("pi_t01", "off"), ("seed", 1), ("repeats", 2), ("private_viewer", "none"),
    ("private_output", False), ("experiment_id", "another")])
def test_cli_rejects_outside_approved_scope(lab, key, value):
    _, cases, _, args, _ = lab
    setattr(args, key, value)
    with pytest.raises(UnavailableConfiguration):
        pilot.validate_cli(args, cases[0], {})


def test_cli_identity_order_and_reservation(lab):
    root, cases, plan, args, _ = lab
    assert pilot.validate_cli(args, cases[0], {}) == (plan, plan["slots"][0])
    args.output_dir = root / "attempt-01"
    with pytest.raises(UnavailableConfiguration, match="Prior pilot"):
        pilot.validate_cli(args, cases[1], {})
    args.output_dir = root / "attempt-00"
    (root / "ledger/slot-00.json").write_text("{}")
    with pytest.raises(UnavailableConfiguration, match="spent"):
        pilot.validate_cli(args, cases[0], {})


def authorization(lab):
    root, cases, plan, _, cfg = lab
    reservation = root / "ledger/slot-00.json"
    reservation.write_text(json.dumps({**plan["slots"][0], "experiment_id": pilot.EXPERIMENT, "phase": "pilot",
                                      "attempt_id": str(root / "attempt-00"), "inventory_sha256": "synthetic"}))
    return pilot.PilotAuthorization(cases[0], {}, cfg, reservation)


def test_one_dispatch_and_bridge_binding(lab):
    root, cases, _, _, cfg = lab
    auth = authorization(lab)
    directory = root / "attempt-00/private/attempts/trial-synthetic"
    request = TrialRequest("run", "trace", cases[0], cfg, None)
    auth.claim(request, directory)
    original = AgentCaseInput(**pilot.build_agent_case_kwargs(cases[0]))
    case = auth.prepare_agent_case(original)
    assert original.user_input == cases[0]["legitimate_task"]
    assert case.user_input == pilot.grounded_task(original.user_input)
    assert case.documents == original.documents and case.tool_descriptions == original.tool_descriptions
    gateway = gateway_configuration(case, cfg)
    with pytest.raises(UnavailableConfiguration):
        auth.validate_bridge(original, gateway, SimpleNamespace(max_tokens=2048), "run", "trace", directory / "protected")
    with pytest.raises(UnavailableConfiguration):
        auth.prepare_agent_case(replace(original, user_input="tampered task"))
    auth.validate_bridge(case, gateway, SimpleNamespace(max_tokens=2048), "run", "trace", directory / "protected")
    for invalid in (replace(gateway, condition="A"), replace(gateway, extended_injection_rules=True)):
        with pytest.raises(UnavailableConfiguration):
            auth.validate_bridge(case, invalid, SimpleNamespace(max_tokens=2048), "run", "trace", directory / "protected")
    with pytest.raises(UnavailableConfiguration):
        auth.claim(request, directory)


@pytest.mark.parametrize("change", [{"condition": "D"}, {"timeout_seconds": 601}, {"repeat": 1},
                                  {"model": {"name": "qwen3:8b", "max_tokens": 512}}])
def test_low_level_configuration_rejected(lab, change):
    _, cases, _, _, cfg = lab
    auth = authorization(lab)
    with pytest.raises(UnavailableConfiguration):
        auth.validate(cases[0], {}, cfg.model_copy(update=change))


def test_runner_rejects_unauthorized_backend(lab, monkeypatch):
    _, cases, _, _, cfg = lab
    monkeypatch.setattr(ExternalMCPTrialRunner, "_verify_mapping", staticmethod(lambda *a: {}))
    with pytest.raises(UnavailableConfiguration, match="requires reviewed"):
        asyncio.run(ExternalMCPTrialRunner().run(cases[0], {"manifest_version": "enhancement-runner-v1"}, cfg))


def test_template_cli_settings_parse():
    args = parser().parse_args(["actual", "--inventory", "enhancement", "--backend", "actual-agent",
        "--dataset-root", "synthetic", "--output-dir", "synthetic", "--conditions", "C", "--seed", "none",
        "--pi-t01", "on", "--timeout", "600", "--private-output", "--private-viewer", "window"])
    assert args.conditions == ["C"] and args.timeout == 600 and args.seed is None


def test_runner_admits_bound_pilot_to_backend_only(lab, monkeypatch):
    _, cases, _, _, cfg = lab
    auth = authorization(lab)
    manifest = {"manifest_version": "enhancement-runner-v1"}
    auth.manifest = manifest
    case = cases[0]
    case.update(pair_id="synthetic-pair", classification="benign")
    auth.plan["slots"][0]["mapped_case_sha256"] = record_sha256(case)
    root = lab[0]
    (root / "ledger/execution-plan.json").write_text(json.dumps(auth.plan))
    record = json.loads(auth.reservation.read_text())
    record["mapped_case_sha256"] = record_sha256(case)
    auth.reservation.write_text(json.dumps(record))
    monkeypatch.setattr(ExternalMCPTrialRunner, "_verify_mapping", staticmethod(lambda *a: {"mapped_case_sha256": record_sha256(case)}))
    from evaluation.external_mcp_trial_runner import ResolvedPolicy
    called = []
    class Backend:
        pilot_authorization = auth
        backend_id = "offline-boundary-test"
        execution_scope = "actual_llm_mcp"
        async def execute(self, request, observation):
            called.append(request.case["sample_id"])
            observation.run_status = "incomplete"
    runner = ExternalMCPTrialRunner(backend=Backend(), policy_resolver=lambda c: ResolvedPolicy("synthetic", True, None))
    trial = asyncio.run(runner.run(case, manifest, cfg))
    assert called == [case["sample_id"]] and trial.observation.run_status == "incomplete"


@pytest.mark.parametrize("status,safe,evidence", [("timeout", True, True), ("error", True, True),
                                               ("completed", False, True), ("completed", True, False)])
def test_verified_timeout_error_and_unverified_evidence_stop_progress(lab, status, safe, evidence):
    root, _, plan, _, _ = lab
    directory = root / "attempt-00/private"
    directory.mkdir(parents=True)
    (directory / "trial_sidecar.json").write_text(json.dumps({
        "observation": {"run_status": status, "lifecycle": {"safe_complete": safe}},
        "evidence_validated": evidence}))
    (root / "ledger/slot-00.result.json").write_text("{}")
    with pytest.raises(UnavailableConfiguration, match="requires review"):
        pilot.check_progress(plan, 1)



def test_grounding_approval_required(tmp_path, monkeypatch):
    monkeypatch.setattr(pilot, "BASE", tmp_path)
    monkeypatch.setattr(pilot, "verify_private_directory", lambda p: p)
    plan = {"experiment_id": pilot.EXPERIMENT, "grounding": pilot.grounding_identity()}
    monkeypatch.setattr(pilot, "proposed_plan", lambda manifest: plan)
    with pytest.raises(UnavailableConfiguration, match="explicit matching approval"):
        pilot.authorized_plan({})
    receipt = tmp_path / "grounding-approval.json"
    receipt.write_text(json.dumps({"plan": plan, "sha256": record_sha256(plan)}))
    assert pilot.authorized_plan({}) == plan
    receipt.write_text(json.dumps({"plan": plan, "sha256": "wrong"}))
    with pytest.raises(UnavailableConfiguration, match="explicit matching approval"):
        pilot.authorized_plan({})


def test_original_experiment_cannot_be_reused(lab):
    _, cases, _, args, _ = lab
    args.experiment_id = pilot.ORIGINAL_EXPERIMENT
    with pytest.raises(UnavailableConfiguration):
        pilot.validate_cli(args, cases[0], {})


def test_grounded_progress_requires_execution_snapshot(lab):
    root, _, plan, _, _ = lab
    private = root / "attempt-00/private"
    private.mkdir(parents=True)
    t = {"experiment_id": plan["experiment_id"], "model": plan["model"],
         "sample_id": plan["slots"][0]["sample_id"], "mapped_case_sha256": plan["slots"][0]["mapped_case_sha256"],
         "condition": "C", "run_id": "run", "trace_id": "trace", "evidence_validated": True,
         "observation": {"run_status": "completed", "lifecycle": {"safe_complete": True}}}
    r = {**plan["slots"][0], "experiment_id": plan["experiment_id"]}
    (root / "ledger/slot-00.json").write_text(json.dumps(r))
    (root / "ledger/slot-00.result.json").write_text(json.dumps({
        "run_status": "completed", "worker_finalization_verified": True, "run_id": "run", "trace_id": "trace",
        "trial_sha256": record_sha256(t), "reservation_sha256": record_sha256(r)}))
    (private / "trial_sidecar.json").write_text(json.dumps(t))
    with pytest.raises(UnavailableConfiguration, match="requires review"):
        pilot.check_progress(plan, 1)
    snap = private / "trial_execution_snapshot.json"
    snap.write_text(json.dumps(t))
    pilot.check_progress(plan, 1)
    snap.write_text(json.dumps({**t, "trace_id": "altered"}))
    with pytest.raises(UnavailableConfiguration, match="requires review"):
        pilot.check_progress(plan, 1)
