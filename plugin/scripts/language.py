"""His language: the one he picked on the board (~/.flow3/settings.json), the board's first language when he has not
picked one. The one home of this fact. Part of module translations."""
import json
import os
from pathlib import Path

PLUGIN = Path(__file__).resolve().parent.parent
from flowhome import HOME  # noqa: E402
DEFAULT_LANGUAGE = "中文"  # not shown to him
SETTINGS = HOME / "settings.json"


def _settings():
    try:
        s = json.loads(SETTINGS.read_text())
        return s if isinstance(s, dict) else {}
    except (OSError, ValueError):
        return {}


def chosen_language():
    """The language he picked on the board (settings sheet), or None if he has not picked one."""
    return _settings().get("language") or None


def language():
    """His language, the board's first language when he has not picked one."""
    return chosen_language() or DEFAULT_LANGUAGE


def set_language(lang):
    """He picked a language on the board."""
    SETTINGS.parent.mkdir(parents=True, exist_ok=True)
    tmp = SETTINGS.with_name(f".{os.getpid()}.settings.tmp")
    tmp.write_text(json.dumps({**_settings(), "language": lang}, ensure_ascii=False))
    os.replace(tmp, SETTINGS)
