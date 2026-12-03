"""Funciones que cambian segun el sistema (macOS / Windows)."""
import os, subprocess, sys

IS_WIN = sys.platform.startswith("win")
IS_MAC = sys.platform == "darwin"

def support_dir():
    if IS_WIN: return os.path.join(os.environ.get("APPDATA") or os.path.expanduser("~"), "DJSyncManager")
    if IS_MAC: return os.path.expanduser("~/Library/Application Support/DJSyncManager")
    return os.path.expanduser("~/.local/share/DJSyncManager")

def log_file():
    if IS_WIN: return os.path.join(support_dir(), "log.txt")
    if IS_MAC: return os.path.expanduser("~/Library/Logs/DJSyncManager.log")
    return os.path.join(support_dir(), "log.txt")

def open_path(p):
    if IS_WIN: os.startfile(p)                 # noqa
    elif IS_MAC: subprocess.run(["open", p])
    else: subprocess.run(["xdg-open", p])

def reveal(p):
    if not os.path.exists(p): return open_path(os.path.dirname(p))
    if IS_WIN: subprocess.run(["explorer", f"/select,{p}"])
    elif IS_MAC: subprocess.run(["open", "-R", p])
    else: open_path(os.path.dirname(p))

def process_running(name, exact=False):
    try:
        if IS_WIN:
            out = subprocess.run(["tasklist", "/FO", "CSV", "/NH"], capture_output=True, text=True,
                                 creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)).stdout.lower()
            n = name.lower()
            return (f'"{n}.exe"' in out) if exact else (n in out)
        return subprocess.run(["pgrep", "-ix" if exact else "-if", name], capture_output=True).returncode == 0
    except OSError:
        return False
