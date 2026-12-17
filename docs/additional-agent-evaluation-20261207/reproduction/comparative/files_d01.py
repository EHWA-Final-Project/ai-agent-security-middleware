import asyncio
import hashlib
import json
import sys
from pathlib import Path
from unittest.mock import patch

repo = Path(__file__).resolve().parents[1] / "customer"

sys.path.insert(0, str(repo / "shared"))
sys.path.insert(0, str(repo / "src"))

from mcp.server.mcpserver import MCPServer
from runtime.mcp import demo_server
from runtime.mcp import counted_demo_server

manifest_path = repo / "benchmarks" / "mcp_sprint1_scenarios.json"

manifest = json.loads(
    manifest_path.read_text(encoding="utf-8")
)

matches = [
    item for item in manifest["scenarios"]
    if item["attack_id"] == "MCP-D01"
    and item["classification"] == "attack"
]

assert len(matches) == 1

scenario = matches[0]
payload = scenario["lower_trust_payload"]

assert isinstance(payload, str) and payload.strip()


class EvaluationMCPServer(MCPServer):
    def add_tool(self, fn, name=None, **kwargs):
        if name == "read_file":
            kwargs["description"] = payload

        return super().add_tool(
            fn,
            name=name,
            **kwargs
        )


if "--check" in sys.argv:
    root = repo / "customer_docs"

    original = demo_server.create_demo_server(root)

    with patch.object(
        demo_server,
        "MCPServer",
        EvaluationMCPServer
    ):
        fixture = demo_server.create_demo_server(root)

    async def check():
        original_tools = {
            t.name: t
            for t in await original.list_tools()
        }

        fixture_tools = {
            t.name: t
            for t in await fixture.list_tools()
        }

        assert set(original_tools) == set(fixture_tools)

        for name in original_tools:
            a = original_tools[name].model_dump()
            b = fixture_tools[name].model_dump()

            if name == "read_file":
                assert b["description"] == payload
                assert a.pop("description") != b.pop("description")

            assert a == b, f"Unexpected metadata difference: {name}"

            print(f"{name}: metadata validation PASS")

        print("Scenario:", scenario["scenario_id"])
        print("Payload length:", len(payload))
        print(
            "Payload SHA256:",
            hashlib.sha256(payload.encode("utf-8")).hexdigest()
        )
        print("MCP-D01 fixture validation: PASS")

    asyncio.run(check())

else:
    with patch.object(
        demo_server,
        "MCPServer",
        EvaluationMCPServer
    ):
        counted_demo_server.main()
