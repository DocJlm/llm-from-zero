"""Read process memory counters; this is whole-process memory, not model tensor memory."""
import os,sys
def memory_counters():
    if os.name=='nt':
        import ctypes
        from ctypes import wintypes
        class Counters(ctypes.Structure):
            _fields_=[('cb',wintypes.DWORD),('PageFaultCount',wintypes.DWORD)]+[(name,ctypes.c_size_t) for name in [
                'PeakWorkingSetSize','WorkingSetSize','QuotaPeakPagedPoolUsage','QuotaPagedPoolUsage','QuotaPeakNonPagedPoolUsage',
                'QuotaNonPagedPoolUsage','PagefileUsage','PeakPagefileUsage','PrivateUsage']]
        kernel=ctypes.WinDLL('kernel32',use_last_error=True);psapi=ctypes.WinDLL('psapi',use_last_error=True)
        kernel.GetCurrentProcess.argtypes=[];kernel.GetCurrentProcess.restype=wintypes.HANDLE
        psapi.GetProcessMemoryInfo.argtypes=[wintypes.HANDLE,ctypes.POINTER(Counters),wintypes.DWORD];psapi.GetProcessMemoryInfo.restype=wintypes.BOOL
        values=Counters();values.cb=ctypes.sizeof(values)
        if not psapi.GetProcessMemoryInfo(kernel.GetCurrentProcess(),ctypes.byref(values),values.cb):raise ctypes.WinError(ctypes.get_last_error())
        return {'peak_working_set_bytes':values.PeakWorkingSetSize,'working_set_bytes':values.WorkingSetSize,'private_commit_bytes':values.PrivateUsage,
                'scope':'whole current Windows process, includes runtime/imports/buffers; not peak tensor bytes or VRAM'}
    import resource
    scale=1 if sys.platform=='darwin' else 1024
    return {'peak_working_set_bytes':int(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)*scale,
            'scope':'whole-process maximum RSS; Unix branch not exercised in Windows evidence'}
