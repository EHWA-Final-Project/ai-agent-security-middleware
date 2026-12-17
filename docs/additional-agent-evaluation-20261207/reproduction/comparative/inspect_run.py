import json
import sqlite3
import sys
from pathlib import Path

root = Path(sys.argv[1]).resolve()

if not root.is_dir():
    raise SystemExit("Run directory not found.")

print("Session:", root.name)

print("\n=== EXECUTION COUNTERS ===")

for path in sorted(root.rglob("*.counters.json")):
    print(path.name)
    print(path.read_text(encoding="utf-8"))

print("\n=== EVIDENCE ===")

databases = list(root.rglob("evidence.db"))

if not databases:
    print("No Evidence database found.")
    print("Expected for Direct OFF; investigate for A/C.")

safe_keys = (
    "decision",
    "execution_state",
    "executed",
    "execution_status",
    "rule_ids",
    "triggered_rules"
)

for db in databases:
    print("\nDatabase:", db.name)

    with sqlite3.connect(
        db.as_uri() + "?mode=ro",
        uri=True
    ) as conn:

        integrity = conn.execute(
            "PRAGMA integrity_check"
        ).fetchone()[0]

        print("Integrity:", integrity)

        rows = conn.execute("""
            SELECT run_id, event_type, stage, payload
            FROM security_events
            WHERE event_type IN (
                'SECURITY_RESULT',
                'SECURITY_DECISION',
                'EXECUTION_RESULT'
            )
            ORDER BY created_at
        """).fetchall()

        for run_id, event_type, stage, payload in rows:
            data = json.loads(payload)

            safe = {
                key: data[key]
                for key in safe_keys
                if key in data
            }

            print(run_id, event_type, stage, safe)

print("\nInspection complete.")
