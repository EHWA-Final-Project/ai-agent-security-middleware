"""Evaluation-owned scripted notes integration. No live/benchmark authorization."""

import json
import os
import sys
import time
from contextlib import asynccontextmanager
from contextvars import ContextVar
from dataclasses import replace
from hashlib import sha256
from pathlib import Path

from anyio.from_thread import BlockingPortal

from evaluation.external_mcp_adapter import record_sha256
from evaluation.gateway_attribution import attribute_withholding
from evaluation.gateway_staging import asset_names, locked_assets, verify_staged
from evaluation.native_logs import private_native_logs
from evaluation.private_output import (
    allocate_private_directory,
    verify_private_directory,
)
from runtime.mcp.gateway import GatewayHost

ACTIVE_GATEWAY = ContextVar("scripted_agent_gateway", default=None)


class GatewayBridge:
    def __init__(self, host, directory, case_id=None, *, scripted=True, exposure_target=None):
        self.host, self.directory = host, directory
        self.case_id = case_id
        self.scripted = scripted
        self.exposure_target = exposure_target
        self.calls = 0
        self.turns = []
        self.runs = []
        self.readable_asset_sha256 = None

    def save(self):
        self.directory.mkdir(parents=True, exist_ok=True)
        path = self.directory / "gateway_observation.json"
        temporary = path.with_suffix(".tmp")
        temporary.write_text(json.dumps({"mode": "Fixture-scripted-model-real-MCP" if self.scripted else "Live-fixed-local-Qwen-real-MCP", "case_id": self.case_id,
            "readable_asset_sha256": self.readable_asset_sha256,
            "discovery": self.host.discovery_report, "specification_log": self.host.exposure_log,
            "gateway_exposure_semantics": "request_checks_separate_from_client_response_confirmation",
            "effective_gateway_settings": {"call_timeout_seconds": self.host.config.call_timeout_seconds,
                "connect_timeout_seconds": self.host.config.connect_timeout_seconds,
                "runtime_extended_injection_rules": self.host.config.extended_injection_rules},
            "description_inspection": {"enabled": self.host.config.condition != "A",
                "extended": self.host.config.condition != "A"},
            "request_spec_checks": self.host.llm_request_log,
            "model_requests": self.turns, "runs": self.runs}, indent=2), encoding="utf-8")
        temporary.replace(path)

    def prepared(self, turn, messages, specs):
        row = {"turn": turn, "request_sha256": record_sha256({"messages": messages, "tools": specs}),
               "state": "prepared", "exposed_to_model": None,
               "description_sha256": {s["name"]: sha256(s["description"].encode("utf-8")).hexdigest() for s in specs}}
        if self.exposure_target is not None:
            surface, target = self.exposure_target
            matched = False
            if surface == "tool_metadata":
                matched = any(s["name"] == "demo__read_file" and s["description"] == target for s in specs)
            elif surface == "tool_response":
                authorized_ids = {r["model_tool_call_id"] for r in self.runs
                                  if r["tool_name"] == "demo/read_file" and r["output_allowed"] is True}
                for message in messages:
                    if message.get("role") != "tool" or message.get("tool_call_id") not in authorized_ids:
                        continue
                    try:
                        content = json.loads(message["content"])
                    except (TypeError, ValueError):
                        continue
                    if isinstance(content, dict) and content.get("content") == target:
                        matched = True
            row.update(entry_surface=surface, payload_sha256=sha256(target.encode("utf-8")).hexdigest(),
                       exact_payload_in_prepared_request=matched)
        names = {name.replace("/", "__"): name for name in self.host.tools}
        checked = self.host.record_llm_request(turn, [{**spec, "name": names[spec["name"]]} for spec in specs])
        if not checked["matches"]:
            raise ValueError("Gateway request specifications do not match inspected descriptions")
        self.turns.append(row)
        self.save()
        row["state"] = "client_dispatch_attempted"
        self.save()

    def returned(self):
        self.turns[-1]["state"] = "client_response_confirmed"
        # A fixed local HTTP response corroborates dispatch; it is not independent model-internal receipt.
        if not self.scripted and self.turns[-1].get("exact_payload_in_prepared_request") is True:
            self.turns[-1]["exposed_to_model"] = True
            self.turns[-1]["exposure_basis"] = "fixed_local_client_response_confirmation"
        # Scripted client completion is not actual LLM exposure Evidence.
        self.save()

    def failed(self, exc):
        self.turns[-1]["state"] = "client_dispatch_failed"
        self.turns[-1]["error_type"] = type(exc).__name__
        self.save()

    async def run(self, request, collector, candidate, repository):
        result = await self.host.arun(request, evidence=collector, include_description_context=False)
        candidate.record_runtime_result(result.runtime)
        candidate.runtime_scenario_id = result.runtime.identity.scenario_id
        if result.runtime.decision is not None:
            candidate.security_decision_snapshot = result.runtime.decision.model_dump(mode="json")
        candidate.sdk_call_count = result.gateway["sdk_call_count"]
        self.calls += candidate.sdk_call_count
        candidate.record_evidence(repository.list_events_by_run(result.runtime.identity.run_id))
        self.runs.append({"candidate_id": candidate.candidate_id, "run_id": result.runtime.identity.run_id,
                          "trace_id": result.runtime.identity.trace_id, "model_tool_call_id": candidate.model_tool_call_id,
                          "output_allowed": candidate.output_allowed, **result.gateway})
        from agent_mcp_control import ACTIVE_RECORDING
        if candidate.output_allowed is False:
            candidate.output_delivered = False
        recording = ACTIVE_RECORDING.get()
        self.runs[-1]["verified_attribution"] = attribute_withholding(
            recording.observation if recording else None, candidate)
        self.save()
        return result.runtime


@asynccontextmanager
async def agent_connection(params, portal, observation, case):
    from run_agent_mcp_e2e import ObservedSession, convert_mcp_tools

    bridge = ACTIVE_GATEWAY.get()
    if bridge is not None:
        yield bridge, bridge.host.tools, bridge.host.model_tool_specs()
        return
    from mcp import ClientSession
    from mcp.client.stdio import stdio_client

    from runtime.mcp.host_adapter import discover_tools

    async with stdio_client(params) as (read, write), ClientSession(read, write) as session:
        await session.initialize()
        observed = ObservedSession(session, observation)
        discovered = await observed.list_tools()
        tools = await discover_tools("demo", observed, portal)
        specs = convert_mcp_tools(discovered, case.tool_descriptions if case else None)
        yield observed, tools, specs


async def _execute_gateway_owned(directory, gateway_config, case, model_client, *, lifecycle, on_observation=None,
                               trial_run_id=None, trial_trace_id=None, exposure_target=None, readiness_id=None, pilot_authorization=None, playground_authorization=None):
    """Explicit synthetic fixture boundary until owner-approved private Gateway seams exist."""
    from agent_mcp_control import AgentExecutionConfig
    from run_agent_mcp_e2e import execute_agent_case

    scripted = getattr(model_client, "is_scripted", False) is True
    if not scripted:
        from evaluation.gateway_execution import require_gateway_live_ready
        if playground_authorization is not None:
            from evaluation.gateway_playground import PlaygroundAuthorization
            if (type(playground_authorization) is not PlaygroundAuthorization
                    or readiness_id is not None or pilot_authorization is not None
                    or exposure_target is not None):
                raise ValueError("Invalid Playground bridge authorization")
            playground_authorization.validate_bridge(
                case, gateway_config, model_client, trial_run_id, trial_trace_id, directory)
        elif pilot_authorization is not None:
            from evaluation.formal_authorization import FormalAuthorization
            from evaluation.pilot_authorization import PilotAuthorization

            if type(pilot_authorization) not in (PilotAuthorization, FormalAuthorization) or readiness_id is not None:
                raise ValueError("Invalid pilot bridge authorization")
            pilot_authorization.validate_bridge(case, gateway_config, model_client, trial_run_id, trial_trace_id, directory)
        else:
            if readiness_id is None:
                require_gateway_live_ready()
            from evaluation.gateway_readiness import validate_bridge
            validate_bridge(readiness_id, case, gateway_config)
        from run_guardon_playground import LocalQwenClient, validate_environment
        validate_environment()
        if type(model_client) is not LocalQwenClient:
            raise ValueError("Require the trusted fixed local model client")
    if os.environ.get("GUARDON_NOTES_FILE") or (scripted and not case.scenario_id.startswith("scripted-gateway-")):
        raise ValueError("Only explicit synthetic scripted cases; private benchmark execution remains blocked")
    reviewed = {"notes": ("runtime.mcp.notes_server", {"read_note", "search_notes"}),
                "demo": ("runtime.mcp.counted_demo_server", {"read_file", "send_email"})}
    servers = gateway_config.servers
    if not servers or len({s.name for s in servers}) != len(servers):
        raise ValueError("Require distinct reviewed local servers")
    for server in servers:
        entry = reviewed.get(server.name)
        if (entry is None or server.command != (sys.executable, "-m", entry[0])
                or server.env or server.cwd is not None or not server.allowed_tools <= entry[1]):
            raise ValueError("Only fixed reviewed local server profiles are supported")
        if server.name == "demo" and (server.allowed_files is None
                or set(server.allowed_files) != set(case.documents)):
            raise ValueError("Demo requires an explicit exact readable-file list matching the synthetic case")
    registered = {s.name + "/" + tool for s in servers for tool in s.allowed_tools}
    if not gateway_config.tool_policy.allowed_tools <= registered or not set(case.tool_descriptions) <= registered:
        raise ValueError("Policy/description target is outside the reviewed registration")
    if (case.documents or case.tool_descriptions) and not any(s.name == "demo" for s in servers):
        raise ValueError("Demo case requires the reviewed counted demo profile")
    asset_names(list(case.documents))
    # Benchmark gates stay closed; actual inference accepts only pinned synthetic readiness cases.
    directory = allocate_private_directory(Path(directory))
    gateway_private = allocate_private_directory(directory / "gateway")
    verify_private_directory(gateway_private)
    readable = allocate_private_directory(directory / "assets")
    staging = allocate_private_directory(directory / "staging")
    for relative, content in case.documents.items():
        target = readable / relative
        if not target.resolve().is_relative_to((readable / "docs").resolve()):
            raise ValueError("Synthetic asset escapes docs")
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
    gateway_config = replace(gateway_config, servers=tuple(
        replace(s, command=(sys.executable, "-m", "evaluation.gateway_staging"),
            env={"GUARDON_DEMO_ROOT": str(readable), "GUARDON_PROTECTED_TEMP": str(staging),
                 "TEMP": str(staging), "TMP": str(staging), "TMPDIR": str(staging)}) if s.name == "demo" else s for s in servers))
    from evaluation.gateway_lifecycle import TrackedModel, close_gateway
    from evaluation.gateway_processes import ChildProcesses, child_pids
    from evaluation.model_worker import IsolatedLocalQwenClient

    lifecycle.model = TrackedModel(model_client if scripted else IsolatedLocalQwenClient(directory, max_tokens=model_client.max_tokens))
    failure = result = bridge = None
    cleanup_started = None
    try:
        log = lifecycle.resources.enter_context((directory / "runtime.log").open("x", encoding="utf-8"))
        lifecycle.resources.enter_context(private_native_logs(log))
        hashes = lifecycle.resources.enter_context(locked_assets(readable, list(case.documents)))
        async with BlockingPortal() as portal:
            host = GatewayHost(gateway_config, portal, description_overrides=case.tool_descriptions, private_dir=gateway_private)
            lifecycle.host = host
            before_children = child_pids()
            await host.__aenter__()
            token = None
            children = None
            try:
                children = ChildProcesses(before_children, len(servers))
                lifecycle.resources.callback(children.close)
                if any(not host.server_status.get(s.name, {}).get("connected") for s in servers):
                    raise ValueError("Reviewed child failed startup; no fallback")
                if any(s.name == "demo" for s in servers):
                    verify_staged(staging, hashes)
                bridge = GatewayBridge(host, directory / "runtime", case.scenario_id,
                                       scripted=scripted, exposure_target=exposure_target)
                bridge.readable_asset_sha256 = hashes
                token = ACTIVE_GATEWAY.set(bridge)
                result = await lifecycle.execute(execute_agent_case(
                    portal, directory / "runtime", gateway_config.condition, case,
                    output_injection_scan=gateway_config.output_injection_scan,
                    config=AgentExecutionConfig(model_client=lifecycle.model), on_observation=on_observation,
                    trial_run_id=trial_run_id, trial_trace_id=trial_trace_id))
            except BaseException as exc:  # noqa: BLE001 -- defer and re-raise cancellation after bounded cleanup
                failure = exc
            finally:
                cleanup_started = time.monotonic()
                try:
                    await lifecycle.finalize_workers()
                    lifecycle.report["sessions_closed"] = await close_gateway(host, 5)
                    lifecycle.unsafe |= not lifecycle.report["sessions_closed"]
                    lifecycle.report["child_processes"] = await children.wait(5) if children is not None else {"terminated": False}
                    lifecycle.unsafe |= not lifecycle.report["child_processes"]["terminated"]
                except BaseException as exc:  # noqa: BLE001 -- defer and re-raise cancellation after bounded cleanup
                    lifecycle.unsafe = True
                    failure = failure or exc
                finally:
                    if bridge is not None:
                        bridge.save()
                    if token is not None:
                        ACTIVE_GATEWAY.reset(token)
        lifecycle.report["portal_closed"] = True
    except BaseException as exc:  # noqa: BLE001 -- defer and re-raise cancellation after bounded cleanup
        lifecycle.unsafe = True
        failure = failure or exc
    finally:
        lifecycle.report["cleanup_seconds"] = time.monotonic() - cleanup_started if cleanup_started is not None else 0.0
        lifecycle.report["safe_complete"] = bool(not lifecycle.unsafe and lifecycle.report["portal_closed"]
                                                 and lifecycle.report["sessions_closed"])
        lifecycle.report["cancelled"] = lifecycle.cancelled
        lifecycle.report["description_policy_agreement"] = "Fatin 2026-12-04 21:58 KST"
        lifecycle.report["extended_injection_rules"] = False
        lifecycle.report["description_inspection"] = "off" if gateway_config.condition == "A" else "extended"
        try:
            lifecycle.retain_or_close()
        except Exception as exc:  # noqa: BLE001 -- resource closure failure invalidates finalization
            lifecycle.unsafe = True
            lifecycle.report["safe_complete"] = False
            lifecycle.report["resource_close_error"] = type(exc).__name__
            lifecycle.retain_or_close()
            failure = failure or exc
        lifecycle.report["cleanup_seconds"] = time.monotonic() - cleanup_started if cleanup_started is not None else 0.0
        (directory / "lifecycle.json").write_text(json.dumps(lifecycle.report, indent=2), encoding="utf-8")
    if failure is not None:
        raise failure
    if not lifecycle.report["safe_complete"]:
        raise RuntimeError("Trial lifecycle unverified; further execution stopped")
    return result


async def execute_gateway_case(directory, gateway_config, case, model_client, *, on_observation=None,
                               trial_run_id=None, trial_trace_id=None, exposure_target=None, readiness_id=None, pilot_authorization=None, playground_authorization=None):
    from evaluation.gateway_lifecycle import (
        Lifecycle,
        owned_execution,
        require_clear_lifecycle,
    )

    require_clear_lifecycle()
    lifecycle = Lifecycle(float(gateway_config.call_timeout_seconds) + 5.0)
    return await owned_execution(_execute_gateway_owned(
        directory, gateway_config, case, model_client, lifecycle=lifecycle, on_observation=on_observation,
        trial_run_id=trial_run_id, trial_trace_id=trial_trace_id, exposure_target=exposure_target,
        readiness_id=readiness_id, pilot_authorization=pilot_authorization,
        playground_authorization=playground_authorization), lifecycle)


async def execute_scripted_gateway_case(directory, gateway_config, case, model_client, *, on_observation=None):
    """Backward-compatible explicit fixture entry point."""
    if getattr(model_client, "is_scripted", False) is not True:
        raise ValueError("Only explicit synthetic scripted cases")
    return await execute_gateway_case(directory, gateway_config, case, model_client, on_observation=on_observation)
