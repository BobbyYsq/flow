"""What the chat page shows: the board's own notes (chats/<project>/log.jsonl) and a background chat's record file
(read by its tool, scripts/tools) turned into page lines. Reads and converts only: which chat, and from where in
it, are given by the caller (module conversation); the only thing written is a line appended to the notes."""
import json
import threading
import time
from pathlib import Path

from flowhome import chat_dir  # noqa: E402  (server.py put plugin/scripts on the path)
from sessions import background_chat  # noqa: E402  (server.py put plugin/scripts on the path)
from tools.base import ATTACHED  # noqa: E402
from msg import msg

LOCK = threading.Lock()  # appending to a chat log


def log_append(pid, entry):
    entry.setdefault("t", time.time())
    d = chat_dir(pid)
    d.mkdir(parents=True, exist_ok=True)
    with LOCK, open(d / "log.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")


def log_read(pid, since=0):
    p = chat_dir(pid) / "log.jsonl"
    if not p.exists():
        return []
    out = []
    with open(p, encoding="utf-8") as f:
        for i, line in enumerate(f):
            if i < since:
                continue
            try:
                e = json.loads(line)
            except ValueError:
                continue
            e["n"] = i
            out.append(e)
    return out


def log_time(pid):
    """When the board last wrote a line of this project's chat (0: never)."""
    p = chat_dir(pid) / "log.jsonl"
    return p.stat().st_mtime if p.exists() else 0


def log_len(pid):
    p = chat_dir(pid) / "log.jsonl"
    if not p.exists():
        return 0
    with open(p, encoding="utf-8") as f:
        return sum(1 for _ in f)


def log_end(pid, why=None):
    """A turn is over: the line every turn ends with, so the page folds its steps; why: what went wrong (a msg), before
    it. Whatever ends a turn, or keeps one from starting, comes here."""
    if why:
        log_append(pid, {"who": "error", **why})
    log_append(pid, {"who": "end"})


def log_unsent(pid, why):
    """Why his words did not go (a msg). What waits in the queue is tried every minute: the same reason right after itself
    is not written again."""
    last = log_read(pid, max(0, log_len(pid) - 1))
    if not (last and last[-1].get("who") == "error" and last[-1].get("text") == why["text"]):
        log_append(pid, {"who": "error", **why})


STOPPED = {"who": "note", "stopped": True, **msg("已按你的要求停下。")}  # the page knows it by "stopped", not by its words

HANDOVER = ("（这个项目交接给了你：上一个对话结束了，或负责人换了开发的 AI。先读 flow 的规则 ~/.flow3/plugin/RULES.md、"  # not shown to him
            "flow/decisions.md 和 flow/tasks 里没做完的任务文件，按技能 next 接手，告诉负责人接着做什么；没有没做完的任务就说一句。）\n\n")


HANDOVERS = ("（这个项目交接给了你：", "（他把这个项目换给你接着做")  # not shown to him: how HANDOVER began in every version so far


BOARD_MARK = "(sent by the board)"  # not shown to him


def split_files(text):
    """His words and the stored names of the files he attached (the ATTACHED lines at the end)."""
    lines, files = text.rstrip().split("\n"), []
    while lines and lines[-1].startswith(ATTACHED):
        files.insert(0, Path(lines.pop()[len(ATTACHED):].strip()).name)
    return "\n".join(lines).strip(), files


def his_words(text):
    """A message as he said it: (his words, the stored names of what he attached); None when the board sent it itself (a
    handover's /next, 「换并全部翻译」's /language: they end with its mark). Without the HANDOVER before it (records keep
    the wording of their day: when HANDOVER's first words change, the old ones stay in HANDOVERS). The one answer to which
    words are his: the page and the chat list's names."""
    text = (text.split("\n\n", 1)[-1] if text.startswith(HANDOVERS) else text).strip()
    return None if text.endswith(BOARD_MARK) else split_files(text)


def record_entries(facts):
    """What one line of a background chat's record says (Tool.recorded) → what the page shows. What the board sent itself is not his (his_words)."""
    out = []
    for f in facts:
        if "his" in f:
            said = his_words(f["his"])
            if not said:
                continue
            words, files = said
            text = f"{f.get('command', '')} {words}".strip()
            if text or files:
                out.append({"who": "him", "text": text, "files": files})
        elif "say" in f:
            out.append({"who": "ai", "text": f["say"]})
        elif "do" in f:
            out.append({"who": "tool", **f["do"]})
        elif "end" in f:
            out.append({"who": "end"})
    return out


def read_lines(path, pos):
    """Whole lines of a file from byte pos: (parsed lines, the position after the last whole line)."""
    with open(path, "rb") as fh:
        fh.seek(pos)
        chunk = fh.read()
    whole = chunk[:chunk.rfind(b"\n") + 1]
    out = []
    for line in whole.split(b"\n"):
        try:
            out.append(json.loads(line))
        except ValueError:
            pass
    return out, pos + len(whole)


def last_part(entries, n, since):
    """The end of a chat read from its start: its last n lines, more when something the page still needs is older (since: a time).
    Never cut inside a run of steps, which the page shows as one. (the lines, how many came before them)."""
    cut = max(0, len(entries) - max(1, n))
    while cut and (entries[cut - 1].get("t", 0) >= since or entries[cut - 1]["who"] == entries[cut]["who"] == "tool"):
        cut -= 1
    return entries[cut:], cut


def chat_entries(pid, cursor, conv):
    """What the page shows since cursor "<log lines>.<record bytes>.<chat id>.<conversation>": the board's own notes
    (log.jsonl) and, for a background chat, its record file read and converted now (no copy is kept).
    conv: the project's conversation (sessions.session): "conversation" (its number), its
    background chat (sessions.background_chat) and where in that chat's record the board starts showing (<entry>_from). A new conversation starts an empty screen: a cursor from the old one gets
    everything anew, reset=True."""
    try:
        n, pos, who, old = (cursor.split(".") + ["", "", "", ""])[:4]
        n, pos = int(n or 0), int(pos or 0)
    except ValueError:
        n, pos, who, old = 0, 0, "", ""
    cur = conv.get("conversation", "0")
    reset = old != cur and cursor not in ("", "0")
    if reset:
        n, pos, who = 0, 0, ""
    entries = log_read(pid, n)
    n += len(entries)
    ai, tool, sid = background_chat(conv)
    f = tool.record(sid) if sid else None
    if f:
        start = conv.get(f"{ai}_from", 0)
        if who != sid[:8]:
            pos = start
        lines, pos = read_lines(f, max(pos, start))
        for ev in lines:
            for e in record_entries(tool.recorded(ev)):
                e["t"] = tool.recorded_at(ev) or time.time()
                entries.append(e)
        entries.sort(key=lambda e: e.get("t", 0))
    return entries, f"{n}.{pos}.{sid[:8] if f else ''}.{cur}", reset
