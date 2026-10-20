"""Native Windows job ownership, process identity and accounting; no extra packages."""
import ctypes as C
from ctypes import wintypes as W
import os
import uuid


class BasicLimits(C.Structure):
    _fields_ = [("process_time", C.c_longlong), ("job_time", C.c_longlong),
                ("flags", W.DWORD), ("min_working_set", C.c_size_t),
                ("max_working_set", C.c_size_t), ("active_limit", W.DWORD),
                ("affinity", C.c_size_t), ("priority", W.DWORD), ("scheduling", W.DWORD)]


class IOCounters(C.Structure):
    _fields_ = [(name, C.c_ulonglong) for name in ("reads", "writes", "other", "read_bytes", "write_bytes", "other_bytes")]


class ExtendedLimits(C.Structure):
    _fields_ = [("basic", BasicLimits), ("io", IOCounters),
                ("process_memory_limit", C.c_size_t), ("job_memory_limit", C.c_size_t),
                ("peak_process_memory", C.c_size_t), ("peak_job_memory", C.c_size_t)]


class Accounting(C.Structure):
    _fields_ = [("user", C.c_longlong), ("kernel", C.c_longlong),
                ("period_user", C.c_longlong), ("period_kernel", C.c_longlong),
                ("page_faults", W.DWORD), ("total_processes", W.DWORD),
                ("active_processes", W.DWORD), ("terminated_by_limit", W.DWORD)]


class ThreadEntry(C.Structure):
    _fields_ = [("size", W.DWORD), ("usage", W.DWORD), ("thread_id", W.DWORD),
                ("owner_pid", W.DWORD), ("base_priority", W.LONG),
                ("delta_priority", W.LONG), ("flags", W.DWORD)]


def api():
    if os.name != "nt":
        raise RuntimeError("Windows Job Object backend required; no silent uncontained fallback")
    kernel = C.WinDLL("kernel32", use_last_error=True)
    signatures = {
        "CreateJobObjectW": ([W.LPVOID, W.LPCWSTR], W.HANDLE),
        "OpenJobObjectW": ([W.DWORD, W.BOOL, W.LPCWSTR], W.HANDLE),
        "SetInformationJobObject": ([W.HANDLE, C.c_int, W.LPVOID, W.DWORD], W.BOOL),
        "QueryInformationJobObject": ([W.HANDLE, C.c_int, W.LPVOID, W.DWORD, W.LPVOID], W.BOOL),
        "AssignProcessToJobObject": ([W.HANDLE, W.HANDLE], W.BOOL),
        "TerminateJobObject": ([W.HANDLE, W.UINT], W.BOOL),
        "CloseHandle": ([W.HANDLE], W.BOOL),
        "OpenProcess": ([W.DWORD, W.BOOL, W.DWORD], W.HANDLE),
        "GetProcessTimes": ([W.HANDLE, W.LPVOID, W.LPVOID, W.LPVOID, W.LPVOID], W.BOOL),
        "WaitForSingleObject": ([W.HANDLE, W.DWORD], W.DWORD),
        "CreateToolhelp32Snapshot": ([W.DWORD, W.DWORD], W.HANDLE),
        "Thread32First": ([W.HANDLE, W.LPVOID], W.BOOL),
        "Thread32Next": ([W.HANDLE, W.LPVOID], W.BOOL),
        "OpenThread": ([W.DWORD, W.BOOL, W.DWORD], W.HANDLE),
        "ResumeThread": ([W.HANDLE], W.DWORD),
        "GetCurrentProcess": ([], W.HANDLE),
        "IsProcessInJob": ([W.HANDLE, W.HANDLE, W.LPVOID], W.BOOL),
    }
    for name, (args, result) in signatures.items():
        getattr(kernel, name).argtypes = args
        getattr(kernel, name).restype = result
    return kernel


def checked(value):
    if not value:
        raise C.WinError(C.get_last_error())
    return value


def creation_time(kernel, handle):
    created, exited, kernel_time, user_time = [W.FILETIME() for _ in range(4)]
    checked(kernel.GetProcessTimes(handle, C.byref(created), C.byref(exited), C.byref(kernel_time), C.byref(user_time)))
    return (created.dwHighDateTime << 32) | created.dwLowDateTime


def process_identity(pid):
    kernel = api()
    handle = checked(kernel.OpenProcess(0x1000 | 0x100000, False, pid))
    try:
        return {"pid": pid, "creation_filetime": creation_time(kernel, handle)}
    finally:
        kernel.CloseHandle(handle)


def same_process_alive(identity):
    """True/False/None; access failure is unknown, never proof of termination."""
    kernel = api()
    handle = kernel.OpenProcess(0x1000 | 0x100000, False, identity["pid"])
    if not handle:
        return False if C.get_last_error() == 87 else None
    try:
        if creation_time(kernel, handle) != identity["creation_filetime"]:
            return False
        status = kernel.WaitForSingleObject(handle, 0)
        return True if status == 258 else False if status == 0 else None
    except OSError:
        return None
    finally:
        kernel.CloseHandle(handle)


def resume_suspended_process(process):
    kernel = api()
    snapshot = kernel.CreateToolhelp32Snapshot(0x00000004, 0)
    if snapshot == C.c_void_p(-1).value:
        raise C.WinError(C.get_last_error())
    tids = []
    try:
        entry = ThreadEntry()
        entry.size = C.sizeof(entry)
        more = kernel.Thread32First(snapshot, C.byref(entry))
        while more:
            if entry.owner_pid == process.pid:
                tids.append(entry.thread_id)
            entry.size = C.sizeof(entry)
            more = kernel.Thread32Next(snapshot, C.byref(entry))
        if C.get_last_error() != 18:
            raise C.WinError(C.get_last_error())
    finally:
        kernel.CloseHandle(snapshot)
    if len(tids) != 1:
        raise RuntimeError("expected exactly one suspended primary thread")
    thread = checked(kernel.OpenThread(0x0002, False, tids[0]))
    try:
        prior = kernel.ResumeThread(thread)
        if prior != 1:
            raise RuntimeError("unexpected initial suspend count: " + str(prior))
    finally:
        kernel.CloseHandle(thread)
    return {"thread_id": tids[0], "previous_suspend_count": prior}


def current_process_in_job(name):
    kernel = api()
    handle = checked(kernel.OpenJobObjectW(0x0004, False, name))
    try:
        belongs = W.BOOL()
        checked(kernel.IsProcessInJob(kernel.GetCurrentProcess(), handle, C.byref(belongs)))
        return bool(belongs.value)
    finally:
        kernel.CloseHandle(handle)


class WindowsJob:
    def __init__(self):
        self.kernel = api()
        self.name = "Local\\llm-study-" + uuid.uuid4().hex
        C.set_last_error(0)
        self.handle = checked(self.kernel.CreateJobObjectW(None, self.name))
        try:
            if C.get_last_error() == 183:
                raise RuntimeError("unexpected pre-existing job name")
            limits = ExtendedLimits()
            limits.basic.flags = 0x2000  # KILL_ON_JOB_CLOSE; no breakaway flags.
            checked(self.kernel.SetInformationJobObject(self.handle, 9, C.byref(limits), C.sizeof(limits)))
        except BaseException:
            self.close()
            raise

    def assign(self, process):
        # CPython's existing process HANDLE identifies exactly the child we spawned.
        checked(self.kernel.AssignProcessToJobObject(self.handle, W.HANDLE(int(process._handle))))

    def sample(self):
        account, limits = Accounting(), ExtendedLimits()
        checked(self.kernel.QueryInformationJobObject(self.handle, 1, C.byref(account), C.sizeof(account), None))
        checked(self.kernel.QueryInformationJobObject(self.handle, 9, C.byref(limits), C.sizeof(limits), None))
        return {"active_processes": account.active_processes, "total_processes": account.total_processes,
                "user_cpu_seconds": account.user / 10_000_000,
                "kernel_cpu_seconds": account.kernel / 10_000_000,
                "peak_job_memory_bytes": limits.peak_job_memory,
                "peak_process_memory_bytes": limits.peak_process_memory,
                "memory_definition": "Windows PeakJobMemoryUsed/PeakProcessMemoryUsed; not RSS or GPU VRAM"}

    def terminate(self, code=124):
        checked(self.kernel.TerminateJobObject(self.handle, code))

    def close(self):
        if getattr(self, "handle", None):
            self.kernel.CloseHandle(self.handle)
            self.handle = None

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()


def observe_job(name):
    kernel = api()
    handle = kernel.OpenJobObjectW(0x0004, False, name)  # QUERY only.
    if not handle:
        error = C.get_last_error()
        return {"exists": False, "active_processes": 0} if error == 2 else {"exists": None, "error": error}
    try:
        account = Accounting()
        checked(kernel.QueryInformationJobObject(handle, 1, C.byref(account), C.sizeof(account), None))
        return {"exists": True, "active_processes": account.active_processes}
    except OSError as exc:
        return {"exists": None, "error": str(exc)}
    finally:
        kernel.CloseHandle(handle)
