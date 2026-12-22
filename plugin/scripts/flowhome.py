"""Where flow keeps its things on this computer, the port its board answers on, which projects are on the board, and the
note the board leaves for the keeper (keeper.py): the one home of these facts.
HOME is ~/.flow3, or FLOW3_HOME when set (test boards); the installed plugin, the board's access token and the project
list live in it. What a project's entry says is the board's home's (board/home.py)."""
import os
from pathlib import Path

import store

HOME = Path(os.environ.get("FLOW3_HOME", Path.home() / ".flow3"))
PLUGIN = HOME / "plugin"  # where install.py puts the plugin; commands flow writes for AIs run it from here
PROJECTS = HOME / "projects.json"
TOKEN = HOME / "token"
ASKED = HOME / "asked"
STARTUP = Path(os.environ.get("APPDATA", Path.home())) / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Startup" / "flow3-board.cmd"  # Windows: what opens flow at sign-in
PORT = int(os.environ.get("FLOW3_PORT", "8871"))


def ask(what):
    """The board's note for the keeper: "update", "again", "remove" or "remove all". The last one counts."""
    store.write(ASKED, what)


def asked():
    """The keeper takes the note: what it asks, once; "" when there is none."""
    try:
        what = ASKED.read_text(encoding="utf-8")
        ASKED.unlink()
    except OSError:
        return ""
    return what


def projects():
    """The projects on the board ({id, name, path, language, roles, …}); [] when there is no list yet; a
    damaged one is store.Broken, never an empty one."""
    return _whole(store.load(PROJECTS, []))


def _whole(plist):
    return [p for p in plist if isinstance(p, dict) and p.get("id")]


def change_projects(fn):
    """The one way the list is changed (by the board's home): fn(the projects) → the projects from now on, or None."""
    store.change(PROJECTS, lambda plist: fn(_whole(plist)), [])


def ids():
    """The projects' ids for a loop that runs by itself: none while the list is damaged (the page says so), so the loop
    goes on when it is whole again."""
    try:
        return [p["id"] for p in projects()]
    except store.Broken:
        return []


CLAUDE_QUOTA = HOME / "usage" / "claude.json"  # what Claude's status line was last told (statusline.py writes it, tools/claude.py reads it)
CHAT_DOCS = {"about": "flow/about.md", "instructions": "flow/instructions.md", "memory": "flow/memory.md"}  # a chat project's own texts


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
