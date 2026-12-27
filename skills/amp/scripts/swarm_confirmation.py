"""Interactive consent for one additional concurrent swarm."""
import os
import re
import sys
from pathlib import Path


def _display(value):
    return re.sub(r"[\x00-\x1f\x7f-\x9f\u2028-\u202e\u2066-\u2069]", " ", str(value))[:500]


def _windows_confirm(message):
    import ctypes
    user32 = ctypes.windll.user32
    station = user32.GetProcessWindowStation
    station.restype = ctypes.c_void_p
    handle = station()
    if not handle:
        return False
    class Flags(ctypes.Structure):
        _fields_ = [("inherit", ctypes.c_int), ("reserved", ctypes.c_int), ("flags", ctypes.c_uint)]
    info = Flags()
    query = user32.GetUserObjectInformationW
    query.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p, ctypes.c_uint, ctypes.c_void_p]
    if not query(handle, 1, ctypes.byref(info), ctypes.sizeof(info), None) or not info.flags & 1:
        return False
    return user32.MessageBoxW(None, message, "AMP Swarm", 0x124) == 6


def confirm_parallel(project_root: Path, existing_journal: Path, proposed_journal: Path,
                     run_id: str, goal: str) -> bool:
    if any(os.environ.get(k) for k in ("CI", "GITHUB_ACTIONS", "BUILD_NUMBER")):
        return False
    message = (
        f"Project: {_display(project_root)}\n"
        f"Active journal: {_display(existing_journal)}\n"
        f"Active run: {_display(run_id)}\n"
        f"Proposed journal: {_display(proposed_journal)}\n"
        f"Goal: {_display(goal)}\n\n"
        "Allow one additional concurrent swarm with a separate Orchestrator?"
    )
    try:
        if sys.platform == "win32":
            return _windows_confirm(message)
        if not (os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY") or sys.platform == "darwin"):
            return False
        import tkinter as tk
        from tkinter import messagebox
        root = tk.Tk()
        try:
            root.withdraw()
            return messagebox.askyesno("AMP Swarm", message, parent=root, default=messagebox.NO) is True
        finally:
            root.destroy()
    except Exception:
        return False
