"""Stops the server when the run.bat window that started it is closed (Windows only).

run.bat sets STOP_WITH_WINDOW=1. Closing a terminal tab can leave the server running; this
thread finds the cmd.exe that started the server and ends the server when that window is gone.
"""
import ctypes
import os
import threading
import time

TH32CS_SNAPPROCESS = 0x2
SYNCHRONIZE = 0x00100000
WAIT_OBJECT_0 = 0


class _Entry(ctypes.Structure):
    _fields_ = [("dwSize", ctypes.c_ulong), ("cntUsage", ctypes.c_ulong), ("th32ProcessID", ctypes.c_ulong),
                ("th32DefaultHeapID", ctypes.c_void_p), ("th32ModuleID", ctypes.c_ulong),
                ("cntThreads", ctypes.c_ulong), ("th32ParentProcessID", ctypes.c_ulong),
                ("pcPriClassBase", ctypes.c_long), ("dwFlags", ctypes.c_ulong), ("szExeFile", ctypes.c_char * 260)]


def _processes() -> dict:
    k = ctypes.windll.kernel32
    k.CreateToolhelp32Snapshot.restype = ctypes.c_void_p
    snap = k.CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0)
    table = {}
    entry = _Entry()
    entry.dwSize = ctypes.sizeof(_Entry)
    ok = k.Process32First(ctypes.c_void_p(snap), ctypes.byref(entry))
    while ok:
        table[entry.th32ProcessID] = (entry.th32ParentProcessID, entry.szExeFile.decode(errors="ignore").lower())
        ok = k.Process32Next(ctypes.c_void_p(snap), ctypes.byref(entry))
    k.CloseHandle(ctypes.c_void_p(snap))
    return table


def find_window_process(pid: int, table: dict):
    """Walk up from pid and return the first cmd.exe ancestor, or None."""
    seen = set()
    while pid in table and pid not in seen:
        seen.add(pid)
        parent, name = table[pid]
        if name == "cmd.exe" and pid != os.getpid():
            return pid
        pid = parent
    return None


def _alive(pid: int) -> bool:
    k = ctypes.windll.kernel32
    k.OpenProcess.restype = ctypes.c_void_p
    handle = k.OpenProcess(SYNCHRONIZE, False, pid)
    if not handle:
        return False
    try:
        return k.WaitForSingleObject(ctypes.c_void_p(handle), 0) != WAIT_OBJECT_0
    finally:
        k.CloseHandle(ctypes.c_void_p(handle))


def start_if_enabled() -> None:
    if os.name != "nt" or os.environ.get("STOP_WITH_WINDOW") != "1":
        return
    window = find_window_process(os.getpid(), _processes())
    if window is None:
        return

    def watch() -> None:
        while _alive(window):
            time.sleep(1.5)
        os._exit(0)

    threading.Thread(target=watch, daemon=True, name="window-watch").start()
