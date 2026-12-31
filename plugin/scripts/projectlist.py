"""Which projects are on the board (~/.flow3/projects.json), for every program: read them, find one by its folder, its kind;
and the one way the list is changed. Module project-list. What an entry says is the board's home's (board/home.py); a
move from another computer adds its projects too (movein.py)."""
import unicodedata
from pathlib import Path

import flowhome
import store

PROJECTS = flowhome.HOME / "projects.json"
CHAT_DOCS = {"about": "flow/about.md", "instructions": "flow/instructions.md", "memory": "flow/memory.md"}  # a chat project's own texts; plugin/CHAT.md names the same places to the AIs that write them: a change here goes there too
PRACTICE = "~practice"  # the id of the practice project (board/practice.py): on no list, so whatever goes through his projects never meets it; no project of his can have it: an id is made of a folder's name without such a sign (board/home.py add_project)
CHAT_FILES = "files"  # beside them: the files he puts in


def projects():
    """The projects on the board ({id, name, path, language, roles, …}); [] when there is no list yet; a
    damaged one is store.Broken, never an empty one."""
    return _whole(store.load(PROJECTS, []))


def _whole(plist):
    return [p for p in plist if isinstance(p, dict) and p.get("id")]


def change(fn):
    """The one way the list is changed: fn(the projects) → the projects from now on, or None."""
    store.change(PROJECTS, lambda plist: fn(_whole(plist)), [])


def _file_name(pid):
    """An id as most computers see it when it names a file: Shop and shop are one (projectkeys, flowhome.chat_dir)."""
    return unicodedata.normalize("NFC", pid).casefold()


def free(pid, plist, taken):
    """An id for a new project that no project in plist has, nor names the same file as. taken(id): it is not free for another reason."""
    have = {_file_name(p["id"]) for p in plist}
    while _file_name(pid) in have or taken(pid):
        pid += "-2"
    return pid


def apart():
    """Projects that got such ids before free() looked at it: where this computer takes the two for one file, the later one
    gets an id of its own; its switches, roles and name stay. [(its id, the new one)]"""
    moved = []
    if not PROJECTS.with_name(PROJECTS.name.upper()).exists():  # this disk tells them apart, or there is no list
        return moved

    def put(plist):
        out = []
        for p in plist:
            if _file_name(p["id"]) in {_file_name(q["id"]) for q in out}:
                new = free(p["id"], plist + out, lambda i: flowhome.chat_dir(i).exists())
                moved.append((p["id"], new))
                p = {**p, "id": new}
            out.append(p)
        return out if moved else None
    change(put)
    return moved


def practice():
    """The practice project as an entry like the others, None when it was not begun."""
    return store.load(flowhome.PRACTICE / "project.json", None, lost_ok=True)


def ids():
    """The projects' ids for a loop that runs by itself: none while the list is damaged (the page says so), so the loop
    goes on when it is whole again."""
    try:
        return [p["id"] for p in projects()]
    except store.Broken:
        return []


def kind(p):
    """A project's kind: "practice" (projectlist.practice), "chat" (a chat project: only chatting, many chats, no flow process; his decision 38) or ""
    (a software project, flow's process). Written only by the board's home when the project is added; an entry without
    it is a software project."""
    k = (p or {}).get("kind")
    return k if k in ("chat", "practice") else ""


def kind_of(folder):
    """The kind a folder already is, from what is in it: "chat" when these two texts of a chat project are there (chatproj.create makes them;
    by name, not all of CHAT_DOCS: one made before a new text was thought of has not got it), so one taken off the board, or brought from another computer, comes back as what it was."""
    return "chat" if all((Path(folder) / CHAT_DOCS[k]).is_file() for k in ("about", "instructions")) and not (Path(folder) / "flow" / "decisions.md").is_file() else ""


def same_folder(a, b):
    """One folder, however it is written: through a link, or in other letters on a disk that takes Shop and shop for one."""
    a, b = Path(a).expanduser(), Path(b).expanduser()
    try:
        return a.samefile(b)
    except OSError:  # one of them is not there now
        return a.resolve() == b.resolve()


def project_at(folder):
    """The board's project whose folder is this one (same_folder), or None."""
    return next((p for p in projects() if p.get("path") and same_folder(p["path"], folder)), None)


ROLES = ("developer", "checker")
CHOICE = {"ai": "roles", "model": "models", "effort": "efforts"}  # what he chooses for a role → the field of a project's entry that keeps it, each {role: value}: a new thing to choose is one more here, and board-home saves and reads it


def keep(whole):
    """Each project keeps the AIs its roles have now as his choice (whole: his roles with the defaults filled in), before the
    default changes."""
    change(lambda plist: [{**p, "roles": whole(p.get("roles"))} for p in plist])


def without_key(eid):
    """No project names this paid key any more (module ai-keys, when it is deleted): each role it filled goes back to its
    default and each project's switch for it is off, so a key added later under the same name is never used without his
    yes (money)."""
    def without(p):
        gone = [role for role, now in (p.get("roles") or {}).items() if now == "api:" + eid]
        p = {**p, **{k: {r: v for r, v in p[k].items() if r not in gone} for k in CHOICE.values() if p.get(k)}}
        return {**p, "project_keys": [i for i in p["project_keys"] if i != eid]} if p.get("project_keys") else p
    change(lambda plist: [without(p) for p in plist])
