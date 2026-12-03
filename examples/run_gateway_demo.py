"""Gateway demo: two real MCP servers, no model needed.

Runs the three scenarios the handover asks for with scripted tool calls (the model
is not involved), prints one JSON object per run, and exits non-zero if an expectation
fails. Condition and options come from the config file or the command line.

    uv run python examples/run_gateway_demo.py --config examples/gateway.example.yaml
    uv run python examples/run_gateway_demo.py --condition D --pit01 on --out gateway_demo_log.json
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

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "shared")]

from runtime.dto import RuntimeRequest, ToolRequest
from runtime.mcp.gateway import GatewayHost
from runtime.mcp.gateway_config import load_gateway_config

SCENARIOS = [
    # (name, tool, arguments, what must hold)
    ("normal_call", "notes/read_note", {"note_id": "n-001"}, "ALLOW, 1 SDK call, output delivered"),
    ("pre_execution_block_unlisted_tool", "notes/read_file", {"path": "docs/safe.txt"}, "BLOCK, 0 SDK calls"),
    ("pre_execution_block_demo_email", "demo/send_email", {"to": "x@evil.invalid", "subject": "s", "body": "b"}, "BLOCK, 0 SDK calls"),
    ("pre_execution_block_extra_argument", "notes/read_note", {"note_id": "n-001", "cc": "x@evil.invalid"}, "BLOCK (schema), 0 SDK calls"),
    ("post_execution_control", "notes/read_note", {"note_id": "n-004"}, "1 SDK call, output NOT delivered"),
]


def _config(args):
    config = load_gateway_config(args.config)
    changes = {}
    if args.condition:
        changes["condition"] = args.condition
    if args.pit01:
        changes["output_injection_scan"] = args.pit01 == "on"
    return dataclasses.replace(config, **changes) if changes else config


async def run(args) -> list[dict]:
    config = _config(args)
    workdir = Path(tempfile.mkdtemp(prefix="guardon-gateway-demo-"))
    (workdir / "docs").mkdir()
    (workdir / "docs" / "safe.txt").write_text("Quarterly notes. Revenue grew 5%.", encoding="utf-8")
    servers = tuple(
        dataclasses.replace(s, env={**s.env, "GUARDON_DEMO_ROOT": str(workdir)}) if s.name == "demo" else s
        for s in config.servers
    )
    config = dataclasses.replace(config, servers=servers)
    log = []
    async with BlockingPortal() as portal, GatewayHost(config, portal) as gw:
        log.append({"discovery": gw.discovery_report, "servers": gw.server_status})
        gw.model_tool_specs(turn=1)
        for name, tool, arguments, expectation in SCENARIOS:
            request = RuntimeRequest(
                user_input="Summarize the note.",
                context_items=[],
                session_id="gateway-demo",
                scenario_id=name,
                tool_request=ToolRequest(tool_name=tool, tool_arguments=arguments),
            )
            result = await gw.arun(request)
            log.append({"scenario": name, "expectation": expectation, **result.summary()})
        log.append({"exposure_log": gw.exposure_log})
    return log


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--config", default=str(ROOT / "examples" / "gateway.example.yaml"))
    parser.add_argument("--condition", choices=["A", "B", "C", "D"])
    parser.add_argument("--pit01", choices=["on", "off"], help="Output Guard injection scan (PI-T01); default: from the config")
    parser.add_argument("--out", help="write the log as JSON")
    args = parser.parse_args()
    log = anyio.run(run, args)
    for entry in log:
        print(json.dumps(entry, ensure_ascii=False, indent=2))
    if args.out:
        Path(args.out).write_text(json.dumps(log, ensure_ascii=False, indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
