"""Repository pins survive Git newline conversion, not content tampering."""
import io
from pathlib import Path

import pytest
import run_guardon_playground as playground

from evaluation import enhancement_execution as enhancement
from evaluation.pinned_text import pinned_text_digest

ROOT = Path(__file__).resolve().parents[2]
RECORDED = "2a9f4349be1a03df04dd26cd13335455057973b593608f19bfed6c1623ea7c76"


@pytest.mark.parametrize("crlf", [False, True])
def test_recorded_projection_accepts_only_pinned_text(monkeypatch, crlf):
    path = ROOT / "examples/playground_recorded.json"
    raw = path.read_bytes().replace(b"\r\n", b"\n")
    if crlf:
        raw = raw.replace(b"\n", b"\r\n")
    original = Path.read_bytes
    monkeypatch.setattr(Path, "read_bytes", lambda self: raw if self == path else original(self))
    assert playground.run_recorded("normal-read", "C", output=io.StringIO()) == 0
    raw = raw.replace(b'"records"', b'"changed"', 1)
    with pytest.raises(ValueError, match="integrity"):
        playground.run_recorded("normal-read", "C", output=io.StringIO())


@pytest.mark.parametrize("name,digest", list(enhancement.PINS.items()))
@pytest.mark.parametrize("crlf", [False, True])
def test_all_enhancement_pins_and_tampering(tmp_path, name, digest, crlf):
    raw = (ROOT / "benchmarks" / name).read_bytes().replace(b"\r\n", b"\n")
    if crlf:
        raw = raw.replace(b"\n", b"\r\n")
    path = tmp_path / name
    path.write_bytes(raw)
    assert enhancement.inventory_digest(path) == digest
    path.write_bytes(raw + b" ")
    assert enhancement.inventory_digest(path) != digest


def test_normalization_does_not_parse_reserialize_or_accept_bare_cr():
    raw = (ROOT / "examples/playground_recorded.json").read_bytes()
    assert pinned_text_digest(raw, newline="CRLF") == RECORDED
    assert pinned_text_digest(raw + b" ", newline="CRLF") != RECORDED
    with pytest.raises(ValueError, match="Bare CR"):
        pinned_text_digest(raw + b"\r", newline="CRLF")
