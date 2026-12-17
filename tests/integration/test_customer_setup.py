"""The customer configuration example loads with the real loader and behaves as documented."""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import anyio
import pytest

from runtime.mcp.gateway_config import (
    GatewayConfigError,
    load_gateway_config,
    parse_gateway_config,
)

EXAMPLE = Path(__file__).resolve().parents[2] / "examples" / "customer"


def _verifier():
    spec = importlib.util.spec_from_file_location("verify_customer_setup", EXAMPLE / "verify_customer_setup.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def test_customer_config_loads_and_keeps_email_out_of_the_call_list():
    config = load_gateway_config(EXAMPLE / "gateway.customer.yaml")
    assert "files/send_email" not in config.tool_policy.allowed_tools
    assert "send_email" in config.server("files").allowed_tools  # registered, shown, not callable


@pytest.mark.parametrize("condition", ["A", "B", "C", "D"])
def test_customer_calls_end_as_documented(condition):
    log = anyio.run(_verifier().run, condition)
    failed = [e["call"] for e in log if "call" in e and not e["ok"]]
    assert failed == []


def test_policy_naming_an_unregistered_tool_is_refused():
    raw = {
        "servers": {"files": {"command": ["x"], "allowed_tools": ["read_file"]}},
        "tool_policy": {"allowed_tools": ["files/send_email"]},
    }
    with pytest.raises(GatewayConfigError):
        parse_gateway_config(raw)
