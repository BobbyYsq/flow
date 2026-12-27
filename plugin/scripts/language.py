"""His language: the one he picked on the board (~/.flow3/settings.json), the board's first language when he has not
picked one. The one home of this fact. Part of module translations."""
from pathlib import Path

PLUGIN = Path(__file__).resolve().parent.parent
import store  # noqa: E402
from flowhome import HOME  # noqa: E402
DEFAULT_LANGUAGE = "中文"  # not shown to him
SETTINGS = HOME / "settings.json"


def chosen_language():
    """The language he picked on the board (settings sheet), or None if he has not picked one."""
    return store.load(SETTINGS, {}, lost_ok=True).get("language") or None


def language():
    """His language, the board's first language when he has not picked one."""
    return chosen_language() or DEFAULT_LANGUAGE


def set_language(lang):
    """He picked a language on the board."""
    store.change(SETTINGS, lambda s: {**s, "language": lang}, {}, lost_ok=True)
