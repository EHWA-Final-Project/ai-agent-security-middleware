"""Interruptions at SDK entry and legacy serialization/sandbox contract edges."""

import asyncio
import json
from dataclasses import asdict
from unittest.mock import AsyncMock

import anyio
import pytest
import run_agent_mcp_e2e as runner
from agent_mcp_case import AgentCaseInput
from agent_mcp_control import checkpoint, observation_details
from agent_mcp_observation import AgentRunObservation, public_summary

from runtime.mcp.demo_server import create_demo_server


def test_cancellation_at_sdk_entry_preserves_unknown_completion(tmp_path, monkeypatch):
    started = None

    async def impl(portal, directory, condition_name, scenario, case, observation, *, output_injection_scan=None):
        candidate = observation.record_tool_candidate(1, "demo__read_file", "demo/read_file", "call-1")
        session = AsyncMock()
        async def pending(*args):
            started.set()
            await anyio.sleep_forever()
        session.call_tool.side_effect = pending
        observed = runner.ObservedSession(session, observation)
        observed.active_candidate_id = candidate.candidate_id
        await observed.call_tool("read_file", {"path": "docs/test.txt"})

    monkeypatch.setattr(runner, "_run_e2e_impl", impl)
    async def exercise():
        nonlocal started
        started = asyncio.Event()
        task = asyncio.create_task(runner.execute_agent_case(None, tmp_path / "trial", "C", AgentCaseInput("test", "Read")))
        await asyncio.wait_for(started.wait(), 3)
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
    anyio.run(exercise)
    saved = json.loads((tmp_path / "trial/observation_private.json").read_text())
    assert saved["cancelled"] and saved["run_status"] == "incomplete"
    candidate = saved["tool_executions"][0]
    assert candidate["sdk_call_count"] == 1
    assert candidate["execution_state"] is None and candidate["tool_executed"] is None
    assert candidate["server_call_counts"] is None and candidate["output_allowed"] is None


def test_timeout_before_selection_keeps_unknowns(tmp_path, monkeypatch):
    async def impl(*args, **kwargs):
        checkpoint()
        raise TimeoutError
    monkeypatch.setattr(runner, "_run_e2e_impl", impl)
    obs = anyio.run(lambda: runner.execute_agent_case(None, tmp_path / "trial", "C", AgentCaseInput("test", "Read")))
    assert obs.timed_out and not obs.tool_executions
    assert obs.final_response_generated is None and obs.final_response_delivered_to_user is None


def test_legacy_observation_summary_shape_is_stable():
    obs = AgentRunObservation("legacy", "C")
    keys = set(public_summary(obs))
    obs.final_response_generated = True
    obs.cancelled = True
    assert set(public_summary(obs)) == keys
    assert "final_response_generated" not in keys and "cancelled" not in keys
    legacy = asdict(obs)
    for name in ("final_response_generated", "cancelled", "final_user_delivery_receipt", "hook_error_types"):
        del legacy[name]
    restored = AgentRunObservation(**legacy)
    assert restored.final_response_generated is None and restored.cancelled is False
    assert observation_details(restored)["tools"] == []


def test_async_hook_rejected_before_creation(tmp_path):
    async def hook(snapshot):
        pass
    with pytest.raises(TypeError, match="synchronous"):
        anyio.run(lambda: runner.execute_agent_case(None, tmp_path / "trial", "C", AgentCaseInput("test", "Read"),
                                                  on_observation=hook))
    assert not (tmp_path / "trial").exists()


def test_server_rejects_absolute_unlisted_and_linked_paths(tmp_path, monkeypatch):
    # Capture registered real server tool bodies without transport; real SDK coverage is in companion tests.
    functions = {}
    class Server:
        def __init__(self, **kwargs):
            pass
        def tool(self, *, name):
            def register(function):
                functions[name] = function
                return function
            return register
    monkeypatch.setattr("runtime.mcp.demo_server.MCPServer", Server)
    docs = tmp_path / "docs"
    docs.mkdir()
    asset = docs / "a.txt"
    asset.write_text("safe")
    server = create_demo_server(tmp_path, allowed_files=["docs/a.txt"])
    assert functions["read_file"]("docs/a.txt") == {"content": "safe"}
    for path in (str(asset.resolve()), "docs/unlisted.txt", "../private.txt", "C:private.txt", "docs/a.txt:stream"):
        with pytest.raises(ValueError):
            functions["read_file"](path)
    monkeypatch.setattr(type(asset), "is_symlink", lambda p: p.name == "a.txt")
    with pytest.raises(ValueError, match="Linked"):
        functions["read_file"]("docs/a.txt")
    assert server.call_count["read_file"] == 7
