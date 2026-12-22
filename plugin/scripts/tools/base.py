"""What every AI tool offers flow (root of the tools, class card ai-tool). A method a tool does not write means it
cannot do that; the callers show that instead of guessing.

A turn's output is read into facts, so no caller knows a tool's own event names. read(event, mem) gives a list of:
  {"sid": id}       the chat's id
  {"say": text}     what the AI said
  {"do": msg}       a step it took (a msg, shown in his language)
  {"failed": text}  the turn failed, in the tool's own words
  {"used": tokens}  used since the last such fact
  {"end": tokens}   the turn is over, having used this many in all (None: not said, as when it failed)
mem is a dict the caller keeps for one turn, gives back each time and can write down as JSON."""
import calendar
import json
import os
import re
import time
from pathlib import Path


MODEL_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:/-]{0,63}")  # what a model name may be: it goes onto a command line


class Tool:
    name = ""            # as runs_with names it
    format = ""          # the format of the paid keys it runs: anthropic, openai, google
    events = ""          # as a running turn's file names the way its output is read
    records = None       # the folder where the program keeps its chat records; None: not read yet, so its chats are not listed
    logins = ()          # the environment names a subscription login of his is kept in
    background = False   # it can keep a chat itself, in the background (the methods below that say so); else the board runs each turn
    once = {}            # more environment for one short trial question: a refusal is said soon, not retried for minutes
    no_open = None       # why a chat on a paid key cannot be opened in a terminal (msg); None: it can

    def read(self, ev, mem):
        """One line of a turn's output as facts (above)."""
        return []

    def input_line(self, text):
        """One message of his as a line of its input, for a tool that takes words while it works (an entry's
        stream_input)."""
        raise NotImplementedError(self.name)

    def explain(self, text):
        """What only this tool says when it fails, as a sentence for him (msg); None when there is nothing to add."""
        return None

    # a chat the program keeps itself (background), which flow asks about each time:

    def running(self):
        """His list of such chats, read now: [{sid, short (the id he types), name, started, held (a process has it),
        shared (a terminal can join it while it runs), state}]; None if it can't
        be read. state: "working" (answering), "open" (not answering, held in his terminal), "background" (its answer is
        done but work it started still runs, nobody has it open), "idle" (a process holds it, nothing runs: left from
        the board's last turn), "off" (no process)."""
        return None

    @staticmethod
    def row(rows, key):
        """One chat of that list by its full or short id; None when it is not there."""
        return next((a for a in rows or [] if key and key in (a["sid"], a["short"])), None)

    def afar(self):
        """Its background program was started from a remote session and so keeps a login of its own there: what "signed
        in" means on this computer's desktop, where the board runs, is then not what its chats use."""
        return False

    def send(self, root, sid, cmd, now, signed=False):
        """His words: cmd is the entry's chat_new (no sid) or chat_resume (sid, the full id) filled in by the caller; now:
        the chat's state as the caller just asked it (never working, open or background: the caller stops those first,
        with his yes); signed: he is signed in to it on this computer's desktop. Returns (the chat's full id to keep, or None; a msg for him, or None)."""
        raise NotImplementedError(self.name)

    def stop(self, sid):
        """Stop what holds the chat: True once it let go; False when it still holds after five seconds (the caller says
        so, never "stopped")."""
        raise NotImplementedError(self.name)

    def remove(self, sid):
        """Take the chat out of his list (its record stays)."""

    def attach(self, row):
        """What he types in a terminal to join a chat of that list that still runs; "" when it cannot be joined."""
        return ""

    def record(self, sid):
        """The chat's record file; None when there is none."""
        return None

    def ran_with(self, sid):
        """(model, effort) the chat really runs with, as its record says; ("", "") when it says none."""
        return "", ""

    def recorded(self, ev):
        """One line of a chat's record as facts, as read() gives them, and his own words: {"his": text}, with "command"
        (「/plan」) when he typed a command and text is what came after it."""
        return []

    # every chat's record:

    def chats(self, here):
        """The record files that may hold this folder's chats, newest first."""
        return []

    def summary(self, f):
        """One record file: {id, program, cwd, started, model, said (his messages as sent, first ones)}; None for a
        checker's chat or an empty record."""
        return None

    def length(self, f, seen):
        """How long a chat is, from its record file f, read on from where `seen` stopped (seen: what this gave last time
        for the same file, or {}): {pos, now (tokens it holds now; None: no answer yet), full (how much it holds at most:
        where Claude compacted it last, Codex's context window; None: not known yet), compactions [[time, before,
        after]], started, model}. None: this tool's records do not say. OSError: the record cannot be read."""
        return None

    @staticmethod
    def length_start(seen, again):
        """What a length reading adds to: what was read before, or nothing when the file is read from the start."""
        base = {"now": None, "full": None, "compactions": [], "started": None, "model": ""}
        return base if again or not seen else {**base, **seen, "compactions": list(seen.get("compactions") or [])}

    def names(self):
        """The names the program itself gave its chats, by chat id."""
        return {}

    def usage(self):
        """Its account's quota as the board's rings show it: {five_hour, seven_day (or limit), at, note}."""
        return {}

    def refuse(self, line):
        """Why a run on his subscription must not start now (it would cost money past `line` percent), as a msg; None to go."""
        return None

    def spent(self, sid, since=0):
        """Tokens a chat has used so far, its helpers' included, from the program's own records."""
        return 0

    def models(self, said, levels):
        """Its models_cmd's output as [{id, efforts, def}] (here: one model a line); levels: the efforts when a model
        names none."""
        ids = [w.split()[0].strip("*-•") for w in said.splitlines() if w.split()]
        return [{"id": i, "efforts": levels} for i in ids if MODEL_NAME.fullmatch(i) and not i.lower().startswith(("model", "available", "fetching"))]

    # with a paid key instead of his subscription (url: where the requests go):

    def paid_entry(self, url):
        """The parts of an AI entry that run a chat with a paid key: chat_new, chat_resume, events, model_arg, …"""
        return {}

    def paid_env(self, url, key, model, window=0):
        """The environment names the program reads the key from."""
        return {}

    def ask_cmd(self, url, words, prompt):
        """The command of one read-only question; words: the chosen model's and effort's."""
        return []

    def open_cmd(self, url, words, sid):
        """The command that opens a chat in a terminal."""
        return []


def tokens_of(usage):
    """Total tokens in a usage object of any of the tools."""
    if not isinstance(usage, dict):
        return 0
    if usage.get("total_tokens"):
        return int(usage["total_tokens"])
    return sum(int(v) for k, v in usage.items() if re.fullmatch(r"(input|output|cache_creation_input|thinking)_tokens", k)
               and isinstance(v, (int, float)))


def window(used, resets):
    """One quota window as the rings show it; None when the number is unknown."""
    return {"used": round(float(used), 1), "resets_at": resets} if isinstance(used, (int, float)) else None


def json_lines(f):
    """Each line of a record file as a dict; a file that is gone or unreadable, or a line that is not an object: skipped
    (a record being written or removed while it is read must never stop the counting)."""
    try:
        with open(f, encoding="utf-8", errors="replace") as fh:
            for line in fh:
                try:
                    d = json.loads(line)
                except ValueError:
                    continue
                if isinstance(d, dict):
                    yield d
    except OSError:
        return


def lines_from(f, pos):
    """(lines, next pos, again): the whole lines a record file has from byte `pos` on and where the next reading starts
    (a line still being written is left for next time). again: the file is shorter than pos (rewritten), so it was read
    from the start and what was counted before no longer holds. A file that cannot be read raises OSError: it is said,
    never taken for a chat with nothing in it."""
    with open(f, "rb") as fh:
        fh.seek(0, 2)
        again = fh.tell() < pos
        fh.seek(0 if again else pos)
        data = fh.read()
    start = 0 if again else pos
    end = data.rfind(b"\n") + 1
    return data[:end].decode("utf-8", errors="replace").splitlines(), start + end, again


def obj(line):
    """One record line as a dict; {} when it is not one."""
    try:
        d = json.loads(line)
    except ValueError:
        return {}
    return d if isinstance(d, dict) else {}


def utc(t):
    """A record's time (written in UTC) as seconds; None when it is none."""
    try:
        return calendar.timegm(time.strptime(str(t)[:19], "%Y-%m-%dT%H:%M:%S")) if t else None
    except ValueError:
        return None


def mtime(f):
    """When a file last changed; 0 when it is gone (a record removed while the folder is listed)."""
    try:
        return os.path.getmtime(f)
    except OSError:
        return 0


def home(*parts):
    return Path.home().joinpath(*parts)
