"""Backups automaticos, lista y restauracion."""
import hashlib, json, os, shutil, subprocess
from datetime import datetime
from . import state, sysutil

def backups_dir(): return os.path.join(state.SUPPORT, "backups")

def _read(d):
    try:
        with open(os.path.join(d, "meta.json")) as f: return json.load(f)
    except (OSError, ValueError):
        return {}

def _write(d, meta):
    with open(os.path.join(d, "meta.json"), "w") as f: json.dump(meta, f)

def _begin(run):
    d = os.path.join(backups_dir(), run); os.makedirs(d, exist_ok=True)
    meta = _read(d)
    meta.setdefault("program", run.split("_")[0])
    meta.setdefault("created", datetime.now().isoformat(timespec="seconds"))
    meta.setdefault("items", [])
    return d, meta

def backup(src, run):
    """Copia un archivo o carpeta dentro del backup 'run'."""
    if not os.path.exists(src): return ""
    d, meta = _begin(run)
    name = hashlib.md5(src.encode()).hexdigest()[:6] + "_" + os.path.basename(src.rstrip("/"))
    dst = os.path.join(d, name)
    if not os.path.exists(dst):
        (shutil.copytree if os.path.isdir(src) else shutil.copy2)(src, dst)
    if not any(i["name"] == name for i in meta["items"]):
        meta["items"].append({"src": src, "name": name})
    _write(d, meta)
    return dst

def _is_state(program, f):
    return f.startswith(f"state2_{program}_") or f in (f"libs2_{program}.json", f"{program}_volumes.json")

def save_state(program, run):
    """Guarda tambien la lista de backups de la app, para que Restaurar quede coherente."""
    d, meta = _begin(run)
    sd = os.path.join(d, "state"); os.makedirs(sd, exist_ok=True)
    os.makedirs(state.SUPPORT, exist_ok=True)
    for f in os.listdir(state.SUPPORT):
        if _is_state(program, f): shutil.copy2(os.path.join(state.SUPPORT, f), os.path.join(sd, f))
    meta["has_state"] = True
    _write(d, meta)

def restore_state(program, run):
    sd = os.path.join(backups_dir(), run, "state")
    for f in os.listdir(state.SUPPORT):
        if _is_state(program, f): os.remove(os.path.join(state.SUPPORT, f))
    if os.path.isdir(sd):
        for f in os.listdir(sd): shutil.copy2(os.path.join(sd, f), os.path.join(state.SUPPORT, f))

def list_backups():
    out = []
    if not os.path.isdir(backups_dir()): return out
    for n in os.listdir(backups_dir()):
        d = os.path.join(backups_dir(), n); meta = _read(d)
        if meta.get("items") or meta.get("has_state"):
            out.append({"run": n, "dir": d, **meta})
    return sorted(out, key=lambda b: b.get("created", ""), reverse=True)

def restore(run, log):
    """Vuelve a un backup. Antes guarda el estado actual por seguridad."""
    d = os.path.join(backups_dir(), run); meta = _read(d)
    program = meta.get("program", "x"); safe = f"{program}_prerestore_{state.stamp()}"
    done = 0
    for item in meta.get("items", []):
        src, saved = item["src"], os.path.join(d, item["name"])
        if not os.path.isdir(os.path.dirname(src)):
            log(f"Omitido (disco no disponible): {src}"); continue
        backup(src, safe)
        if os.path.isdir(src): shutil.rmtree(src)
        elif os.path.exists(src): os.remove(src)
        (shutil.copytree if os.path.isdir(saved) else shutil.copy2)(saved, src)
        done += 1
    if meta.get("has_state"):
        save_state(program, safe); restore_state(program, run)
    return done

def prune(keep):
    by = {}
    for b in list_backups(): by.setdefault(b.get("program"), []).append(b)
    for lst in by.values():
        for b in lst[int(keep):]: shutil.rmtree(b["dir"], ignore_errors=True)

def app_running(name: str) -> bool:
    return sysutil.process_running(name)

def open_folder(path):
    os.makedirs(path, exist_ok=True)
    sysutil.open_path(path)
