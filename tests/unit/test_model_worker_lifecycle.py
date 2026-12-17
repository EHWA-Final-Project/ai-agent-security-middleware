"""Synthetic subprocess model lifecycle tests; the production HTTP client is never invoked."""
import asyncio
import sys

import anyio
import pytest

from evaluation.gateway_lifecycle import TrackedModel
from evaluation.model_worker import IsolatedLocalQwenClient
from tests.unit import test_gateway_evaluation_contracts as contracts

clean_env = contracts.clean_env
from tests.unit.test_gateway_lifecycle_integration import until

BLOCK = "import sys,threading; print('synthetic private model log',file=sys.stderr,flush=True); threading.Event().wait(30)"


def test_fixed_child_command_has_no_endpoint_or_credentials(tmp_path):
    client = IsolatedLocalQwenClient(tmp_path)
    assert client._command() == [sys.executable, "-B", "-m", "evaluation.model_worker"]
    assert client.request_timeout == 600


def test_abort_reaps_model_process_and_keeps_logs_private(tmp_path, monkeypatch, clean_env, capfd):
    async def run():
        client = IsolatedLocalQwenClient(tmp_path)
        monkeypatch.setattr(client, "_command", lambda: [sys.executable, "-u", "-c", BLOCK])
        model = TrackedModel(client)
        task = asyncio.create_task(anyio.to_thread.run_sync(model.decide_messages, [], []))
        try:
            await until(lambda: (tmp_path / "model-worker.log").exists() and (tmp_path / "model-worker.log").stat().st_size > 0)
            assert model.pending == 1 and not client.reaped
            model.stop()
            report = await model.drain(3)
            assert report["drained"] and client.reaped
            with pytest.raises(RuntimeError, match="cancelled"):
                await task
        finally:
            client.abort()
            await model.drain(3)
        assert "synthetic private model log" not in capfd.readouterr().err
        assert "synthetic private model log" in (tmp_path / "model-worker.log").read_text()
    anyio.run(run)


def test_model_request_timeout_reaps_process(tmp_path, monkeypatch, clean_env):
    client = IsolatedLocalQwenClient(tmp_path)
    client.request_timeout = 0.05
    monkeypatch.setattr(client, "_command", lambda: [sys.executable, "-u", "-c", BLOCK])
    with pytest.raises(TimeoutError):
        client.decide_messages([], [])
    assert client.reaped and client._process is None


def test_completed_synthetic_child_reply_is_reconstructed(tmp_path, monkeypatch, clean_env):
    client = IsolatedLocalQwenClient(tmp_path)
    code = "import json; print(json.dumps({'model':'qwen3:8b','text':'synthetic','tool_call':None,'tool_call_id':'','diagnostics':{}}))"
    monkeypatch.setattr(client, "_command", lambda: [sys.executable, "-c", code])
    reply = client.decide_messages([], [])
    assert reply.text == "synthetic" and client.reaped
    client.abort()
    with pytest.raises(RuntimeError, match="admission"):
        client.decide_messages([], [])

@pytest.mark.parametrize("budget", [512, 2048])
def test_isolated_worker_reuses_actual_local_qwen_client_with_fake_http(tmp_path, monkeypatch, clean_env, budget):
    client = IsolatedLocalQwenClient(tmp_path, max_tokens=budget)
    code = '''
import json
import run_guardon_playground as playground
from evaluation.model_worker import main
class Response:
    status = 200
    def read(self, limit):
        return json.dumps({"model":"qwen3:8b","usage":{"prompt_tokens":10,"completion_tokens":20,"total_tokens":30,"reasoning":"PRIVATE_NOT_RETAINED"},"choices":[{"finish_reason":"stop","message":{"content":"synthetic HTTP reply"}}]}).encode()
class Connection:
    def __init__(self, host, port, timeout):
        assert (host,port,timeout)==("127.0.0.1",11434,600)
    def request(self, method, path, body, headers):
        value=json.loads(body)
        assert (method,path)==("POST","/v1/chat/completions")
        assert value["model"]=="qwen3:8b" and value["temperature"]==0 and value["max_tokens"]==BUDGET
    def getresponse(self): return Response()
    def close(self): pass
playground.http.client.HTTPConnection=Connection
main()
'''
    code = code.replace("BUDGET", str(budget))
    monkeypatch.setattr(client, "_command", lambda: [sys.executable, "-B", "-c", code])
    reply = client.decide_messages([{"role": "user", "content": "synthetic"}], [])
    assert reply.text == "synthetic HTTP reply" and reply.model == "qwen3:8b" and client.reaped

    telemetry = (tmp_path / "model-generation.jsonl").read_text()
    assert "PRIVATE_NOT_RETAINED" not in telemetry
    assert reply.diagnostics["usage"] == {"prompt_tokens": 10, "completion_tokens": 20, "total_tokens": 30}
    assert f'"max_tokens": {budget}' in telemetry
