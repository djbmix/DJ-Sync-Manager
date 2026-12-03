"""Serato: escribe .crate en la carpeta _Serato_ de CADA disco donde esta la musica."""
import hashlib, json, ntpath, os, struct
from .base import Adapter
from .. import backup, settings, state, sysutil
from ..i18n import T

def _tag(name: bytes, data: bytes) -> bytes:
    return name + struct.pack(">I", len(data)) + data

def _u16(s: str) -> bytes:
    return s.encode("utf-16-be")

def build_crate(paths) -> bytes:
    out = _tag(b"vrsn", _u16("1.0/Serato ScratchLive Crate"))
    for col in ("song", "artist", "bpm", "key", "album", "length"):
        out += _tag(b"ovct", _tag(b"tvcn", _u16(col)) + _tag(b"tvcw", _u16("0")))
    for p in paths:
        out += _tag(b"otrk", _tag(b"ptrk", _u16(p)))
    return out

def volume_of(path):
    """(raiz del volumen, ruta relativa con '/'). Disco principal -> ('/', 'Users/...')."""
    if sysutil.IS_WIN:
        drive, rest = ntpath.splitdrive(path); rel = rest.replace("\\", "/").lstrip("/")
        if not drive or drive.upper() == os.environ.get("SystemDrive", "C:").upper(): return "/", rel
        return drive.upper() + "\\", rel
    parts = path.split("/")
    if path.startswith("/Volumes/") and len(parts) > 3:
        vol = "/Volumes/" + parts[2]
        if os.path.realpath(vol) != "/":
            return vol, "/".join(parts[3:])
    return "/", path.lstrip("/")

def serato_dir(vol):
    return os.path.expanduser("~/Music/_Serato_") if vol == "/" else os.path.join(vol, "_Serato_")

def _access(vol):
    """'ok' | 'missing' (desconectado) | 'denied' (sin permiso)."""
    if vol == "/": return "ok"
    try:
        os.listdir(vol); return "ok"
    except FileNotFoundError:
        return "missing"
    except OSError:
        return "denied"

def _writable(path):
    return os.access(path, os.W_OK)

def _digest(expected):
    h = hashlib.md5()
    for fn in sorted(expected): h.update(fn.encode()); h.update(expected[fn])
    return h.hexdigest()

def _owned(fn, names):
    """El crate 'fn' pertenece a alguno de estos backups (su crate raiz o un subcrate suyo)."""
    return any(fn == n + ".crate" or fn.startswith(n + "%%") for n in names)

def _read_marker(path):
    try:
        with open(path) as f: return [l for l in f.read().splitlines() if l]
    except OSError:
        return []

def _same_files(sub, expected):
    try:
        for fn, data in expected.items():
            with open(os.path.join(sub, fn), "rb") as f:
                if f.read() != data: return False
    except OSError:
        return False
    return True

def _load_vfile(path):
    try:
        with open(path) as f: data = json.load(f)
    except (OSError, ValueError):
        return [], {}
    if isinstance(data, dict) and "digests" in data: return list(data.get("volumes", [])), dict(data["digests"])
    return (list(data) if isinstance(data, (list, dict)) else []), {}

class SeratoAdapter(Adapter):
    id, label, process_name = "serato", "Serato DJ", "Serato DJ"

    def existing_top_names(self, path=None):
        names = set()
        for vol in {"/", volume_of(path)[0] if path else "/"}:
            sdir = serato_dir(vol); sub = os.path.join(sdir, "Subcrates")
            managed = set(_read_marker(os.path.join(sdir, ".djsync_managed")))
            try: files = os.listdir(sub)
            except OSError: continue
            for fn in files:
                if fn.endswith(".crate") and fn not in managed: names.add(fn[:-6].split("%%")[0])
        return names

    def sync(self, playlists, log, run=None, scope=None):
        """Escribe SOLO los backups de 'scope'. Los demas crates (tuyos o de otros backups) no se tocan."""
        run = run or f"serato_{state.stamp()}"
        scope = sorted(set(scope) if scope is not None else {k.split("/")[0] for k in playlists})
        if not scope: return T("Serato: sin cambios en los crates, ya está al día.")
        by_vol = {}
        for key, tracks in playlists.items():
            if key.split("/")[0] not in scope: continue
            for t in tracks:
                vol, rel = volume_of(t)
                by_vol.setdefault(vol, {}).setdefault(key, []).append(rel)
        for d in by_vol.values():                       # crates padre vacios para que se vea el arbol
            for key in list(d):
                parts = key.split("/")
                for i in range(1, len(parts)): d.setdefault("/".join(parts[:i]), [])
        vfile = os.path.join(state.SUPPORT, "serato_volumes.json")
        known, dig = _load_vfile(vfile)
        plan, denied, total = [], [], 0
        for vol in sorted(set(by_vol) | set(known)):
            sdir = serato_dir(vol); sub = os.path.join(sdir, "Subcrates"); marker = os.path.join(sdir, ".djsync_managed")
            expected = {k.replace("/", "%%") + ".crate": build_crate(r) for k, r in by_vol.get(vol, {}).items()}
            per = {n: (_digest({f: b for f, b in expected.items() if _owned(f, [n])}) if any(_owned(f, [n]) for f in expected) else "") for n in scope}
            status = _access(vol)
            if status == "missing":
                if expected: log(T("Disco no conectado: {v}. Se actualizará cuando lo conectes.", v=vol))
                continue
            if status == "denied":
                if any(per[n] and dig.get(vol, {}).get(n) != per[n] for n in scope): denied.append(vol)
                continue
            mk = _read_marker(marker); old = [f for f in mk if _owned(f, scope)]
            if not expected and not old: continue
            if set(old) == set(expected) and _same_files(sub, expected):
                dig.setdefault(vol, {}).update({n: p for n, p in per.items() if p}); continue
            target = sdir if os.path.isdir(sdir) else (vol if vol != "/" else os.path.dirname(sdir))
            if not _writable(target): denied.append(vol)
            else: plan.append((vol, sdir, sub, marker, expected, old, mk, per))
        if denied:                                      # antes de escribir NADA
            raise RuntimeError(T("No puedo escribir en el disco «{v}». Revisa: 1) Ajustes del Sistema > Privacidad y seguridad > Acceso total al disco (o Archivos y carpetas > Volúmenes extraíbles) y activa DJ Sync Manager; 2) que el disco no sea de solo lectura (NTFS).",
                                 v=", ".join(os.path.basename(d.rstrip("/\\")) or d for d in denied)))
        for vol, sdir, sub, marker, expected, old, mk, per in plan:
            try:
                if os.path.isdir(sub):
                    log(T("Backup de {p}", p=sub)); backup.backup(sub, run)
                if os.path.exists(marker): backup.backup(marker, run)
                for fn in old:
                    try: os.remove(os.path.join(sub, fn))
                    except OSError: pass
                if expected:
                    os.makedirs(sub, exist_ok=True)
                    for fn, data in sorted(expected.items()):
                        with open(os.path.join(sub, fn), "wb") as f: f.write(data)
                names = [f for f in mk if f not in old and f not in expected] + sorted(expected)
                if names:
                    with open(marker, "w") as f: f.write("\n".join(names))
                elif os.path.exists(marker):
                    os.remove(marker)
                pref = os.path.join(sdir, "neworder.pref")           # orden de crates guardado por Serato
                if expected and settings.get("serato_sort") and os.path.exists(pref):
                    backup.backup(pref, run); os.remove(pref)         # Serato lo rehace en orden alfabetico
                    log(T("Orden alfabético: se reinició el orden de crates de Serato."))
            except OSError as e:
                raise RuntimeError(T("No pude escribir en {p}: {e}", p=sdir, e=e))
            d = dig.setdefault(vol, {})
            for n in scope:
                if per[n]: d[n] = per[n]
                else: d.pop(n, None)
            total += len(expected)
            log(T("Serato en {v}: {n} crates", v=(T("disco interno") if vol == "/" else vol), n=len(expected)))
        with open(vfile, "w") as f: json.dump({"volumes": sorted(set(known) | set(by_vol)), "digests": dig}, f)
        if not plan: return T("Serato: sin cambios en los crates, ya está al día.")
        return T("{n} crates escritos en Serato ({v} discos)", n=total, v=len(plan))
