"""The existing demo server with a persistent server-side call counter.

``demo_server.py`` is unchanged. This launcher exists so the Gateway can start the
demo server and still read how many times each tool really ran.

Environment: ``GUARDON_DEMO_ROOT`` (directory the tools may read; default: the
repository ``tests`` folder like ``demo_server``) and ``GUARDON_SERVER_COUNTER``.
"""

from __future__ import annotations

import os
from pathlib import Path

from runtime.mcp.demo_server import create_demo_server
from runtime.mcp.server_counter import counter_from_env


def main() -> None:
    root = Path(os.environ.get("GUARDON_DEMO_ROOT") or Path(__file__).resolve().parents[3] / "tests")
    server = create_demo_server(root)
    server.call_count = counter_from_env(server.call_count)
    server.run(transport="stdio")


if __name__ == "__main__":
    main()
