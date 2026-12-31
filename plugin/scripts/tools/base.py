"""What every AI tool offers flow (root of the tools, class card ai-tool). A method a tool does not write means it
cannot do that; the callers show that instead of guessing.

A turn's output is read into facts, so no caller knows a tool's own event names. read(event, mem) gives a list of:
  {"sid": id}       the chat's id
  {"say": text}     what the AI said
  {"do": msg}       a step it took (a msg, shown in his language)
  {"failed": text}  the turn failed, in the tool's own words
  {"used": tokens}  used since the last such fact, said as the turn goes by a tool that takes words while it works (what he
                    adds is let in by this count). His daily limit counts these. They are the vendor's own numbers, and
                    vendors differ in whether what is read again from the cache is in them: Claude's (total below) leaves
                    it out, Codex's and Grok's have it in, Copilot's is what it says it wrote. So a limit means something
                    else per vendor; one more tool says here what its number holds. None: the output does not say, or in
                    words not known here (tokens_of): the caller says so for a run paid by use, never counts it as 0
  {"unread": text}  his words that went into this turn (input_line) and were not read by it: the caller has them wait
  {"end": tokens}   the turn is over, having used this many in all (None: not said, as when it failed)
mem is a dict the caller keeps for one turn, gives back each time and can write down as JSON."""
import calendar
import json
import os
import re
import signal
import subprocess
import sys
import time
from pathlib import Path

from msg import msg


SKILLS = Path(__file__).resolve().parents[2] / "skills"  # flow's own, one folder each
SKILL_TEXT = re.compile(r"^[ \t]*(?:\d+\t)?name: (?:flow-)?([\w-]+)\n(?:[ \t]*(?:\d+\t)?[\w-]+: .*\n)*?[ \t]*(?:\d+\t)?description: ", re.M)  # how every skill's file starts, with or without line numbers


def texts(got):
    """Every text in what a tool gave back. None when it was too long for Claude Code: the AI was shown only its start."""
    if isinstance(got, str):
        return [] if got.startswith("<persisted-output>") else [got]
    if isinstance(got, dict) and got.get("persistedOutputPath"):
        return []
    return [t for x in (got.values() if isinstance(got, dict) else got if isinstance(got, list) else ()) for t in texts(x)]


def skills_in(got):
    """The flow skills whose text a tool gave the AI: opened, however it was read. The one answer to that, for the
    reminder of a step's skill (steps.py) and for what he sees the AI do (opened)."""
    return [n for t in texts(got) if "description: " in t for n in SKILL_TEXT.findall(t) if (SKILLS / n).is_dir()]


def opened(got):
    """The same as steps he reads (see "do"): a skill read as a file looks like one opened with the skill command
    (2026-12-26: he saw quick opened, and not that the AI had gone on to plan, which it had read with cat)."""
    return [{"do": msg("使用技能：{t}", t="flow:" + n)} for n in dict.fromkeys(skills_in(got))]


MODEL_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:/-]{0,63}")  # what a model name may be: it goes onto a command line


ATTACHED = "[attached file] "  # not shown to him: one line per file he attached, after his words, in what the board sends any AI (board/conversation.py)


class Tool:
    name = ""            # as runs_with names it
    format = ""          # the format of the paid keys it runs: anthropic, openai, google
    events = ""          # as a running turn's file names the way its output is read
    records = None       # the folder where the program keeps its chat records; None: not read yet, so its chats are not listed
    logins = ()          # the environment names a subscription login of his is kept in
    background = False   # it can keep a chat itself, in the background (the methods below that say so); else the board runs each turn
    once = {}            # more environment for one short trial question: a refusal is said soon, not retried for minutes
    READ_ONLY = ()       # the words that keep a run from writing (a checker), for his subscription (ais.json {read_only}) and a paid key (apirun puts them in ask_cmd's words). Every tool writes its own: without them no entry of it, on a login or a key, is read (ais.entries)
    OPEN = ()            # the words that open a chat again in a terminal, its id after them ({open}, open_cmd)
    no_open = None       # why a chat on a paid key cannot be opened in a terminal (msg); None: it can

    def read(self, ev, mem):
        """One line of a turn's output as facts (above)."""
        return []

    def input_line(self, text):
        """One message of his as a line of its input, for a tool that takes words while it works (an entry's
        stream_input)."""
        raise NotImplementedError(self.name)

    def live(self, cmd):
        """The command that runs a turn so that it takes his words while it works (stream_input): cmd itself, unless the
        program needs another to hold its input."""
        return cmd

    def explain(self, text):
        """What only this tool says when it fails, as a sentence for him (msg); None when there is nothing to add."""
        return None

    # a chat the program keeps itself (background), which flow asks about each time:

    def running(self):
        """His list of such chats, read now: [{sid, short (the id he types), name, started, held (the number of the process that has it; 0: none),
        shared (a terminal can join it while it runs), state}]; None if it can't
        be read. state: "working" (answering), "asks" (it waits for him to allow or choose something), "open" (not answering, held in his terminal), "background" (its answer is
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
        the chat's state as the caller just asked it (never working or one a process holds: the caller stops those first,
        with his yes); signed: he is signed in to it on this computer's desktop. Returns (the chat's full id to keep, or None; a msg for him, or None)."""
        raise NotImplementedError(self.name)

    rereads = ""  # the command (for into) that makes a chat its program keeps read flow's skills again: one that has them from when that process began. "": this tool needs none, or it is not known

    joining = False      # whether this computer lets his words into a running chat at all (joins, into)

    def joins(self, row):
        """Whether his words can go into this chat of that list while a process holds it (into), whatever it is doing."""
        return False

    def into(self, root, sid, text):
        """His words into a chat a process holds, whatever that is doing: read between its steps, or answered at once when
        only work it started still runs; nothing is stopped. "in", "no" (nothing was said: try again or wait), or
        "unsure" (said, but its record does not show it: never sent again by itself)."""
        raise NotImplementedError(self.name)

    def stop(self, sid):
        """Stop what holds the chat: True once it let go; False when it still holds after five seconds (the caller says
        so, never "stopped")."""
        raise NotImplementedError(self.name)

    def close(self):
        """End everything of it that still runs in the background: he signs out, and a program that began before keeps the
        login it began with."""

    def remove(self, sid):
        """Take the chat out of his list (its record stays)."""

    def attach(self, row):
        """What he types in a terminal to join a chat of that list that still runs; "" when it cannot be joined."""
        return ""

    def record(self, sid):
        """The chat's record file (a Path); None when there is none."""
        return None

    def left(self, sid, since=0):
        """What the chat started that still runs by itself while it has answered, the oldest first: [{what (as the AI named it; "" when
        it did not), since (seconds)}]; nothing that began before `since`, when the process that holds the chat did: it ended with the one before."""
        return []

    def ran_with(self, sid):
        """(model, effort) the chat really runs with, as its record says; ("", "") when it says none."""
        return "", ""

    def recorded(self, ev):
        """One line of a chat's record as facts, as read() gives them, and his own words: {"his": text}, with "command"
        (「/plan」) when he typed a command and text is what came after it."""
        return []

    def recorded_at(self, ev):
        """When that line was written, in seconds; None when it does not say."""
        return utc(ev.get("timestamp"))

    LENGTH = 1  # which way of counting length() uses: raise it whenever length() counts differently or gives a new number, and every record is read again from its start

    # every chat's record:

    def chats(self, here):
        """The record files that may hold this folder's chats, newest first."""
        return []

    def summary(self, f):
        """One record file: {id, program, cwd, started, model, said (his messages as sent, first ones)}; None for a
        checker's chat or an empty record."""
        return None

    def mine(self, root):
        """This folder's own chats: [(record file, summary)]."""
        here, out = str(Path(root).resolve()), []
        for f in self.chats(here):
            try:
                s = self.summary(f)
            except (OSError, ValueError, AttributeError, KeyError, TypeError):
                continue
            if s and str(Path(s["cwd"] or "/").resolve()) == here:
                out.append((Path(f), s))
        return out

    # taken to a new computer (moving.py). Its login and what it can make again stay

    rules = ()  # what he told this AI for all projects, and skills of his own: places under his home folder

    def carried(self, root):
        """[(file or folder, its name under lands(root))]: a project's chats and what the AI remembers of it."""
        return []

    def closed(self):
        """There are records of chats here that flow cannot read (the program packed them or put them away), so that nobody can
        say whose project they are of: carried() leaves them, and he is told."""
        return False

    def lands(self, root):
        """The folder where what carried() names is found by the program, for the project's new place."""
        return self.records

    def rename(self, names):
        """The names the program gave chats ({id: name}, as names() says them), told to the program here."""

    def length(self, f, seen):
        """How long a chat is, from its record file f, read on from where `seen` stopped (seen: what this gave last time
        for the same file, or {}): {pos, now (tokens it holds now; None: no answer yet), full (how much it holds at most:
        where Claude compacted it last, Codex's context window; None: not known yet), compactions [[time, before,
        after]], started, model}. Changed what it counts? Raise LENGTH. None: this tool's records do not say. OSError: the record cannot be read."""
        return None

    TALLY = 2  # as LENGTH, for tally()

    def tallied(self, root):
        """Every record of work on this folder, with whose it is: [(record file, "chat" | "helper", its id: the same on
        another computer)]. A helper: what a chat started, and a checker's run. None: this tool's records are not counted (tally)."""
        return None

    def tally(self, f, seen):
        """What a record adds up to by day ({pos, days, at}: tools/tally.py), read on from where `seen` stopped. A number this tool does
        not write down is left out, never 0. Changed what it counts? Raise TALLY. OSError: the record cannot be read."""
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

    line: int  # percent of a quota window (usage) at which nothing new starts on his subscription, because past the quota his account may be charged; None: flow cannot stop it (said on the board's 「AI 账号」). No default: a tool that does not say fails before anything of it starts (tools/__init__.py), never counts as free

    def refuse(self):
        """Why a run on his subscription must not start now: a window that has not begun anew is used up to `line`. A msg; None to go (also with no numbers)."""
        said = self.usage() if self.line is not None else {}
        for key, hours in (("five_hour", 5), ("seven_day", 7 * 24)):
            w = said.get(key) or {}
            ends = w.get("resets_at") or (said.get("at") or time.time()) + hours * 3600  # not said: the latest it can be
            if ends > time.time() and (w.get("used") or 0) >= self.line:
                return self.at_line(key, f"{w['used']:.0f}", time.strftime("%m-%d %H:%M", time.localtime(ends)))
        return None

    def at_line(self, window, p, when):
        """The sentence refuse says: which window, percent used, when it begins anew. One with a line has it."""
        raise NotImplementedError(self.name)

    def spent(self, sid, since=0):
        """Tokens a chat has used so far, its helpers' included, from the program's own records; 0 for no chat, None when it
        has no record of that chat (it cannot be told, which is never "used nothing"). No default: a paid chat
        open in a terminal is held to his daily limit by this number alone, so a tool that cannot count it must say so
        in no_open (then none is opened); one that forgot fails here before it starts, never counts as 0. A paid run that
        ended without saying what it used (stopped, failed) is counted by it too (ais_usage.left_over)."""
        raise NotImplementedError(self.name)

    def opened(self, pid, root, since):
        """The ids of the chats a program in his terminal (its process pid, in this folder) has worked in since then: he can
        begin a new one there (/clear, /new), and its use counts too. No default, as spent."""
        raise NotImplementedError(self.name)

    def began(self, sid):
        """When a chat began, by its record, in seconds; None when there is no record or it does not say."""
        f = self.record(sid)
        return next((t for t in map(self.recorded_at, json_lines(f)) if t), None) if f else None

    def models(self, said, levels):
        """Its models_cmd's output as [{id, efforts, def}] (here: one model a line); levels: the efforts when a model
        names none."""
        ids = [w.split()[0].strip("*-•") for w in said.splitlines() if w.split()]
        return [{"id": i, "efforts": levels} for i in ids if MODEL_NAME.fullmatch(i) and not i.lower().startswith(("model", "available", "fetching"))]

    # with a paid key instead of his subscription (url: where the requests go):

    def paid_entry(self, url, own):
        """The parts of an AI entry that run a chat with a paid key: chat_new, chat_resume, events, model_arg, … own: the
        same program's entry on his subscription (ais.json); made from its commands wherever the program is started the
        same way, so an option changed there changes here."""
        return {}

    def paid_env(self, url, key, model, window=0):
        """The environment names the program reads the key from."""
        return {}

    def paid_names(self):
        """Every name paid_env sets for some key (one with KEY or TOKEN in it goes anyway: without_keys)."""
        return set(self.paid_env("https://example.com", "key", "model", 1))

    def own_env(self, env=None):
        """What its program may see when it runs on his subscription, whoever starts it: this environment without paid keys,
        without another AI's login, and without what sends a paid chat of it to a key's address (that chat may be starting this)."""
        gone = self.paid_names()
        return {k: v for k, v in without_keys(os.environ if env is None else env, self.logins).items() if k not in gone}

    def ask_cmd(self, url, words, prompt):
        """The command of one question; words: what keeps it from writing (READ_ONLY) and the chosen model's and effort's, put
        in by the caller (apirun), so a tool cannot forget them."""
        return []

    def open_cmd(self, url, words, sid):
        """The command that opens a chat in a terminal."""
        return []


def tokens_of(usage):
    """Total tokens in a usage object of any of the tools; 0 for none given; None when it holds something but no name known
    here: another tool's or a new version's words, which must never read as "used nothing" (his daily limit)."""
    if not isinstance(usage, dict) or not usage:
        return 0
    if usage.get("total_tokens"):
        return int(usage["total_tokens"])
    known = [v for k, v in usage.items() if re.fullmatch(r"(input|output|cache_creation_input|thinking|total)_tokens", k)]
    return sum(int(v) for v in known if isinstance(v, (int, float))) if known else None


SECRET_NAME = re.compile(r"KEY|SECRET|TOKEN", re.I)


def without_keys(env, keep=()):
    """An environment without his paid keys: no name with KEY, SECRET or TOKEN but those to keep. The one rule (own_env, ais.ai_env)."""
    return {k: v for k, v in env.items() if not SECRET_NAME.search(k) or k in keep}


def booted():
    """When this computer started, in seconds; 0 when it does not say. A process number noted before that is another program's now."""
    try:
        if os.name == "nt":
            import ctypes
            ctypes.windll.kernel32.GetTickCount64.restype = ctypes.c_uint64
            return time.time() - ctypes.windll.kernel32.GetTickCount64() / 1000
        if sys.platform == "darwin":
            return int(re.search(r"sec = (\d+)", subprocess.run(["/usr/sbin/sysctl", "-n", "kern.boottime"], capture_output=True, text=True, timeout=5).stdout)[1])
        return int(re.search(r"(?m)^btime (\d+)", Path("/proc/stat").read_text())[1])
    except (OSError, ValueError, TypeError, AttributeError, subprocess.SubprocessError):
        return 0


def began(pid):
    """When this process started, as the system writes it; "" when it does not say. The same number with another start is another program."""
    try:
        if sys.platform.startswith("linux"):
            return Path(f"/proc/{pid}/stat").read_text().rpartition(")")[2].split()[19]
        return "" if os.name == "nt" else subprocess.run(["ps", "-o", "lstart=", "-p", str(pid)], capture_output=True, text=True, timeout=5, env={**os.environ, "LC_ALL": "C", "TZ": "UTC"}).stdout.strip()
    except (OSError, IndexError, subprocess.SubprocessError):
        return ""


def end_group(pid, wait=10):
    """End a process flow started in a group of its own (start_new_session) and everything it started; one that has not let
    go after `wait` seconds is ended by force. The time is for a paid run to count what it used (apirun)."""
    if os.name == "nt":  # no groups there: its tree
        subprocess.run(["taskkill", "/F", "/T", "/PID", str(pid)], capture_output=True)
        return
    for how in (signal.SIGTERM, signal.SIGKILL):
        try:
            os.killpg(pid, how)
        except OSError:
            return
        for _ in range(wait * 10):
            try:
                os.killpg(pid, 0)
                gone = False
            except OSError:
                gone = True
            try:
                let_go = os.waitpid(pid, os.WNOHANG)[0] == pid  # until then an ended one stays listed as if it ran
            except OSError:  # not a child of this process (a board started again), or already waited for
                let_go = True
            if gone and let_go:
                return
            time.sleep(0.1)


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
