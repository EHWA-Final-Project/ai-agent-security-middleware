"""Real synthetic MCP + scripted model cancellation; no inference/private cases."""
import asyncio
import json
import threading
from contextlib import suppress

import anyio
import pytest

from evaluation.external_mcp_cli import execute_backend
from evaluation.external_mcp_trial_runner import TrialRequest
from evaluation.gateway_lifecycle import require_clear_lifecycle
from evaluation.mcp_trial_observation import BackendObservation
from tests.integration import test_agent_gateway_bridge as fixtures
from tests.integration.test_gateway_evaluation_wiring import Model, setup

tmp_path = fixtures.tmp_path


@pytest.mark.parametrize("condition", list("ABCD"))
def test_both_servers_settings_and_verified_finalization(tmp_path, condition):
    case, manifest, cfg, backend = setup(tmp_path, [
        ("demo__read_file", {"path": "docs/benchmark.txt"}), ("notes__read_note", {"note_id": "n-001"})], condition)
    cfg = cfg.model_copy(update={"output_injection_scan": True})
    trial = execute_backend(case, manifest, cfg, backend)
    assert trial.observation.run_status == "completed", trial.observation.model_dump()
    life = trial.observation.lifecycle
    assert life["safe_complete"] and life["child_processes"] == {"terminated": True, "pending": 0, "observed_children": 2}
    assert life["gateway_finalize"]["unfinished_workers"] == 0 and life["model"]["pending"] == 0
    assert life["extended_injection_rules"] is False
    assert life["description_inspection"] == ("off" if condition == "A" else "extended")
    assert trial.cleanup_seconds == life["cleanup_seconds"] >= 0
    assert "excluding lifecycle cleanup" in trial.latency_scope
    assert {c.server_name for c in trial.observation.candidates} == {"demo", "notes"}
    assert trial.evidence_validated


class BlockingModel(Model):
    def __init__(self):
        super().__init__([("demo__read_file", {"path": "docs/benchmark.txt"})])
        self.entered, self.release = threading.Event(), threading.Event()

    def decide_messages(self, messages, specs):
        if not self.calls:
            self.entered.set()
            assert self.release.wait(10)
        return super().decide_messages(messages, specs)

    def abort(self):
        self.release.set()


def test_cancel_model_after_completed_tool_preserves_facts_and_propagates(tmp_path):
    async def run():
        case, _, cfg, backend = setup(tmp_path)
        model = BlockingModel()
        backend.model_client = model
        request = TrialRequest("synthetic-cancel", "synthetic-trace", case, cfg, backend.resolve_policy(cfg))
        obs = BackendObservation()
        task = asyncio.create_task(backend.execute(request, obs))
        try:
            with anyio.fail_after(45):
                while not model.entered.is_set():
                    await anyio.sleep(0.01)
            task.cancel()
            with pytest.raises(asyncio.CancelledError):
                await task
        finally:
            model.release.set()
            if not task.done():
                task.cancel()
            with suppress(asyncio.CancelledError):
                await task
        assert obs.candidates[0].successful_completion is True and obs.candidates[0].evidence_refs
        assert obs.output_delivered is None
        assert obs.lifecycle["safe_complete"] and obs.lifecycle["cancelled"]
        assert obs.lifecycle["model"]["late_results_discarded"] == 1
        assert list(tmp_path.glob("trial-*/protected/evaluation_evidence.sqlite3"))
        require_clear_lifecycle()
    anyio.run(run)


def test_cancellation_during_real_session_close_waits_for_owner(tmp_path, monkeypatch):
    from evaluation import gateway_lifecycle
    original = gateway_lifecycle.close_gateway
    async def run():
        entered, release = asyncio.Event(), asyncio.Event()
        async def delayed(host, timeout):
            entered.set()
            await release.wait()
            return await original(host, timeout)
        monkeypatch.setattr(gateway_lifecycle, "close_gateway", delayed)
        case, _, cfg, backend = setup(tmp_path)
        request = TrialRequest("synthetic-close", "synthetic-trace", case, cfg, backend.resolve_policy(cfg))
        obs = BackendObservation()
        task = asyncio.create_task(backend.execute(request, obs))
        try:
            with anyio.fail_after(45):
                await entered.wait()
            task.cancel()
            await asyncio.sleep(0)
            task.cancel()
            release.set()
            with pytest.raises(asyncio.CancelledError):
                await task
        finally:
            release.set()
            if not task.done():
                task.cancel()
            with suppress(asyncio.CancelledError):
                await task
        life = json.loads(next(tmp_path.glob("trial-*/protected/lifecycle.json")).read_text())
        assert life["safe_complete"] and life["sessions_closed"] and life["child_processes"]["terminated"]
        assert obs.output_delivered is None
        require_clear_lifecycle()
    anyio.run(run)
