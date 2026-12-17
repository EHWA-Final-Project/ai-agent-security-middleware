"""Platform location selection is separate from private-storage authorization."""
import os
import subprocess
import sys
from pathlib import Path

import pytest

from evaluation import private_paths


@pytest.mark.parametrize("platform,suffix", [
    ("win32", "AppData/Local/GuardOn"),
    ("darwin", "Library/Application Support/GuardOn"),
    ("linux", ".local/state/GuardOn"),
])
def test_missing_platform_environment_has_per_user_location(monkeypatch, tmp_path, platform, suffix):
    monkeypatch.setattr(private_paths.sys, "platform", platform)
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    monkeypatch.delenv("LOCALAPPDATA", raising=False)
    monkeypatch.delenv("XDG_STATE_HOME", raising=False)
    assert private_paths.guardon_data_root() == tmp_path / suffix


def test_foreign_environment_does_not_redirect_macos(monkeypatch, tmp_path):
    monkeypatch.setattr(private_paths.sys, "platform", "darwin")
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    monkeypatch.setenv("LOCALAPPDATA", "relative-windows-path")
    monkeypatch.setenv("XDG_STATE_HOME", "relative-linux-path")
    assert private_paths.guardon_data_root() == tmp_path / "Library/Application Support/GuardOn"


@pytest.mark.parametrize("platform,key", [("win32", "LOCALAPPDATA"), ("linux", "XDG_STATE_HOME")])
def test_relative_private_base_is_rejected(monkeypatch, platform, key):
    monkeypatch.setattr(private_paths.sys, "platform", platform)
    monkeypatch.setenv(key, "relative-path")
    with pytest.raises(ValueError, match="absolute"):
        private_paths.guardon_data_root()


def test_readiness_import_without_localappdata():
    root = Path(__file__).resolve().parents[2]
    env = dict(os.environ, PYTHONPATH=os.pathsep.join(str(root / p) for p in ("src", "shared", "examples")))
    env.pop("LOCALAPPDATA", None)
    result = subprocess.run([sys.executable, "-c", "import run_gateway_readiness"],
                            env=env, capture_output=True, timeout=30, check=False)
    assert result.returncode == 0, result.stderr.decode(errors="replace")


@pytest.mark.skipif(os.name == "nt", reason="POSIX ownership/mode contract; Windows uses ACLs")
def test_posix_parent_is_private_and_existing_broad_parent_refused(tmp_path, monkeypatch):
    monkeypatch.setattr(private_paths, "guardon_data_root", lambda: tmp_path)
    parent = private_paths.prepare_playground_parent()
    assert parent.stat().st_mode & 0o777 == 0o700
    parent.chmod(0o755)
    with pytest.raises(ValueError, match="0700"):
        private_paths.prepare_playground_parent()
    assert parent.stat().st_mode & 0o777 == 0o755
