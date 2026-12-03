"""Preferencias del usuario (settings.json)."""
import json, os
from . import state

DEFAULTS = {"lang": "es", "watch": False, "interval": 5, "auto": False, "keep": 15, "traktor_volume": "", "rekordbox_xml": "", "rb_guide_hide": False, "serato_sort": False, "auto_update_check": True}
_cache = None

def _file(): return os.path.join(state.SUPPORT, "settings.json")

def _load():
    global _cache
    if _cache is None:
        _cache = dict(DEFAULTS)
        try:
            with open(_file()) as f: _cache.update(json.load(f))
        except (OSError, ValueError):
            pass
    return _cache

def get(key): return _load().get(key, DEFAULTS.get(key))

def put(key, value):
    _load()[key] = value
    os.makedirs(state.SUPPORT, exist_ok=True)
    with open(_file(), "w") as f: json.dump(_cache, f)
