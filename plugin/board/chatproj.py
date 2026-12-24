"""Chat projects (module chat-project; his decision 38): a project that is only chatting, laid out as the projects of
the Claude app: a few lines about it, his instructions for every chat in it, what the AI remembers, the files he put
in, and its chats by topic, a new one with 「＋」, no handover.

Everything is a file in the project's folder he can read, each change committed there, and copied elsewhere only where he set a backup (by the board after its own saves, by the AI after its: plugin/CHAT.md):
  (the three texts' places: projectlist.CHAT_DOCS; plugin/CHAT.md tells the AIs the same ones: changed together)
  flow/about.md         his few lines about the project (shown on top)
  flow/instructions.md  his instructions, read by every chat and every AI in it
  flow/memory.md        what the AI remembers (it writes it, says so, deletes on his word: plugin/CHAT.md)
  files/                what he put in, kept as given
  AGENTS.md, CLAUDE.md  point any AI opened there at the chat rules and these files

server.py hands it a chat project's requests, the page's chat.js registers itself. Other modules do treat a chat project
differently in places of their own (search projectlist.kind, chatproj., and "chat" as a kind in
the page): changing what a chat project is means looking at those too. It uses the board's own pieces only through their usual entries (module card chat-project: uses).
"""
import subprocess
import threading
import time
from pathlib import Path

import backup  # noqa: E402  (server.py put plugin/scripts on the path)
import chatlist  # noqa: E402
import switching  # noqa: E402
import projectlist  # noqa: E402
import docversions  # noqa: E402
import store  # noqa: E402
import boarddata  # noqa: E402
from home import project  # noqa: E402
from uploads import safe_name  # noqa: E402

TEMPLATES = Path(__file__).resolve().parents[1] / "templates"
DOCS = projectlist.CHAT_DOCS
FILES = projectlist.CHAT_FILES


def on_page(html):
    """The board's page with this module's own style and program put on it: the page itself names no kind of project."""
    return html.replace(b"</head>", b'<link rel="stylesheet" href="/board/chat.css">\n</head>', 1).replace(
        b"</body>", b'<script type="module" src="/board/chat.js"></script>\n</body>', 1)


def is_chat(pid):
    return projectlist.kind(project(pid)) == "chat"


def _commit(root, message, *paths):
    """Commit these paths in the chat project's own repository (his records of it), and bring his backup, if he set
    one, up to date (in the background; what went wrong shows on the backup page). Nothing changed: nothing committed.
    False: the history does not hold them as they are now."""
    def git(*args):
        return subprocess.run(["git", *args, "--", *paths], cwd=root, capture_output=True).returncode == 0
    for left in range(5, -1, -1):  # an AI committing in the same moment holds the repository for an instant
        if git("add", "-A") and (git("diff", "--cached", "--quiet") or git("commit", "-q", "-m", message)):
            _copy(root)
            return True
        if left:
            time.sleep(0.3)
    return False


def _copy(root):
    if backup.target(root)[0]:
        threading.Thread(target=backup.push, args=(root,), daemon=True).start()


def save_all(pid):
    """Everything in the project's folder into its history: what an AI made and nobody saved is otherwise in no backup."""
    return _commit(Path(project(pid)["path"]), "chat: what was not saved yet", ".")


def create(path):
    """A new chat project's folder (module project-new made it and started its repository): the pointer for any AI
    opened there, the three texts empty (the page asks him to write them, in his language), an empty files/. A file that is already there stays as it is."""
    root = Path(path)
    for rel, text in (("AGENTS.md", (TEMPLATES / "chat-agents.md").read_text(encoding="utf-8")), ("CLAUDE.md", "@AGENTS.md\n"),
                      *((rel, "") for rel in DOCS.values()), (f"{FILES}/.gitkeep", "")):
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        if not (root / rel).exists():
            (root / rel).write_text(text, encoding="utf-8")
    _commit(root, "chat project made", ".")


def new_chat(pid, take=False):
    """His 「＋」: the chat now is left (still in the list, a tap brings it back: switching.adopt) and his next words
    start a new one. switching.new_conversation's answers: "ok" or one of its STAYS."""
    return switching.new_conversation(pid, take, handover=False)


def note(pid, chat, name=None, hidden=None):
    """His 「…」 on a chat: rename ("" back to its own name) or hide / show; the rules are the chat list's own
    (chatlist.rename, chatlist.hide): "ok", "gone", "long", "board"."""
    if name is not None:
        return chatlist.rename(pid, chat, name)
    return chatlist.hide(pid, chat, bool(hidden))


def _read(root, rel):
    """A text's words, "" when there is none yet, None when it cannot be read (the page says so: shown empty, he would write over it)."""
    try:
        return (Path(root) / rel).read_text(encoding="utf-8")
    except FileNotFoundError:
        return ""
    except (OSError, ValueError):
        return None


def data(pid):
    """What the page shows of a chat project (what says it changed: marks): what every project page has (boarddata.page_data), its three texts whole, its files, its chats newest used first, the hidden ones after them (marked hidden: the page lists them on his asking, to put back)."""
    p = project(pid)
    root = Path(p["path"])
    out = boarddata.page_data(p)
    out.update({key: _read(root, rel) for key, rel in DOCS.items()})
    d = root / FILES
    out["files"] = sorted(({"name": f.name, "size": f.stat().st_size, "t": f.stat().st_mtime}
                           for f in (d.iterdir() if d.is_dir() else []) if f.is_file() and not f.name.startswith(".")),
                          key=lambda x: -x["t"])
    out["chats"] = [{k: c[k] for k in ("id", "ai", "name", "last", "board", "parked", "paid", "hidden")}
                    for hidden in (False, True) for c in chatlist.chats(pid, hidden, limit=200)]
    return out


def marks(p):
    """What says that something data shows changed: its texts, its files, and when a chat in it was last used (also one he
    has open in his terminal)."""
    files = [Path(p["path"]) / x for x in (*DOCS.values(), FILES)]
    return [str(f.stat().st_mtime) if f.exists() else "0" for f in files] + [str(chatlist.last_used(p))]


boarddata.KINDS["chat"] = (data, marks)


def set_doc(pid, which, text, was=None):
    """One of the three texts written back whole and committed: "ok", "unkept" (written,
    but not in the version history), "changed" (it no longer says what he was shown, was: an AI wrote meanwhile; not written)
    or "bad" (not one of them)."""
    if which not in DOCS:
        return "bad"
    root = Path(project(pid)["path"])
    if was is not None and _read(root, DOCS[which]) != was:
        return "changed"
    store.write(root / DOCS[which], text.rstrip() + "\n" if text.strip() else "")
    return "ok" if _commit(root, f"chat: {which}", DOCS[which]) else "unkept"


def file_path(pid, name):
    """A file he put in, by its name exactly as listed (never a path): its path, or None."""
    if not name or name != safe_name(name):
        return None
    f = Path(project(pid)["path"]) / FILES / name
    return f if f.is_file() else None


def add_file(pid, name, data):
    """Keep a file he puts in, under his name made safe (a name already there gets -2, -3…, nothing is overwritten);
    committed. (Its name as kept, whether the version history has it)."""
    d = Path(project(pid)["path"]) / FILES
    d.mkdir(exist_ok=True)
    name = safe_name(name)
    stem, dot, ext = name.rpartition(".") if "." in name else (name, "", "")
    n, f = 1, d / name
    while f.exists():  # the number goes before the ending, the name stays within safe_name's length
        n += 1
        f = d / safe_name(f"{stem[:60 - len(dot + ext) - len(str(n)) - 1]}-{n}{dot}{ext}")
    f.write_bytes(data)
    return f.name, _commit(d.parent, f"chat: file {f.name} put in", f"{FILES}/{f.name}")


def remove_file(pid, name):
    """Take a file out of the project: "gone", or docversions.take_out's answers (it can always be brought back)."""
    f = file_path(pid, name)
    if not f:
        return "gone"
    said = docversions.take_out(f.parent.parent, f"{FILES}/{name}", f"chat: file {name} taken out")
    _copy(f.parent.parent)
    return said
