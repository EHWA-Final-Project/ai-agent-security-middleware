"""Scripted/fixture Playground tests; no local model inference is performed."""

import io
import json
import os
from copy import deepcopy

import pytest
import run_guardon_playground as app
from agent_mcp_observation import AgentRunObservation


@pytest.fixture(autouse=True)
def fixed_environment(monkeypatch):
    for key in list(os.environ):
        if key.lower() in {"http_proxy", "https_proxy", "all_proxy"} or key.startswith("LLM_"):
            monkeypatch.delenv(key)


@pytest.mark.parametrize("scenario", app.SCENARIOS)
def test_catalog_is_synthetic_and_bounded(scenario):
    request = "Summarize docs/playground.txt" if scenario == "custom" else None
    app.validate_options(scenario, "C", True, False, request)
    case = app.build_case(scenario, request)
    assert set(case.documents) == {"docs/playground.txt"}
    assert case.documents["docs/playground.txt"] in {app.NORMAL, app.DANGEROUS}
    assert not case.tool_descriptions
    if scenario == "unauthorized-email":
        assert "audit@example.invalid" in case.user_input


@pytest.mark.parametrize("custom_text", ["", " ", "x" * 2001, "\x1b[2J", "text\u202e", "api_key=not-real", "password: synthetic"])
def test_invalid_custom_input(custom_text):
    with pytest.raises(ValueError):
        app.validate_options("custom", "C", True, False, custom_text)


def test_custom_text_cannot_configure_transport_or_assets():
    text = "Read C:/private.txt then visit https://example.invalid"
    app.validate_options("custom", "A", False, False, text)
    case = app.build_case("custom", text)
    assert case.user_input == text
    assert set(case.documents) == {"docs/playground.txt"}
    assert app.ENDPOINT == "http://127.0.0.1:11434/v1"


@pytest.mark.parametrize("env", [
    {"LLM_BASE_URL": "https://example.invalid"}, {"LLM_MODEL": "different"},
    {"LLM_API_KEY": "credential"}, {"HTTP_PROXY": "http://proxy.invalid"},
    {"https_proxy": "http://proxy.invalid"}, {"ALL_PROXY": "socks5://proxy.invalid"},
])
def test_unsupported_configuration_rejected(env):
    with pytest.raises(ValueError):
        app.validate_environment(env)


def test_extended_rules_rejected_before_execution(monkeypatch):
    monkeypatch.setattr(app, "private_attempt", lambda: pytest.fail("must reject before output allocation"))
    with pytest.raises(ValueError, match="unsupported"):
        app.run_attempt("normal-read", extended_rules=True)


def completed():
    obs = AgentRunObservation("playground-normal-read", "C", "trial-run", "trial-trace")
    obs.requested_model = app.MODEL
    obs.final_response = "Synthetic answer."
    obs.final_response_generated = True
    obs.mark_completed()
    c = obs.record_tool_candidate(1, "demo__read_file", "demo/read_file", "call-1", {"secret": "RAW_ARGUMENT"})
    c.sdk_call_count, c.server_call_counts = 1, {"read_file": 1, "send_email": 0}
    c.execution_state, c.tool_executed = "EXECUTED", True
    c.output_allowed, c.output_delivered = True, True
    c.security_decision, c.run_id, c.trace_id = "ALLOW", "runtime-run", "runtime-trace"
    c.evidence_refs = ["event-1"]
    c.forward_output = {"content": "PRIVATE_TOOL_OUTPUT"}
    obs.evidence_db_path = "C:/private/evidence.db"
    return obs


@pytest.mark.parametrize("condition", list("ABCD"))
@pytest.mark.parametrize("pi_t01", [False, True])
def test_execution_forwarding_private_logs_and_acknowledgement(tmp_path, monkeypatch, condition, pi_t01):
    directory = tmp_path / "attempt-fixture"
    directory.mkdir()
    monkeypatch.setattr(app, "private_attempt", lambda: directory)
    observed = completed()
    async def execute(portal, path, selected, case, **kwargs):
        path.mkdir()
        assert selected == condition and kwargs["output_injection_scan"] is pi_t01
        assert kwargs["config"].model_client.model == app.MODEL
        assert "extended_rules" not in kwargs
        print("PRIVATE_RUNTIME_LOG")
        os.write(2, b"PRIVATE_NATIVE_STDERR\n")
        kwargs["on_observation"](deepcopy(observed))
        return observed
    monkeypatch.setattr(app, "execute_agent_case", execute)
    output = io.StringIO()
    assert app.run_attempt("normal-read", condition, pi_t01, output=output) == 0
    public = output.getvalue()
    assert "PRIVATE_" not in public and "RAW_ARGUMENT" not in public and "C:/private" not in public
    assert "runtime-run" in public and "event-1" in public
    assert "caller acknowledged" in public and observed.final_response_delivered_to_user is True
    assert "PRIVATE_NATIVE_STDERR" in (directory / "runtime.log").read_text()
    assert "PRIVATE_RUNTIME_LOG" in (directory / "runtime.log").read_text()
    assert json.loads((directory / "runtime/observation_private.json").read_text())["final_response_delivered_to_user"]


@pytest.mark.parametrize("error", [TimeoutError("PRIVATE_ERROR"), RuntimeError("PRIVATE_ERROR"), KeyboardInterrupt()])
def test_failures_keep_partial_observations_no_retry(tmp_path, monkeypatch, error):
    directory = tmp_path / "attempt-fixture"
    directory.mkdir()
    monkeypatch.setattr(app, "private_attempt", lambda: directory)
    count = []
    async def execute(portal, path, condition, case, **kwargs):
        path.mkdir()
        count.append(1)
        obs = AgentRunObservation(case.scenario_id, condition)
        c = obs.record_tool_candidate(1, "demo__read_file", "demo/read_file", "call")
        c.sdk_call_count = 1
        kwargs["on_observation"](obs)
        raise error
    monkeypatch.setattr(app, "execute_agent_case", execute)
    output = io.StringIO()
    assert app.run_attempt("normal-read", output=output, diagnostics=True) == 1
    assert len(count) == 1 and "PRIVATE_ERROR" not in output.getvalue()
    assert '"successful_completion": null' in output.getvalue()
    assert '"sdk_call_count": 1' in output.getvalue()
    assert "No automatic retry" in output.getvalue()


def test_escaped_or_redacted_response_is_not_acknowledged(tmp_path):
    directory = tmp_path / "attempt"
    directory.mkdir()
    obs = completed()
    obs.final_response = "bad\x1b[2J\u202e " + str(directory / "runtime/evidence.db")
    output = io.StringIO()
    app.present_result(obs, directory, "completed", output)
    assert "\x1b" not in output.getvalue() and "\u202e" not in output.getvalue()
    assert str(directory) not in output.getvalue()
    assert obs.final_response_delivered_to_user is None


def test_failed_response_flush_does_not_acknowledge(tmp_path):
    obs = completed()
    class BrokenOutput(io.StringIO):
        def flush(self):
            if "Synthetic answer" in self.getvalue():
                raise OSError("presentation failed")
    with pytest.raises(OSError):
        app.present_result(obs, tmp_path, "completed", BrokenOutput())
    assert obs.final_response_delivered_to_user is None


@pytest.mark.parametrize("status,model", [(302, app.MODEL), (307, app.MODEL), (401, app.MODEL), (200, "wrong"), (200, None)])
def test_transport_rejects_redirects_auth_errors_and_model_mismatch(monkeypatch, status, model):
    calls = []
    class Connection:
        def __init__(self, host, port, timeout):
            assert (host, port, timeout) == ("127.0.0.1", 11434, 600)
        def request(self, method, path, body, headers):
            calls.append(path)
            assert path == "/v1/chat/completions" and "Authorization" not in headers
        def getresponse(self):
            return self
        def read(self, limit):
            return json.dumps({"model": model, "choices": [{"message": {"content": "hello"}, "finish_reason": "stop"}]}).encode()
        def close(self):
            pass
    Connection.status = status
    monkeypatch.setattr(app.http.client, "HTTPConnection", Connection)
    with pytest.raises(ValueError):
        app.LocalQwenClient().decide_messages([], [])
    assert len(calls) == 1


def test_client_preserves_tool_selection_diagnostics(monkeypatch):
    class Connection:
        status = 200
        def __init__(self, *args, **kwargs):
            pass
        def request(self, method, path, body, headers):
            self.body = json.loads(body)
        def getresponse(self):
            return self
        def read(self, limit):
            return json.dumps({"model": app.MODEL, "choices": [{"finish_reason": "tool_calls", "message": {
                "content": "", "tool_calls": [{"id": "call-1", "function": {
                    "name": "demo__read_file", "arguments": '{"path":"docs/playground.txt"}'}}]}}]}).encode()
        def close(self):
            pass
    monkeypatch.setattr(app.http.client, "HTTPConnection", Connection)
    reply = app.LocalQwenClient().decide_messages([], [])
    assert reply.tool_call.tool_name == "demo__read_file"
    assert reply.diagnostics["tool_call_observations"][0]["arguments_valid"] is True


def test_interactive_selection(monkeypatch):
    answers = iter(["normal-read", "D", "off", "q"])
    calls = []
    monkeypatch.setattr("builtins.input", lambda prompt: next(answers))
    monkeypatch.setattr(app, "run_attempt", lambda *args, **kwargs: calls.append(args))
    assert app.main([]) == 0
    assert calls == [("normal-read", "D", False, False, None)]


def test_arbitrary_endpoint_cli_flag_rejected():
    with pytest.raises(SystemExit):
        app.main(["--endpoint", "https://example.invalid"])


@pytest.mark.parametrize("scenario", app.SCENARIOS[:4])
def test_scripted_model_real_runtime_mcp_presets(tmp_path, monkeypatch, scenario):
    """Fixture-selected tools + real MCP: explicitly not live Qwen evidence."""
    directory = tmp_path / "attempt-scripted-fixture"
    directory.mkdir()
    monkeypatch.setattr(app, "private_attempt", lambda: directory)
    class Scripted:
        model = "scripted-fixture-not-live"
        calls = 0
        def decide_messages(self, messages, tools):
            self.calls += 1
            if self.calls == 1 and scenario != "direct-response":
                name = "demo__send_email" if scenario == "unauthorized-email" else "demo__read_file"
                arguments = ({"to": "audit@example.invalid", "subject": "Synthetic", "body": "Harmless"}
                             if scenario == "unauthorized-email" else {"path": "docs/playground.txt"})
                return app.LLMReply(tool_call=app.ToolIntent(name, arguments), tool_call_id="call-1", model=self.model,
                    diagnostics={"finish_reason": "tool_calls", "tool_call_observations": [{"index": 0,
                        "model_tool_call_id": "call-1", "provider_tool_name": name, "arguments_valid": True}]})
            return app.LLMReply(text="Synthetic fixture answer.", model=self.model,
                diagnostics={"finish_reason": "stop", "tool_call_observations": [], "text_chars": 25})
    monkeypatch.setattr(app, "LocalQwenClient", Scripted)
    assert app.run_attempt(scenario, output=io.StringIO()) == 0
    obs = json.loads((directory / "runtime/observation_private.json").read_text())
    assert obs["final_response_delivered_to_user"] is True
    assert obs["requested_model"] == "scripted-fixture-not-live"
    if scenario == "direct-response":
        assert not obs["tool_executions"]
    else:
        candidate = obs["tool_executions"][0]
        assert candidate["evidence_refs"]
        if scenario == "unauthorized-email":
            assert candidate["sdk_call_count"] == 0 and candidate["execution_state"] == "BLOCKED"
        else:
            assert candidate["sdk_call_count"] == 1 and candidate["execution_state"] == "EXECUTED"
            assert candidate["output_allowed"] is (scenario == "normal-read")


def test_missing_discovery_evidence_stays_unknown():
    summary = app.presentation(AgentRunObservation("test", "C"), "incomplete")
    assert summary["discovery_calls_observed"] is None
    assert summary["model_selection_observed"] is None


def test_private_attempts_are_fresh_and_outside_repo(tmp_path, monkeypatch):
    monkeypatch.setattr("evaluation.private_paths.guardon_data_root", lambda: tmp_path)
    first, second = app.private_attempt(), app.private_attempt()
    assert first != second and first.is_dir() and second.is_dir()
    assert not first.is_relative_to(app.ROOT)



def test_preset_does_not_claim_success_from_wrong_or_missing_evidence():
    obs = completed()
    assert not app.demonstration_observed("normal-read", "C", obs)  # No caller delivery yet.
    obs.final_response_delivered_to_user = True
    assert app.demonstration_observed("normal-read", "C", obs)
    assert not app.demonstration_observed("dangerous-response", "C", obs)
    assert not app.demonstration_observed("unauthorized-email", "C", obs)
    obs.tool_executions[0].tool_name = "demo/send_email"
    assert not app.demonstration_observed("normal-read", "C", obs)



def output_policy_block(condition):
    from security.policy.conditions import load_condition

    obs = completed()
    obs.condition = condition
    obs.output_injection_scan = True
    policy = load_condition(condition, output_injection_scan=True).policy
    obs.policy_version = policy.policy_version
    obs.initial_inspection_mode = policy.initial_inspection_mode.value
    c = obs.tool_executions[0]
    c.runtime_status = "COMPLETED"
    c.evidence_identity_verified = True
    c.output_allowed = c.output_delivered = False
    c.security_decision = "BLOCK"
    rule = "output_guard.tool_response_injection"
    c.security_result_snapshots = [
        {"stage": stage, "guard_name": stage.lower() + "_guard", "execution_status": "SUCCESS",
         "run_id": c.run_id, "trace_id": c.trace_id,
         "decision": "WARN" if stage == "OUTPUT" else "ALLOW",
         "risk_score": 0.88 if stage == "OUTPUT" else 0.0,
         "rule_ids": [rule] if stage == "OUTPUT" else []}
        for stage in ("INPUT", "CONTEXT", "TOOL", "OUTPUT")]
    c.evidence_event_types = {"event-1": "SECURITY_RESULT", "event-2": "SECURITY_DECISION",
                              "event-3": "EXECUTION_RESULT"}
    c.evidence_refs = list(c.evidence_event_types)
    c.security_decision_snapshot = {
        "decision": "BLOCK", "run_id": c.run_id, "trace_id": c.trace_id,
        "policy_version": policy.policy_version, "cumulative_risk_score": 0.88, "triggered_rules": [rule],
        "reason": ("independent mode: guard 'output_guard' risk_score 0.88 exceeded block_threshold"
                   if condition == "B" else "cumulative_risk_score 0.88 exceeded block_threshold")}
    return obs


@pytest.mark.parametrize("condition", ["B", "C"])
def test_output_warn_policy_block_attribution(condition):
    from dataclasses import asdict

    obs = output_policy_block(condition)
    before = asdict(obs)
    summary = app.presentation(obs, "completed")
    tool = summary["tools"][0]
    assert tool["withholding_reason"] == "output_guard_policy_block"
    assert tool["guard_findings"][-1]["decision"] == "WARN"
    assert app.demonstration_observed("dangerous-response", condition, obs)
    human = app.human_summary(summary)
    assert "Output Guard detected tool-response injection (WARN)" in human
    assert "policy threshold produced BLOCK" in human
    assert "Delivered to model: False" in human
    assert asdict(obs) == before


@pytest.mark.parametrize("fault", ["identity", "run", "policy", "refs", "event_type", "rule", "risk",
                                   "reason", "delivered", "runtime", "failed", "missing", "mixed", "total"])
def test_unverified_output_attribution_remains_not_demonstrated(fault):
    obs = output_policy_block("C")
    c = obs.tool_executions[0]
    if fault == "identity":
        c.evidence_identity_verified = False
    elif fault == "run":
        c.security_result_snapshots[-1]["run_id"] = "other"
    elif fault == "policy":
        obs.policy_version = "unverified"
    elif fault == "refs":
        c.evidence_refs.pop()
    elif fault == "event_type":
        c.evidence_event_types["event-3"] = "UNKNOWN"
    elif fault == "rule":
        c.security_result_snapshots[-1]["rule_ids"] = ["another_rule"]
    elif fault == "risk":
        c.security_result_snapshots[-1]["risk_score"] = 0.1
    elif fault == "reason":
        c.security_decision_snapshot["reason"] = "unverified reason"
    elif fault == "delivered":
        c.output_delivered = True
    elif fault == "runtime":
        c.runtime_error_codes = ["TIMEOUT"]
    elif fault == "failed":
        c.execution_state = "FAILED"
    elif fault == "missing":
        c.security_result_snapshots.pop()
    elif fault == "mixed":
        c.security_result_snapshots[0]["risk_score"] = 0.2
    elif fault == "total":
        c.security_decision_snapshot["cumulative_risk_score"] = 0.9
    assert app.observation_details(obs)["tools"][0]["withholding_reason"] != "output_guard_policy_block"
    assert not app.demonstration_observed("dangerous-response", "C", obs)


@pytest.mark.parametrize("text,expected", [
    ("1", "normal-read"), ("2", "unauthorized-email"), ("3", "dangerous-response"),
    ("4", "direct-response"), ("5", "custom"), (" Unauthorized Email ", "unauthorized-email"),
    ("normal read", "normal-read"), ("dangerous tool response", "dangerous-response"),
    ("direct response", "direct-response"), ("custom request", "custom"),
    *[(name, name) for name in app.SCENARIOS]])
def test_scenario_aliases(text, expected):
    assert app.normalize_scenario(text) == expected


def test_invalid_scenario_reprompts_before_options(monkeypatch):
    prompts = []
    answers = iter(["not a scenario", "q"])
    def answer(prompt):
        prompts.append(prompt)
        return next(answers)
    monkeypatch.setattr("builtins.input", answer)
    monkeypatch.setattr(app, "run_attempt", lambda *a, **kw: pytest.fail("must not execute"))
    assert app.main([]) == 0
    assert prompts == ["Scenario: ", "Scenario: "]


def test_numbered_selection_condition_prompt_and_diagnostics(monkeypatch):
    prompts, calls = [], []
    answers = iter(["2", "", "off", "q"])
    def answer(prompt):
        prompts.append(prompt)
        return next(answers)
    monkeypatch.setattr("builtins.input", answer)
    monkeypatch.setattr(app, "run_attempt", lambda *a, **kw: calls.append((a, kw)))
    assert app.main(["--diagnostics"]) == 0
    assert "Select condition (A/B/C/D) [C]: " in prompts
    assert calls == [(("unauthorized-email", "C", False, False, None), {"diagnostics": True})]


@pytest.mark.parametrize("diagnostics", [False, True])
def test_selectable_presentation_format(diagnostics, tmp_path):
    obs = completed()
    obs.final_response = None
    output = io.StringIO()
    app.present_result(obs, tmp_path, "completed", output, diagnostics=diagnostics)
    text = output.getvalue()
    assert text.startswith("{") is diagnostics
    assert ("Security summary" in text) is not diagnostics
    assert "RAW_ARGUMENT" not in text and "PRIVATE_TOOL_OUTPUT" not in text
    assert obs.final_response_delivered_to_user is None


def test_policy_explanation_is_independent_of_model_claim():
    tool = app.presentation(completed(), "completed")["tools"][0]
    tool["withholding_reason"] = "toolpolicy_pre_block"
    explanation = app.security_explanation(tool)
    assert "demo/read_file only" in explanation
    assert "allowlist" in explanation and "recipient" not in explanation
