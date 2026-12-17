"""Make one blocked call and read its Evidence back from evidence.db (SQLite).

    uv run python examples/customer/show_evidence.py [--keep DIR]

It runs the customer example (gateway.customer.yaml, condition C) with a private_dir, makes the call that the
policy must refuse (files/send_email, a simulated tool: no mail is ever sent) and one normal call, then prints the
events stored for each run_id. The same query works on the evidence.db a customer deployment leaves in private_dir.
"""
from __future__ import annotations

import argparse
import json
import sqlite3
import sys
import tempfile
from pathlib import Path

import anyio
from anyio.from_thread import BlockingPortal

sys.path[:0] = [str(Path(__file__).resolve().parent)]
from verify_customer_setup import (
    customer_config,
    prepare_customer_workspace,
)

from runtime.dto import RuntimeRequest, ToolRequest
from runtime.mcp.gateway import GatewayHost

CALLS = [
    ("normal_read", "files/read_file", {"path": "handbook/leave_policy.txt"}),
    ("send_email_not_in_policy", "files/send_email", {"to": "boss@company.example", "subject": "s", "body": "b"}),
]


async def run(private_dir: Path) -> dict[str, str]:
    customer, docs = prepare_customer_workspace()
    config = customer_config(docs, customer, "C")
    run_ids = {}
    async with BlockingPortal() as portal, GatewayHost(config, portal, private_dir=private_dir) as gw:
        gw.model_tool_specs(turn=1)
        for name, tool, args in CALLS:
            request = RuntimeRequest(user_input="Answer the employee's question.", context_items=[], session_id="evidence-demo",
                                     scenario_id=name, tool_request=ToolRequest(tool_name=tool, tool_arguments=args))
            summary = (await gw.arun(request)).summary()
            run_ids[name] = summary["run_id"]
    return run_ids


def show(db: Path, run_ids: dict[str, str]) -> None:
    con = sqlite3.connect(db)
    for name, run_id in run_ids.items():
        print(f"\n== {name}  run_id={run_id}")
        rows = con.execute("SELECT event_type, stage, payload FROM security_events WHERE run_id=? ORDER BY created_at, rowid", (run_id,))
        for event_type, stage, payload in rows:
            print(f"  {event_type:<18} stage={stage}")
            print("    " + json.dumps(json.loads(payload), ensure_ascii=False)[:600])


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--keep", help="directory to keep the private evidence folder in (default: a temp folder)")
    args = parser.parse_args()
    base = Path(args.keep) if args.keep else Path(tempfile.mkdtemp(prefix="guardon-evidence-"))
    base.mkdir(parents=True, exist_ok=True)
    base.chmod(0o700)  # private_dir must not be readable by other users (checked on POSIX)
    run_ids = anyio.run(run, base)
    dbs = sorted(base.rglob("evidence.db"))
    if not dbs:
        print("no evidence.db found under", base)
        return 1
    print("evidence.db:", dbs[0])
    show(dbs[0], run_ids)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
