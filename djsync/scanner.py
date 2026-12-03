"""Escanea la carpeta de respaldo y arma el arbol Genero > Subgenero > canciones."""
import hashlib, os, re
from dataclasses import dataclass, field

AUDIO_EXT = {".mp3", ".wav", ".aiff", ".aif", ".flac", ".m4a", ".aac", ".ogg", ".alac"}

@dataclass
class Node:
    name: str
    path: str
    tracks: list = field(default_factory=list)     # rutas absolutas
    children: list = field(default_factory=list)

    def all_tracks(self):
        out = list(self.tracks)
        for c in self.children:
            out += c.all_tracks()
        return out

def natural_key(s):
    """Orden natural: '2 House' antes que '10 House' (como el Finder)."""
    return [int(t) if t.isdigit() else t.lower() for t in re.split(r"(\d+)", s)]

def path_key(key):
    return [natural_key(p) for p in key.split("/")]

def scan(root: str, cb=None) -> Node:
    """cb(n) se llama por cada carpeta con el total de canciones halladas hasta ahora."""
    count = [0]
    def walk(path):
        node = Node(os.path.basename(path) or path, path)
        try:
            entries = sorted(os.scandir(path), key=lambda e: natural_key(e.name))
        except OSError:
            return node
        for e in entries:
            if e.name.startswith("."):
                continue
            if e.is_dir(follow_symlinks=False):
                node.children.append(walk(e.path))
            elif os.path.splitext(e.name)[1].lower() in AUDIO_EXT:
                node.tracks.append(e.path); count[0] += 1
        if cb: cb(count[0])
        return node
    return walk(os.path.abspath(os.path.expanduser(root)))

def signature(root: str) -> str:
    """Huella de las canciones de una carpeta (ignora .DS_Store y demas)."""
    items, stack = [], [root]
    while stack:
        p = stack.pop()
        try:
            for e in os.scandir(p):
                if e.name.startswith("."): continue
                if e.is_dir(follow_symlinks=False): stack.append(e.path)
                elif os.path.splitext(e.name)[1].lower() in AUDIO_EXT: items.append(e.path)
        except OSError:
            pass
    h = hashlib.md5()
    for i in sorted(items): h.update(i.encode("utf-8", "surrogateescape"))
    return f"{len(items)}:{h.hexdigest()}"

def normalize(snap):
    """Si una carpeta tiene temas sueltos Y subcarpetas, los sueltos van a una lista con el nombre de esa carpeta:
    MERENGUE/{DOWN, IO, UP} + temas sueltos  ->  MERENGUE/{MERENGUE, DOWN, IO, UP}."""
    parents = {k.rpartition("/")[0] for k in snap}
    out = {}
    for k, tr in snap.items():
        if tr and k in parents:
            out.setdefault(k, [])
            out.setdefault(k + "/" + k.rpartition("/")[2], []).extend(tr)
        else:
            out.setdefault(k, []).extend(tr)
    return out

def flatten(root: Node, prefix: str = "") -> dict:
    """{'House': [...], 'House/Deep House': [...]}. prefix = ruta relativa a la biblioteca."""
    out = {}
    def walk(n, key):
        if key and n.all_tracks():
            out[key] = list(n.tracks)
        for c in n.children:
            walk(c, f"{key}/{c.name}" if key else c.name)
    walk(root, prefix)
    return normalize(out)

def read_tags(path: str) -> dict:
    title, artist = os.path.splitext(os.path.basename(path))[0], ""
    try:
        import mutagen
        m = mutagen.File(path, easy=True)
        if m:
            title = (m.get("title") or [title])[0]
            artist = (m.get("artist") or [""])[0]
    except Exception:
        pass
    return {"title": title, "artist": artist}
