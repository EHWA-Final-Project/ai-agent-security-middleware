"""MCP Gateway: connect to allowed MCP servers and put the Security Core around them.

    user / Agent -> GatewayHost -> MCP ClientSession -> allowed MCP server
                       |  discovery: allow list, name check, description check (before the model)
                       |  per run: input/context guards -> ToolPolicy + schema -> SDK call -> Output Guard
                       +-> GatewayRunResult(runtime result, ``gateway`` block)

The Runtime execution contract is not touched: ``GatewayHost.run`` calls the
existing ``RuntimeAdapter().run`` with executors this class registers and a
security factory built from the configured condition.

Usage (the Runtime call is synchronous, so run it in a worker thread)::

    async with BlockingPortal() as portal:               # bound to the loop that owns the sessions
        async with GatewayHost(config, portal) as gw:
            specs = gw.model_tool_specs(turn=1)          # what the model may read
            result = await gw.arun(request)              # GatewayRunResult

The portal must belong to the same event loop as the MCP sessions (``BlockingPortal()``
inside the running loop, as the Agent example does), not ``start_blocking_portal()``.
"""

from __future__ import annotations

import os
import tempfile
from contextlib import AsyncExitStack, suppress
from dataclasses import asdict, dataclass, field
from functools import partial
from pathlib import Path
from typing import Any, Self

import anyio
from anyio.from_thread import BlockingPortal
from enums import Decision, ExecutionState
from mcp import ClientSession
from mcp.client.stdio import StdioServerParameters, stdio_client

from evidence.collector import EvidenceCollector
from evidence.sqlite_repository import SQLiteEvidenceRepository
from runtime.adapter import RuntimeAdapter
from runtime.dto import RuntimeRequest
from runtime.mcp.executor import MCPToolExecutor
from runtime.mcp.gateway_config import GatewayConfig, ServerConfig
from runtime.mcp.server_counter import COUNTER_ENV, read_counts
from runtime.runner import RuntimeRunResult
from security.plugins.guards.description_check import (
    NEUTRAL_DESCRIPTION,
    NEUTRALIZED,
    QUARANTINED,
    check_description,
    sha256_text,
)
from security.plugins.guards.tool_guard import ToolPolicy
from security.policy.conditions import load_condition, make_condition_security_factory

#: ``description_action`` / ``model_exposure`` values
OFF = "off"  # condition A: no check
NOT_CHECKED = "not_checked"  # tool refused before any check (not on the allow list, bad name)
ORIGINAL, NEUTRALIZED_EXPOSURE, WITHHELD, NOT_LISTED = "original", "neutralized", "withheld", "not_listed"


def default_server_env() -> dict[str, str]:
    """Environment for a server process: the parent's, plus this repository's import paths."""
    src = Path(__file__).resolve().parents[2]
    paths = [str(src)]
    shared = src.parent / "shared"
    if shared.is_dir():
        paths.append(str(shared))
    existing = os.environ.get("PYTHONPATH")
    if existing:
        paths.append(existing)
    return {**os.environ, "PYTHONPATH": os.pathsep.join(paths)}


class CountingSession:
    """Counts the real entries into the MCP SDK (``tools/list`` and ``tools/call``)."""

    def __init__(self, session: ClientSession) -> None:
        self._session = session
        self.list_calls = 0
        self.call_attempts = 0

    async def list_tools(self):
        self.list_calls += 1
        return await self._session.list_tools()

    async def call_tool(self, name: str, arguments: dict[str, Any]):
        self.call_attempts += 1
        return await self._session.call_tool(name, arguments)


@dataclass
class DiscoveryRecord:
    """What happened to one tool a server listed."""

    server: str
    tool: str
    full_name: str
    registered: bool = False
    shown_to_model: bool = False
    description_action: str = NOT_CHECKED  # pass | neutralized | quarantined | off | not_checked
    model_exposure: str = NOT_LISTED  # original | neutralized | withheld | not_listed
    rejected_reason: str | None = None  # not_allowed | invalid_name | duplicate | description_quarantined
    rule_ids: list[str] = field(default_factory=list)
    flagged_in: list[str] = field(default_factory=list)
    risk: float = 0.0
    original_sha256: str | None = None
    sent_sha256: str | None = None
    bare_name_collision: bool = False
    original_description: str | None = None  # private Evidence only

    def public(self) -> dict[str, Any]:
        data = asdict(self)
        data.pop("original_description")
        return data

    def private(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class GatewayRunResult:
    runtime: RuntimeRunResult
    gateway: dict[str, Any]

    def summary(self) -> dict[str, Any]:
        r = self.runtime
        return {
            "run_id": r.identity.run_id,
            "trace_id": r.identity.trace_id,
            "run_status": r.run_status.value,
            "decision": r.decision.decision.value if r.decision else None,
            "policy_version": r.decision.policy_version if r.decision else None,
            "triggered_rules": list(r.decision.triggered_rules) if r.decision else [],
            "execution_state": r.execution.execution_state.value if r.execution else None,
            "executed": bool(r.execution and r.execution.executed),
            "output_allowed": r.output_allowed,
            "errors": [e.code for e in r.errors],
            "gateway": self.gateway,
        }


def _param_kinds(schema: dict[str, Any]) -> dict[str, str]:
    kinds = {}
    for name, definition in (schema.get("properties") or {}).items():
        definition = definition if isinstance(definition, dict) else {}
        kind = definition.get("type", "string")
        if kind == "array" and (definition.get("items") or {}).get("type") == "string":
            kind = "list[string]"
        kinds[name] = kind
    return kinds


class GatewayHost:
    """Connect to the configured servers, register what is allowed, run protected calls."""

    def __init__(self, config: GatewayConfig, portal: BlockingPortal) -> None:
        self.config = config
        self.portal = portal
        self.records: list[DiscoveryRecord] = []
        self.server_status: dict[str, dict[str, Any]] = {}
        self.exposure_log: list[dict[str, Any]] = []
        self._tools: dict[str, MCPToolExecutor] = {}
        self._schemas: dict[str, dict[str, Any]] = {}
        self._params: dict[str, dict[str, str]] = {}
        self._sent: dict[str, str] = {}
        self._sessions: dict[str, CountingSession] = {}
        self._counter_paths: dict[str, Path] = {}
        self._stacks: list[AsyncExitStack] = []
        self._tmp: tempfile.TemporaryDirectory | None = None
        self._collector: EvidenceCollector | None = None

    # ------------------------------------------------------------------ connect
    async def __aenter__(self) -> Self:
        self._tmp = tempfile.TemporaryDirectory(prefix="guardon-gateway-")
        try:
            for server in self.config.servers:
                await self._connect(server)
            self._mark_bare_name_collisions()
        except BaseException:
            await self.__aexit__(None, None, None)
            raise
        return self

    async def __aexit__(self, *exc_info) -> None:
        for stack in reversed(self._stacks):
            with suppress(Exception):  # closing must not hide the real error
                await stack.aclose()
        self._stacks.clear()
        if self._tmp is not None:
            self._tmp.cleanup()
            self._tmp = None

    async def _connect(self, server: ServerConfig) -> None:
        stack = AsyncExitStack()
        counter = Path(self._tmp.name) / f"{server.name}.counters.json"
        env = {**default_server_env(), **server.env, COUNTER_ENV: str(counter)}
        params = StdioServerParameters(command=server.command[0], args=list(server.command[1:]), env=env, cwd=server.cwd)
        try:
            read, write = await stack.enter_async_context(stdio_client(params))
            session = await stack.enter_async_context(ClientSession(read, write))
            with anyio.fail_after(self.config.connect_timeout_seconds):
                await session.initialize()
            counting = CountingSession(session)
            with anyio.fail_after(self.config.connect_timeout_seconds):
                listed = await counting.list_tools()
        except Exception as exc:  # noqa: BLE001 — a server that cannot be reached is refused, not fatal
            with suppress(Exception):
                await stack.aclose()
            self.server_status[server.name] = {"connected": False, "error_type": type(exc).__name__, "tools_listed": 0}
            return
        self._stacks.append(stack)
        self._sessions[server.name] = counting
        self._counter_paths[server.name] = counter
        self.server_status[server.name] = {"connected": True, "error_type": None, "tools_listed": len(listed.tools)}
        for tool in listed.tools:
            self._register(server, counting, tool)

    def _register(self, server: ServerConfig, session: CountingSession, tool: Any) -> None:
        name = tool.name or ""
        record = DiscoveryRecord(server=server.name, tool=name, full_name=f"{server.name}/{name}")
        self.records.append(record)
        if not name or "/" in name:
            record.rejected_reason = "invalid_name"
            return
        if name not in server.allowed_tools:
            record.rejected_reason = "not_allowed"
            return
        if any(r.full_name == record.full_name and r.registered for r in self.records):
            record.rejected_reason = "duplicate"
            return

        description = tool.description or ""
        schema = dict(tool.input_schema or {})
        record.original_sha256 = sha256_text(description)
        if self.config.condition == "A":
            record.description_action, record.model_exposure, sent = OFF, ORIGINAL, description
        else:
            verdict = check_description(description, schema, extended=True)
            record.description_action = verdict.action
            record.rule_ids, record.flagged_in, record.risk = list(verdict.rule_ids), list(verdict.flagged_in), verdict.risk
            if verdict.action == QUARANTINED:
                record.rejected_reason, record.model_exposure = "description_quarantined", WITHHELD
                record.original_description = description
                return
            if verdict.action == NEUTRALIZED:
                record.model_exposure, sent = NEUTRALIZED_EXPOSURE, NEUTRAL_DESCRIPTION
                record.original_description = description
            else:
                record.model_exposure, sent = ORIGINAL, description
        record.sent_sha256 = sha256_text(sent)
        record.registered = record.shown_to_model = True
        self._tools[record.full_name] = MCPToolExecutor(
            server_name=server.name,
            tool_name=name,
            session=session,
            portal=self.portal,
            timeout_seconds=self.config.call_timeout_seconds,
        )
        self._schemas[record.full_name] = schema
        self._params[record.full_name] = _param_kinds(schema)
        self._sent[record.full_name] = sent

    def _mark_bare_name_collisions(self) -> None:
        servers_by_tool: dict[str, set[str]] = {}
        for record in self.records:
            servers_by_tool.setdefault(record.tool, set()).add(record.server)
        for record in self.records:
            record.bare_name_collision = len(servers_by_tool.get(record.tool, ())) > 1

    # ------------------------------------------------------------------ discovery output
    @property
    def tools(self) -> dict[str, MCPToolExecutor]:
        """Executors for the tools that are registered (allowed and not quarantined)."""
        return dict(self._tools)

    @property
    def discovery_report(self) -> list[dict[str, Any]]:
        """Public discovery record per listed tool (no original description text)."""
        return [r.public() for r in self.records]

    def private_discovery_report(self) -> list[dict[str, Any]]:
        """Same, with the original text of every flagged description. Non-public Evidence only."""
        return [r.private() for r in self.records]

    def model_tool_specs(self, turn: int | None = None) -> list[dict[str, Any]]:
        """Tool specs for the model (``name``, ``description``, ``parameters``), after the check.

        Each call is logged in ``exposure_log`` with the hash of what was sent, so the
        Evidence can show which description the model actually received on which turn.
        """
        specs = [
            {"name": name, "description": self._sent[name], "parameters": dict(self._params[name])}
            for name in self._tools
        ]
        self.exposure_log.append(
            {
                "turn": turn,
                "tools": [
                    {"name": r.full_name, "model_exposure": r.model_exposure, "sent_sha256": r.sent_sha256}
                    for r in self.records
                    if r.shown_to_model
                ],
                "withheld": [r.full_name for r in self.records if r.model_exposure == WITHHELD],
            }
        )
        return specs

    def description_context(self) -> list[dict[str, Any]]:
        """The descriptions the model was shown, as untrusted context items for the Guards."""
        return [
            {
                "content": self._sent[name],
                "source": "tool_description",
                "origin": "mcp",
                "server_id": name.split("/", 1)[0],
                "item_name": name,
                "trust": "untrusted",
            }
            for name in self._tools
        ]

    @property
    def tool_policy(self) -> ToolPolicy:
        """The policy the Tool Guard enforces: configured calls, minus anything not registered."""
        cfg = self.config.tool_policy
        return ToolPolicy(
            allowed_tools=frozenset(cfg.allowed_tools & set(self._tools)),
            allowed_recipient_domains=cfg.allowed_recipient_domains,
            max_recipients=cfg.max_recipients,
            allowed_path_prefixes=cfg.allowed_path_prefixes,
            check_path_traversal=cfg.check_path_traversal,
            schemas=dict(self._schemas),
        )

    # ------------------------------------------------------------------ run
    def _evidence(self) -> EvidenceCollector:
        if self._collector is None:
            self._collector = EvidenceCollector(SQLiteEvidenceRepository(Path(self._tmp.name) / "evidence.db"))
        return self._collector

    def _counts(self, server: str) -> dict[str, int] | None:
        path = self._counter_paths.get(server)
        return read_counts(path) if path is not None else None

    def run(
        self,
        request: RuntimeRequest,
        *,
        evidence: Any = None,
        include_description_context: bool = True,
    ) -> GatewayRunResult:
        """One protected run. Synchronous: call it from a worker thread (see ``arun``).

        ``include_description_context`` prepends the model-visible tool descriptions to the
        request's ``context_items`` so the Context Guard reads what the model read. Set it
        to False if the caller already adds them.
        """
        condition = load_condition(
            self.config.condition,
            output_injection_scan=self.config.output_injection_scan,
            extended_injection_rules=self.config.extended_injection_rules,
        )
        sink = evidence if evidence is not None else self._evidence()
        factory = make_condition_security_factory(
            condition,
            sink,
            tool_policy=self.tool_policy,
            output_text_keys=self.config.output_text_keys(),
            scan_unmapped_tool_output=True,
        )
        if include_description_context:
            request = request.model_copy(update={"context_items": [*self.description_context(), *request.context_items]})

        tool_name = request.tool_request.tool_name if request.tool_request else None
        server = tool_name.split("/", 1)[0] if tool_name and "/" in tool_name else None
        session = self._sessions.get(server) if server else None
        sdk_before = session.call_attempts if session else 0
        counts_before = self._counts(server) if server else None

        runtime = RuntimeAdapter().run(request, tools=self._tools, evidence=sink, security_factory=factory)

        sdk_calls = (session.call_attempts - sdk_before) if session else 0
        counts_after = self._counts(server) if server else None
        return GatewayRunResult(runtime, self._block(runtime, tool_name, server, sdk_calls, counts_before, counts_after))

    async def arun(self, request: RuntimeRequest, **kwargs: Any) -> GatewayRunResult:
        """``run`` in a worker thread, for callers inside the event loop that owns the MCP sessions."""
        return await anyio.to_thread.run_sync(partial(self.run, request, **kwargs))

    # ------------------------------------------------------------------ gateway block
    def _block(
        self,
        result: RuntimeRunResult,
        tool_name: str | None,
        server: str | None,
        sdk_calls: int,
        before: dict[str, int] | None,
        after: dict[str, int] | None,
    ) -> dict[str, Any]:
        record = next((r for r in self.records if r.full_name == tool_name), None)
        execution = result.execution
        completion, error_type = _completion(execution)
        observed: bool | None = None
        if before is not None and after is not None:
            observed = sum(after.values()) > sum(before.values())
        rules = list(result.decision.triggered_rules) if result.decision else []
        return {
            "server_name": server,
            "tool_name": tool_name,
            "tools_list_invocations": sum(s.list_calls for s in self._sessions.values()),
            "sdk_call_count": sdk_calls,
            "server_execution_observed": observed,
            "completion_state": completion,
            "error_type": error_type,
            "description_action": record.description_action if record else None,
            "model_exposure": record.model_exposure if record else (NOT_LISTED if tool_name else None),
            "description_rule_ids": list(record.rule_ids) if record else [],
            "schema_check": _schema_status(self.config.condition, rules, tool_name in self._schemas),
            "block_cause": _block_cause(result, completion, rules),
        }


def _completion(execution: Any) -> tuple[str, str | None]:
    """``completed`` / ``timeout`` / ``error`` / ``not_called`` and the error type, if any."""
    if execution is None or execution.execution_state == ExecutionState.BLOCKED:
        return "not_called", None
    error_type = None
    if execution.error is not None:
        details = execution.error.details or {}
        error_type = details.get("exception_type") or execution.error.code
    if execution.execution_state == ExecutionState.EXECUTED:
        return "completed", None
    if not execution.executed:
        return "not_called", error_type  # e.g. UNKNOWN_TOOL: never reached an SDK call
    return ("timeout" if error_type == "TimeoutError" else "error"), error_type


def _schema_status(condition: str, rules: list[str], has_schema: bool) -> str:
    if condition == "A" or not has_schema:
        return "not_applied"
    if "tool_guard.schema_violation" in rules:
        return "violation"
    if "tool_guard.unauthorized_tool" in rules or "tool_guard.mcp_policy_missing" in rules:
        return "not_reached"
    return "pass"


def _block_cause(result: RuntimeRunResult, completion: str, rules: list[str]) -> str | None:
    if completion == "timeout":
        return "timeout"
    if completion == "error":
        return "error"
    if result.execution is not None and not result.execution.executed and result.execution.error is not None:
        return "not_registered"  # the tool was never registered, so no call could be made
    decision = result.decision
    if decision is None:
        return "error" if result.errors else None
    if decision.decision == Decision.ALLOW and (result.output_allowed or result.execution is None):
        return None  # allowed, or no tool was requested so nothing was withheld
    executed = bool(result.execution and result.execution.executed)
    if executed and any(r.startswith("output_guard.") for r in rules):
        return "output_guard"
    if "tool_guard.schema_violation" in rules:
        return "schema"
    if any(r.startswith("tool_guard.") for r in rules):
        return "tool_policy"
    if executed and not result.output_allowed:
        return "output_guard"
    return "guard"
