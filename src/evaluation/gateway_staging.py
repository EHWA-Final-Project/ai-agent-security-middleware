"""Windows caller-owned asset validation and child temporary-root preflight."""
import ctypes
import json
import os
import re
import runpy
import stat
import tempfile
from contextlib import contextmanager
from hashlib import sha256
from pathlib import Path, PurePosixPath

from evaluation.private_output import verify_private_directory


def asset_names(names):
    if not isinstance(names, (list, tuple)) or len(set(names)) != len(names):
        raise ValueError("Exact asset list required")
    for name in names:
        if not isinstance(name, str):
            raise TypeError("Asset names must be strings")
        parts = name.split("/")
        if (len(parts) < 2 or parts[0] != "docs" or PurePosixPath(name).as_posix() != name
                or any(not p or p in {".", ".."} or p.endswith((".", " "))
                       or re.search(r'[<>:"\\|?*\x00-\x1f]', p)
                       or re.fullmatch(r"(?i)(con|prn|aux|nul|com[1-9]|lpt[1-9])(\..*)?", p) for p in parts)):
            raise ValueError("Unsupported asset path")
    return tuple(names)


def validate_assets(root, names):
    names = asset_names(names)
    verify_private_directory(root)
    files = {}
    for path in Path(root).rglob("*"):
        info = path.lstat()
        if path.is_symlink() or path.is_junction() or getattr(info, "st_file_attributes", 0) & 0x400:
            raise ValueError("Linked asset paths are unsupported")
        if stat.S_ISDIR(info.st_mode):
            continue
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
            raise ValueError("Require ordinary non-hardlinked files")
        relative = path.relative_to(root).as_posix()
        if relative not in names:
            raise ValueError("Unlisted input asset")
        files[relative] = sha256(path.read_bytes()).hexdigest()
    if set(files) != set(names):
        raise ValueError("Missing input asset")
    return files


@contextmanager
def locked_assets(root, names):
    """Deny ordinary Windows write/delete opens until server staging and session close.

    This is not a sandbox against administrators or hostile same-account ACL changes.
    """
    hashes = validate_assets(root, names)
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    create = kernel.CreateFileW
    create.argtypes = [ctypes.c_wchar_p, ctypes.c_uint32, ctypes.c_uint32, ctypes.c_void_p,
                       ctypes.c_uint32, ctypes.c_uint32, ctypes.c_void_p]
    create.restype = ctypes.c_void_p
    close = kernel.CloseHandle
    close.argtypes = [ctypes.c_void_p]
    handles = []
    try:
        for path in [Path(root), *sorted(Path(root).rglob("*"))]:
            handle = create(str(path), 0x80000000, 1, None, 3, 0x02000000, None)
            if handle == ctypes.c_void_p(-1).value:
                raise OSError(ctypes.get_last_error(), "Cannot lock controlled assets")
            handles.append(handle)
        if validate_assets(root, names) != hashes:
            raise ValueError("Assets changed during lock acquisition")
        yield hashes
        if validate_assets(root, names) != hashes:
            raise ValueError("Assets changed during execution")
    finally:
        for handle in reversed(handles):
            close(handle)


def verify_staged(temp_root, hashes):
    verify_private_directory(temp_root)
    record = json.loads((temp_root / "child_attestation.json").read_text())
    if record != {"temporary_root_verified": True}:
        raise ValueError("Missing child preflight")
    stages = list(temp_root.glob("guardon-demo-files-*"))
    if len(stages) != 1 or stages[0].is_symlink() or stages[0].is_junction():
        raise ValueError("Actual child staging directory unavailable")
    # Fresh CPython staging remains under the preverified restricted parent.
    actual = {p.relative_to(stages[0]).as_posix(): sha256(p.read_bytes()).hexdigest()
              for p in stages[0].rglob("*") if p.is_file()}
    if actual != hashes:
        raise ValueError("Child staged files differ from validated assets")
    with (temp_root / "staging_verification.json").open("x", encoding="utf-8") as handle:
        json.dump({"actual_child_staging_verified": True, "asset_sha256": actual,
                   "stage_name": stages[0].name}, handle)


def child_main():
    expected = Path(os.environ["GUARDON_PROTECTED_TEMP"])
    verify_private_directory(expected)
    actual = Path(tempfile.gettempdir())
    if actual.resolve() != expected.resolve():
        raise ValueError("Child temporary directory differs from protected root")
    validate_assets(Path(os.environ["GUARDON_DEMO_ROOT"]), json.loads(os.environ["GUARDON_ALLOWED_FILES"]))
    with (expected / "child_attestation.json").open("x", encoding="utf-8") as handle:
        json.dump({"temporary_root_verified": True}, handle)
    # No alternate server or guards: invoke the unchanged reviewed upstream launcher.
    runpy.run_module("runtime.mcp.counted_demo_server", run_name="__main__")


if __name__ == "__main__":
    child_main()
