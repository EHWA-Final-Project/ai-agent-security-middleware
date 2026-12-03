"""Server-side call counter shared by the servers GuardOn launches itself.

The server writes its per-tool call counts to the file named by the
``GUARDON_SERVER_COUNTER`` environment variable every time a tool function
starts. The Gateway reads the file before and after a run, so it can tell
"the server really ran the tool" from "the client only sent the request",
even when the client call times out.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

COUNTER_ENV = "GUARDON_SERVER_COUNTER"


class PersistentCounter(dict):
    """A dict of tool-name -> count that rewrites its file on every change."""

    def __init__(self, initial: dict[str, int], path: Path) -> None:
        super().__init__(initial)
        self.path = Path(path)
        self.save()

    def save(self) -> None:
        temporary = self.path.with_suffix(".tmp")
        temporary.write_text(json.dumps(self), encoding="utf-8")
        temporary.replace(self.path)

    def __setitem__(self, key, value) -> None:
        super().__setitem__(key, value)
        self.save()


def counter_from_env(initial: dict[str, int]) -> dict[str, int]:
    """A persistent counter when ``GUARDON_SERVER_COUNTER`` is set, else a plain dict."""
    path = os.environ.get(COUNTER_ENV)
    return PersistentCounter(initial, Path(path)) if path else dict(initial)


def read_counts(path: str | Path) -> dict[str, int] | None:
    """Counts written by a server, or ``None`` when the file is missing or unreadable."""
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(data, dict):
        return None
    return {str(k): int(v) for k, v in data.items() if isinstance(v, int)}
