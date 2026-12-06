"""Synthetic privacy/desktop/native-output checks; no model or Gateway execution."""

import io
import os
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace
from uuid import uuid4

import pytest

from evaluation import private_output
from evaluation.external_mcp_cli import parser, validate_options
from evaluation.native_logs import private_native_logs
from evaluation.private_presenter import window_presenter


@pytest.mark.skipif(os.name != "nt", reason="Windows ACL contract")
def test_actual_new_acl_and_existing_directory_rejection(tmp_path):
    if "GUARDON_TEST_PRIVATE_PARENT" not in os.environ:
        pytest.skip("Positive ACL test requires an existing restricted parent")
    target = Path(os.environ["GUARDON_TEST_PRIVATE_PARENT"]) / ("synthetic-privacy-test-" + uuid4().hex)
    assert private_output.allocate_private_directory(target) == target
    private_output.verify_private_directory(target)
    assert not list(target.iterdir())
    with pytest.raises(ValueError):
        private_output.allocate_private_directory(target)


@pytest.mark.skipif(os.name != "nt", reason="Windows ACL contract")
def test_actual_missing_parent_fails_without_creating_tree(tmp_path):
    target = tmp_path / "missing" / "child"
    with pytest.raises(ValueError):
        private_output.allocate_private_directory(target)
    assert not target.parent.exists()


@pytest.mark.parametrize("stdout,code", [(b"", 0), (b"VERIFIED", 1), (b"unverified", 0)])
def test_verification_failures_do_not_authorize_writes(tmp_path, monkeypatch, stdout, code):
    monkeypatch.setattr(private_output.subprocess, "run", lambda *a, **kw: SimpleNamespace(returncode=code, stdout=stdout))
    with pytest.raises(ValueError):
        private_output.allocate_private_directory(tmp_path / "attempt")
    assert not (tmp_path / "attempt").exists()


def test_native_subprocess_and_python_logs_are_private(tmp_path, capsys):
    path = tmp_path / "synthetic.log"
    with path.open("w", encoding="utf-8") as log, private_native_logs(log):
        print("SYNTHETIC_PYTHON")
        os.write(2, b"SYNTHETIC_NATIVE\n")
        subprocess.run([sys.executable, "-c", "import os; os.write(1,b'SYNTHETIC_CHILD\\n')"], check=True)
        with pytest.raises(ValueError, match="Concurrent"), private_native_logs(log):
            pytest.fail("must not nest")
    public = capsys.readouterr()
    assert "SYNTHETIC" not in public.out + public.err
    private = path.read_text()
    assert all(token in private for token in ("SYNTHETIC_PYTHON", "SYNTHETIC_NATIVE", "SYNTHETIC_CHILD"))


def test_capture_restores_descriptors_after_failure(tmp_path):
    with (tmp_path / "synthetic.log").open("w") as log:
        with pytest.raises(RuntimeError), private_native_logs(log):
            raise RuntimeError("synthetic")
        with private_native_logs(log):
            os.write(1, b"second capture succeeds\n")


@pytest.mark.parametrize("ack", [True, False])
def test_window_requires_explicit_button_action(monkeypatch, ack, capsys):
    buttons = {}
    class Root:
        def title(self, *a): pass
        def protocol(self, *a): pass
        def mainloop(self):
            buttons["I have read this exact response" if ack else "Close without acknowledgement"]()
        def quit(self): pass
        def destroy(self): pass
    class Widget:
        def __init__(self, *a, **kw):
            if "command" in kw:
                buttons[kw["text"]] = kw["command"]
        def pack(self): pass
        def insert(self, position, text): self.text = text
        def get(self, *a): return self.text
        def configure(self, **kw): pass
        def bind(self, *a): pass
    monkeypatch.setitem(sys.modules, "tkinter", SimpleNamespace(Tk=Root, Label=Widget, Button=Widget))
    monkeypatch.setitem(sys.modules, "tkinter.scrolledtext", SimpleNamespace(ScrolledText=Widget))
    receipt = window_presenter()("synthetic private text")
    assert (receipt is not None) is ack
    assert capsys.readouterr().out == ""


def test_private_flags_cannot_enable_mapping_or_fixture_execution(tmp_path):
    args = parser().parse_args(["validate", "--backend", "mapping-only", "--dataset-root", str(tmp_path),
                               "--output-dir", str(tmp_path / "out"), "--private-viewer", "window"])
    with pytest.raises(ValueError, match="only to actual"):
        validate_options(args)


def test_native_capture_requires_real_private_stream():
    with pytest.raises((io.UnsupportedOperation, AttributeError)), private_native_logs(io.StringIO()):
        pytest.fail("no capture without descriptor")


@pytest.mark.skipif(os.name != "nt", reason="Windows ACL contract")
def test_existing_unprotected_temp_is_not_private(tmp_path):
    with pytest.raises(ValueError):
        private_output.verify_private_directory(tmp_path)


@pytest.mark.parametrize("path", [r"\\server\share\output", "C:/output:stream"])
def test_redirected_path_forms_rejected_before_acl_call(monkeypatch, path):
    monkeypatch.setattr(private_output.subprocess, "run", lambda *a, **kw: pytest.fail("must reject before subprocess"))
    with pytest.raises(ValueError):
        private_output.allocate_private_directory(path)
