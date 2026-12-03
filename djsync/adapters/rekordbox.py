"""Rekordbox: fusiona nuestros backups dentro de TU XML (o crea uno nuevo si no eliges ninguno)."""
import glob, os, re
from urllib.parse import quote, unquote
from xml.etree import ElementTree as ET
from .base import Adapter
from .. import backup, settings, state
from ..i18n import T
from .. import sysutil
from ..scanner import read_tags, path_key

OUT = os.path.expanduser("~/Music/DJSyncManager/rekordbox_sync.xml")
MANAGED = "DJ Sync Manager"

def to_location(path):
    if sysutil.IS_WIN: return "file://localhost/" + quote(path.replace("\\", "/"), safe="/:")
    return "file://localhost" + quote(path)

def loc_to_path(loc):
    for p in ("file://localhost", "file://"):
        if loc.startswith(p):
            loc = loc[len(p):]; break
    p = unquote(loc)
    if sysutil.IS_WIN and re.match(r"^/[A-Za-z]:", p): p = p[1:].replace("/", "\\")
    return p

KNOWN_XML = ["~/Library/rekordbox/rekordbox/rekordbox.xml", "~/Library/rekordbox/rekordbox.xml",
             "~/Documents/Rekordbox/rekordbox.xml", "~/Documents/rekordbox/rekordbox.xml", "~/Music/rekordbox/rekordbox.xml"]

def _is_rb_xml(p):
    try:
        with open(p, "rb") as f: return b"DJ_PLAYLISTS" in f.read(4096)
    except OSError:
        return False

def _from_settings():
    """Lee las preferencias de Rekordbox (campo del XML importado)."""
    home = os.path.expanduser("~"); files = []
    for pat in ("Library/Application Support/Pioneer/rekordbox*/rekordbox3.settings",
                "Library/Application Support/AlphaTheta/rekordbox*/rekordbox3.settings",
                "Library/Pioneer/rekordbox*/rekordbox3.settings",
                "AppData/Roaming/Pioneer/rekordbox*/rekordbox3.settings",
                "AppData/Roaming/AlphaTheta/rekordbox*/rekordbox3.settings"):
        files += glob.glob(os.path.join(home, pat))
    for f in sorted(files, key=os.path.getmtime, reverse=True):
        try:
            with open(f, "rb") as fh: txt = fh.read().decode("utf-8", "ignore")
        except OSError:
            continue
        m = re.search(r'<VALUE[^>]*name="bridgeImportedLibraryFile"[^>]*>', txt)
        if not m: continue
        for k, v in re.findall(r'(\w+)="([^"]*)"', m.group(0)):
            if k != "name" and v.lower().endswith(".xml") and os.path.isfile(v): return v
    return None

def _scan(maxdepth):
    found = []
    for base, depth in (("~/Library/rekordbox*", 3), ("~/Library/Pioneer", 3), ("~/Library/Application Support/Pioneer", 3),
                        ("~/Library/Application Support/AlphaTheta", 3), ("~/Documents", maxdepth), ("~/Desktop", 2), ("~/Downloads", 2)):
        for top in glob.glob(os.path.expanduser(base)):
            for dp, dn, fn in os.walk(top):
                if dp[len(top):].count(os.sep) >= depth: dn[:] = []
                dn[:] = [d for d in dn if not d.startswith(".")]
                for n in fn:
                    p = os.path.join(dp, n)
                    if n.lower().endswith(".xml") and os.path.abspath(p) != os.path.abspath(OUT) and _is_rb_xml(p):
                        found.append(p)
    return sorted(set(found))

def detect_xml():
    """XML que usa Rekordbox: 1) preferencias, 2) ubicaciones conocidas, 3) busqueda si hay uno solo."""
    p = _from_settings()
    if p: return p
    for k in KNOWN_XML:
        k = os.path.expanduser(k)
        if os.path.isfile(k) and _is_rb_xml(k): return k
    found = _scan(3)
    return found[0] if len(found) == 1 else None

def user_xml():
    """XML a usar: el forzado en settings.json (avanzado) o el que Rekordbox ya tiene configurado."""
    p = settings.get("rekordbox_xml")
    if p and os.path.isfile(p): return p
    return detect_xml() or (OUT if os.path.isfile(OUT) else None)

def _count_managed(path):
    try:
        top = ET.parse(path).getroot().find("PLAYLISTS").find("NODE")
        mine = top.find("NODE[@Name='%s']" % MANAGED)
        return len(mine.findall("NODE")), len(mine.findall(".//NODE[@Type='1']"))
    except Exception:
        return 0, 0

def diagnose():
    """Texto de diagnostico para mostrar al usuario."""
    import time
    src = user_xml(); lines = []
    if src:
        lines.append(T("XML en uso: {p}", p=src))
        lines.append(T("Modificado: {d} · {s} KB", d=time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(os.path.getmtime(src))), s=os.path.getsize(src) // 1024))
        nb, npl = _count_managed(src)
        lines.append(T("Carpeta «DJ Sync Manager»: {b} backups, {n} playlists", b=nb, n=npl) if nb else T("La carpeta «DJ Sync Manager» todavía no está en ese XML."))
    else:
        lines.append(T("No se encontró un XML de Rekordbox. Se crearía: {p}", p=OUT))
    lines.append(T("Backups registrados para Rekordbox: {n}", n=len(state.libs("rekordbox"))))
    up = sysutil.process_running("rekordbox", exact=True)
    lines.append(T("Rekordbox está abierto: ciérralo y ábrelo para ver los cambios.") if up else T("Rekordbox está cerrado."))
    return "\n".join(lines)

def current_xml():
    """Archivo XML que se esta usando (o el que se creara)."""
    return user_xml() or OUT

def is_configured(path):
    """True si Rekordbox ya tiene ESTE archivo como 'Imported Library'."""
    c = _from_settings()
    return bool(c) and os.path.abspath(c) == os.path.abspath(path)

def _child(parent, tag, **attrs):
    n = parent.find(tag)
    return n if n is not None else ET.SubElement(parent, tag, **attrs)

class RekordboxAdapter(Adapter):
    id, label, process_name = "rekordbox", "Rekordbox", "rekordbox"
    needs_closed = False      # solo escribimos un XML; Rekordbox lo lee al abrirse

    def existing_top_names(self, path=None):
        src = user_xml()
        if not src: return set()
        try:
            top = ET.parse(src).getroot().find("PLAYLISTS").find("NODE")
            return {n.get("Name") for n in top.findall("NODE") if n.get("Name") != MANAGED}
        except Exception:
            return set()

    def sync(self, playlists, log, run=None, scope=None):
        run = run or f"rekordbox_{state.stamp()}"
        src = user_xml()
        if src:
            log(T("Rekordbox: usando tu XML: {p}", p=src)); log(T("Backup de {p}", p=src)); backup.backup(src, run)
            tree = ET.parse(src); root = tree.getroot(); out = src
        else:
            log(T("Rekordbox: no encontré tu XML, creando uno nuevo."))
            root = ET.Element("DJ_PLAYLISTS", Version="1.0.0")
            ET.SubElement(root, "PRODUCT", Name="rekordbox", Version="6.0.0", Company="AlphaTheta")
            tree, out = None, OUT
            os.makedirs(os.path.dirname(OUT), exist_ok=True)
        coll = _child(root, "COLLECTION")
        ids = {}
        for tr in coll.findall("TRACK"):
            ids[loc_to_path(tr.get("Location", ""))] = tr.get("TrackID")
        used = [int(i) for i in ids.values() if i and str(i).isdigit()]
        nxt = max(used) + 1 if used else 1
        for t in sorted({t for v in playlists.values() for t in v}):
            if t in ids: continue
            tg = read_tags(t)
            ET.SubElement(coll, "TRACK", TrackID=str(nxt), Name=tg["title"], Artist=tg["artist"],
                          Location=to_location(t))
            ids[t] = str(nxt); nxt += 1
        coll.set("Entries", str(len(coll.findall("TRACK"))))

        scope = set(scope) if scope is not None else {k.split("/")[0] for k in playlists}
        pl_root = _child(_child(root, "PLAYLISTS"), "NODE", Type="0", Name="ROOT")
        top = next((n for n in pl_root.findall("NODE") if n.get("Name") == MANAGED), None)
        if top is None: top = ET.SubElement(pl_root, "NODE", Type="0", Name=MANAGED)
        for n in list(top.findall("NODE")):              # quita SOLO los backups que vamos a reescribir
            if n.get("Name") in scope: top.remove(n)
        folders = {"": top}
        def folder_for(path):
            if path in folders: return folders[path]
            parent = folder_for(path.rpartition("/")[0])
            n = ET.SubElement(parent, "NODE", Type="0", Name=path.rpartition("/")[2])
            folders[path] = n
            return n
        for pl, tr in sorted(playlists.items(), key=lambda kv: path_key(kv[0])):
            if pl.split("/")[0] not in scope or not tr: continue
            leaf = pl.rpartition("/")[2]
            if any(k.startswith(pl + "/") for k in playlists):
                parent, leaf = folder_for(pl), leaf + " (sueltas)"
            else:
                parent = folder_for(pl.rpartition("/")[0])
            node = ET.SubElement(parent, "NODE", Type="1", Name=leaf, KeyType="0", Entries=str(len(tr)))
            for t in tr:
                ET.SubElement(node, "TRACK", Key=ids[t])
        for n in [pl_root] + [x for x in top.iter("NODE") if x.get("Type") == "0"]:
            n.set("Count", str(len([c for c in n if c.tag == "NODE"])))
        if tree is None:
            ET.indent(root); tree = ET.ElementTree(root)
        tree.write(out, encoding="UTF-8", xml_declaration=True)
        nb, npl = _count_managed(out)
        log(T("Verificado en {p}: carpeta «DJ Sync Manager» con {b} backups y {n} playlists.", p=out, b=nb, n=npl))
        if src:
            return T("XML actualizado: {p}\nEn Rekordbox abre la sección «rekordbox xml» (reiníciala si no ves cambios) y arrastra la carpeta «DJ Sync Manager» a tu colección.", p=out)
        return T("No encontré el XML que usa Rekordbox, así que creé uno nuevo: {p}\nUna sola vez: en Rekordbox, Preferencias > Avanzado > Base de datos > rekordbox xml, elige ese archivo.", p=out)
