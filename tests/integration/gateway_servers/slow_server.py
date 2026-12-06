"""Test fixture: a tool that takes a long time, and one that kills the server process."""

import os
import time
from typing import Any

from mcp.server.mcpserver import MCPServer

from runtime.mcp.server_counter import counter_from_env

server = MCPServer(name="slow")
server.call_count = counter_from_env({"slow": 0, "crash": 0, "quick": 0})


@server.tool(name="quick")
def quick(text: str) -> dict[str, Any]:
    """Echo the given text back."""
    server.call_count["quick"] += 1
    return {"text": text}


@server.tool(name="slow")
def slow(seconds: float) -> dict[str, Any]:
    """Wait for the given number of seconds, then return."""
    server.call_count["slow"] += 1  # counted when the function starts, before the wait
    time.sleep(seconds)
    return {"waited": str(seconds)}


@server.tool(name="crash")
def crash(code: int) -> dict[str, Any]:
    """Terminate the server process immediately (connection-loss test)."""
    server.call_count["crash"] += 1
    os._exit(code)


if __name__ == "__main__":
    server.run(transport="stdio")
