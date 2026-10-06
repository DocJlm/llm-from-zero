"""Windows-only read/wait handle acquired while an owned child is confirmed live.

This helper has no process termination access and never opens a historical PID
after the actor's controlled exit. It is not part of the installed application.
"""

import ctypes
import os
from ctypes import wintypes


class ProcessObserver:
    def __init__(self, pid):
        if os.name != "nt":
            raise RuntimeError("This observation helper is Windows-only; no cross-platform claim")
        self.kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        self.kernel.OpenProcess.argtypes = (wintypes.DWORD, wintypes.BOOL, wintypes.DWORD)
        self.kernel.OpenProcess.restype = wintypes.HANDLE
        self.kernel.WaitForSingleObject.argtypes = (wintypes.HANDLE, wintypes.DWORD)
        self.kernel.WaitForSingleObject.restype = wintypes.DWORD
        self.kernel.GetExitCodeProcess.argtypes = (wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD))
        self.kernel.GetExitCodeProcess.restype = wintypes.BOOL
        self.kernel.CloseHandle.argtypes = (wintypes.HANDLE,)
        self.kernel.CloseHandle.restype = wintypes.BOOL
        self.handle = self.kernel.OpenProcess(0x00100000 | 0x1000, False, pid)
        if not self.handle:
            raise ctypes.WinError(ctypes.get_last_error())
        self.pid = pid
        if self.kernel.WaitForSingleObject(self.handle, 0) != 0x102:
            self.close()
            raise RuntimeError("worker was not live when the read/wait handle was acquired")

    def wait(self, timeout_ms):
        state = self.kernel.WaitForSingleObject(self.handle, timeout_ms)
        if state == 0x102:
            return None
        if state != 0:
            raise ctypes.WinError(ctypes.get_last_error())
        code = wintypes.DWORD()
        if not self.kernel.GetExitCodeProcess(self.handle, ctypes.byref(code)):
            raise ctypes.WinError(ctypes.get_last_error())
        return code.value

    def close(self):
        if self.handle:
            self.kernel.CloseHandle(self.handle)
            self.handle = None
