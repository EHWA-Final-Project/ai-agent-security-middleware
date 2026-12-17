"""GuardOn MCP proxy: the Gateway exposed as a stdio MCP server (a "method 2" connection).

Any MCP client (ollmcp, Claude Desktop, an SDK client) can connect to this one server instead of the real
servers. The Gateway starts the real servers from ``gateway.yaml``, checks the tool descriptions, and answers
``tools/list`` with only the tools that passed. Every ``tools/call`` goes through ``GatewayHost.arun`` so the
Tool Guard (ToolPolicy, schema) runs before the real server and the Output Guard runs after it.

    python -m runtime.mcp.proxy_server --config gateway.yaml [--private-dir DIR] [--condition A|B|C|D]

What the proxy can and cannot see: a proxy only receives tool calls. It never sees the user's message or the
documents the client puts into the model's context, so the Input Guard and Context Guard do not run here
(the tool descriptions are the one Context Guard input it does have). Tool names are shown as ``server__tool``
because MCP clients and model APIs do not accept ``/`` in a tool name.

Not implemented: a client that sends ``tools/list_changed``-style updates, HTTP transports, per-client policy.
"""

from __future__ import annotations

import argparse
import dataclasses
import logging
import sys
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

import anyio
from anyio.from_thread import BlockingPortal
from mcp import types
from mcp.server.lowlevel import Server
from mcp.server.stdio import stdio_server

from runtime.dto import RuntimeRequest, ToolRequest
from runtime.mcp.gateway import GatewayHost
from runtime.mcp.gateway_config import GatewayConfig, load_gateway_config

PROXY_SESSION_ID = "mcp-proxy"
SEPARATOR = "__"
log = logging.getLogger("guardon.proxy")


def proxy_name(full_name: str) -> str:
    """``files/read_file`` -> ``files__read_file``."""
    return full_name.replace("/", SEPARATOR, 1)


def _forward_text(output: Any) -> str:
    if output is None:
        return ""
    if isinstance(output, str):
        return output
    if isinstance(output, dict):  # a tool result such as {"content": "..."}; keep the text if there is one
        for key in ("content", "text", "result"):
            if isinstance(output.get(key), str):
                return output[key]
    import json

    return json.dumps(output, ensure_ascii=False, default=str)


def blocked_result(summary: dict[str, Any]) -> types.CallToolResult:
    """What the client gets when a call is not delivered. No tool output and no attacker text is repeated."""
    cause = (summary.get("gateway") or {}).get("block_cause") or "policy"
    rules = ", ".join(summary.get("triggered_rules") or []) or "-"
    executed = summary.get("executed")
    note = " The tool had already run; its output was withheld." if executed else " The tool was not run."
    text = f"GuardOn blocked this tool call (cause: {cause}; rule: {rules}; run: {summary.get('run_id')}).{note}"
    return types.CallToolResult(content=[types.TextContent(text=text)], is_error=True)


def build_server(config: GatewayConfig, private_dir: Path | None = None) -> Server:
    @asynccontextmanager
    async def lifespan(_server: Server) -> AsyncIterator[dict[str, Any]]:
        async with BlockingPortal() as portal, GatewayHost(config, portal, private_dir=private_dir) as gw:
            log.info("gateway ready: %d tools, condition %s", len(gw.tools), config.condition)
            yield {"gw": gw, "names": {proxy_name(n): n for n in gw.tools}}

    async def list_tools(ctx, _params) -> types.ListToolsResult:
        gw: GatewayHost = ctx.lifespan_context["gw"]
        tools = []
        for spec in gw.model_tool_specs():  # logs which description the client was shown
            schema = gw.tool_input_schema(spec["name"]) or {"type": "object", "properties": {}}
            tools.append(types.Tool(name=proxy_name(spec["name"]), description=spec["description"], input_schema=schema))
        return types.ListToolsResult(tools=tools)

    async def call_tool(ctx, params: types.CallToolRequestParams) -> types.CallToolResult:
        gw: GatewayHost = ctx.lifespan_context["gw"]
        full_name = ctx.lifespan_context["names"].get(params.name)
        if full_name is None:  # never registered (not allowed, quarantined, or invented): refuse here, run nothing
            return types.CallToolResult(content=[types.TextContent(text=f"GuardOn: unknown tool {params.name!r}.")], is_error=True)
        request = RuntimeRequest(
            user_input="",  # a proxy does not see the user's message
            context_items=[],
            session_id=PROXY_SESSION_ID,
            scenario_id=params.name,
            tool_request=ToolRequest(tool_name=full_name, tool_arguments=dict(params.arguments or {})),
        )
        result = await gw.arun(request)
        summary = result.summary()
        if summary["executed"] and summary["output_allowed"] and summary["decision"] in ("ALLOW", "WARN"):
            return types.CallToolResult(content=[types.TextContent(text=_forward_text(result.runtime.forward_output))])
        return blocked_result(summary)

    return Server("guardon-gateway", lifespan=lifespan, on_list_tools=list_tools, on_call_tool=call_tool)


async def serve(config: GatewayConfig, private_dir: Path | None = None) -> None:
    server = build_server(config, private_dir)
    async with stdio_server() as (read, write):
        await server.run(read, write, server.create_initialization_options())


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--config", required=True, help="gateway.yaml")
    parser.add_argument("--private-dir", help="keep Evidence and counters here (a directory only you can read)")
    parser.add_argument("--condition", choices=["A", "B", "C", "D"])
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, stream=sys.stderr, format="%(name)s %(message)s")  # stdout is the protocol
    config = load_gateway_config(args.config)
    if args.condition:
        config = dataclasses.replace(config, condition=args.condition)
    anyio.run(serve, config, Path(args.private_dir) if args.private_dir else None)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
