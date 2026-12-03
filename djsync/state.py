"""Guarda la ultima sincronizacion y calcula nuevas / eliminadas / movidas."""
import hashlib, json, os
from datetime import datetime

from . import scanner, sysutil
SUPPORT = sysutil.support_dir()
os.makedirs(SUPPORT, exist_ok=True)

def _file(root, program):
    h = hashlib.md5((os.path.abspath(root) + program).encode()).hexdigest()[:10]
    return os.path.join(SUPPORT, f"state2_{program}_{h}.json")

FORMAT = 2     # 2 = temas sueltos en una lista con el nombre de su carpeta

def _read(root, program):
    try:
        with open(_file(root, program)) as f:
            return json.load(f)
    except (OSError, ValueError):
        return None

def load(root, program) -> dict:
    data = _read(root, program)
    if isinstance(data, dict) and data.get("__v") == FORMAT: return data.get("snap", {})
    return scanner.normalize(data) if isinstance(data, dict) else {}

def needs_migration(root, program) -> bool:
    """True si el backup se guardo con el formato anterior y hay que reescribirlo en el programa."""
    data = _read(root, program)
    return isinstance(data, dict) and data.get("__v") != FORMAT

def save(root, program, snapshot: dict):
    os.makedirs(SUPPORT, exist_ok=True)
    with open(_file(root, program), "w") as f:
        json.dump({"__v": FORMAT, "snap": snapshot}, f)

# --- bibliotecas registradas (carpeta donde se crearon las playlists) ---
def _reg(program): return os.path.join(SUPPORT, f"libs2_{program}.json")

def _libs(program):
    try:
        with open(_reg(program)) as f: return json.load(f)
    except (OSError, ValueError): return []

def register(root, program):
    os.makedirs(SUPPORT, exist_ok=True)
    libs = _libs(program); root = os.path.abspath(root)
    if root not in libs: libs.append(root)
    with open(_reg(program), "w") as f: json.dump(libs, f)

def find_root(path, program):
    """Biblioteca registrada que contiene (o es) la carpeta elegida."""
    path = os.path.abspath(path)
    ok = [r for r in _libs(program) if path == r or path.startswith(r + os.sep)]
    return max(ok, key=len) if ok else None

def libs(program): return _libs(program)

def lib_name(root): return os.path.basename(os.path.abspath(root))

def union(program, override=None):
    """Une el snapshot de TODOS los backups registrados (uno puede venir sustituido)."""
    out = {}
    for r in _libs(program):
        out.update(override[r] if override and r in override else load(r, program))
    return out

def in_scope(key, scope):
    return not scope or key == scope or key.startswith(scope + "/")

def merge(old, new_scope, scope):
    out = {k: v for k, v in old.items() if not in_scope(k, scope)}
    out.update(new_scope)
    return out

def diff(old, new, scope=""):
    """Compara solo dentro de 'scope'. Devuelve listas con detalle."""
    old = {k: v for k, v in old.items() if in_scope(k, scope)}
    added = [(k, t) for k, v in new.items() for t in sorted(set(v) - set(old.get(k, [])))]
    removed = [(k, t) for k, v in old.items() for t in sorted(set(v) - set(new.get(k, [])))]
    rem_by = {os.path.basename(t): (k, t) for k, t in removed}
    new_l, moved, used = [], [], set()
    for k, t in added:
        b = os.path.basename(t)
        if b in rem_by and rem_by[b][0] != k:
            moved.append((rem_by[b][0], k, t)); used.add(b)
        else:
            new_l.append((k, t))
    removed_l = [(k, t) for k, t in removed if os.path.basename(t) not in used]
    per = {}
    def bump(k, f): per.setdefault(k, {"new": 0, "removed": 0, "moved": 0})[f] += 1
    for k, _ in new_l: bump(k, "new")
    for k, _ in removed_l: bump(k, "removed")
    for a, b, _ in moved: bump(a, "moved"); bump(b, "moved")
    return {"new": new_l, "removed": removed_l, "moved": moved, "per": per}

def stamp():
    return datetime.now().strftime("%Y%m%d_%H%M%S")
