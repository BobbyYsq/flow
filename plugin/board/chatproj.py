"""Chat projects (module chat-project; his decision 38): a project that is only chatting, laid out as the projects of
the Claude app: a few lines about it, his instructions for every chat in it, what the AI remembers, the files he put
in, and its chats by topic, a new one with 「＋」, no handover.

Everything is a file in the project's folder he can read, each change committed there (never pushed):
  flow/about.md         his few lines about the project (shown on top)
  flow/instructions.md  his instructions, read by every chat and every AI in it
  flow/memory.md        what the AI remembers (it writes it, says so, deletes on his word: plugin/CHAT.md)
  files/                what he put in, kept as given
  AGENTS.md, CLAUDE.md  point any AI opened there at the chat rules and these files

The rest of the board does not know this module: server.py hands it a chat project's requests, the page's chat.js
registers itself. It uses the board's own pieces only through their usual entries (module card chat-project: uses).
"""
import subprocess
import time
from pathlib import Path

import chatlist  # noqa: E402  (server.py put plugin/scripts on the path)
import conversation  # noqa: E402
import flowhome  # noqa: E402
import documents  # noqa: E402
import store  # noqa: E402
import tools  # noqa: E402
import translations  # noqa: E402
from boarddata import summary  # noqa: E402
from home import project, safe_name  # noqa: E402

TEMPLATES = Path(__file__).resolve().parents[1] / "templates"
DOCS = {"about": "flow/about.md", "instructions": "flow/instructions.md", "memory": "flow/memory.md"}
FILES = "files"


def on_page(html):
    """The board's page with this module's own style and program put on it: the page itself names no kind of project."""
    return html.replace(b"</head>", b'<link rel="stylesheet" href="/board/chat.css">\n</head>', 1).replace(
        b"</body>", b'<script type="module" src="/board/chat.js"></script>\n</body>', 1)


def is_chat(pid):
    return flowhome.kind(project(pid)) == "chat"


def _commit(root, message, *paths):
    """Commit these paths in the chat project's own repository (his records of it; never pushed). Nothing changed:
    nothing committed. False: the history does not hold them as they are now."""
    def git(*args):
        return subprocess.run(["git", *args, "--", *paths], cwd=root, capture_output=True).returncode == 0
    for left in range(5, -1, -1):  # an AI committing in the same moment holds the repository for an instant
        if git("add", "-A") and (git("diff", "--cached", "--quiet") or git("commit", "-q", "-m", message)):
            return True
        if left:
            time.sleep(0.3)
    return False


def create(path):
    """A new chat project's folder (module project-new made it and started its repository): the pointer for any AI
    opened there, the three texts empty (the page asks him to write them, in his language), an empty files/."""
    root = Path(path)
    (root / "AGENTS.md").write_text((TEMPLATES / "chat-agents.md").read_text(encoding="utf-8"), encoding="utf-8")
    (root / "CLAUDE.md").write_text("@AGENTS.md\n", encoding="utf-8")
    for rel in DOCS.values():
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        (root / rel).write_text("", encoding="utf-8")
    (root / FILES).mkdir(exist_ok=True)
    (root / FILES / ".gitkeep").write_text("", encoding="utf-8")
    _commit(root, "chat project made", ".")


def new_chat(pid, take=False):
    """His 「＋」: the chat now is left (still in the list, a tap brings it back: conversation.adopt) and his next words
    start a new one. conversation.new_conversation's answers: "ok", "busy", "open", "background"."""
    return conversation.new_conversation(pid, take, handover=False)


def note(pid, chat, name=None, hidden=None):
    """His 「…」 on a chat: rename ("" back to its own name) or hide / show; the rules are the chat list's own
    (chatlist.rename, chatlist.hide): "ok", "gone", "long", "board"."""
    if name is not None:
        return chatlist.rename(pid, chat, name)
    return chatlist.hide(pid, chat, bool(hidden))


def _read(root, rel):
    try:
        return (Path(root) / rel).read_text(encoding="utf-8")
    except OSError:
        return ""


def data(pid):
    """What the page shows of a chat project: what every project page has (the board's summary: who answers, what it
    reads, attachments' rules), its three texts whole, its files, its chats newest used first, the hidden ones after them (marked hidden: the page lists them on his asking, to put back)."""
    p = project(pid)
    root = Path(p["path"])
    out = summary(p, tools.running())
    out.update({key: _read(root, rel) for key, rel in DOCS.items()})
    d = root / FILES
    out["files"] = sorted(({"name": f.name, "size": f.stat().st_size, "t": f.stat().st_mtime}
                           for f in (d.iterdir() if d.is_dir() else []) if f.is_file() and not f.name.startswith(".")),
                          key=lambda x: -x["t"])
    out["outputs"] = [{**d, "title": translations.title(root, d["id"], "")} for d in documents.docs(root) if d["group"] == "output"]  # what its AIs made for him (output/)
    out["chats"] = [{k: c[k] for k in ("id", "ai", "name", "last", "board", "parked", "paid", "hidden")}
                    for hidden in (False, True) for c in chatlist.chats(pid, hidden, limit=200)]
    return out


def set_doc(pid, which, text):
    """One of the three texts written back whole and committed: "ok", "unkept" (written,
    but not in the version history), or "bad" (not one of them)."""
    if which not in DOCS:
        return "bad"
    root = Path(project(pid)["path"])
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
    """Take a file out of the project: "gone", or documents.take_out's answers (it can always be brought back)."""
    f = file_path(pid, name)
    if not f:
        return "gone"
    return documents.take_out(f.parent.parent, f"{FILES}/{name}", f"chat: file {name} taken out")
