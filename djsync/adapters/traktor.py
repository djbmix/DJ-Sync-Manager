"""Traktor: edita collection.nml (incluye discos externos). Regenera la carpeta 'DJ Sync Manager'."""
import glob, ntpath, os, posixpath
from xml.etree import ElementTree as ET
from .base import Adapter
from .. import backup, settings, state
from ..i18n import T
from .. import sysutil
from ..scanner import read_tags, path_key

MANAGED = "DJ Sync Manager"

def boot_volume():
    v = settings.get("traktor_volume")
    if v: return v
    try:
        for n in os.listdir("/Volumes"):
            if os.path.realpath("/Volumes/" + n) == "/": return n
    except OSError:
        pass
    return "Macintosh HD"

def _vol(path):
    """(nombre del volumen, ruta dentro del volumen con '/')."""
    if sysutil.IS_WIN:
        drive, rest = ntpath.splitdrive(path)
        return (drive or "C:"), rest.replace("\\", "/")
    parts = path.split("/")
    if path.startswith("/Volumes/") and len(parts) > 3 and os.path.realpath("/Volumes/" + parts[2]) != "/":
        return parts[2], "/" + "/".join(parts[3:])
    return boot_volume(), path

def _split(path):
    vol, p = _vol(path); d, f = posixpath.split(p)
    return vol, "/:" + "".join(x + "/:" for x in d.split("/") if x), f

def _key(path):
    vol, d, f = _split(path)
    return f"{vol}{d}{f}"

class TraktorAdapter(Adapter):
    id, label, process_name = "traktor", "Traktor", "Traktor"

    @staticmethod
    def find_nml():
        c = []
        for base in ("~/Documents", "~/OneDrive/Documents", "~/OneDrive/Documentos"):
            c += glob.glob(os.path.expanduser(base + "/Native Instruments/Traktor */collection.nml"))
        return sorted(c)[-1] if c else None

    def existing_top_names(self, path=None):
        nml = self.find_nml()
        try:
            top = ET.parse(nml).getroot().find("PLAYLISTS").find("NODE").find("SUBNODES")
            return {n.get("NAME") for n in top.findall("NODE") if n.get("NAME") != MANAGED}
        except Exception:
            return set()

    def sync(self, playlists, log, run=None, scope=None):
        nml = self.find_nml()
        if not nml:
            raise RuntimeError(T("No encontré collection.nml de Traktor en ~/Documents/Native Instruments"))
        run = run or f"traktor_{state.stamp()}"
        log(T("Backup de {p}", p=nml)); backup.backup(nml, run)
        tree = ET.parse(nml); root = tree.getroot()
        coll = root.find("COLLECTION")
        have = {f"{e.find('LOCATION').get('VOLUME')}{e.find('LOCATION').get('DIR')}{e.find('LOCATION').get('FILE')}"
                for e in coll.findall("ENTRY") if e.find("LOCATION") is not None}
        added = 0
        for t in sorted({t for v in playlists.values() for t in v}):
            if _key(t) in have: continue
            vol, d, f = _split(t); tg = read_tags(t)
            e = ET.SubElement(coll, "ENTRY", TITLE=tg["title"], ARTIST=tg["artist"])
            ET.SubElement(e, "LOCATION", DIR=d, FILE=f, VOLUME=vol, VOLUMEID=vol)
            added += 1
        coll.set("ENTRIES", str(len(coll.findall("ENTRY"))))

        scope = set(scope) if scope is not None else {k.split("/")[0] for k in playlists}
        top = root.find("PLAYLISTS").find("NODE")  # $ROOT
        subs = top.find("SUBNODES")
        mine = next((n for n in subs.findall("NODE") if n.get("NAME") == MANAGED), None)
        if mine is None: mine = ET.SubElement(subs, "NODE", TYPE="FOLDER", NAME=MANAGED)
        msn = mine.find("SUBNODES")
        if msn is not None:                              # quita SOLO los backups que vamos a reescribir
            for n in list(msn.findall("NODE")):
                if n.get("NAME") in scope: msn.remove(n)
        folders = {"": mine}
        def sub_of(node):
            sn = node.find("SUBNODES")
            return sn if sn is not None else ET.SubElement(node, "SUBNODES")
        def folder_for(path):
            if path in folders: return folders[path]
            parent = folder_for(path.rpartition("/")[0])
            n = ET.SubElement(sub_of(parent), "NODE", TYPE="FOLDER", NAME=path.rpartition("/")[2])
            folders[path] = n
            return n
        for pl, tr in sorted(playlists.items(), key=lambda kv: path_key(kv[0])):
            if pl.split("/")[0] not in scope or not tr: continue
            leaf = pl.rpartition("/")[2]
            if any(k.startswith(pl + "/") for k in playlists):
                parent, leaf = folder_for(pl), leaf + " (sueltas)"
            else:
                parent = folder_for(pl.rpartition("/")[0])
            node = ET.SubElement(sub_of(parent), "NODE", TYPE="PLAYLIST", NAME=leaf)
            p = ET.SubElement(node, "PLAYLIST", ENTRIES=str(len(tr)), TYPE="LIST", UUID=str(abs(hash(pl))))
            for t_ in tr:
                ET.SubElement(ET.SubElement(p, "ENTRY"), "PRIMARYKEY", TYPE="TRACK", KEY=_key(t_))
        for n in list(mine.iter("NODE")) + [top]:
            sn = n.find("SUBNODES")
            if sn is not None: sn.set("COUNT", str(len(sn.findall("NODE"))))
        tree.write(nml, encoding="UTF-8", xml_declaration=True)
        return T("Traktor: {a} pistas nuevas en la coleccion, {b} playlists", a=added, b=len(playlists))
