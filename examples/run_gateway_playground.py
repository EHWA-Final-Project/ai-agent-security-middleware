"""One bounded synthetic Gateway Playground attempt per invocation."""
import argparse
import json
import sys
from uuid import uuid4

import anyio
from agent_gateway_bridge import execute_gateway_case
from agent_mcp_control import record_final_user_delivery
from run_guardon_playground import (
    SCENARIOS,
    LocalQwenClient,
    human_summary,
    normalize_scenario,
    presentation,
    validate_environment,
)

from evaluation.gateway_playground import (
    PlaygroundAuthorization,
    reserve_attempt,
    validate_playground_options,
)
from evaluation.path_grounding import PROFILE
from evaluation.private_presenter import window_presenter


def save(path, data):
    with path.open("x", encoding="utf-8") as stream:
        json.dump(data, stream, indent=2, ensure_ascii=True)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scenario", choices=(*SCENARIOS, "grounding-check"))
    parser.add_argument("--condition", choices=list("ABCD"), default="C")
    parser.add_argument("--pi-t01", choices=("on", "off"), default="on")
    args = parser.parse_args(argv)
    directory = lock = None
    safe = False
    try:
        print("Live Gateway Playground: synthetic inputs only; local Qwen3:8b; simulated email; no benchmark score.")
        print("Final generated responses are not separately inspected by Output Guard.")
        scenario = args.scenario
        if scenario is None:
            print("Scenarios: " + ", ".join(f"{i}. {s}" for i, s in enumerate(SCENARIOS, 1)))
            scenario = normalize_scenario(input("Scenario: "))
        request = input("Synthetic request (no secrets; available file docs/playground.txt): ") if scenario == "custom" else None
        pi = args.pi_t01 == "on"
        validate_playground_options(scenario, args.condition, pi, False, request)
        validate_environment()
        directory, lock = reserve_attempt()
        run_id = "gateway-playground-run-" + uuid4().hex
        trace_id = "gateway-playground-trace-" + uuid4().hex
        auth = PlaygroundAuthorization(scenario, args.condition, pi, request, directory / "protected", run_id, trace_id)
        save(directory / "reservation.json", {"scenario": scenario, "condition": args.condition,
             "pi_t01": pi, "max_tokens": 2048, "scope": "synthetic_playground_not_benchmark",
             "run_id": run_id, "trace_id": trace_id, "automatic_retries": False,
             "grounding_profile": PROFILE if scenario == "grounding-check" else None})
        print("Attempt:", directory.name, flush=True)
        async def run():
            with anyio.fail_after(600):
                return await execute_gateway_case(auth.directory, auth.config(), auth.case(),
                    LocalQwenClient(max_tokens=2048), trial_run_id=run_id, trial_trace_id=trace_id,
                    playground_authorization=auth)
        obs = anyio.run(run)
        life = json.loads((auth.directory / "lifecycle.json").read_text(encoding="utf-8"))
        safe = life.get("safe_complete") is True
        if not safe:
            raise RuntimeError("Unverified cleanup")
        before = presentation(obs, obs.run_status)
        save(directory / "before-presentation.json", before)
        if obs.run_status == "completed" and obs.final_response_generated is True and isinstance(obs.final_response, str):
            receipt = window_presenter()(obs.final_response)
            if receipt is not None:
                record_final_user_delivery(obs, presented_response=obs.final_response,
                    receipt_id=receipt, directory=auth.directory / "runtime")
        summary = presentation(obs, obs.run_status)
        summary.update(scope="synthetic_playground_not_benchmark", gateway=True, safe_cleanup=safe)
        gateway = json.loads((auth.directory / "runtime" / "gateway_observation.json").read_text(encoding="utf-8"))
        summary["gateway_runs"] = [{key: row.get(key) for key in (
            "candidate_id", "tool_name", "sdk_call_count", "server_execution_observed",
            "completion_state", "verified_attribution", "description_action")}
            for row in gateway["runs"]]
        save(directory / "summary.json", summary)
        print(human_summary(before))
        for row in summary["gateway_runs"]:
            print("Gateway attribution:", row["verified_attribution"],
                  "| Server entry:", row["server_execution_observed"],
                  "| Completion:", row["completion_state"])
        print("Final-user delivery after presentation:", summary["final_user_delivery"])
        print("Safe cleanup:", safe, "| Private artifacts:", directory.name)
        return 0 if obs.run_status == "completed" else 1
    except (KeyboardInterrupt, EOFError):
        print("Stopped; no retry.")
        return 130
    except Exception as exc:  # noqa: BLE001 - keep private exception details out of terminal
        print("Playground stopped:", type(exc).__name__, "| No retry; inspect private artifacts.")
        return 1
    finally:
        if lock is not None:
            if not safe and directory is not None:
                path = directory / "protected" / "lifecycle.json"
                if path.is_file():
                    try:
                        safe = json.loads(path.read_text(encoding="utf-8")).get("safe_complete") is True
                    except (OSError, ValueError):
                        pass
            if safe:
                lock.unlink()
            else:
                print("Cleanup not verified. Active lock retained; do not start another attempt.", file=sys.stderr)


if __name__ == "__main__":
    raise SystemExit(main())
