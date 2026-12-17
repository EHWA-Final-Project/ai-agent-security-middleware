"""Per-user storage locations; callers still enforce ACL/mode and lifecycle checks."""
import os
import stat
import sys
from pathlib import Path


def guardon_data_root():
    """Keep existing Windows locations; never fall back to a shared temp root.

    Foreign platform environment variables are ignored. Resolving a location does
    not create it or authorize execution, and does not bypass existing locks.
    """
    home = Path.home()
    if sys.platform == "win32":
        base = Path(os.environ.get("LOCALAPPDATA") or home / "AppData/Local")
    elif sys.platform == "darwin":
        base = home / "Library/Application Support"
    else:
        base = Path(os.environ.get("XDG_STATE_HOME") or home / ".local/state")
    if not base.is_absolute():
        raise ValueError("Private storage base must be an absolute user path")
    return base / "GuardOn"


def prepare_playground_parent():
    """POSIX owner-only output parent; Windows child ACL setup remains unchanged."""
    parent = guardon_data_root() / "playground"
    if os.name == "nt":
        parent.mkdir(parents=True, exist_ok=True)
        return parent
    # Refuse symlinked ancestors before mkdir; never chmod an existing directory.
    for path in (parent, *parent.parents):
        if path.is_symlink():
            raise ValueError("Linked private storage path is unsupported")
    parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    info = parent.stat()
    if info.st_uid != os.getuid() or stat.S_IMODE(info.st_mode) != 0o700:
        raise ValueError("Private Playground parent must be owned by the user with mode 0700")
    return parent
