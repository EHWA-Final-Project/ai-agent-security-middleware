"""Serial process-wide capture using the existing Playground descriptor boundary."""

import inspect
import os
from contextlib import contextmanager
from threading import Lock

_CAPTURE_LOCK = Lock()


@contextmanager
def private_native_logs(log):
    from examples.run_guardon_playground import private_runtime_logs

    if not _CAPTURE_LOCK.acquire(blocking=False):
        raise ValueError("Concurrent process-wide log capture is unsupported")
    saved = None
    try:
        # MCP binds stderr when its module loads. Embedded hosts/pytest may bind
        # a descriptor other than 2; redirect that descriptor too, never patch Gateway.
        from mcp.client.stdio import stdio_client

        stream = inspect.signature(stdio_client).parameters["errlog"].default
        descriptor = stream.fileno()
        stream.flush()
        if descriptor not in (1, 2, log.fileno()):
            saved = (descriptor, os.dup(descriptor))
            os.dup2(log.fileno(), descriptor)
        with private_runtime_logs(log):
            yield
    finally:
        try:
            if saved is not None:
                descriptor, original = saved
                os.dup2(original, descriptor)
                os.close(original)
        finally:
            _CAPTURE_LOCK.release()
