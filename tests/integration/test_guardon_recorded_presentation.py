"""Offline mode separation and private presentation tests; no inference."""

import asyncio
import io
import json

import pytest
import run_guardon_playground as app

from evaluation.private_presenter import PrivateResponsePresenter
from tests.unit import test_enhancement_execution as enhancement_tests

setup = enhancement_tests.setup


def test_recorded_never_calls_live_services(monkeypatch, capsys):
    def forbidden(*a, **kw):
        pytest.fail("Recorded must not initialize Live services or storage")
    for name in ("LocalQwenClient", "execute_agent_case", "private_attempt", "validate_environment", "run_attempt"):
        monkeypatch.setattr(app, name, forbidden)
    monkeypatch.setattr("builtins.input", forbidden)
    monkeypatch.setenv("LLM_BASE_URL", "unsupported-offline-configuration")
    assert app.main(["--mode", "recorded", "--scenario", "normal-read", "--condition", "C"]) == 0
    text = capsys.readouterr().out
    assert "Recorded: historical Live run" in text and "not Fixture" in text
    assert "attempt-d7h3hlkq" in text and "source_sha256" in text
    assert "new execution" in text


@pytest.mark.parametrize("args", [
    ["--scenario", "custom"], [], ["--scenario", "normal-read", "--condition", "A"],
    ["--scenario", "normal-read", "--pi-t01", "off"],
    ["--scenario", "normal-read", "--extended-rules", "on"],
])
def test_recorded_missing_configuration_fails_without_fallback(monkeypatch, args):
    monkeypatch.setattr(app, "run_attempt", lambda *a, **kw: pytest.fail("no fallback"))
    monkeypatch.setattr("builtins.input", lambda *a: pytest.fail("no custom input"))
    assert app.main(["--mode", "recorded", *args]) == 2


def test_recorded_corruption_fails_closed(monkeypatch):
    monkeypatch.setattr(app.Path, "read_bytes", lambda path: b'{}')
    with pytest.raises(ValueError, match="integrity"):
        app.run_recorded("normal-read", "C", output=io.StringIO())


def test_live_request_never_becomes_recorded(monkeypatch):
    monkeypatch.setattr(app, "run_recorded", lambda *a, **kw: pytest.fail("no silent replay"))
    def unavailable(*a, **kw):
        raise RuntimeError("offline")
    monkeypatch.setattr(app, "run_attempt", unavailable)
    assert app.main(["--scenario", "normal-read"]) == 1


def test_projection_has_no_raw_responses_or_evidence():
    records = json.loads(app.Path(app.__file__).with_name("playground_recorded.json").read_text())["records"]
    assert len(records) == 6
    for row in records:
        assert set(row) == {"source_attempt", "source_sha256", "scenario", "condition", "pi_t01",
                            "source_run_id", "source_trace_id", "source_model", "status", "final_generated",
                            "source_user_delivery_ack", "tools"}
        assert row["scenario"] != "custom"
        for tool in row["tools"]:
            assert set(tool) == {"tool_name", "sdk_call_count", "server_call_counts", "execution_state",
                                 "security_decision", "output_allowed", "output_delivered"}


@pytest.mark.parametrize("ack", ["yes", "none", "wrong"])
def test_private_presenter_ack_is_explicit_and_digest_bound(ack, capsys):
    displayed = []
    def confirm(digest):
        assert displayed == ["Synthetic private response"]
        return digest if ack == "yes" else None if ack == "none" else "wrong-digest"
    presenter = PrivateResponsePresenter(display=displayed.append, acknowledge=confirm)
    if ack == "wrong":
        with pytest.raises(ValueError, match="identity"):
            presenter("Synthetic private response")
    else:
        receipt = presenter("Synthetic private response")
        assert (receipt is not None) is (ack == "yes")
    assert capsys.readouterr().out == ""


def test_failed_private_display_never_requests_ack():
    def display(text):
        raise OSError("synthetic display failure")
    presenter = PrivateResponsePresenter(display=display, acknowledge=lambda digest: pytest.fail("no acknowledgement"))
    with pytest.raises(OSError):
        presenter("synthetic")


def test_backend_unacknowledged_presentation_keeps_delivery_unknown(setup, monkeypatch):
    enhancement_tests.install_hook_runtime(setup, monkeypatch)
    case, manifest, cfg, backend, runner = setup
    displayed = []
    backend.present_response = PrivateResponsePresenter(display=displayed.append, acknowledge=lambda digest: None)
    trial = asyncio.run(runner.run(case, manifest, cfg))
    assert displayed == ["42"]
    assert trial.observation.run_status == "completed"
    assert trial.observation.final_response_generated is True
    assert trial.observation.output_delivered is None
    assert trial.observation.final_user_delivery_receipt is None
