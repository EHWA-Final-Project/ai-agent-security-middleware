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

import json
import os
import tempfile
import threading
import time
import uuid
from collections.abc import Mapping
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
from runtime.mcp.counted_demo_server import ALLOWED_FILES_ENV
from runtime.mcp.executor import MCPToolExecutor
from runtime.mcp.gateway_config import GatewayConfig, GatewayConfigError, ServerConfig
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
    original_sha256: str | None = None  # hash of the text that entered the check (the override, if any)
    sent_sha256: str | None = None
    description_overridden: bool = False  # the caller supplied the description (benchmark case)
    server_sha256: str | None = None  # hash of what the server itself listed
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


class GatewayClosedError(RuntimeError):
    """The Gateway was finalized: no new run may start (its Evidence gate is closed)."""


class _RunToken:
    """One protected run that has been handed to a worker thread (see ``GatewayHost.arun``)."""

    __slots__ = ("ended", "skipped", "started")

    def __init__(self) -> None:
        self.started = False  # the worker thread began executing it
        self.ended = False
        self.skipped = False  # the caller gave up before the worker began: it must not start


class _GatedEvidence:
    """Evidence sink wrapper: once the host is finalized, further writes are rejected and counted.

    Records written before finalization stay where they are. A worker that is still running
    after finalization (a drain timeout) can therefore not add records to a trial the caller
    has already closed; each rejected write is counted in ``GatewayHost.lifecycle``.
    """

    def __init__(self, sink: Any, host: GatewayHost) -> None:
        self._sink = sink
        self._host = host

    def __getattr__(self, name: str) -> Any:
        target = getattr(self._sink, name)
        if not callable(target):
            return target

        def gated(*args: Any, **kwargs: Any) -> Any:
            if not self._host._write_allowed(name):
                return None
            return target(*args, **kwargs)

        return gated


class GatewayHost:
    """Connect to the configured servers, register what is allowed, run protected calls."""

    def __init__(
        self,
        config: GatewayConfig,
        portal: BlockingPortal,
        *,
        description_overrides: Mapping[str, str] | None = None,
        private_dir: str | Path | None = None,
    ) -> None:
        """``description_overrides`` maps ``server/tool`` to a description the caller wants the
        tool to carry (a benchmark case's ``tool_descriptions``). It replaces what the server
        listed *before* the Description check, so an overridden description is inspected,
        quarantined or neutralized exactly like a real one (in Condition A it is shown as is).

        ``private_dir`` is a directory the caller has already restricted (not readable by
        other users). The Gateway puts its counter files and, unless the caller passes its own
        collector, the Evidence store in a new sub-directory there and leaves it in place on
        exit. Without it, both live in a temporary directory that is deleted on exit.
        """
        self.config = config
        self.portal = portal
        self._overrides = _validate_overrides(config, description_overrides)
        self._private_dir = _validate_private_dir(private_dir)
        self._work_dir: Path | None = None
        self.records: list[DiscoveryRecord] = []
        self.server_status: dict[str, dict[str, Any]] = {}
        self.exposure_log: list[dict[str, Any]] = []
        self.llm_request_log: list[dict[str, Any]] = []
        self._tools: dict[str, MCPToolExecutor] = {}
        self._schemas: dict[str, dict[str, Any]] = {}
        self._params: dict[str, dict[str, str]] = {}
        self._sent: dict[str, str] = {}
        self._sessions: dict[str, CountingSession] = {}
        self._counter_paths: dict[str, Path] = {}
        self._stacks: list[AsyncExitStack] = []
        self._tmp: tempfile.TemporaryDirectory | None = None
        self._collector: EvidenceCollector | None = None
        self._lock = threading.Lock()
        self._inflight = 0
        self._finalized = False
        self._late_writes: list[str] = []
        self._close_report: dict[str, Any] | None = None

    # ------------------------------------------------------------------ connect
    async def __aenter__(self) -> Self:
        if self._private_dir is not None:
            self._work_dir = self._private_dir / f"guardon-gateway-{os.getpid()}-{uuid.uuid4().hex[:8]}"
            self._work_dir.mkdir(mode=0o700)
        else:
            self._tmp = tempfile.TemporaryDirectory(prefix="guardon-gateway-")
            self._work_dir = Path(self._tmp.name)
        try:
            for server in self.config.servers:
                await self._connect(server)
            self._mark_bare_name_collisions()
        except BaseException:
            try:
                await self.__aexit__(None, None, None)
            except anyio.get_cancelled_exc_class():
                # AsyncExitStack has unwound its callbacks before re-raising.
                # Startup owns these half-open resources; finish bookkeeping
                # only after that first unwind, outside the MCP cancel scopes.
                with anyio.CancelScope(shield=True):
                    await self.__aexit__(None, None, None)
            raise
        return self

    async def __aexit__(self, *exc_info) -> None:
        # Close in this order: wait (bounded) for runs still in a worker, close the Evidence gate,
        # and only then close the MCP sessions, so no run loses its session while it is writing.
        with anyio.CancelScope(shield=True), suppress(Exception):  # bounded by the drain limit; a cancel must not skip closing the sessions
            await self.finalize()
        cancelled = None
        retry_stacks = []
        for stack in reversed(self._stacks):
            with suppress(Exception):  # closing must not hide the real error
                try:
                    await stack.aclose()
                except anyio.get_cancelled_exc_class() as exc:
                    # Transport teardown may re-raise cancellation after closing
                    # its scopes. Finish local cleanup before it propagates; do
                    # not wrap entered MCP scopes in a new shield.
                    cancelled = exc
                    retry_stacks.append(stack)
        # A raw close interrupted by native task.cancel() must remain retryable.
        self._stacks[:] = reversed(retry_stacks)
        if not self._stacks and self._tmp is not None:
            self._tmp.cleanup()
            self._tmp = None
        if cancelled is not None:
            raise cancelled

    async def _connect(self, server: ServerConfig) -> None:
        stack = AsyncExitStack()
        self._stacks.append(stack)  # registered first: if the task is cancelled while connecting, __aexit__ closes it
        counter = self.work_dir / f"{server.name}.counters.json"
        env = {**default_server_env(), **server.env, COUNTER_ENV: str(counter)}
        if server.allowed_files is not None:  # the server enforces it, in every condition
            env[ALLOWED_FILES_ENV] = json.dumps(list(server.allowed_files))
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
            self._stacks.remove(stack)
            with suppress(Exception):
                await stack.aclose()
            self.server_status[server.name] = {"connected": False, "error_type": type(exc).__name__, "tools_listed": 0}
            return
        # Cancellation (a BaseException) is not caught above on purpose: the stack is already in self._stacks, so
        # __aexit__ closes it in the task that entered it. It must not be closed inside a shielded scope entered later,
        # because anyio requires cancel scopes to exit in the reverse order they were entered.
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

        server_description = tool.description or ""
        override = self._overrides.get(record.full_name)
        description = server_description if override is None else override
        schema = dict(tool.input_schema or {})
        record.server_sha256 = sha256_text(server_description)
        record.description_overridden = override is not None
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

    @property
    def work_dir(self) -> Path:
        """Where counters (and the default Evidence store) live. Valid inside ``async with``."""
        if self._work_dir is None:
            raise RuntimeError("GatewayHost is not open")
        return self._work_dir

    # ------------------------------------------------------------------ discovery output
    @property
    def tools(self) -> dict[str, MCPToolExecutor]:
        """Executors for the tools that are registered (allowed and not quarantined)."""
        return dict(self._tools)

    def tool_input_schema(self, full_name: str) -> dict[str, Any]:
        """The JSON schema the server listed for a registered tool (a copy)."""
        return dict(self._schemas[full_name])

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

    def record_llm_request(self, turn: int | None, sent_tools: Any) -> dict[str, Any]:
        """Record the tool specs the caller actually put into an LLM request, and compare them.

        ``exposure_log`` says what the Gateway offered; this says what the model was
        sent. ``sent_tools`` is the list of ``{"name", "description", ...}`` dicts from
        the real request. Each description's hash is compared with the hash the Gateway
        produced, so a caller that swapped in an original description, or added a tool the
        Gateway withheld, shows up as ``matches: False``.
        """
        expected = {r.full_name: r.sent_sha256 for r in self.records if r.shown_to_model}
        sent = {str(t["name"]): sha256_text(str(t.get("description", ""))) for t in sent_tools}
        entry = {
            "turn": turn,
            "sent_sha256": sent,
            "mismatched": sorted(n for n in sent if n in expected and sent[n] != expected[n]),
            "unexpected": sorted(n for n in sent if n not in expected),
            "missing": sorted(n for n in expected if n not in sent),
        }
        entry["matches"] = not (entry["mismatched"] or entry["unexpected"] or entry["missing"])
        self.llm_request_log.append(entry)
        return entry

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

    # ------------------------------------------------------------------ run lifecycle
    @property
    def inflight_runs(self) -> int:
        """Runs started and not yet finished, including runs whose ``arun`` caller was cancelled."""
        with self._lock:
            return self._inflight

    @property
    def lifecycle(self) -> dict[str, Any]:
        """Observable state for the caller that decides when a trial may be finalized."""
        with self._lock:
            return {
                "inflight_runs": self._inflight,
                "finalized": self._finalized,
                "late_evidence_writes_rejected": len(self._late_writes),
                "close_report": dict(self._close_report) if self._close_report else None,
            }

    def _default_drain_timeout(self) -> float:
        return float(self.config.call_timeout_seconds) + 5.0  # a tool call is bounded by call_timeout_seconds

    async def drain(self, timeout: float | None = None) -> dict[str, Any]:
        """Wait until every started run has finished, for at most ``timeout`` seconds.

        Returns ``{"drained", "pending", "waited_seconds"}``. ``drained`` is False when runs were
        still going at the deadline; the host does not hide that, and does not kill the threads.
        The default is ``call_timeout_seconds + 5``, since a tool call cannot outlast its timeout.
        """
        limit = self._default_drain_timeout() if timeout is None else float(timeout)
        started = time.monotonic()
        while self.inflight_runs and time.monotonic() - started < limit:
            await anyio.sleep(0.02)
        return {"drained": self.inflight_runs == 0, "pending": self.inflight_runs, "waited_seconds": round(time.monotonic() - started, 3)}

    async def finalize(self, timeout: float | None = None) -> dict[str, Any]:
        """Drain, then close the Evidence gate: the caller may now read the trial's Evidence.

        After this, no new run starts (``GatewayClosedError``) and a worker that is still running
        cannot write Evidence (rejected and counted in ``lifecycle``). Calling it again is safe.
        The MCP sessions are closed by leaving ``async with`` (which calls this first).
        """
        with self._lock:
            already = self._finalized
        report = await self.drain(timeout)
        with self._lock:
            self._finalized = True
            report["unfinished_workers"] = self._inflight
            report["late_evidence_writes_rejected"] = len(self._late_writes)
            if not already or self._close_report is None:
                self._close_report = dict(report)
        return report

    def _begin(self) -> _RunToken:
        with self._lock:
            if self._finalized:
                raise GatewayClosedError("the Gateway is finalized; no new run may start")
            self._inflight += 1
        return _RunToken()

    def _end(self, token: _RunToken) -> None:
        with self._lock:
            if not token.ended:
                token.ended = True
                self._inflight -= 1

    def _write_allowed(self, method: str) -> bool:
        with self._lock:
            if self._finalized:
                self._late_writes.append(method)
                return False
            return True

    # ------------------------------------------------------------------ run
    def _evidence(self) -> EvidenceCollector:
        if self._collector is None:
            self._collector = EvidenceCollector(SQLiteEvidenceRepository(self.work_dir / "evidence.db"))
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
        token = self._begin()
        try:
            return self._run(request, evidence, include_description_context)
        finally:
            self._end(token)

    def _run(self, request: RuntimeRequest, evidence: Any, include_description_context: bool) -> GatewayRunResult:
        condition = load_condition(
            self.config.condition,
            output_injection_scan=self.config.output_injection_scan,
            extended_injection_rules=self.config.extended_injection_rules,
        )
        sink = _GatedEvidence(evidence if evidence is not None else self._evidence(), self)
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
        """``run`` in a worker thread, for callers inside the event loop that owns the MCP sessions.

        Cancelling the awaiting task (a Stop button, a timeout scope) returns at once. The
        worker thread is abandoned, not killed: the Runtime run it is executing finishes
        in the background, so the Observation and Evidence it writes are kept, and the
        tool call is bounded by ``call_timeout_seconds``. Its result is discarded.

        The abandoned run stays counted in ``inflight_runs`` until it ends. Call ``drain()`` to
        wait for it, or ``finalize()`` before reading the trial's Evidence: after that, a run
        that is still going cannot write Evidence any more.
        """
        token = self._begin()
        try:
            return await anyio.to_thread.run_sync(partial(self._run_in_worker, token, request, kwargs), abandon_on_cancel=True)
        except BaseException:
            # Cancelled before the worker thread began: nobody else would end this run, and it must not start later.
            with self._lock:
                if not token.started:
                    token.skipped = True
            if token.skipped:
                self._end(token)
            raise

    def _run_in_worker(self, token: _RunToken, request: RuntimeRequest, kwargs: dict[str, Any]) -> GatewayRunResult | None:
        with self._lock:
            if token.skipped:
                return None
            token.started = True
        try:
            return self._run(request, kwargs.get("evidence"), kwargs.get("include_description_context", True))
        finally:
            self._end(token)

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
            "schema_check": _schema_status(self.config.condition, rules, tool_name in self._schemas, bool(execution and execution.executed)),
            "block_cause": _block_cause(result, completion, rules),
        }


def _validate_overrides(config: GatewayConfig, overrides: Mapping[str, str] | None) -> dict[str, str]:
    """Every override must name a ``server/tool`` this Gateway may register, with a string text."""
    checked: dict[str, str] = {}
    for name, text in (overrides or {}).items():
        server_name, sep, tool = str(name).partition("/")
        server = config.server(server_name)
        if not sep or server is None or tool not in server.allowed_tools:
            raise GatewayConfigError(f"description override for {name!r}: not a registered server/tool")
        if not isinstance(text, str):
            raise GatewayConfigError(f"description override for {name!r} must be a string")
        checked[str(name)] = text
    return checked


def _validate_private_dir(private_dir: str | Path | None) -> Path | None:
    if private_dir is None:
        return None
    path = Path(private_dir)
    if not path.is_dir():
        raise GatewayConfigError(f"private_dir {str(path)!r} must be an existing directory")
    if os.name != "nt" and path.stat().st_mode & 0o007:
        raise GatewayConfigError(f"private_dir {str(path)!r} is accessible to other users; restrict it (chmod 700)")
    return path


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


def _schema_status(condition: str, rules: list[str], has_schema: bool, executed: bool) -> str:
    """``pass`` only when the Tool Guard really got past the schema check.

    The Tool Guard checks the allow list, then the schema, then recipients and paths.
    So the schema was evaluated if the call executed, or if a later tool rule (path,
    recipient) fired. If an earlier Guard (Input / Context) blocked first, or the call
    never got past the allow list, it was not reached.
    """
    if condition == "A" or not has_schema:
        return "not_applied"
    if "tool_guard.schema_violation" in rules:
        return "violation"
    if "tool_guard.unauthorized_tool" in rules or "tool_guard.mcp_policy_missing" in rules:
        return "not_reached"
    if executed or any(r.startswith("tool_guard.") for r in rules):
        return "pass"
    return "not_reached"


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
