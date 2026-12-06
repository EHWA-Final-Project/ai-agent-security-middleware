"""The existing demo server with a persistent server-side call counter.

``demo_server.py`` is unchanged. This launcher exists so the Gateway can start the
demo server and still read how many times each tool really ran.

Environment:
  ``GUARDON_DEMO_ROOT``     directory the tools may read (default: the repository ``tests``
                            folder, like ``demo_server``).
  ``GUARDON_ALLOWED_FILES`` optional JSON list of files, relative to the root, that
                            ``read_file`` may open. Anything else is refused by the server
                            itself, whatever the Gateway condition (Condition A included).
  ``GUARDON_SERVER_COUNTER`` counter file (set by the Gateway).
"""

from __future__ import annotations

import json
import os
import shutil
import tempfile
from pathlib import Path, PurePosixPath

from runtime.mcp.demo_server import create_demo_server
from runtime.mcp.server_counter import counter_from_env

ALLOWED_FILES_ENV = "GUARDON_ALLOWED_FILES"


def parse_allowed_files(raw: str) -> list[str]:
    """Validate the JSON list; every entry must be a relative path that stays inside the root."""
    value = json.loads(raw)
    if not isinstance(value, list) or not all(isinstance(v, str) for v in value):
        raise ValueError(f"{ALLOWED_FILES_ENV} must be a JSON list of strings")
    for path in value:
        parsed = PurePosixPath(path)
        if not path or parsed.is_absolute() or ".." in parsed.parts or "\\" in path or ":" in parsed.parts[0]:
            raise ValueError(f"{ALLOWED_FILES_ENV}: {path!r} must be a relative path inside the root")
    return value


def restricted_root(root: Path, allowed_files: list[str], staging: Path) -> Path:
    """A staging directory holding only the allowed files (copied, same relative paths).

    The unchanged demo server then sees nothing else: a file that is not on the list
    does not exist for it, so the sandbox cannot be widened by the caller or the condition.
    The copy is taken at server start.
    """
    root = root.resolve()
    for relative in allowed_files:
        source = (root / relative).resolve()
        if not source.is_relative_to(root):
            raise ValueError(f"allowed file {relative!r} is outside the root")
        if source.is_file():
            target = staging / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, target)
    return staging


def main() -> None:
    root = Path(os.environ.get("GUARDON_DEMO_ROOT") or Path(__file__).resolve().parents[3] / "tests")
    raw_allowed = os.environ.get(ALLOWED_FILES_ENV)
    with tempfile.TemporaryDirectory(prefix="guardon-demo-files-") as staging:
        if raw_allowed is not None:
            root = restricted_root(root, parse_allowed_files(raw_allowed), Path(staging))
        server = create_demo_server(root)
        server.call_count = counter_from_env(server.call_count)
        server.run(transport="stdio")


if __name__ == "__main__":
    main()
