"""Claude Code: everything flow knows of how it behaves. A chat on his subscription runs as a background chat: Claude
keeps it, he sees it in his own list, and flow asks about it at the moment it matters, keeping no copy of its state.
One on a paid key is a turn the board runs (claude -p, its words going in on its input, so he can add some while it
works)."""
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
from tools.base import Tool, began, home, json_lines, lines_from, mtime, obj, opened, tokens_of, utc, without_keys


SESSIONS = home(".claude", "sessions")  # one file per running process: "unwatched" is true while nobody has the chat attached
CLAUDE_JSON = home(".claude.json")
LOGIN = home(".claude", ".credentials.json")  # the login a remote session writes; only whether it is there is asked, never read
DAEMON = home(".claude", "daemon.lock")  # the process that runs every background chat: {"pid", …}
HIS = ("typed", "queued", "suggestion_accepted")  # promptSource of a person's words (typed, queued while busy, a suggestion he took);
                                                  # measured on every record on this computer, the board's own sends included
COMMAND = re.compile(r"^<command-message>[^<]*</command-message>\s*<command-name>(/[^<\s]+)</command-name>"
                     r"(?:\s*<command-args>([\s\S]*?)</command-args>)?\s*$")


def trust(folder):
    """He added this folder to the board: that is his yes for Claude to work in it (approved 2026-12-11, task open-work).
    Claude keeps that yes in ~/.claude.json (projects.<folder>.hasTrustDialogAccepted); a background chat cannot be
    started in a folder without it. It looks the folder up letter by letter, on Windows with / (C:/…). Written only when missing; Claude writes the same file without a lock, so a write of
    Claude's in the same instant can still be lost: that is why the file as it was is kept (store.change, theirs; said in
    flow/overview.md). Damaged: left alone, Claude itself says so."""
    def yes(data):
        entry = data.setdefault("projects", {}).setdefault(Path(folder).resolve().as_posix(), {})
        if entry.get("hasTrustDialogAccepted") is True:
            return None
        entry["hasTrustDialogAccepted"] = True
        return data
    with contextlib.suppress(store.Broken):
        if CLAUDE_JSON.exists():
            store.change(CLAUDE_JSON, yes, {}, theirs=flowhome.HOME, indent=2)


def run(args, timeout=30, cwd=None):
    """One of its own commands on his subscription: without the paid keys of this environment, since the program behind all
    background chats keeps the environment of whoever starts it first (decision 11)."""
    try:
        r = subprocess.run(["claude"] + args, cwd=cwd, capture_output=True, text=True, timeout=timeout,
                           stdin=subprocess.DEVNULL, env=without_keys(os.environ, Claude.logins))
        return r.stdout + r.stderr
    except (OSError, subprocess.SubprocessError) as e:
        return str(e)


def results(content):
    """What its tools gave back, in a row of its record or output that carries it (type user, blocks tool_result)."""
    return [b.get("content") for b in content if isinstance(b, dict) and b.get("type") == "tool_result"] if isinstance(content, list) else []


def step(name, inp):
    """One of its tool uses, as the line he reads."""
    inp = inp or {}
    if name == "Bash":
        return msg("运行：{t}", t=(inp.get("description") or inp.get("command", ""))[:120])
    if name in ("Edit", "Write", "MultiEdit"):
        return msg("修改：{t}", t=Path(inp.get("file_path", "")).name)
    if name == "Read":
        return msg("阅读：{t}", t=Path(inp.get("file_path", "")).name)
    if name == "Skill":
        return msg("使用技能：{t}", t=str(inp.get("skill", "")))
    if name in ("Agent", "Task"):
        return msg("请帮手：{t}", t=str(inp.get("description", ""))[:80])
    if name in ("Grep", "Glob"):
        return msg("查找：{t}", t=str(inp.get("pattern", ""))[:80])
    return {"text": str(name)}


class Claude(Tool):
    line = 95  # with paid overage on in his account it charges past 100, and flow cannot see whether it is on
    READ_ONLY = ("--permission-mode", "plan")
    OPEN = ("--resume",)
    name, format, events = "claude", "anthropic", "claude_stream"
    records = home(".claude", "projects")
    background = True
    joining = typed.CAN
    logins = ("CLAUDE_CODE_OAUTH_TOKEN",)
    once = {"CLAUDE_CODE_MAX_RETRIES": "2"}

    def __init__(self):
        self._record = {}  # chat id -> its record file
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
        out = run(cmd[1:], timeout=120, cwd=root)
        m = re.search(r"claude attach (\w+)", out)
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

    def record(self, sid):
        """Looked up again whenever the known place is gone: Claude moves the record when the chat moves to another
        folder (measured 2026-12-11: a chat that entered a worktree)."""
        if sid and not (sid in self._record and self._record[sid].exists()):
            found = list(self.records.glob(f"*/{sid}.jsonl"))
            if found:
                self._record[sid] = found[0]
        return self._record.get(sid) if sid else None

    def ran_with(self, sid):
        """Each answer carries message.model and effort (a background chat keeps the ones it was started with): from
        the last answer in its record."""
        f = self.record(sid)
        if not f:
            return "", ""
        try:
            with open(f, "rb") as h:
                end, tail = f.stat().st_size, b""
                while end > 0:  # back from the end in parts, until an answer is found
                    start = max(0, end - 400_000)
                    h.seek(start)
                    part = h.read(end - start) + tail
                    lines = part.split(b"\n")
                    tail, end = (lines.pop(0) if start else b""), start
                    for line in reversed(lines):
                        if b'"assistant"' not in line:
                            continue
                        try:
                            d = json.loads(line)
                        except ValueError:
                            continue
                        m = (d.get("message") or {}).get("model") if d.get("type") == "assistant" else ""
                        if m and m != "<synthetic>":
                            return m, str(d.get("effort") or "")
        except OSError:
            pass
        return "", ""

    def recorded(self, ev):
        """Who said it comes from the record's own mark, never from how the text looks, and only what is marked as a
        person's words counts (a list of what is his, not of what isn't): any other row (notifications, command output,
        compaction summaries, "interrupted" marks, sdk calls, kinds added later) is not his. Two marks: promptSource
        (his typed words), and Claude's command tags (a slash command, on the board or in his terminal: such rows carry
        no promptSource, measured 2026-12-11)."""
        if ev.get("isSidechain") or ev.get("isMeta"):
            return []
        kind, c = ev.get("type"), (ev.get("message") or {}).get("content")
        if kind == "user" and results(c):
            return opened(results(c))
        if kind == "user":
            text = c if isinstance(c, str) else "".join(x.get("text", "") for x in c or [] if isinstance(x, dict) and x.get("type") == "text")
            cmd = COMMAND.match(text.strip())
            if cmd:
                return [{"his": cmd.group(2) or "", "command": cmd.group(1).replace("/flow:", "/", 1)}]
            return [{"his": text}] if ev.get("promptSource") in HIS else []
        said = ev.get("attachment") or {}  # what he said while it worked, where it read it (measured 2026-12-25, 2.1.358)
        if kind == "attachment" and said.get("type") == "queued_command" and said.get("commandMode") == "prompt" and (said.get("origin") or {}).get("kind") == "human":
            c = said.get("prompt")
            return [{"his": c if isinstance(c, str) else "".join(x.get("text", "") for x in c or [] if isinstance(x, dict) and x.get("type") == "text")}]
        if kind == "assistant":
            return [{"say": x["text"]} if x.get("type") == "text" else {"do": step(x.get("name"), x.get("input"))}
                    for x in c or [] if x.get("type") == "tool_use" or x.get("type") == "text" and x.get("text", "").strip()]
        if kind == "system" and ev.get("subtype") == "turn_duration":
            return [{"end": None}]
        return []

    # its chats

    def chats(self, here):
        """It names a folder's records after its path with every other character than A-Z, a-z, 0-9 made "-", so
        ~/code/日常 and ~/code/灵感 share one: the record says where the chat ran."""
        return sorted(map(str, self.lands(here).glob("*.jsonl")), key=mtime, reverse=True)

    def summary(self, f):
        """Also title (his /rename) and own (its own title). None for a checker's: its first permission mode is plan (a
        chat that enters plan mode later is still his)."""
        out = {"id": Path(f).stem, "program": self.name, "cwd": "", "started": None, "model": "", "said": []}
        mode = ""
        with open(f, encoding="utf-8", errors="replace") as h:
            for i, line in enumerate(h):
                if i > 200:
                    break
                try:
                    d = json.loads(line)
                except ValueError:  # the line being written now
                    continue
                out["cwd"] = out["cwd"] or d.get("cwd") or ""
                if not out["model"]:
                    mode = mode or d.get("permissionMode") or ""
                    if mode == self.READ_ONLY[1]:
                        return None
                out["started"] = out["started"] or utc(d.get("timestamp"))
                if d.get("type") == "assistant" and not out["model"]:
                    m = (d.get("message") or {}).get("model") or ""
                    out["model"] = "" if m == "<synthetic>" else m
                if d.get("type") == "user" and not d.get("isMeta"):
                    c = (d.get("message") or {}).get("content")
                    out["said"].append((c if isinstance(c, str) else next((x.get("text") for x in c or [] if isinstance(x, dict) and x.get("type") == "text"), "")) or "")
            h.seek(0, 2)  # its titles (written again as they change): the last ones in the record's end, else its start
            size = h.tell()
            for key, field in (("customTitle", "title"), ("aiTitle", "own")):
                for at in (max(0, size - 300_000), 0):
                    h.seek(at)
                    found = re.findall(r'"%s":"((?:[^"\\]|\\.)*)"' % key, h.read(300_000))
                    if found:
                        out[field] = json.loads('"' + found[-1] + '"')
                        break
        return out if out["started"] else None

    def length(self, f, seen):
        """Its record says what each answer held (usage: input, cache read, cache written) and marks each compaction
        (system compact_boundary, compactMetadata preTokens/postTokens). Only those lines and the last answer are
        parsed: a record of hundreds of MB is read in seconds once, then only what was added."""
        lines, pos, again = lines_from(f, seen.get("pos", 0))
        out, last = self.length_start(seen, again), None
        for line in lines:
            if out["started"] is None and '"timestamp"' in line:
                out["started"] = utc(obj(line).get("timestamp"))
            if "compact_boundary" in line:
                d = obj(line)
                m = d.get("compactMetadata") or {}
                if d.get("subtype") == "compact_boundary" and isinstance(m.get("preTokens"), int):
                    out["compactions"].append([utc(d.get("timestamp")), m["preTokens"], m.get("postTokens")])
                    out["full"], out["now"] = m["preTokens"], m.get("postTokens")
            elif '"usage"' in line and '"assistant"' in line:
                last = line
        m = obj(last).get("message") if last else None
        if isinstance(m, dict) and isinstance(m.get("usage"), dict):
            u = m["usage"]
            out["now"] = sum(int(u.get(k) or 0) for k in ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens"))
            out["model"] = m.get("model") or out["model"]
        return {**out, "pos": pos}

    rules = (".claude/CLAUDE.md", ".claude/skills", ".claude/agents", ".claude/commands")

    def carried(self, root):
        """A chat's record, the folder of its name beside it (long answers, its helpers), and Claude's memory of the project."""
        out = [(at, at.name) for f, _ in self.mine(root) for at in (f, f.with_suffix("")) if at.exists()]
        memory = self.lands(root) / "memory"
        return out + ([(memory, "memory")] if memory.is_dir() else [])

    def lands(self, root):
        return self.records / re.sub(r"[^A-Za-z0-9]", "-", str(Path(root).resolve()))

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

    def spent(self, sid, since=0):
        """The chat's record and its subagents/ folder, each answer once by message id; helpers' files not changed since
        `since` are skipped (the same in both readings)."""
        seen, total = set(), 0
        for base in self.records.glob("*"):
            for f in [base / f"{sid}.jsonl", *(x for x in (base / sid / "subagents").glob("*.jsonl") if mtime(x) >= since)]:
                for d in json_lines(f):
                    m = d.get("message")
                    if isinstance(m, dict) and isinstance(m.get("id"), str) and m["id"] not in seen and isinstance(m.get("usage"), dict):
                        seen.add(m["id"])
                        used = tokens_of(m["usage"])
                        if used is None:  # words not known here (a new version's): it cannot be told, which is never "used nothing"
                            raise NotImplementedError(self.name)
                        total += used
        return total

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
