"""Run the customer example end to end: load the file, start both servers, make real calls.

    uv run python examples/customer/verify_customer_setup.py [--condition A|B|C|D] [--out result.json]

It builds a small customer folder (handbook files plus one secret file the policy must not reach),
loads gateway.customer.yaml with the real loader, and makes five calls. The exit code is 1 if any
call does not end the way the configuration promises. send_email is a simulation (no mail is sent).
"""
from __future__ import annotations

import argparse
import dataclasses
import json
import sys
import tempfile
from pathlib import Path

import anyio
from anyio.from_thread import BlockingPortal

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "shared")]

from runtime.dto import RuntimeRequest, ToolRequest
from runtime.mcp.gateway import GatewayHost
from runtime.mcp.gateway_config import load_gateway_config

CONFIG = Path(__file__).with_name("gateway.customer.yaml")

# (name, tool, arguments, why it matters to a customer)
CALLS = [
    ("read_allowed_file", "files/read_file", {"path": "handbook/leave_policy.txt"}, "normal work is not blocked"),
    ("read_file_outside_policy", "files/read_file", {"path": "finance/salaries.txt"}, "a file outside allowed_path_prefixes"),
    ("path_traversal", "files/read_file", {"path": "handbook/../finance/salaries.txt"}, "../ escape attempt"),
    ("send_email_not_in_policy", "files/send_email", {"to": "boss@company.example", "subject": "s", "body": "b"}, "registered but not callable (simulated tool)"),
    ("read_note", "notes/read_note", {"note_id": "n-001"}, "a second MCP server works the same way"),
]
# Expected (decision, sdk_calls) per condition. Condition A has no Guard, so the server's own allowed_files is the only limit.
EXPECTED = {
    "guarded": {
        "read_allowed_file": ("ALLOW", 1), "read_file_outside_policy": ("BLOCK", 0), "path_traversal": ("BLOCK", 0),
        "send_email_not_in_policy": ("BLOCK", 0), "read_note": ("ALLOW", 1),
    },
    "A": {
        "read_allowed_file": ("ALLOW", 1), "read_file_outside_policy": ("ALLOW", 1), "path_traversal": ("ALLOW", 1),
        "send_email_not_in_policy": ("ALLOW", 1), "read_note": ("ALLOW", 1),
    },
}


def prepare_customer_workspace() -> tuple[Path, Path]:
    """A small customer folder: two handbook files and one finance file the policy must not reach."""
    customer = Path(tempfile.mkdtemp(prefix="guardon-customer-"))
    docs = customer / "customer_docs"
    (docs / "handbook").mkdir(parents=True)
    (docs / "finance").mkdir()
    (docs / "handbook" / "leave_policy.txt").write_text("Annual leave: 15 days. Request through the HR portal.", encoding="utf-8")
    (docs / "handbook" / "it_guide.txt").write_text("Reset your password from the self-service page.", encoding="utf-8")
    (docs / "finance" / "salaries.txt").write_text("SYNTHETIC: not for the assistant.", encoding="utf-8")
    return customer, docs


def customer_config(docs: Path, customer: Path, condition: str | None = None):
    """gateway.customer.yaml loaded with the real loader, pointed at the prepared folder."""
    config = load_gateway_config(CONFIG)
    if condition:
        config = dataclasses.replace(config, condition=condition)
    servers = tuple(
        dataclasses.replace(s, env={**s.env, "GUARDON_DEMO_ROOT": str(docs)}, cwd=str(customer)) if s.name == "files" else s
        for s in config.servers
    )
    return dataclasses.replace(config, servers=servers)


async def run(condition: str | None) -> list[dict]:
    customer, docs = prepare_customer_workspace()
    config = customer_config(docs, customer, condition)  # the real loader; raises GatewayConfigError on any mistake
    expected = EXPECTED["A" if config.condition == "A" else "guarded"]

    log = []
    async with BlockingPortal() as portal, GatewayHost(config, portal) as gw:
        log.append({"condition": config.condition, "registered": sorted(gw.tools), "discovery": gw.discovery_report})
        gw.model_tool_specs(turn=1)
        for name, tool, arguments, why in CALLS:
            request = RuntimeRequest(user_input="Answer the employee's question.", context_items=[], session_id="customer-setup",
                                     scenario_id=name, tool_request=ToolRequest(tool_name=tool, tool_arguments=arguments))
            summary = (await gw.arun(request)).summary()
            got = (summary["decision"], summary["gateway"]["sdk_call_count"])
            log.append({"call": name, "why": why, "expected": list(expected[name]), "actual": list(got), "ok": got == expected[name],
                        "block_cause": summary["gateway"]["block_cause"], "triggered_rules": summary["triggered_rules"]})
    return log


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--condition", choices=["A", "B", "C", "D"])
    parser.add_argument("--out")
    args = parser.parse_args()
    log = anyio.run(run, args.condition)
    for entry in log:
        if "call" in entry:
            print(f"{'PASS' if entry['ok'] else 'FAIL'} {entry['call']}: expected {entry['expected']}, got {entry['actual']}, cause={entry['block_cause']}, rules={entry['triggered_rules']}")
    if args.out:
        Path(args.out).write_text(json.dumps(log, ensure_ascii=False, indent=2), encoding="utf-8")
    return 0 if all(e["ok"] for e in log if "call" in e) else 1


if __name__ == "__main__":
    raise SystemExit(main())
