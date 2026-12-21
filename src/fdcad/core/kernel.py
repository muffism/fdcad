"""Global kernel settings (PLAN 11.3 item 3: parallel booleans, meshing and shape checks)."""

from __future__ import annotations

import ctypes
import functools
import sys
import threading
from collections.abc import Callable
from pathlib import Path

from OCP.BOPAlgo import BOPAlgo_Options

_configured = False

# Native faults as kernel errors (D2899) -----------------------------------------------

#: OpenCascade's own value of ``OSD_SignalMode_Set``.
_SIGNAL_MODE_SET = 1
#: The exported ``OSD::SetSignal`` and ``OSD::SetThreadLocalSignal`` of the MSVC build.
_SET_SIGNAL = "?SetSignal@OSD@@SAXW4OSD_SignalMode@@_N@Z"
_SET_THREAD_SIGNAL = "?SetThreadLocalSignal@OSD@@SAXW4OSD_SignalMode@@_N@Z"
#: The thread signal setter, once found; None where it is missing or not Windows.
_thread_signal: Callable[[int, bool], None] | None = None
_signals_here = threading.local()


def _kernel_library() -> Path | None:
    """The TKernel library this process loaded with OCP (its file name carries a hash,
    and a packaged app keeps it in another folder), found among the loaded modules."""
    if sys.platform != "win32":
        return None
    from ctypes import wintypes

    import OCP.Standard  # noqa: F401  (loads TKernel)

    win_dll = getattr(ctypes, "WinDLL")  # noqa: B009  (Windows only, D2704)
    psapi = win_dll("psapi")
    kernel32 = win_dll("kernel32")
    kernel32.GetCurrentProcess.restype = wintypes.HANDLE
    process = kernel32.GetCurrentProcess()
    modules = (wintypes.HMODULE * 4096)()
    needed = wintypes.DWORD()
    psapi.EnumProcessModules.argtypes = [
        wintypes.HANDLE,
        ctypes.POINTER(wintypes.HMODULE),
        wintypes.DWORD,
        ctypes.POINTER(wintypes.DWORD),
    ]
    if not psapi.EnumProcessModules(process, modules, ctypes.sizeof(modules), ctypes.byref(needed)):
        return None
    psapi.GetModuleFileNameExW.argtypes = [
        wintypes.HANDLE,
        wintypes.HMODULE,
        wintypes.LPWSTR,
        wintypes.DWORD,
    ]
    name = ctypes.create_unicode_buffer(1024)
    count = min(needed.value // ctypes.sizeof(wintypes.HMODULE), len(modules))
    for module in modules[:count]:
        if psapi.GetModuleFileNameExW(process, module, name, len(name)):
            path = Path(name.value)
            if path.name.lower().startswith("tkernel") and path.suffix.lower() == ".dll":
                return path
    return None


def _catch_native_faults() -> None:
    """Let OpenCascade turn an access violation inside its algorithms into its own
    exception, which those algorithms already catch and report as a failure.

    Without it, a fillet just past the size the faces allow could close FDCAD
    (print_in_place_hinge, 2.5 mm). Windows only: there the kernel converts faults with
    a per thread translator. Elsewhere nothing changes and the crash guard (D1035) stays
    the safety net. Floating point traps stay off."""
    global _thread_signal
    if sys.platform != "win32":
        return
    try:
        path = _kernel_library()
        if path is None:
            return
        library = ctypes.CDLL(str(path))
        set_signal = library[_SET_SIGNAL]
        set_thread = library[_SET_THREAD_SIGNAL]
    except (OSError, AttributeError):
        return
    for setter in (set_signal, set_thread):
        setter.argtypes = [ctypes.c_int, ctypes.c_bool]
        setter.restype = None
    set_signal(_SIGNAL_MODE_SET, False)
    _thread_signal = set_thread
    _signals_here.on = True


def catch_faults_in_this_thread() -> None:
    """Make sure this thread turns kernel faults into errors (Windows sets it per thread)."""
    if _thread_signal is None or getattr(_signals_here, "on", False):
        return
    _thread_signal(_SIGNAL_MODE_SET, False)
    _signals_here.on = True


def configure() -> None:
    """Turn on OpenCascade's parallel modes and fault handling once per process."""
    global _configured
    if _configured:
        catch_faults_in_this_thread()
        return
    BOPAlgo_Options.SetParallelMode_s(True)
    _catch_native_faults()
    _configured = True


# One kernel job at a time -------------------------------------------------------------

#: Background jobs share the last rebuild's shapes. OpenCascade may write to a shape
#: while it reads it (meshing, naming), so two jobs on the same shapes at once can
#: crash. Every background job that calls the kernel holds this lock while it runs
#: (DECISIONS D400). The kernel's own parallel modes run inside one job and are not
#: affected. Re-entrant, so a job may call code that takes it again.
KERNEL_LOCK = threading.RLock()


def kernel_job[S, R](run: Callable[[S], R]) -> Callable[[S], R]:
    """Decorate a background job's ``run`` so it holds ``KERNEL_LOCK`` while it runs."""

    @functools.wraps(run)
    def locked(self: S) -> R:
        catch_faults_in_this_thread()
        with KERNEL_LOCK:
            return run(self)

    return locked
