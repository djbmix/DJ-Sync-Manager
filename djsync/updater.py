"""Busca versiones nuevas en GitHub Releases y, en macOS, las instala solas."""
import json, os, platform, re, shlex, ssl, subprocess, sys, tempfile, urllib.error, urllib.request
from . import __version__

REPO = "djbmix/DJ-Sync-Manager"

def _ctx():
    try:
        import certifi
        return ssl.create_default_context(cafile=certifi.where())
    except Exception:
        return ssl.create_default_context()

def parse(v):
    return tuple(int(x) for x in re.findall(r"\d+", v)[:3])

def is_newer(remote, local=__version__):
    return parse(remote) > parse(local)

def latest():
    """Ultima version publicada, o None si todavia no hay ninguna."""
    req = urllib.request.Request(f"https://api.github.com/repos/{REPO}/releases/latest",
                                 headers={"User-Agent": "DJSyncManager", "Accept": "application/vnd.github+json"})
    try:
        with urllib.request.urlopen(req, timeout=8, context=_ctx()) as r:
            data = json.load(r)
    except urllib.error.HTTPError as e:
        if e.code == 404: return None
        raise
    return {"version": str(data.get("tag_name", "")).lstrip("v"), "name": data.get("name") or "",
            "notes": (data.get("body") or "").strip(), "page": data.get("html_url") or f"https://github.com/{REPO}/releases",
            "assets": {a["name"]: a["browser_download_url"] for a in data.get("assets", [])}}

def asset_name():
    if sys.platform == "darwin":
        return "DJ-Sync-Manager-intel.dmg" if platform.machine() == "x86_64" else "DJ-Sync-Manager-apple-silicon.dmg"
    return "DJ-Sync-Manager-windows.zip"

def app_bundle():
    p = os.path.abspath(os.path.join(os.path.dirname(sys.executable), "..", ".."))
    return p if p.endswith(".app") else None

def can_self_install():
    return sys.platform == "darwin" and getattr(sys, "frozen", False) and app_bundle() is not None

def download(url, dest, progress=None):
    req = urllib.request.Request(url, headers={"User-Agent": "DJSyncManager"})
    with urllib.request.urlopen(req, timeout=30, context=_ctx()) as r, open(dest, "wb") as f:
        total = int(r.headers.get("Content-Length") or 0); got = 0
        while True:
            chunk = r.read(1 << 16)
            if not chunk: break
            f.write(chunk); got += len(chunk)
            if progress: progress(got, total)

def swap_script(pid, target, new):
    """Espera a que la app cierre, cambia la carpeta .app y la abre. Si algo falla, deja la anterior."""
    t, n = shlex.quote(target), shlex.quote(new)
    return f"""#!/bin/bash
while kill -0 {int(pid)} 2>/dev/null; do sleep 0.5; done
OLD={t}.old
rm -rf "$OLD"
if mv {t} "$OLD" && ditto {n} {t}; then
  rm -rf "$OLD"; xattr -cr {t}; open {t}
else
  rm -rf {t}; mv "$OLD" {t} 2>/dev/null; open {t}
fi
"""

def install_mac(dmg):
    mount = tempfile.mkdtemp(prefix="djsync_mnt_")
    subprocess.run(["hdiutil", "attach", dmg, "-nobrowse", "-readonly", "-mountpoint", mount, "-quiet"], check=True)
    try:
        src = next(os.path.join(mount, n) for n in os.listdir(mount) if n.endswith(".app"))
        stage = tempfile.mkdtemp(prefix="djsync_new_"); new = os.path.join(stage, os.path.basename(src))
        subprocess.run(["ditto", src, new], check=True)
    finally:
        subprocess.run(["hdiutil", "detach", mount, "-quiet", "-force"])
    sh = os.path.join(stage, "update.sh")
    with open(sh, "w") as f: f.write(swap_script(os.getpid(), app_bundle(), new))
    os.chmod(sh, 0o755)
    subprocess.Popen(["/bin/bash", sh], start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
