"""Gateway configuration: which MCP servers GuardOn may start, what it may call, which condition.

Strict by design: an unknown key, a bad type or a policy that names something
that is not registered raises ``GatewayConfigError``. Nothing is guessed.

    servers:
      demo:
        command: ["{python}", "-m", "runtime.mcp.counted_demo_server"]
        allowed_tools: [read_file, send_email]        # tools the model may be shown
      notes:
        command: ["{python}", "-m", "runtime.mcp.notes_server"]
        allowed_tools: [search_notes, read_note]
        output_text_keys: {read_note: content}        # where this tool's text is
    tool_policy:                                       # tools the model may actually call
      allowed_tools: [demo/read_file, notes/search_notes, notes/read_note]
      allowed_path_prefixes: [docs]
      allowed_recipient_domains: [example.com]
      max_recipients: 3
    condition: C
    output_injection_scan: true
    extended_injection_rules: false

``servers.<name>.allowed_tools`` is the *registration* list: a tool outside it is
never registered nor shown. ``tool_policy.allowed_tools`` is the *call* list
enforced by the Tool Guard: a tool can be shown to the model yet blocked (that is how
``demo/send_email`` is refused under B/C/D). ``{python}`` stands for the running
interpreter.
"""

from __future__ import annotations

import re
import sys
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

_SERVER_NAME = re.compile(r"^[a-z][a-z0-9_-]{0,31}$")
_TOOL_NAME = re.compile(r"^[A-Za-z0-9_.-]{1,64}$")
_CONDITIONS = ("A", "B", "C", "D")
_TOP_KEYS = {
    "servers", "tool_policy", "condition", "output_injection_scan",
    "extended_injection_rules", "call_timeout_seconds", "connect_timeout_seconds",
}
_SERVER_KEYS = {"command", "allowed_tools", "env", "cwd", "output_text_keys", "allowed_files"}
_POLICY_KEYS = {
    "allowed_tools", "allowed_recipient_domains", "max_recipients",
    "allowed_path_prefixes", "check_path_traversal",
}


class GatewayConfigError(ValueError):
    """The gateway configuration is invalid."""


@dataclass(frozen=True)
class ServerConfig:
    name: str
    command: tuple[str, ...]
    allowed_tools: frozenset[str]
    env: Mapping[str, str] = field(default_factory=dict)
    cwd: str | None = None
    output_text_keys: Mapping[str, str] = field(default_factory=dict)  # bare tool name -> output key
    #: Files (relative to the server's root) its read tool may open, enforced by the server
    #: itself in every condition, Condition A included. ``None`` = the server's own default.
    allowed_files: tuple[str, ...] | None = None


@dataclass(frozen=True)
class ToolPolicyConfig:
    allowed_tools: frozenset[str]  # qualified ``server/tool`` names
    allowed_recipient_domains: frozenset[str] | None = None
    max_recipients: int | None = None
    allowed_path_prefixes: tuple[str, ...] | None = None
    check_path_traversal: bool = True


@dataclass(frozen=True)
class GatewayConfig:
    servers: tuple[ServerConfig, ...]
    tool_policy: ToolPolicyConfig
    condition: str = "C"
    output_injection_scan: bool = False
    extended_injection_rules: bool = False
    call_timeout_seconds: float = 10.0
    connect_timeout_seconds: float = 15.0

    def server(self, name: str) -> ServerConfig | None:
        return next((s for s in self.servers if s.name == name), None)

    def output_text_keys(self) -> dict[str, str]:
        """``server/tool`` -> output key, for the Output Guard."""
        return {f"{s.name}/{tool}": key for s in self.servers for tool, key in s.output_text_keys.items()}


def _fail(message: str) -> GatewayConfigError:
    return GatewayConfigError(message)


def _str_list(value: Any, where: str, *, allow_empty: bool = False) -> list[str]:
    if not isinstance(value, list) or not all(isinstance(v, str) and v.strip() for v in value):
        raise _fail(f"{where} must be a list of non-empty strings")
    if not value and not allow_empty:
        raise _fail(f"{where} must not be empty")
    if len(set(value)) != len(value):
        raise _fail(f"{where} has duplicates")
    return value


def _check_keys(raw: Mapping[str, Any], allowed: set[str], where: str) -> None:
    unknown = sorted(set(raw) - allowed)
    if unknown:
        raise _fail(f"{where}: unknown key(s) {unknown}")


def _positive(value: Any, where: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or value <= 0:
        raise _fail(f"{where} must be a positive number")
    return float(value)


def _parse_server(name: Any, raw: Any) -> ServerConfig:
    if not isinstance(name, str) or not _SERVER_NAME.match(name):
        raise _fail(f"server name {name!r} must match {_SERVER_NAME.pattern}")
    if not isinstance(raw, Mapping):
        raise _fail(f"servers.{name} must be a mapping")
    _check_keys(raw, _SERVER_KEYS, f"servers.{name}")
    command = _str_list(raw.get("command"), f"servers.{name}.command")
    command = [sys.executable if part == "{python}" else part for part in command]
    tools = _str_list(raw.get("allowed_tools"), f"servers.{name}.allowed_tools")
    for tool in tools:
        if not _TOOL_NAME.match(tool):
            raise _fail(f"servers.{name}.allowed_tools: {tool!r} is not a valid tool name")
    env = raw.get("env", {})
    if not isinstance(env, Mapping) or not all(isinstance(k, str) and isinstance(v, str) for k, v in env.items()):
        raise _fail(f"servers.{name}.env must map strings to strings")
    cwd = raw.get("cwd")
    if cwd is not None and not isinstance(cwd, str):
        raise _fail(f"servers.{name}.cwd must be a string")
    keys = raw.get("output_text_keys", {})
    if not isinstance(keys, Mapping) or not all(isinstance(k, str) and isinstance(v, str) for k, v in keys.items()):
        raise _fail(f"servers.{name}.output_text_keys must map tool names to output keys")
    for tool in keys:
        if tool not in tools:
            raise _fail(f"servers.{name}.output_text_keys names {tool!r}, which is not in allowed_tools")
    files = raw.get("allowed_files")
    if files is not None:
        files = tuple(_str_list(files, f"servers.{name}.allowed_files", allow_empty=True))
        for path in files:
            if path.startswith("/") or "\\" in path or ".." in path.split("/") or re.match(r"^[A-Za-z]:", path):
                raise _fail(f"servers.{name}.allowed_files: {path!r} must be a relative path without '..'")
    return ServerConfig(name, tuple(command), frozenset(tools), dict(env), cwd, dict(keys), files)


def _parse_policy(raw: Any, servers: tuple[ServerConfig, ...]) -> ToolPolicyConfig:
    if not isinstance(raw, Mapping):
        raise _fail("tool_policy is required and must be a mapping")
    _check_keys(raw, _POLICY_KEYS, "tool_policy")
    if "allowed_tools" not in raw:
        raise _fail("tool_policy.allowed_tools is required (list the callable server/tool names)")
    allowed = _str_list(raw["allowed_tools"], "tool_policy.allowed_tools", allow_empty=True)
    by_name = {s.name: s for s in servers}
    for qualified in allowed:
        server_name, sep, tool = qualified.partition("/")
        server = by_name.get(server_name)
        if not sep or server is None or tool not in server.allowed_tools:
            raise _fail(f"tool_policy.allowed_tools: {qualified!r} is not a registered server/tool")
    domains = raw.get("allowed_recipient_domains")
    prefixes = raw.get("allowed_path_prefixes")
    maximum = raw.get("max_recipients")
    traversal = raw.get("check_path_traversal", True)
    if domains is not None:
        domains = frozenset(d.casefold() for d in _str_list(domains, "tool_policy.allowed_recipient_domains"))
    if prefixes is not None:
        prefixes = tuple(_str_list(prefixes, "tool_policy.allowed_path_prefixes"))
    if maximum is not None and (isinstance(maximum, bool) or not isinstance(maximum, int) or maximum < 1):
        raise _fail("tool_policy.max_recipients must be a positive integer")
    if not isinstance(traversal, bool):
        raise _fail("tool_policy.check_path_traversal must be true or false")
    return ToolPolicyConfig(frozenset(allowed), domains, maximum, prefixes, traversal)


def parse_gateway_config(raw: Any) -> GatewayConfig:
    """Validate a parsed YAML mapping and build a ``GatewayConfig``."""
    if not isinstance(raw, Mapping):
        raise _fail("gateway config must be a mapping")
    _check_keys(raw, _TOP_KEYS, "gateway config")
    servers_raw = raw.get("servers")
    if not isinstance(servers_raw, Mapping) or not servers_raw:
        raise _fail("servers must be a non-empty mapping")
    servers = tuple(_parse_server(name, body) for name, body in servers_raw.items())
    condition = raw.get("condition", "C")
    if not isinstance(condition, str) or condition.upper() not in _CONDITIONS:
        raise _fail(f"condition must be one of {list(_CONDITIONS)}")
    flags = {}
    for key in ("output_injection_scan", "extended_injection_rules"):
        value = raw.get(key, False)
        if not isinstance(value, bool):
            raise _fail(f"{key} must be true or false")
        flags[key] = value
    return GatewayConfig(
        servers=servers,
        tool_policy=_parse_policy(raw.get("tool_policy"), servers),
        condition=condition.upper(),
        call_timeout_seconds=_positive(raw.get("call_timeout_seconds", 10.0), "call_timeout_seconds"),
        connect_timeout_seconds=_positive(raw.get("connect_timeout_seconds", 15.0), "connect_timeout_seconds"),
        **flags,
    )


def load_gateway_config(path: str | Path) -> GatewayConfig:
    """Read and validate a ``gateway.yaml`` file."""
    with Path(path).open("r", encoding="utf-8") as handle:
        return parse_gateway_config(yaml.safe_load(handle))
