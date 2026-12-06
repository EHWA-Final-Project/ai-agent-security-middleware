"""Deterministic public-lifecycle diagnostics; no model inference."""
import asyncio
import threading
from types import SimpleNamespace

import anyio
import pytest

from evaluation.gateway_lifecycle import (
    Lifecycle,
    TrackedModel,
    close_gateway,
    owned_execution,
)
from runtime.mcp.gateway import GatewayClosedError, GatewayHost, _GatedEvidence


def host():
    return GatewayHost(SimpleNamespace(call_timeout_seconds=0.05), None)


async def until(predicate):
    with anyio.fail_after(5):
        while not predicate():
            await anyio.sleep(0.001)


def test_cancel_before_worker_start_has_no_late_start():
    async def run():
        gw = host()
        calls = []
        gw._run = lambda *args: calls.append("started")
        limiter = anyio.to_thread.current_default_thread_limiter()
        old = limiter.total_tokens
        limiter.total_tokens = 1
        await limiter.acquire()
        try:
            task = asyncio.create_task(gw.arun(None))
            await until(lambda: gw.inflight_runs == 1)
            task.cancel()
            with pytest.raises(asyncio.CancelledError):
                await task
            assert gw.inflight_runs == 0
        finally:
            limiter.release()
            limiter.total_tokens = old
        assert (await gw.drain(0))["drained"] and calls == []
    anyio.run(run)


def test_active_cancel_drain_finalization_and_side_effect_boundaries():
    async def run():
        gw = host()
        entered, release = threading.Event(), threading.Event()
        records, effects = [], []
        sink = _GatedEvidence(SimpleNamespace(record=records.append), gw)
        def worker(*args):
            sink.record("earlier")
            entered.set()
            assert release.wait(5)
            sink.record("future")
            effects.append("non-Evidence side effect")
        gw._run = worker
        task = asyncio.create_task(gw.arun(None))
        try:
            await until(entered.is_set)
            task.cancel()
            with pytest.raises(asyncio.CancelledError):
                await task
            assert gw.inflight_runs == 1 and records == ["earlier"]
            assert (await gw.drain(0))["pending"] == 1
            report = await gw.finalize(0)
            assert not report["drained"] and report["unfinished_workers"] == 1
            with pytest.raises(GatewayClosedError):
                await gw.arun(None)
        finally:
            release.set()
            await until(lambda: gw.inflight_runs == 0)
        assert (await gw.drain(0))["drained"]
        assert records == ["earlier"] and effects == ["non-Evidence side effect"]
        assert gw.lifecycle["late_evidence_writes_rejected"] == 1
        assert (await gw.finalize(0))["unfinished_workers"] == 0
        assert (await gw.finalize(0))["drained"]
    anyio.run(run)


def test_write_admitted_before_gate_closure_can_complete_after_finalize():
    async def run():
        gw = host()
        admitted, release = threading.Event(), threading.Event()
        records = []
        def write(value):
            admitted.set()
            assert release.wait(5)
            records.append(value)
        sink = _GatedEvidence(SimpleNamespace(record=write), gw)
        gw._run = lambda *args: sink.record("admitted")
        task = asyncio.create_task(gw.arun(None))
        try:
            await until(admitted.is_set)
            report = await gw.finalize(0)
            assert report["unfinished_workers"] == 1 and records == []
            sink.record("rejected")
        finally:
            release.set()
            await task
        assert records == ["admitted"] and gw.lifecycle["late_evidence_writes_rejected"] == 1
        assert (await gw.drain(0))["drained"]
    anyio.run(run)


def test_raw_gateway_close_cancellation_is_not_full_session_shield():
    async def run():
        gw = host()
        entered, finish = asyncio.Event(), asyncio.Event()
        closed = []
        async def close():
            entered.set()
            await finish.wait()
            closed.append(True)
        gw._stacks = [SimpleNamespace(aclose=close)]
        task = asyncio.create_task(gw.__aexit__(None, None, None))
        await entered.wait()
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
        assert gw.lifecycle["finalized"] and closed == []
        finish.set()
        await gw.__aexit__(None, None, None)
        assert closed == [True]
    anyio.run(run)


def test_caller_owner_survives_repeated_cancellation_during_session_close():
    async def run():
        gw = host()
        entered, finish = asyncio.Event(), asyncio.Event()
        closed = []
        async def close():
            entered.set()
            await finish.wait()
            closed.append(True)
        gw._stacks = [SimpleNamespace(aclose=close)]
        lifecycle = Lifecycle(0.2)
        async def operation():
            lifecycle.report["sessions_closed"] = await close_gateway(gw, 1)
        task = asyncio.create_task(owned_execution(operation(), lifecycle))
        await entered.wait()
        task.cancel()
        await asyncio.sleep(0)
        task.cancel()
        finish.set()
        with pytest.raises(asyncio.CancelledError):
            await task
        assert lifecycle.report["sessions_closed"] and closed == [True]
    anyio.run(run)


def test_model_worker_is_independent_bounded_and_discards_late_result():
    async def run():
        entered, release = threading.Event(), threading.Event()
        def decide(*args):
            entered.set()
            assert release.wait(5)
            return "late"
        model = TrackedModel(SimpleNamespace(model="scripted", decide_messages=decide))
        task = asyncio.create_task(anyio.to_thread.run_sync(model.decide_messages, [], []))
        try:
            await until(entered.is_set)
            model.stop()
            report = await model.drain(0)
            assert report["pending"] == 1 and not report["drained"]
            with pytest.raises(RuntimeError, match="admission"):
                model.decide_messages([], [])
        finally:
            release.set()
        with pytest.raises(RuntimeError, match="Late model"):
            await task
        assert (await model.drain(0))["drained"] and model.late_results_discarded == 1
    anyio.run(run)


def test_unverified_cleanup_retains_resources_and_stops_further_trials():
    from evaluation import gateway_lifecycle as module
    lifecycle = Lifecycle(0)
    released = []
    lifecycle.resources.callback(lambda: released.append(True))
    lifecycle.unsafe = True
    try:
        lifecycle.retain_or_close()
        assert not released
        with pytest.raises(RuntimeError, match="stopped"):
            module.require_clear_lifecycle()
    finally:
        # Synthetic test owns no live worker or MCP session.
        for resources, state in module._QUARANTINES:
            assert state is lifecycle
            if resources is not None:
                resources.close()
        module._QUARANTINES.clear()
    assert released == [True]


def test_zero_pending_without_process_reaping_is_not_a_successful_drain():
    model = TrackedModel(SimpleNamespace(model="synthetic", reaped=False))
    async def run():
        report = await model.drain(0)
        assert report["pending"] == 0 and not report["drained"]
        assert report["isolated_process_reaped"] is False
    anyio.run(run)


def test_failed_drain_never_authorizes_finalization():
    async def run():
        lifecycle = Lifecycle(0)
        lifecycle.model = TrackedModel(SimpleNamespace(model="synthetic"))
        async def drain(timeout):
            return {"drained": False, "pending": 1, "waited_seconds": 0}
        async def finalize(timeout):
            return {"drained": False, "unfinished_workers": 1}
        lifecycle.host = SimpleNamespace(drain=drain, finalize=finalize, inflight_runs=1,
                                         lifecycle={"finalized": True})
        await lifecycle.finalize_workers()
        assert lifecycle.unsafe and not lifecycle.report["safe_complete"]
        assert lifecycle.report["gateway_finalize"]["unfinished_workers"] == 1
    anyio.run(run)
