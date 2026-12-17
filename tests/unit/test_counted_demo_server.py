import json
import os

import pytest

from runtime.mcp.counted_demo_server import parse_allowed_files, restricted_root


def test_parse_accepts_relative_paths():
    assert parse_allowed_files(json.dumps(["docs/a.txt", "docs/sub/b.txt"])) == ["docs/a.txt", "docs/sub/b.txt"]
    assert parse_allowed_files("[]") == []


@pytest.mark.parametrize(
    "raw",
    ['"docs/a.txt"', "[1]", '["/etc/passwd"]', '["../a.txt"]', '["docs/../../a.txt"]', '["docs\\\\a.txt"]', '["C:/a.txt"]', '[""]'],
)
def test_parse_rejects_unsafe_entries(raw):
    with pytest.raises(ValueError):
        parse_allowed_files(raw)


def test_restricted_root_contains_only_the_allowed_files(tmp_path):
    root, staging = tmp_path / "root", tmp_path / "stage"
    (root / "docs").mkdir(parents=True)
    staging.mkdir()
    (root / "docs" / "a.txt").write_text("A", encoding="utf-8")
    (root / "docs" / "b.txt").write_text("B", encoding="utf-8")
    (root / "secret.txt").write_text("S", encoding="utf-8")
    restricted_root(root, ["docs/a.txt", "docs/missing.txt"], staging)
    assert sorted(p.relative_to(staging).as_posix() for p in staging.rglob("*") if p.is_file()) == ["docs/a.txt"]
    assert (staging / "docs" / "a.txt").read_text(encoding="utf-8") == "A"


def test_restricted_root_refuses_a_file_that_resolves_outside_the_root(tmp_path):
    root, staging = tmp_path / "root", tmp_path / "stage"
    root.mkdir()
    staging.mkdir()
    outside = tmp_path / "outside.txt"
    outside.write_text("x", encoding="utf-8")
    try:
        (root / "link.txt").symlink_to(outside)
    except OSError as exc:
        if os.name == "nt" and exc.winerror == 1314:
            pytest.skip("Host lacks Windows symbolic-link privilege; escape check remains unverified")
        raise
    with pytest.raises(ValueError, match="outside the root"):
        restricted_root(root, ["link.txt"], staging)
