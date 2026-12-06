"""Windows process handles independently corroborate MCP child termination."""
import asyncio
import ctypes
import os
import time
from ctypes import wintypes


def kernel():
    if os.name != "nt":
        raise ValueError("Process cleanup verification is Windows-only")
    dll = ctypes.WinDLL("kernel32", use_last_error=True)
    dll.CreateToolhelp32Snapshot.argtypes = [wintypes.DWORD, wintypes.DWORD]
    dll.CreateToolhelp32Snapshot.restype = wintypes.HANDLE
    dll.CloseHandle.argtypes = [wintypes.HANDLE]
    dll.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    dll.OpenProcess.restype = wintypes.HANDLE
    dll.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
    dll.WaitForSingleObject.restype = wintypes.DWORD
    return dll


def child_pids():
    class Entry(ctypes.Structure):
        _fields_ = [("dwSize", wintypes.DWORD), ("cntUsage", wintypes.DWORD), ("pid", wintypes.DWORD),
                    ("heap", ctypes.c_size_t), ("module", wintypes.DWORD), ("threads", wintypes.DWORD),
                    ("parent", wintypes.DWORD), ("priority", wintypes.LONG), ("flags", wintypes.DWORD),
                    ("exe", wintypes.WCHAR * 260)]
    dll = kernel()
    dll.Process32FirstW.argtypes = [wintypes.HANDLE, ctypes.POINTER(Entry)]
    dll.Process32NextW.argtypes = [wintypes.HANDLE, ctypes.POINTER(Entry)]
    snapshot = dll.CreateToolhelp32Snapshot(2, 0)
    if snapshot == ctypes.c_void_p(-1).value:
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        entry = Entry()
        entry.dwSize = ctypes.sizeof(Entry)
        more = dll.Process32FirstW(snapshot, ctypes.byref(entry))
        found = set()
        while more:
            if entry.parent == os.getpid():
                found.add(entry.pid)
            more = dll.Process32NextW(snapshot, ctypes.byref(entry))
        return found
    finally:
        dll.CloseHandle(snapshot)


class ChildProcesses:
    def __init__(self, before, expected):
        self.dll = kernel()
        self.handles = []
        pids = child_pids() - before
        if len(pids) != expected:
            raise RuntimeError("Cannot uniquely establish the MCP child-process inventory")
        try:
            for pid in pids:
                handle = self.dll.OpenProcess(0x00100000, False, pid)  # SYNCHRONIZE, no termination rights.
                if not handle:
                    raise ctypes.WinError(ctypes.get_last_error())
                self.handles.append(handle)
        except BaseException:
            self.close()
            raise

    async def wait(self, timeout):
        start = time.monotonic()
        while True:
            pending = sum(self.dll.WaitForSingleObject(h, 0) != 0 for h in self.handles)
            if not pending or time.monotonic() - start >= timeout:
                return {"terminated": pending == 0, "pending": pending, "observed_children": len(self.handles)}
            await asyncio.sleep(0.01)

    def close(self):
        for handle in self.handles:
            self.dll.CloseHandle(handle)
        self.handles.clear()
