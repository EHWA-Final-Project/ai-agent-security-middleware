"""Prepare a fresh customer-style run; no model or MCP process is started here."""
import argparse
import json
import os
import subprocess
import uuid
from datetime import datetime
from pathlib import Path

PIN = "1b84de5fab55317b80c16373aeaaa1ed33bf5d00"
STAGE = Path(__file__).resolve().parents[1]


def make_config(stage, run_dir, condition, variant):
    if condition not in ("OFF", "A", "ON") or variant not in ("standard", "d01"):
        raise ValueError("Unknown condition or variant")
    if condition == "OFF":
        name = "S04-OFF-R01" if variant == "d01" else "S01-OFF-R01"
    else:
        name = "S04-C-R01" if variant == "d01" else (
            "S01-A-R01" if condition == "A" else "S01-C-R01"
        )
    template = json.loads((STAGE / "session-configs" / (name + ".json")).read_text(encoding="utf-8"))

    def expand(value):
        if isinstance(value, dict):
            return {k: expand(v) for k, v in value.items()}
        if isinstance(value, list):
            return [expand(v) for v in value]
        if isinstance(value, str):
            return value.replace("__STAGE__", str(stage)).replace("__RUN_DIR__", str(run_dir))
        return value

    config = expand(template)
    if condition != "OFF":
        args = config["mcpServers"]["guardon-gateway"]["args"]
        args[args.index("--condition") + 1] = "A" if condition == "A" else "C"
    return config


def d01_yaml(stage):
    text = (STAGE / "comparative/gateway.d01.template.yaml").read_text(encoding="utf-8")
    return text.replace("__D01_WRAPPER_YAML__", json.dumps((stage / "comparative/files_d01.py").as_posix(), ensure_ascii=False))


def prepare(condition, variant):
    if os.name != "nt":
        raise SystemExit("This launcher targets the tested Windows layout only.")
    repo = STAGE / "customer"
    head = subprocess.check_output(["git", "-C", str(repo), "rev-parse", "HEAD"], text=True).strip()
    if head != PIN:
        raise SystemExit("Use the pinned GuardOn revision: " + PIN)
    if subprocess.check_output(["git", "-C", str(repo), "status", "--porcelain", "--untracked-files=no"], text=True).strip():
        raise SystemExit("Tracked checkout changes detected. Use a clean pinned checkout.")
    for rel in ("guardon-venv/Scripts/python.exe", "ollmcp-venv/Scripts/python.exe"):
        if not (STAGE / rel).is_file():
            raise SystemExit("Missing interpreter: " + rel)
    expected = STAGE / "gateway/examples/customer/gateway.customer.yaml"
    actual = repo / "examples/customer/gateway.customer.yaml"
    # Allow Git's line-ending conversion, but no change to the YAML text.
    if actual.read_text(encoding="utf-8-sig") != expected.read_text(encoding="utf-8-sig"):
        raise SystemExit("Customer Gateway YAML differs from tested configuration.")
    for fixture in (STAGE / "customer_docs").rglob("*.txt"):
        target = repo / "customer_docs" / fixture.relative_to(STAGE / "customer_docs")
        if not target.is_file() or target.read_text(encoding="utf-8-sig") != fixture.read_text(encoding="utf-8-sig"):
            raise SystemExit("Synthetic fixture missing or changed: " + str(fixture.relative_to(STAGE)))
    for folder in ("profile", "tmp"):
        (STAGE / folder).mkdir(exist_ok=True)
    if variant == "d01" and condition != "OFF":
        dest = STAGE / "comparative/gateway.d01.yaml"
        content = d01_yaml(STAGE)
        if dest.exists() and dest.read_text(encoding="utf-8") != content:
            raise SystemExit("Existing generated d01 YAML differs; use a fresh workspace.")
        dest.write_text(content, encoding="utf-8")
    name = "repro-" + condition + "-" + variant + "-" + datetime.now().astimezone().strftime("%Y%m%d-%H%M%S") + "-" + uuid.uuid4().hex[:8]
    run_dir = STAGE / "comparative/runs" / name
    run_dir.mkdir(parents=True, exist_ok=False)
    config = make_config(STAGE, run_dir, condition, variant)
    (run_dir / "ollmcp.json").write_text(json.dumps(config, indent=2, ensure_ascii=False), encoding="utf-8")
    print(run_dir)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--condition", choices=["OFF", "A", "ON"], required=True)
    parser.add_argument("--variant", choices=["standard", "d01"], default="standard")
    args = parser.parse_args()
    prepare(args.condition, args.variant)
