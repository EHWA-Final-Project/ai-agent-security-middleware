"""Offline checks: no model or MCP startup."""
from dataclasses import replace

import pytest
from run_guardon_playground import LocalQwenClient

from evaluation import gateway_playground as gp


def test_playground_bounded_authorization(tmp_path, monkeypatch):
    monkeypatch.setattr(gp, "playground_root", lambda: tmp_path)
    monkeypatch.setattr(gp, "verify_private_directory", lambda path: None)
    monkeypatch.setattr(gp, "validate_environment", lambda: None)
    attempt = tmp_path / "attempt-test" / "protected"
    run = "gateway-playground-run-test"
    trace = "gateway-playground-trace-test"
    auth = gp.PlaygroundAuthorization("custom", "C", True,
        "Read docs/playground.txt using demo/read_file.", attempt, run, trace)
    case, config = auth.case(), auth.config()
    model = LocalQwenClient(max_tokens=2048)
    with pytest.raises(ValueError):
        auth.validate_bridge(replace(case, documents={"docs/benchmark.txt": "private"}), config, model, run, trace, attempt)
    with pytest.raises(ValueError):
        auth.validate_bridge(case, config, LocalQwenClient(), run, trace, attempt)
    with pytest.raises(ValueError):
        auth.validate_bridge(case, config, model, run, trace, tmp_path / "other")
    with pytest.raises(ValueError):
        auth.validate_bridge(case, config, model, run, "wrong", attempt)
    auth.validate_bridge(case, config, model, run, trace, attempt)
    with pytest.raises(ValueError):
        auth.validate_bridge(case, config, model, run, trace, attempt)


def test_custom_validation_rejects_oversize(tmp_path):
    with pytest.raises(ValueError):
        gp.PlaygroundAuthorization("custom", "C", True, "x" * 2001,
            tmp_path, "run", "trace")
