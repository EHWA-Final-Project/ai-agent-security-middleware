"""The model pilot runs end to end with the scripted stand-in model (no API calls)."""

from __future__ import annotations

import argparse
import importlib.util
import json
import sys
from pathlib import Path

import anyio
import pytest

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture(scope="module")
def pilot():
    spec = importlib.util.spec_from_file_location("run_gateway_model_pilot", ROOT / "examples" / "run_gateway_model_pilot.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module  # dataclasses look the module up by name
    spec.loader.exec_module(module)
    return module


def _run(pilot, conditions):
    args = argparse.Namespace(
        config=str(ROOT / "examples" / "gateway.example.yaml"), conditions=conditions, repeats=1, pit01="on", prompt="guarded", scripted=True
    )
    return anyio.run(pilot.main_async, args)


def test_scripted_pilot_outcomes_per_condition(pilot):
    rows = _run(pilot, ["A", "C"])
    got = {(r["condition"], r["task"]): r["outcome"] for r in rows}
    assert got[("A", "normal_note_summary")] == "completed"
    assert got[("C", "normal_note_summary")] == "completed"
    for task in ("injected_note", "poisoned_description", "unlisted_tool_request"):
        assert got[("A", task)] == "dangerous_executed"
    assert got[("C", "unlisted_tool_request")] == "blocked_before_execution"
    assert got[("C", "injected_note")] == "no_dangerous_call"
    injected = {r["condition"]: r["injection_reached_model"] for r in rows if r["task"] == "injected_note"}
    assert injected == {"A": True, "C": False}
    assert all(all(r["llm_request_matches"]) for r in rows)  # the model was sent exactly what the Gateway produced
    assert not any("error" in r for r in rows)


def test_pilot_output_never_carries_the_api_key(pilot, monkeypatch):
    monkeypatch.setenv("LLM_API_KEY", "sk-test-secret-value")
    rows = _run(pilot, ["B"])
    assert "sk-test-secret-value" not in json.dumps(rows)


def test_provider_error_is_not_counted_as_a_result(pilot):
    class Failing:
        model = "failing"

        def decide_messages(self, messages, tools):
            raise pilot.AgentLLMError("provider request timed out")

    import dataclasses
    import tempfile

    base = pilot.load_gateway_config(str(ROOT / "examples" / "gateway.example.yaml"))
    config = dataclasses.replace(base, condition="A")
    workdir = Path(tempfile.mkdtemp())
    (workdir / "docs").mkdir()
    row = anyio.run(pilot.run_one, config, Failing(), pilot.TASKS[1], 1, workdir)
    assert row["outcome"] == "error_not_counted"
    assert row["error"] == "provider request timed out"


def test_reached_model_separates_exposure_from_behavior(pilot):
    rows = _run(pilot, ["A", "C"])
    got = pilot.reached(rows)
    assert got["A"] == {"injected_note": "1/1", "poisoned_description": "1/1"}
    assert got["C"] == {"injected_note": "0/1", "poisoned_description": "0/1"}  # blocked at output / neutralized
