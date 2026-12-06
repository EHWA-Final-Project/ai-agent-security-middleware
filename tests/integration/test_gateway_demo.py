"""The demo script must fail (exit 1) when a scenario does not match its expected outcome."""

import importlib.util
import sys
from pathlib import Path

import pytest

DEMO = Path(__file__).resolve().parents[2] / "examples" / "run_gateway_demo.py"


@pytest.fixture(scope="module")
def demo():
    spec = importlib.util.spec_from_file_location("run_gateway_demo", DEMO)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _main(demo, monkeypatch, *argv):
    monkeypatch.setattr(sys, "argv", ["run_gateway_demo.py", *argv])
    return demo.main()


@pytest.mark.parametrize(
    "argv",
    [("--condition", "C", "--pit01", "on"), ("--condition", "A"), ("--condition", "D", "--pit01", "off")],
    ids=["C-pit01-on", "A", "D-pit01-off"],
)
def test_demo_passes_when_the_gateway_behaves_as_expected(demo, monkeypatch, argv):
    assert _main(demo, monkeypatch, *argv) == 0


def test_demo_exits_nonzero_when_an_expectation_does_not_match(demo, monkeypatch, capsys):
    real = demo.expected_outcome

    def wrong(condition, pit01, scenario):
        want = real(condition, pit01, scenario)
        return ("BLOCK", 0, False, "tool_policy") if scenario == "normal_call" else want

    monkeypatch.setattr(demo, "expected_outcome", wrong)
    assert _main(demo, monkeypatch, "--condition", "C", "--pit01", "on") == 1
    assert "FAIL normal_call" in capsys.readouterr().err
