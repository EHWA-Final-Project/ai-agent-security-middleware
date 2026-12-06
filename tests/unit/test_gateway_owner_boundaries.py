"""Diagnostic reproductions of upstream blockers; passing is NOT readiness approval."""
import threading
from types import SimpleNamespace

import anyio
import pytest

from runtime.mcp.counted_demo_server import restricted_root
from runtime.mcp.gateway import GatewayHost


def test_upstream_staging_follows_in_root_link_known_blocker(tmp_path):
    root, staging = tmp_path / "root", tmp_path / "staging"
    root.mkdir(); staging.mkdir()
    (root / "unlisted.txt").write_text("synthetic unlisted content")
    try:
        (root / "listed.txt").symlink_to(root / "unlisted.txt")
    except OSError:
        pytest.skip("Host cannot create symbolic links")
    restricted_root(root, ["listed.txt"], staging)
    assert (staging / "listed.txt").read_text() == "synthetic unlisted content"
    # Owner fix required: copying resolves the link before our server can reject it.


def test_upstream_cancel_worker_continues_known_blocker():
    release, entered, finished = threading.Event(), threading.Event(), threading.Event()
    mutations = []
    host = GatewayHost(SimpleNamespace(call_timeout_seconds=0.1), None)
    def worker(request, evidence, include_description_context):
        entered.set()
        assert release.wait(5)
        mutations.append("late worker write")
        finished.set()
    host._run = worker
    async def run():
        try:
            with anyio.move_on_after(0.2) as scope:
                await host.arun(None)
            assert entered.is_set() and scope.cancelled_caught and not finished.is_set()
        finally:
            release.set()
            assert await anyio.to_thread.run_sync(lambda: finished.wait(5))
        assert mutations == ["late worker write"]
        assert (await host.drain(0))["drained"] and host.inflight_runs == 0
        assert (await host.finalize(0))["unfinished_workers"] == 0
    anyio.run(run)
