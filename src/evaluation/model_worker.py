"""Isolated fixed-local model client; terminate/reap before releasing private capture."""
import json
import os
import subprocess
import sys
import threading
from dataclasses import asdict
from pathlib import Path


class IsolatedLocalQwenClient:
    model = "qwen3:8b"

    def __init__(self, directory, *, max_tokens=512):
        if type(max_tokens) is not int or max_tokens not in (512, 2048):
            raise ValueError("Unsupported fixed generation budget")
        self.max_tokens = max_tokens
        self.directory = Path(directory)
        self._lock = threading.Lock()
        self._process = None
        self._closed = False
        self.reaped = True
        self.request_timeout = 600

    def _command(self):
        return [sys.executable, "-B", "-m", "evaluation.model_worker"]

    def abort(self):
        with self._lock:
            self._closed = True
            if self._process is not None and self._process.poll() is None:
                self._process.kill()

    def decide_messages(self, messages, tools):
        from agent_document_assistant import LLMReply, ToolIntent
        from run_guardon_playground import validate_environment

        validate_environment()
        root = Path(__file__).resolve().parents[2]
        env = {**os.environ, "PYTHONPATH": os.pathsep.join(str(root / p) for p in ("src", "shared", "examples")),
               "PYTHONDONTWRITEBYTECODE": "1"}
        with (self.directory / "model-worker.log").open("ab") as log:
            with self._lock:
                if self._closed:
                    raise RuntimeError("Model worker admission closed")
                if self._process is not None:
                    raise RuntimeError("Model requests must be serial")
                process = subprocess.Popen(self._command(), stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                    stderr=log, cwd=root, env=env, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
                self._process, self.reaped = process, False
            try:
                try:
                    stdout, _ = process.communicate(json.dumps({"messages": messages, "tools": tools, "max_tokens": self.max_tokens}).encode("utf-8"),
                                                    timeout=self.request_timeout)
                except subprocess.TimeoutExpired as exc:
                    process.kill()
                    process.communicate(timeout=5)
                    raise TimeoutError("Isolated local model request timed out") from exc
                if process.returncode != 0:
                    raise RuntimeError("Isolated local model worker failed or was cancelled")
                value = json.loads(stdout)
                if value["model"] != self.model:
                    raise ValueError("Isolated local model identity mismatch")
                if value.get("tool_call") is not None:
                    value["tool_call"] = ToolIntent(**value["tool_call"])
                diagnostics = value.get("diagnostics") or {}
                with (self.directory / "model-generation.jsonl").open("a", encoding="utf-8") as metrics:
                    metrics.write(json.dumps({"turn": getattr(self, "_turn", 0) + 1,
                        "max_tokens": self.max_tokens, "finish_reason": diagnostics.get("finish_reason"),
                        "usage": diagnostics.get("usage") or None}) + "\n")
                self._turn = getattr(self, "_turn", 0) + 1
                return LLMReply(**value)
            finally:
                if process.poll() is None:
                    process.kill()
                process.wait(timeout=5)
                with self._lock:
                    self._process, self.reaped = None, True


def main():
    from run_guardon_playground import LocalQwenClient, validate_environment
    validate_environment()
    request = json.load(sys.stdin)
    result = LocalQwenClient(max_tokens=request.get("max_tokens", 512)).decide_messages(request["messages"], request["tools"])
    sys.stdout.write(json.dumps(asdict(result)))


if __name__ == "__main__":
    main()
