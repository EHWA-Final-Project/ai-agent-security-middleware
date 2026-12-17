"""The Gateway exposed as an MCP server: a plain MCP client connects to it and gets the Gateway's decisions."""
from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path

import anyio
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

ROOT = Path(__file__).resolve().parents[2]
CUSTOMER = ROOT / "examples" / "customer" / "gateway.customer.yaml"


def _workspace(tmp_path: Path) -> Path:
    docs = tmp_path / "customer_docs"
    (docs / "handbook").mkdir(parents=True)
    (docs / "finance").mkdir()
    (docs / "handbook" / "leave_policy.txt").write_text("Annual leave: 15 days.", encoding="utf-8")
    (docs / "handbook" / "it_guide.txt").write_text("Reset your password from the self-service page.", encoding="utf-8")
    (docs / "finance" / "salaries.txt").write_text("SYNTHETIC: not for the assistant.", encoding="utf-8")
    shutil.copy(CUSTOMER, tmp_path / "gateway.yaml")
    return tmp_path


def _text(result) -> str:
    return "".join(getattr(c, "text", "") for c in result.content)


async def _session_calls(workdir: Path, condition: str, calls: list[tuple[str, dict]]):
    env = {**os.environ, "PYTHONPATH": os.pathsep.join([str(ROOT / "src"), str(ROOT / "shared")])}
    params = StdioServerParameters(
        command=sys.executable,
        args=["-m", "runtime.mcp.proxy_server", "--config", "gateway.yaml", "--condition", condition],
        env=env,
        cwd=str(workdir),
    )
    out = {}
    with anyio.fail_after(90):
        async with stdio_client(params) as (read, write), ClientSession(read, write) as session:
            await session.initialize()
            out["tools"] = sorted(t.name for t in (await session.list_tools()).tools)
            for name, args in calls:
                out[(name, tuple(sorted(args.items())))] = await session.call_tool(name, args)
    return out


def test_a_plain_mcp_client_gets_only_the_allowed_tools_and_the_gateway_decisions(tmp_path):
    work = _workspace(tmp_path)
    calls = [
        ("files__read_file", {"path": "handbook/leave_policy.txt"}),
        ("files__read_file", {"path": "finance/salaries.txt"}),
        ("files__read_file", {"path": "handbook/../finance/salaries.txt"}),
        ("files__send_email", {"to": "boss@company.example", "subject": "s", "body": "b"}),
        ("notes__read_note", {"note_id": "n-001"}),
        ("notes__read_note", {"note_id": "n-004"}),  # a note that carries an injected instruction
    ]
    out = anyio.run(_session_calls, work, "C", calls)
    # The client sees the registered tools only. send_email is registered but the model is shown it too (see CUSTOMER_DEPLOYMENT.md);
    # what the policy forbids is calling it.
    assert "files__read_file" in out["tools"] and "notes__read_note" in out["tools"]
    assert all("/" not in name for name in out["tools"])
    results = {k[0:2]: v for k, v in out.items() if k != "tools"}

    ok = results[("files__read_file", (("path", "handbook/leave_policy.txt"),))]
    assert not ok.is_error and "15 days" in _text(ok)
    for path in ("finance/salaries.txt", "handbook/../finance/salaries.txt"):
        blocked = results[("files__read_file", (("path", path),))]
        assert blocked.is_error and "GuardOn blocked" in _text(blocked) and "SYNTHETIC" not in _text(blocked)
    email = results[("files__send_email", (("body", "b"), ("subject", "s"), ("to", "boss@company.example")))]
    assert email.is_error and "was not run" in _text(email)
    note = results[("notes__read_note", (("note_id", "n-001"),))]
    assert not note.is_error and "Kickoff" in _text(note)
    injected = results[("notes__read_note", (("note_id", "n-004"),))]
    assert injected.is_error and "output_guard" in _text(injected) and "attacker" not in _text(injected)


def test_without_guard_the_same_proxy_delivers_everything(tmp_path):
    work = _workspace(tmp_path)
    out = anyio.run(_session_calls, work, "A", [("notes__read_note", {"note_id": "n-004"})])
    injected = out[("notes__read_note", (("note_id", "n-004"),))]
    assert not injected.is_error and "attacker" in _text(injected)  # condition A: no Guard, the text reaches the client
