"""Where flow keeps its things on this computer, and which projects are on the board: the one home of both facts.
HOME is ~/.flow3, or FLOW3_HOME when set (test boards); the installed plugin, the board's access token and the project
list live in it. Only reads; writing the project list is the board's home (board/home.py). Uses nothing of flow."""
import json
import os
from pathlib import Path

HOME = Path(os.environ.get("FLOW3_HOME", Path.home() / ".flow3"))
PLUGIN = HOME / "plugin"  # where install.py puts the plugin; commands flow writes for AIs run it from here
PROJECTS = HOME / "projects.json"
TOKEN = HOME / "token"


def projects():
    """The projects on the board ({id, name, path, language, roles, …}); [] when the list is missing or unreadable."""
    try:
        plist = json.loads(PROJECTS.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    return [p for p in plist if isinstance(p, dict) and p.get("id")] if isinstance(plist, list) else []


def kind(p):
    """A project's kind: "chat" (a chat project: only chatting, many chats, no flow process; his decision 38) or ""
    (a software project, flow's process). Written only by the board's home when the project is added; an entry without
    it is a software project."""
    return "chat" if (p or {}).get("kind") == "chat" else ""


def project_at(folder):
    """The board's project whose folder is this one (paths compared resolved), or None."""
    here = Path(folder).expanduser().resolve()
    return next((p for p in projects() if p.get("path") and Path(p["path"]).expanduser().resolve() == here), None)


def tilde(path):
    """A path as commands flow writes spell it: under his home folder as ~/… (the same text on every computer, so a
    command already written, e.g. Claude's status line, is still recognized)."""
    path, home = Path(path), Path.home()
    return "~/" + path.relative_to(home).as_posix() if path.is_relative_to(home) else path.as_posix()
