"""The chats of one project, for every AI alike: read from each program's own records (the facts: a list of its own misses chats, the records do not), never
from a list the board keeps of "its" chats. What the records cannot say the board notes in chat-notes.json (home):
which entry ran a chat (subscription or which paid key), his name for it, hidden or not, the tasks it worked on.

A chat's name says what it did, as in any chat app's history: his name for it, else the task it worked on (a task
file's header names its chat), else the title its program gave it (Claude's own or his /rename in a terminal, Codex's
thread name), else his first words. The board's own label for the chats it opens ("flow·看板·<project>") says only
the role, the same for all of them, so it is never a name.

Records: Claude ~/.claude/projects/<folder>/<id>.jsonl (its background chats, his terminal chats and the board's
paid turns alike), Codex ~/.codex/sessions/**/rollout-*.jsonl, Antigravity ~/.gemini/antigravity-cli/conversations
(not read yet: its records are seen only after he logs in; until then its chats are not listed, and the capability
table says so). A checker's or helper's chat is left out by its record's own mark: Claude's permission mode "plan",
Codex's read-only sandbox (rules: a checker only reads)."""
import os
import re
from pathlib import Path

import ais  # noqa: E402  (server.py put plugin/scripts on the path)
import ais_models  # noqa: E402
import chatlength  # noqa: E402
import tools  # noqa: E402
import words  # noqa: E402
from chatlog import HANDOVER  # noqa: E402
from home import chat_notes, efforts, models, note_chat, project, roles, session  # noqa: E402

READ = 300  # the newest record files read per program; a summary is kept while its file is unchanged
SEEN = {}  # record file -> (mtime, size, summary)


def _words(text):
    """His words from a turn's first message: the board's turns carry the status card first, then his words."""
    if text.startswith("[flow status card]"):
        text = text.split("\n\n", 1)[-1]
    text = text.removeprefix(HANDOVER)
    text = text.strip()
    return "" if text.startswith(("#", "<")) else " ".join(text.split())[:40]


def _board(text):
    """The entry a board turn ran with, as the board itself wrote it in the status card before his words ("This chat:
    board:<entry>": the card the board puts first for an AI it runs turn by turn, every paid key among them); "" if not."""
    m = re.search(r"^This chat: board:(\S+)", text, re.M) if text.startswith("[flow status card]") else None
    return m.group(1) if m else ""


def _summary(f, read):
    """A record's summary, read once while the file is unchanged."""
    try:
        st = os.stat(f)
    except OSError:
        return None
    k = (st.st_mtime, st.st_size)
    if f in SEEN and SEEN[f][0] == k:
        return SEEN[f][1]
    try:
        s = read(f)
    except (OSError, ValueError, AttributeError, KeyError, TypeError):
        s = None
    if s is not None:
        s["last"] = st.st_mtime
    SEEN[f] = (k, s)
    return s


def task_chats(here):
    """chat id -> the titles of the tasks whose header names it now (`chat: <id> ...`), the task file changed last
    at the end: read from the project's task files, an exact id, nothing guessed."""
    out = {}
    files = []
    for f in Path(here, "flow", "tasks").glob("*.md"):
        try:
            files.append((f.stat().st_mtime, f.read_text(encoding="utf-8", errors="replace")[:3000]))
        except OSError:  # removed while being read
            continue
    for _, head in sorted(files, key=lambda x: x[0]):
        title = re.search(r"^# (.+)$", head, re.M)
        chat = re.search(r"^chat:\s*([0-9a-f][0-9a-f-]{7,})", head, re.M)
        if title and chat:
            out.setdefault(chat.group(1), []).append(title.group(1).strip())
    return out


def worked_on(pid, here, notes):
    """Note on each chat the tasks it worked on (the one changed last at the end, at most 3), so a chat keeps its name
    after its task moves to another chat; notes updated in place, written only when one changes."""
    for sid, now in task_chats(here).items():
        had = (notes.get(sid) or {}).get("tasks") or []
        tasks = ([t for t in had if t not in now] + now)[-3:]
        if tasks != had:
            note_chat(pid, sid, tasks=tasks)
            notes[sid] = {**(notes.get(sid) or {}), "tasks": tasks}


def name_of(c, note, bg, labels):
    """What the chat did, in the order the module's doc says; the board's own label (any project, any language:
    labels is a pattern) is never a name."""
    own = lambda t: t if t and not labels.fullmatch(t) else ""  # noqa: E731
    for name in (note.get("name"), (note.get("tasks") or [""])[-1], own(c.get("title")), own((bg or {}).get("name")),
                 c.get("own"), tools.get(c["program"]).names().get(c["id"]), c["name"]):
        if name:
            return name
    return c["id"][:8]


def _here(path):
    return str(Path(path or "/").resolve())


def tool_chats(tool, here):
    """This folder's chats of one tool, from its own records (tools/base.py): his first words and the board's card read
    out of the messages it found."""
    def read(f):
        s = tool.summary(f)
        if s is not None:
            said = s.pop("said")
            s.update(name=next(filter(None, map(_words, said)), ""), board=next(filter(None, map(_board, said)), ""))
        return s
    return [s for s in (_summary(f, read) for f in tool.chats(here)[:READ]) if s and _here(s["cwd"]) == here]


def attach(pid, entry_id, sid, rows=None):
    """The command that opens this chat in his terminal, the same place for every AI: a Claude background chat by its
    short id (claude attach), else the entry's resume_cmd with the chat's id, folder, model and effort."""
    entry = ais.entries().get(entry_id) or {}
    if entry.get("background"):
        tool = tools.of(entry)
        row = tool.row((rows or {}).get(tool.name), sid)
        if row and row["state"] != "off" and tool.attach(row):  # its process still runs
            return tool.attach(row)
    cmd = entry.get("resume_cmd") or ""
    if not cmd or not sid:
        return ""
    m, e = running(pid) if entry_id == session(pid).get("ai") else ais_models.pick(entry_id, "", "", listed=False)
    return (cmd.replace("{sid}", sid).replace("{dir}", (project(pid) or {}).get("path", "."))
            .replace("{model}", "".join(" " + w for w in ais.model_words(entry, m)))
            .replace("{effort}", "".join(" " + w for w in ais.effort_words(entry, e))))


def known(sess):
    """chat id -> entry, from the project's session as it is now (the developer's chat and the parked ones): the
    chats the board had before it noted entries (chat-notes.json) are still named rightly."""
    out = {}
    for d in [sess, *(sess.get("parked") or {}).values()]:
        for k, v in d.items():
            if k.endswith("_sid") and isinstance(v, str) and v:
                out[v] = k[:-4]
    return out


def find(pid, chat):
    """One chat of this project by its id, hidden or not, however far down the list; None if no record has it."""
    for hidden in (False, True):
        row = next((c for c in chats(pid, hidden, limit=READ * 2) if c["id"] == chat), None)
        if row:
            return row
    return None


def rename(pid, chat, name):
    """His name for a chat ("" or None: back to its own name): "ok", "gone" (no such chat here) or "long" (over 200
    characters). The one place it is done (the chats skill's script and a chat project's 「…」)."""
    name = (name or "").strip()
    if len(name) > 200:
        return "long"
    c = find(pid, chat)
    if not c:
        return "gone"
    note_chat(pid, c["id"], name=name or None)
    return "ok"


def hide(pid, chat, hidden=True):
    """Out of the board's list (nothing deleted), or back in: "ok", "gone", or "board" (the chat the board talks to
    now stays listed)."""
    c = find(pid, chat)
    if not c:
        return "gone"
    if hidden and c["board"]:
        return "board"
    note_chat(pid, c["id"], hidden=True if hidden else None)
    return "ok"


def chats(pid, hidden=False, limit=20):
    """The chats working in this project's folder, newest used first, every AI alike. Each: id, ai (the entry: a paid
    chat its paid entry), program, name (what it did: name_of, in the order the module's doc says), model, started, last, state (a Claude background chat's), board (the board talks to it now), parked (the
    board talks to it when he switches back to that developer), hidden, attach (the terminal command)."""
    p = project(pid)
    if not p:
        return []
    here, sess = _here(p["path"]), session(pid)
    notes, was = chat_notes(pid), known(sess)
    worked_on(pid, here, notes)
    labels = re.compile("|".join(re.escape(f).replace(re.escape("{project}"), ".*") for f in words.every_form("flow·看板·{project}")))  # not shown to him
    rows = tools.running()
    parked = {v for d in (sess.get("parked") or {}).values() for k, v in d.items() if k.endswith("_sid")}
    now = {v for k, v in sess.items() if k.endswith("_sid") and k[:-4] == sess["ai"]}
    out = []
    for c in [c for t in tools.ALL.values() for c in tool_chats(t, here)]:
        n = notes.get(c["id"]) or {}
        if bool(n.get("hidden")) != hidden:
            continue
        ai = n.get("entry") or was.get(c["id"]) or c["board"] or c["program"]  # no card: a chat he opened himself, subscription
        bg = tools.get(c["program"]).row(rows.get(c["program"]), c["id"])
        out.append({"id": c["id"], "ai": ai, "program": c["program"], "paid": ais.metered(ais.entries().get(ai) or {}),
                    "name": name_of(c, n, bg, labels),
                    "model": c["model"], "started": c["started"], "last": c["last"],
                    "state": bg["state"] if bg else "", "board": c["id"] in now,
                    "parked": c["id"] in parked and c["id"] not in now, "hidden": bool(n.get("hidden"))})
    out = sorted(out, key=lambda x: -(x["last"] or 0))[:limit]
    lengths = chatlength.measures([(tools.get(c["program"]), c["id"]) for c in out])
    for c, m in zip(out, lengths):
        c["attach"] = attach(pid, c["ai"], c["id"], rows)
        c["compactions"] = len(m["compactions"]) if m and "compactions" in m else None  # None: its AI does not say
    return out


def running(pid):
    """(model, effort) the developer's next turn runs with, the one answer for the top bar and for which chat is
    which (chat_key): a background chat keeps what it was started with, so its own record says (Tool.ran_with);
    else his choice, each "" filled with the AI's default (ais_models.pick), the same pair its command carries."""
    ai = roles(pid)["developer"]
    entry = ais.entries().get(ai) or {}
    if entry.get("background"):
        rec = tools.of(entry).ran_with(session(pid).get(f"{ai}_sid"))
        if rec[0]:
            return rec
    return ais_models.pick(ai, models(pid)["developer"], efforts(pid)["developer"])


def chat_key(pid):
    """Which of the project's chats is the developer's now: one chat per AI, and for an AI whose chat keeps the options
    it was started with (Claude: model and effort are fixed when it starts) one per model and effort too. Switching
    the developer parks the chat of the old key and takes up the chat of the new one (module conversation). The one place the key is made: a parked chat is found under it as written."""
    ai = roles(pid)["developer"]
    if not ais.entries().get(ai, {}).get("background"):
        return ai
    return "|".join((ai, *running(pid)))  # named, so a chat started on "default" and on that same model is one chat
