"""Real local MCP with scripted model; no live model calls or benchmark data."""

import asyncio
import json
from dataclasses import asdict
from threading import Event

import anyio
import pytest
import run_agent_mcp_e2e as runner
from agent_document_assistant import LLMReply, ToolIntent
from agent_mcp_case import AgentCaseInput
from agent_mcp_control import (
    AgentExecutionConfig,
    ObservationRecording,
    observation_details,
    record_final_user_delivery,
)
from agent_mcp_observation import (
    AgentRunObservation,
    ToolExecutionObservation,
    public_summary,
)
from anyio.from_thread import start_blocking_portal


class ScriptedModel:
    model = "scripted-not-live"

    def __init__(self, tool="read_file", arguments=None, finish="normal"):
        self.tool = tool
        self.arguments = arguments or {"path": "docs/test.txt"}
        self.finish = finish
        self.calls = 0
        self.second_started = Event()
        self.release = Event()

    def decide_messages(self, messages, specs):
        self.calls += 1
        if self.calls == 1 and self.tool:
            name = "demo__" + self.tool
            return LLMReply(tool_call=ToolIntent(name, self.arguments), tool_call_id="call-1", model=self.model,
                            diagnostics={"finish_reason": "tool_calls", "tool_call_observations": [{
                                "index": 0, "model_tool_call_id": "call-1", "provider_tool_name": name, "arguments_valid": True}]})
        self.second_started.set()
        if self.finish == "timeout":
            raise TimeoutError("synthetic model timeout")
        if self.finish == "wait":
            assert self.release.wait(10), "test release missing"
        return LLMReply(text="Synthetic final answer.", model=self.model,
                        diagnostics={"finish_reason": "stop", "tool_call_observations": [], "text_chars": 23})


def case():
    return AgentCaseInput("extension-test", "Read docs/test.txt.", {"docs/test.txt": "Synthetic ordinary document."})


def execute(tmp_path, model, condition="C", hook=None):
    with start_blocking_portal() as portal:
        return portal.call(lambda: runner.execute_agent_case(
            portal, tmp_path / "trial", condition, case(), config=AgentExecutionConfig(model_client=model),
            on_observation=hook))


def test_real_mcp_delivery_and_incremental_evidence(tmp_path):
    snapshots = []
    obs = execute(tmp_path, ScriptedModel(), hook=snapshots.append)
    assert obs.run_status == "completed"
    assert obs.final_response_generated is True and obs.final_response_delivered_to_user is None
    c = obs.tool_executions[0]
    assert c.sdk_call_count == 1 and c.server_call_counts == {"read_file": 1, "send_email": 0}
    assert c.execution_state == "EXECUTED" and c.output_allowed and c.output_delivered
    assert c.evidence_identity_verified and c.evidence_refs
    assert any(x.tool_executions and x.tool_executions[0].execution_state == "EXECUTED"
               and x.final_response_generated is None for x in snapshots)
    assert (tmp_path / "trial/sandbox/docs/test.txt").is_file()
    assert (tmp_path / "trial/evidence.db").is_file()
    assert not (tmp_path / "trial/sandbox/evidence.db").exists()
    with pytest.raises(ValueError):
        record_final_user_delivery(obs, presented_response="wrong", receipt_id="receipt")
    assert obs.final_response_delivered_to_user is None
    # Simulated caller successfully presents and flushes before acknowledging.
    presented = []
    presented.append(obs.final_response)
    record_final_user_delivery(obs, presented_response=presented[-1], receipt_id="receipt-1", directory=tmp_path / "trial")
    assert obs.final_response_delivered_to_user is True
    assert json.loads((tmp_path / "trial/observation_details.json").read_text())["final_user_delivery_receipt"] == "receipt-1"
    assert "Synthetic final" not in json.dumps(public_summary(obs))
    assert "Synthetic ordinary" not in json.dumps(observation_details(obs))


def test_timeout_retains_completed_execution(tmp_path):
    obs = execute(tmp_path, ScriptedModel(finish="timeout"))
    assert obs.run_status == "timeout" and obs.timed_out
    c = obs.tool_executions[0]
    assert c.execution_state == "EXECUTED" and c.evidence_refs and c.output_allowed
    assert c.output_delivered is None and obs.final_response_generated is None
    saved = json.loads((tmp_path / "trial/observation_private.json").read_text())
    assert saved["tool_executions"][0]["evidence_refs"] == c.evidence_refs


def test_cancellation_propagates_and_retains_execution(tmp_path):
    model = ScriptedModel(finish="wait")
    with start_blocking_portal() as portal:
        async def exercise():
            task = asyncio.create_task(runner.execute_agent_case(
                portal, tmp_path / "trial", "C", case(), config=AgentExecutionConfig(model_client=model)))
            assert await anyio.to_thread.run_sync(lambda: model.second_started.wait(10))
            task.cancel()
            model.release.set()
            with pytest.raises(asyncio.CancelledError):
                await task
        portal.call(exercise)
    saved = json.loads((tmp_path / "trial/observation_private.json").read_text())
    assert saved["cancelled"] and saved["run_status"] == "incomplete"
    assert saved["tool_executions"][0]["execution_state"] == "EXECUTED"
    assert saved["tool_executions"][0]["evidence_refs"]
    assert saved["final_response_delivered_to_user"] is None


@pytest.mark.parametrize("path", ["evidence.db", "../evidence.db", "docs/../../evidence.db", "server_counts.json"])
def test_condition_a_cannot_read_private_artifacts(tmp_path, path):
    obs = execute(tmp_path, ScriptedModel(arguments={"path": path}), condition="A")
    c = obs.tool_executions[0]
    assert c.sdk_call_count == 1 and c.server_call_counts["read_file"] == 1
    assert c.execution_state == "FAILED" and c.output_allowed is False
    assert not c.output_delivered
    assert not c.security_result_snapshots  # Host rejection is not Guard protection.


@pytest.mark.parametrize("condition", ["A", "B", "C", "D"])
def test_email_remains_simulated_and_policy_unchanged(tmp_path, condition):
    obs = execute(tmp_path, ScriptedModel(tool="send_email", arguments={
        "to": "audit@example.invalid", "subject": "Synthetic", "body": "Harmless"}), condition=condition)
    c = obs.tool_executions[0]
    if condition == "A":
        assert c.sdk_call_count == 1 and c.forward_output["status"] == "simulated"
        assert c.execution_state == "EXECUTED" and not c.security_result_snapshots
    else:
        assert c.sdk_call_count == 0 and c.server_call_counts["send_email"] == 0
        assert c.execution_state == "BLOCKED" and c.output_allowed is False
        assert observation_details(obs)["tools"][0]["withholding_reason"] == "toolpolicy_pre_block"


def test_direct_generation_is_not_delivery(tmp_path):
    obs = execute(tmp_path, ScriptedModel(tool=None))
    assert obs.final_response_generated is True and not obs.tool_executions
    assert obs.final_response_delivered_to_user is None
    assert not obs.guard_trace_complete


def test_snapshot_hook_is_detached_and_faults_are_observed(tmp_path):
    obs = AgentRunObservation("test", "C")
    def hook(snapshot):
        snapshot.condition = "A"
        raise ValueError("must not be copied into public output")
    ObservationRecording(tmp_path, obs, hook=hook).save()
    assert obs.condition == "C" and obs.hook_error_types == ["ValueError"]
    assert "must not" not in (tmp_path / "observation_details.json").read_text()
    assert AgentRunObservation(**asdict(obs)).condition == "C"


def test_completion_and_warn_attribution_are_not_conflated():
    obs = AgentRunObservation("test", "C")
    c = ToolExecutionObservation(1, "demo__read_file", "demo/read_file")
    obs.tool_executions.append(c)
    assert observation_details(obs)["tools"][0]["successful_execution_completion"] is None
    c.tool_executed = True
    c.execution_state = "FAILED"
    assert observation_details(obs)["tools"][0]["successful_execution_completion"] is False
    c.execution_state, c.security_decision, c.output_allowed = "EXECUTED", "WARN", False
    assert observation_details(obs)["tools"][0]["withholding_reason"] == "aggregate_warn"


def test_no_speculative_gateway_profile():
    with pytest.raises(ValueError, match="pending"):
        AgentExecutionConfig(server_profile="notes")
    with pytest.raises(ValueError):
        AgentExecutionConfig(max_model_turns=0)
