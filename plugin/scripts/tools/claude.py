"""Claude Code: everything flow knows of how it behaves. A chat on his subscription runs as a background chat: Claude
keeps it, he sees it in his own list, and flow asks about it at the moment it matters, keeping no copy of its state.
One on a paid key is a turn the board runs (claude -p, its words going in on its input, so he can add some while it
works). What Claude writes down of a chat is read in claude_record.py."""
import contextlib
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

import flowhome
import store
from tools import typed
from msg import msg
from tools.base import began, home, obj, opened, tokens_of, without_keys
from tools.claude_record import ClaudeRecord, results, step


SESSIONS = home(".claude", "sessions")  # one file per running process: "unwatched" is true while nobody has the chat attached
CLAUDE_JSON = home(".claude.json")
LOGIN = home(".claude", ".credentials.json")  # the login a remote session writes; only whether it is there is asked, never read
DAEMON = home(".claude", "daemon.lock")  # the process that runs every background chat: {"pid", …}


def trust(folder):
    """He added this folder to the board: that is his yes for Claude to work in it (approved 2026-12-11, task open-work).
    Claude keeps that yes in ~/.claude.json (projects.<folder>.hasTrustDialogAccepted); a background chat cannot be
    started in a folder without it. It looks the folder up letter by letter, on Windows with / (C:/…). Written only when missing, in Claude's own
    queue (queue=True): Claude writes this file all the time, and written beside that queue the yes was gone again in 6 of
    25 new folders (measured 2026-12-28 on a Mac; in the queue 0 of 350). Damaged, or never free: left alone, Claude itself says so."""
    def yes(data):
        entry = data.setdefault("projects", {}).setdefault(Path(folder).resolve().as_posix(), {})
        if entry.get("hasTrustDialogAccepted") is True:
            return None
        entry["hasTrustDialogAccepted"] = True
        return data
    with contextlib.suppress(store.Broken, TimeoutError):
        if CLAUDE_JSON.exists():
            store.change(CLAUDE_JSON, yes, {}, theirs=flowhome.HOME, indent=2, queue=True)


def run(args, timeout=30, cwd=None):
    """One of its own commands on his subscription: without the paid keys of this environment, since the program behind all
    background chats keeps the environment of whoever starts it first (decision 11)."""
    try:
        r = subprocess.run(["claude"] + args, cwd=cwd, capture_output=True, text=True, timeout=timeout,
                           stdin=subprocess.DEVNULL, env=without_keys(os.environ, Claude.logins))
        return r.stdout + r.stderr
    except (OSError, subprocess.SubprocessError) as e:
        return str(e)


class Claude(ClaudeRecord):
    line = 95  # with paid overage on in his account it charges past 100, and flow cannot see whether it is on
    READ_ONLY = ("--permission-mode", "plan")
    OPEN = ("--resume",)
    name, format, events = "claude", "anthropic", "claude_stream"
    background = True
    joining = typed.CAN
    rereads = "/reload-plugins"  # it holds every skill's text from its start, also of one not opened yet; typed while it works, it runs when that turn ends (measured 2026-12-29, 2.1.358)
    logins = ("CLAUDE_CODE_OAUTH_TOKEN",)
    once = {"CLAUDE_CODE_MAX_RETRIES": "2"}

    def __init__(self):
        super().__init__()
        self._typing = set()  # the chats this board has open itself for a moment (into): not "open in his terminal"

    # a turn's output (claude -p --output-format stream-json)

    def read(self, ev, mem):
        """system/init carries session_id; assistant messages carry text, tool_use blocks and their use so far (one
        answer comes as several events, its output growing); result ends the turn (is_error, usage: the final word)."""
        kind, m, out = ev.get("type", ""), ev.get("message") or {}, []
        if ev.get("session_id") and mem.get("sid") != ev["session_id"]:
            mem["sid"] = ev["session_id"]
            out.append({"sid": ev["session_id"]})
        if kind == "assistant":
            seen = mem.setdefault("ids", {})
            more = (tokens_of(m.get("usage")) or 0) - seen.get(m.get("id"), 0) if m.get("id") else 0
            if more > 0:
                seen[m["id"]] = seen.get(m["id"], 0) + more
                out.append({"used": more})
            if not ev.get("error") and m.get("model") != "<synthetic>":
                for b in m.get("content") or []:
                    if b.get("type") == "text" and b.get("text", "").strip():
                        out.append({"say": b["text"].strip()})
                    elif b.get("type") == "tool_use":
                        out.append({"do": step(b.get("name"), b.get("input"))})
        elif kind == "user":
            out += opened(results(m.get("content")))
        elif kind == "result":
            if ev.get("is_error") or ev.get("subtype") != "success":
                out.append({"failed": ev.get("result") or ev.get("subtype")})
            told = sum(mem.get("ids", {}).values())
            last = tokens_of(ev.get("usage"))
            total = max(told, last or 0)
            out += [{"used": None if last is None and not told else total - told}, {"end": total}]
        return out

    def input_line(self, text):
        return (json.dumps({"type": "user", "message": {"role": "user", "content": text}}, ensure_ascii=False) + "\n").encode()

    # a background chat

    def running(self):
        """`claude agents --json --all` (about 0.1 s): "status" is busy while answering, and also once it
        has answered and a program it started still runs: only its session file tells them apart ("busy", "shell"; measured
        2026-12-27, 2.1.358, a chat waited three hours for him and passed for one at work); "state" may say working then; "pid" while a process holds it. Measured 2026-12-11 on Claude Code
        2.1.345. The board once took all but idle for busy, so the stop button stayed while he only had the chat open.
        A stopped chat he opens in a terminal (claude --resume) has two rows, the stopped one and the terminal's
        (measured 2026-12-15, 2.1.347): one chat, told by the row a process holds."""
        try:
            rows = json.loads(run(["agents", "--json", "--all"]) or "[]")
        except ValueError:
            return None
        if not isinstance(rows, list):
            return None
        chats = {}
        for a in rows:
            had = chats.get(a.get("sessionId") or a.get("id"), {})
            chats[a.get("sessionId") or a.get("id")] = {**a, **had} if had.get("pid") else {**had, **a}
        return [{"sid": a.get("sessionId"), "short": a.get("id"), "name": a.get("name") or "", "started": (a.get("startedAt") or 0) / 1000 or None,
                 "held": a.get("pid") or 0, "shared": a.get("kind") != "interactive", "state": self._state(a)} for a in chats.values()]

    def _state(self, a):
        try:
            says = json.loads((SESSIONS / f"{a['pid']}.json").read_text()) if a.get("pid") else {}
        except (OSError, ValueError):
            says = {}
        left = says.get("status") == "shell"  # it has answered and only a program it started runs
        if a.get("status") == "busy" and not left:
            return "working"
        if not a.get("pid"):
            return "off"
        if a.get("status") == "waiting":
            return "asks"
        if says.get("unwatched") is not True and a.get("sessionId") not in self._typing:
            return "open"
        return "background" if left or a.get("state") == "working" else "idle"

    def stop(self, sid):
        """`claude stop`, then wait until his list shows it let go and its process has ended: the list says so up to half
        a second earlier, and resuming in between starts a copy (measured 2026-12-25, 2.1.358)."""
        ran = (self.row(self.running(), sid) or {}).get("held")
        run(["stop", sid[:8]])
        for _ in range(20):
            rows = self.running()
            if rows is not None and not (self.row(rows, sid) or {}).get("held") and not (ran and began(ran)):  # an unreadable list proves nothing
                return True
            time.sleep(0.25)
        return False

    def close(self):
        """Its chats run in one program behind them all, on the login that had when it began (see afar)."""
        run(["daemon", "stop", "--any"])

    def remove(self, sid):
        run(["rm", sid[:8]])

    def afar(self):
        """macOS opens the keychain, where Claude keeps his login, only to programs of the desktop session. A Claude
        started over SSH writes a second login to a file, and the one program behind all background chats belongs to
        whoever started it first, also after it updated itself (measured 2026-12-22, 2.1.355: the board's login had
        ended, the chats' had not, and both said the truth). The desktop uses the file too, unless the keychain holds an
        entry, even one that has ended (measured the same day). SSH_CONNECTION is what a remote session leaves in it;
        SSH_AUTH_SOCK is in every desktop program."""
        if sys.platform != "darwin" or not LOGIN.exists():
            return False
        try:
            pid = int(json.loads(DAEMON.read_text())["pid"])
            seen = subprocess.run(["ps", "eww", "-o", "command=", "-p", str(pid)], capture_output=True, text=True, errors="replace", timeout=10).stdout
        except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError):
            return False
        return " SSH_CONNECTION=" in seen

    def _one_login(self):
        """That program ended, so the chat started next starts it here, on the one login. Only while no chat works:
        the chats it holds stay (--keep-workers) and the new one takes them over."""
        if self.afar() and not any(a["state"] in ("working", "background", "asks") for a in self.running() or [{"state": "working"}]):
            run(["daemon", "stop", "--any", "--keep-workers"])

    def send(self, root, sid, cmd, now, signed=False):
        """Resumes by the full id (a short id, or any other option, starts a copy), and only when no process holds it
        (else a copy too): one the board's last turn left behind, which nobody has open, is stopped first."""
        if sid and now == "idle":
            self.stop(sid)
        if signed:
            self._one_login()
        trust(root)
        out, begun = run(cmd[1:], timeout=120, cwd=root), re.compile(r"claude attach (\w+)")
        if "not trusted" in out and not begun.search(out):  # nothing began. Claude itself loses such a yes at times (anthropics/claude-code issue 97888): said once more, never a third time
            trust(root)
            out = run(cmd[1:], timeout=120, cwd=root)
        m = begun.search(out)
        if not m:
            return None, {"text": out.strip()[-600:]} if out.strip() else msg("Claude 没有开起来。")
        short = m.group(1)
        if sid and sid.startswith(short):
            return sid, None
        full = short
        for _ in range(20):  # a new chat: its full id is in his list as soon as it starts
            a = self.row(self.running() or [], short)
            if a and a["sid"]:
                full = a["sid"]
                break
            time.sleep(0.25)
        return full, (msg("接着发时 Claude 另开了一个对话；之后用新的这个。") if sid else None)

    def joins(self, row):
        """Not while it waits for him to allow or choose something: Enter would answer that."""
        return self.joining and bool(row["shared"] and row["short"] and row["sid"]) and row["state"] != "asks"

    def into(self, root, sid, text):
        """`claude attach`, and the words typed there, as he does in his terminal: Claude has no other way that keeps them
        his (its record marks them typed by a person). Measured 2026-12-25 on 2.1.358: read within the same turn once the
        step at hand is done; work in the background runs on. `!`, `#`, `@` first mean something else to it (`!` runs
        the line as a command): a space before them, as before a path. `@name` or a backslash last would catch Enter: a space after."""
        row, f = self.row(self.running(), sid), self.record(sid)
        if not row or not self.joins(row) or not f:
            return "no"
        at, said = f.stat().st_size, " " * bool(re.match(r"[!#@&?]|/(?![\w:-]+(\s|$))", text)) + text + " " * bool(re.search(r"(@\S*|\\)$", text))
        self._typing.add(row["sid"])
        try:
            return typed.type_into(["claude", "attach", row["short"]], root, without_keys(os.environ, self.logins), said, "❯".encode(),
                                   lambda: self.joins(self.row(self.running(), sid) or {"shared": False, "state": "off"}), lambda: self._has(sid, at, text))
        finally:
            self._typing.discard(row["sid"])

    def _has(self, sid, at, text):
        """Whether his words are in the chat's record after byte `at`: as his message, or in Claude's own queue while it
        works. A command is written there in tags, its name and what came after it apart."""
        want = ["".join(x.split()) for x in (text.split(None, 1) if text.startswith("/") else [text])]
        with open(self.record(sid), "rb") as h:
            h.seek(at)
            for line in h:
                if b'"user"' not in line and b'"queue-operation"' not in line:
                    continue
                d = obj(line)
                c = d.get("content") if d.get("type") == "queue-operation" else (d.get("message") or {}).get("content")
                got = "".join((c if isinstance(c, str) else " ".join(str(b.get("text") or "") for b in c or [] if isinstance(b, dict))).split())
                if want and all(w in got for w in want):
                    return True
        return False

    def attach(self, row):
        return f"claude attach {row['short']}" if row["short"] and row["shared"] else ""

    # quota and use

    def usage(self):
        """Claude Code gives its quota only to its status line, which flow's keeps (scripts/statusline.py)."""
        got = store.load(flowhome.CLAUDE_QUOTA, {}, lost_ok=True)
        return {"five_hour": got.get("five_hour"), "seven_day": got.get("seven_day"), "at": got.get("at"),
                "note": None if got else msg("还没有记录：在终端里开一个 Claude 对话说一句，底下那行会把额度记下来。")}

    def at_line(self, window, p, when):
        if window == "five_hour":
            return msg("Claude 5 小时额度已用 {p}%。你的 Claude 账号要是开了超额付费，用过头就会花钱，所以没有开始。{when} 恢复。想现在接着用：在看板设置 → AI 账号里打开「Claude 用完订阅后接着用（会花钱）」，或在项目设置里换别家 AI。", p=p, when=when)
        return msg("Claude 每周额度已用 {p}%。你的 Claude 账号要是开了超额付费，用过头就会花钱，所以没有开始。{when} 恢复。想现在接着用：在看板设置 → AI 账号里打开「Claude 用完订阅后接着用（会花钱）」，或在项目设置里换别家 AI。", p=p, when=when)

    def opened(self, pid, root, since):
        """The program keeps the chat it is in now in its own file (sessionId, measured 2.1.355): after /clear, the new one."""
        sid = (store.load(SESSIONS / f"{pid}.json", {}, lost_ok=True) or {}).get("sessionId")
        return {sid} if isinstance(sid, str) and sid else set()

    # with a paid key

    def paid_entry(self, url, own):
        """Not his subscription's commands: those start a chat Claude keeps itself in the background, on his sign-in; with a
        key the board runs each turn."""
        base = ["claude", "-p", "--input-format", "stream-json", "--output-format", "stream-json", "--verbose",
                "--dangerously-skip-permissions", "{model}", "{effort}"]
        return {"chat_new": base, "chat_resume": base + ["--resume", "{sid}"], "events": self.events,
                "model_arg": own["model_arg"], "stream_input": True}

    def paid_env(self, url, key, model, window=0):
        own = "anthropic.com" in url
        return {"ANTHROPIC_BASE_URL": url, "ANTHROPIC_API_KEY" if own else "ANTHROPIC_AUTH_TOKEN": key,
                **({} if own else {"ENABLE_TOOL_SEARCH": "false"}),  # other vendors' addresses refuse the blocks of tools loaded on demand
                # it takes a model it does not know for one that holds 1m tokens (measured 2.1.347): told where to sum up instead
                **({"CLAUDE_CODE_AUTO_COMPACT_WINDOW": str(window or 200000)} if not own else {}),
                **({"ANTHROPIC_MODEL": model} if model else {}),
                # the small jobs Claude Code gives to its other models go to this one too: the vendor has no Haiku
                **({k: model for k in ("ANTHROPIC_DEFAULT_HAIKU_MODEL", "ANTHROPIC_DEFAULT_SONNET_MODEL", "ANTHROPIC_DEFAULT_OPUS_MODEL", "ANTHROPIC_DEFAULT_FABLE_MODEL", "CLAUDE_CODE_SUBAGENT_MODEL")} if model and not own else {})}

    def ask_cmd(self, url, words, prompt):
        return ["claude", "-p", prompt, "--output-format", "stream-json", "--verbose", *words]

    def open_cmd(self, url, words, sid):
        return ["claude", *self.OPEN, sid, *words]
