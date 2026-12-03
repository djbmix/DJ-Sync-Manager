from .serato import SeratoAdapter
from .rekordbox import RekordboxAdapter
from .traktor import TraktorAdapter

ADAPTERS = {"serato": SeratoAdapter, "rekordbox": RekordboxAdapter, "traktor": TraktorAdapter}
