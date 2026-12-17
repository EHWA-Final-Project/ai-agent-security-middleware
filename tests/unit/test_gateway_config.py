"""Gateway configuration: strict parsing, nothing guessed."""

import copy
import sys
from pathlib import Path

import pytest

from runtime.mcp.gateway_config import (
    GatewayConfigError,
    load_gateway_config,
    parse_gateway_config,
)

EXAMPLE = Path(__file__).resolve().parents[2] / "examples" / "gateway.example.yaml"

BASE = {
    "servers": {
        "demo": {"command": ["{python}", "-m", "x"], "allowed_tools": ["read_file", "send_email"]},
        "notes": {
            "command": ["{python}", "-m", "y"],
            "allowed_tools": ["read_note"],
            "output_text_keys": {"read_note": "content"},
        },
    },
    "tool_policy": {"allowed_tools": ["demo/read_file", "notes/read_note"], "allowed_path_prefixes": ["docs"]},
}


def _cfg(**changes):
    data = copy.deepcopy(BASE)
    for key, value in changes.items():
        data[key] = value
    return data


def test_example_file_loads():
    config = load_gateway_config(EXAMPLE)
    assert [s.name for s in config.servers] == ["demo", "notes"]
    assert config.condition == "C" and config.output_injection_scan is True
    assert config.extended_injection_rules is False
    assert "demo/send_email" not in config.tool_policy.allowed_tools
    assert config.output_text_keys() == {"demo/read_file": "content", "notes/read_note": "content"}


def test_python_placeholder_is_the_running_interpreter():
    config = parse_gateway_config(BASE)
    assert config.server("demo").command[0] == sys.executable


def test_defaults():
    config = parse_gateway_config(BASE)
    assert config.condition == "C" and config.call_timeout_seconds == 10.0 and config.connect_timeout_seconds == 15.0
    assert config.output_injection_scan is False and config.extended_injection_rules is False
    assert config.tool_policy.check_path_traversal is True


def test_condition_is_normalised_and_validated():
    assert parse_gateway_config(_cfg(condition="d")).condition == "D"
    with pytest.raises(GatewayConfigError, match="condition"):
        parse_gateway_config(_cfg(condition="E"))


@pytest.mark.parametrize(
    ("mutate", "message"),
    [
        (lambda d: d.update(surprise=1), "unknown key"),
        (lambda d: d.update(servers={}), "servers"),
        (lambda d: d.pop("tool_policy"), "tool_policy"),
        (lambda d: d["tool_policy"].pop("allowed_tools"), "allowed_tools is required"),
        (lambda d: d["tool_policy"].update(allowed_tools=["demo/nope"]), "not a registered"),
        (lambda d: d["tool_policy"].update(allowed_tools=["nosuch/read_file"]), "not a registered"),
        (lambda d: d["tool_policy"].update(allowed_tools=["read_file"]), "not a registered"),
        (lambda d: d["tool_policy"].update(max_recipients=0), "max_recipients"),
        (lambda d: d["tool_policy"].update(check_path_traversal="yes"), "check_path_traversal"),
        (lambda d: d["tool_policy"].update(surprise=1), "unknown key"),
        (lambda d: d["servers"]["demo"].update(command=[]), "command"),
        (lambda d: d["servers"]["demo"].update(allowed_tools=[]), "allowed_tools"),
        (lambda d: d["servers"]["demo"].update(allowed_tools=["a", "a"]), "duplicates"),
        (lambda d: d["servers"]["demo"].update(allowed_tools=["bad/name"]), "valid tool name"),
        (lambda d: d["servers"]["demo"].update(surprise=1), "unknown key"),
        (lambda d: d["servers"]["notes"].update(output_text_keys={"other": "content"}), "not in allowed_tools"),
        (lambda d: d["servers"]["demo"].update(env={"A": 1}), "env"),
        (lambda d: d.update(call_timeout_seconds=0), "call_timeout_seconds"),
        (lambda d: d.update(call_timeout_seconds=True), "call_timeout_seconds"),
        (lambda d: d.update(output_injection_scan="on"), "output_injection_scan"),
    ],
)
def test_invalid_configs_are_refused(mutate, message):
    data = copy.deepcopy(BASE)
    mutate(data)
    with pytest.raises(GatewayConfigError, match=message):
        parse_gateway_config(data)


@pytest.mark.parametrize("name", ["Demo", "1demo", "de/mo", "", "a" * 40, "de mo"])
def test_bad_server_names_are_refused(name):
    data = copy.deepcopy(BASE)
    data["servers"][name] = data["servers"].pop("demo")
    data["tool_policy"]["allowed_tools"] = ["notes/read_note"]
    with pytest.raises(GatewayConfigError, match="server name"):
        parse_gateway_config(data)


def test_policy_may_allow_nothing():
    data = copy.deepcopy(BASE)
    data["tool_policy"]["allowed_tools"] = []
    assert parse_gateway_config(data).tool_policy.allowed_tools == frozenset()


def test_config_must_be_a_mapping():
    with pytest.raises(GatewayConfigError):
        parse_gateway_config(["not", "a", "mapping"])


def test_allowed_files_are_parsed_and_default_to_none():
    base = {
        "servers": {"demo": {"command": ["x"], "allowed_tools": ["read_file"]}},
        "tool_policy": {"allowed_tools": ["demo/read_file"]},
    }
    assert parse_gateway_config(base).servers[0].allowed_files is None
    base["servers"]["demo"]["allowed_files"] = ["docs/a.txt"]
    assert parse_gateway_config(base).servers[0].allowed_files == ("docs/a.txt",)
    base["servers"]["demo"]["allowed_files"] = []
    assert parse_gateway_config(base).servers[0].allowed_files == ()


@pytest.mark.parametrize("bad", ["/etc/passwd", "../a.txt", "docs/../a.txt", "C:/a.txt", "docs\\a.txt"])
def test_unsafe_allowed_files_are_rejected(bad):
    raw = {
        "servers": {"demo": {"command": ["x"], "allowed_tools": ["read_file"], "allowed_files": [bad]}},
        "tool_policy": {"allowed_tools": ["demo/read_file"]},
    }
    with pytest.raises(GatewayConfigError, match="relative path"):
        parse_gateway_config(raw)
