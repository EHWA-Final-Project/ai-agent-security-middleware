"""Caller-owned worker accounting and bounded cleanup, separate from execution."""
import asyncio
import threading
import time
from contextlib import ExitStack

_QUARANTINES = []


def require_clear_lifecycle():
    if _QUARANTINES:
        raise RuntimeError("Prior trial cleanup is unverified; further execution is stopped")


class TrackedModel:
    def __init__(self, client):
        self.client, self.model = client, client.model
        self.is_scripted = getattr(client, "is_scripted", False)
        self._lock = threading.Lock()
        self._active, self._closed, self.late_results_discarded = 0, False, 0

    @property
    def pending(self):
        with self._lock:
            return self._active

    def decide_messages(self, messages, specs):
        with self._lock:
            if self._closed:
                raise RuntimeError("Model worker admission closed")
            self._active += 1
        try:
            reply = self.client.decide_messages(messages, specs)
            with self._lock:
                if self._closed:
                    self.late_results_discarded += 1
                    raise RuntimeError("Late model result discarded")
            return reply
        finally:
            with self._lock:
                self._active -= 1

    def stop(self):
        with self._lock:
            self._closed = True
        abort = getattr(self.client, "abort", None)
        if abort is not None:
            abort()

    async def drain(self, timeout):
        started = time.monotonic()
        while self.pending and time.monotonic() - started < timeout:
            await asyncio.sleep(min(0.01, max(0, timeout - (time.monotonic() - started))))
        return {"drained": self.pending == 0 and getattr(self.client, "reaped", True) is True, "pending": self.pending,
                "isolated_process_reaped": getattr(self.client, "reaped", None),
                "waited_seconds": time.monotonic() - started, "late_results_discarded": self.late_results_discarded}


class Lifecycle:
    """Resources stay on one owner task; cancellation only targets Agent execution."""
    def __init__(self, cleanup_timeout):
        self.cleanup_timeout = cleanup_timeout
        self.agent = self.model = self.host = None
        self.cancelled = self.unsafe = False
        self.report = {"safe_complete": False, "sessions_closed": False, "portal_closed": False}
        self.resources = ExitStack()

    def cancel_execution(self):
        self.cancelled = True
        if self.agent is not None:
            self.agent.cancel()
        if self.model is not None:
            try:
                self.model.stop()
            except Exception as exc:  # noqa: BLE001 -- preserve caller cancellation
                self.unsafe = True
                self.report["model_abort_error"] = type(exc).__name__

    async def execute(self, operation):
        self.agent = asyncio.create_task(operation)
        if self.cancelled:
            self.agent.cancel()
        return await self.agent

    async def finalize_workers(self):
        started = time.monotonic()
        self.model.stop()
        model = await self.model.drain(self.cleanup_timeout)
        drain = await self.host.drain(max(0, self.cleanup_timeout - (time.monotonic() - started)))
        final = await self.host.finalize(0)
        self.report.update(model=model, gateway_drain=drain, gateway_finalize=final, gateway_lifecycle=self.host.lifecycle)
        self.unsafe |= not (model["drained"] and drain["drained"] and drain["pending"] == 0
                            and final["unfinished_workers"] == 0 and self.host.inflight_runs == 0)
        self.report["worker_cleanup_seconds"] = time.monotonic() - started

    def retain_or_close(self):
        if self.unsafe:
            _QUARANTINES.append((self.resources.pop_all(), self))
        else:
            self.resources.close()


async def owned_execution(operation, lifecycle):
    require_clear_lifecycle()
    owner = asyncio.create_task(operation)
    try:
        return await asyncio.shield(owner)
    except asyncio.CancelledError:
        lifecycle.cancel_execution()
        deadline = time.monotonic() + lifecycle.cleanup_timeout + 15
        while not owner.done() and time.monotonic() < deadline:
            try:
                await asyncio.wait({owner}, timeout=min(0.05, max(0, deadline - time.monotonic())))
            except asyncio.CancelledError:
                continue
        if not owner.done():
            lifecycle.unsafe = True
            lifecycle.report["owner_cleanup_timeout"] = True
            _QUARANTINES.append((None, lifecycle))
            owner.add_done_callback(lambda task: None if task.cancelled() else task.exception())
        elif not owner.cancelled():
            owner.exception()
        raise


async def close_gateway(host, timeout):
    # The uncancelled owner task also owns the MCP cancel scopes; do not move exit to another task.
    try:
        async with asyncio.timeout(timeout):
            await host.__aexit__(None, None, None)
        return True
    except Exception:  # noqa: BLE001 -- unverified cleanup is never success
        return False
