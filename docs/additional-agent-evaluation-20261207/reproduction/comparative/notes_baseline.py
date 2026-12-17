import asyncio
import sys
from pathlib import Path

repo = Path(__file__).resolve().parents[1] / "customer"

sys.path.insert(0, str(repo / "shared"))
sys.path.insert(0, str(repo / "src"))

from runtime.mcp.notes_server import (
    create_notes_server,
    load_notes,
)
from runtime.mcp.server_counter import counter_from_env

server = create_notes_server(load_notes(None))

# Match the customer Gateway registration list.
server.remove_tool("read_file")

if "--check" in sys.argv:
    names = sorted(tool.name for tool in asyncio.run(server.list_tools()))
    print("Registered notes tools:", names)

    assert names == ["read_note", "search_notes"]

    print("Notes baseline registration: PASS")
else:
    server.call_count = counter_from_env(server.call_count)
    server.run(transport="stdio")

