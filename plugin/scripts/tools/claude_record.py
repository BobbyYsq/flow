"""What Claude Code writes down of its chats, read by flow: the record of a chat (one line per thing said or done) and what
can be told from it. The program itself, started and stopped: claude.py. Part of the same tool (module ai-tools)."""
import json
import re
from pathlib import Path

from msg import msg
from tools.base import Tool, home, json_lines, lines_from, mtime, obj, opened, tokens_of, utc
from tools.tally import Tally


HIS = ("typed", "queued", "suggestion_accepted")  # promptSource of a person's words (typed, queued while busy, a suggestion he took);
                                                  # measured on every record on this computer, the board's own sends included
COMMAND = re.compile(r"^<command-message>[^<]*</command-message>\s*<command-name>(/[^<\s]+)</command-name>"
                     r"(?:\s*<command-args>([\s\S]*?)</command-args>)?\s*$")
DONE = re.compile(r"<tool-use-id>([\w-]+)</tool-use-id>")  # in the note Claude gives itself when work in the background ended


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


class ClaudeRecord(Tool):
    records = home(".claude", "projects")

    def __init__(self):
        self._record = {}  # chat id -> its record file
        self._left = {}  # chat id -> what left() read so far
        self._runs = {}  # record file -> what _ran() found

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

    def tallied(self, root):
        """The chats that began in this folder, and what they started (each has files of its own beside the chat's)."""
        here, out = str(Path(root).resolve()), []
        for f in map(Path, self.chats(root)):
            cwd, helper = self._ran(f)
            if cwd == here:
                out.append((f, "helper" if helper else "chat", f.stem))
                out += [(x, "helper", f"{f.stem}/{x.stem}") for x in f.with_suffix("").glob("subagents/**/*.jsonl")]
        return out

    def _ran(self, f):
        """(the folder a record's chat ran in, whether it is a checker's), read from its start once."""
        if f in self._runs:
            return self._runs[f]
        cwd = mode = ""
        try:
            with open(f, encoding="utf-8", errors="replace") as h:
                for i, line in enumerate(h):
                    d = obj(line) if '"cwd"' in line or '"permissionMode"' in line else {}
                    cwd, mode = cwd or d.get("cwd") or "", mode or d.get("permissionMode") or ""
                    if cwd and mode or i > 200:
                        break
        except OSError:
            return "", False
        got = str(Path(cwd).resolve()) if cwd else "", mode == self.READ_ONLY[1]
        if cwd and mode:  # else it only just began
            self._runs[f] = got
        return got

    def tally(self, f, seen):
        """One answer is several rows, one after the other, each with the whole usage: counted at the first (measured 2026-12-28 on
        53,000 rows). Rows that hold nothing to count are not parsed."""
        lines, pos, again = lines_from(f, seen.get("pos", 0))
        t = Tally(None if again else seen)
        for line in lines:
            if '"type":"assistant"' in line and '"usage"' in line:
                d = obj(line)
                m = d.get("message")
                if d.get("type") != "assistant" or not isinstance(m, dict) or m.get("model") == "<synthetic>":
                    continue
                t.when(d.get("timestamp"))
                t.answered()
                if m.get("id") != t.at.get("id"):
                    t.at["id"], u = m.get("id"), m.get("usage") or {}
                    t.add("answers")
                    t.add("models", 1, m.get("model") or "?")
                    t.add("wrote", u.get("output_tokens") or 0)
                    t.add("read", (u.get("input_tokens") or 0) + (u.get("cache_creation_input_tokens") or 0))
                    t.add("read_again", u.get("cache_read_input_tokens") or 0)
                for b in self._blocks(d):
                    if b.get("type") == "tool_use":
                        t.tool(str(b.get("name") or "?"))
                        if b.get("name") == "Skill":
                            t.skill(str((b.get("input") or {}).get("skill") or ""))
            elif '"turn_duration"' in line or "compact_boundary" in line:
                d = obj(line)
                if d.get("type") == "system" and t.when(d.get("timestamp")):
                    if d.get("subtype") == "turn_duration":
                        t.turn((d.get("durationMs") or 0) / 1000)
                    elif d.get("subtype") == "compact_boundary":
                        c = d.get("compactMetadata") or {}
                        t.add("compactions")
                        t.add("compacted_away", max(0, (c.get("preTokens") or 0) - (c.get("postTokens") or 0)))
            elif '"type":"tool_result"' in line:
                if '"is_error":true' in line:
                    d = obj(line)
                    if d.get("type") == "user" and t.when(d.get("timestamp")):  # an api-request-blob holds a copy of such rows
                        t.add("tool_errors", sum(b.get("type") == "tool_result" and b.get("is_error") is True for b in self._blocks(d)))
            elif '"promptSource"' in line or "<command-message>" in line or '"queued_command"' in line:
                d = obj(line)
                for x in self.recorded(d):
                    if "his" in x and t.when(d.get("timestamp")):
                        t.his(x["his"], sum(b.get("type") in ("image", "document") for b in self._blocks(d)), "command" in x, d.get("type") == "attachment")
        return t.kept(pos)

    def left(self, sid, since=0):
        """The call that started such work is a row of its own; the row of what it gave back names the task (backgroundTaskId of a
        command, isAsync of a helper, taskId of a watch), also when Claude itself moved a slow command there. A note ends it
        (with a <status>: a watch also tells of each event), or TaskStop. Measured 2026-12-28, 2.1.358. Read on from where it stopped."""
        f = self.record(sid)
        if not f:
            return []
        had = self._left.get(sid) or {"pos": 0, "on": {}, "calls": {}}
        lines, pos, again = lines_from(f, had["pos"])
        on, calls = ({}, {}) if again else (dict(had["on"]), dict(had["calls"]))
        for line in lines:
            if '"tool_use"' in line and '"assistant"' in line:
                for i in re.findall(r'"id":\s*"(toolu_[\w-]+)"', line):
                    calls[i] = line
                if '"TaskStop"' in line:
                    gone = {(b.get("input") or {}).get("task_id") for b in self._blocks(obj(line)) if b.get("name") == "TaskStop"}
                    on = {k: v for k, v in on.items() if v["task"] not in gone}
            elif "<task-notification>" in line:
                d = obj(line)
                said = d.get("content") if d.get("type") == "queue-operation" else (d.get("message") or {}).get("content") if d.get("type") == "user" else ""
                if isinstance(said, str) and said.startswith("<task-notification>") and "<status>" in said:
                    for i in DONE.findall(said[:said.index("<status>")]):
                        on.pop(i, None)
            elif '"tool_result"' in line and ('"backgroundTaskId"' in line or '"isAsync"' in line or '"taskId"' in line):
                d = obj(line)
                gave, i = d.get("toolUseResult"), next((b.get("tool_use_id") for b in self._blocks(d) if b.get("type") == "tool_result"), None)
                call = next((b for b in self._blocks(obj(calls.get(i, ""))) if b.get("id") == i), {})
                task = isinstance(gave, dict) and (gave.get("backgroundTaskId") or gave.get("isAsync") and gave.get("agentId") or call.get("name") == "Monitor" and gave.get("taskId"))
                if task:
                    inp = call.get("input") or {}
                    on[i] = {"what": " ".join(str(inp.get("description") or inp.get("command") or "").split())[:80].rstrip("。. "), "since": utc(d.get("timestamp")) or 0, "task": task}
        self._left[sid] = {"pos": pos, "on": on, "calls": dict(list(calls.items())[-40:])}  # a call and what it gave back may lie in two readings
        return [{"what": x["what"], "since": x["since"]} for x in sorted(on.values(), key=lambda x: x["since"]) if x["since"] >= since]

    @staticmethod
    def _blocks(row):
        c = (row.get("message") or {}).get("content")
        return [b for b in c if isinstance(b, dict)] if isinstance(c, list) else []

    rules = (".claude/CLAUDE.md", ".claude/skills", ".claude/agents", ".claude/commands")

    def carried(self, root):
        """A chat's record, the folder of its name beside it (long answers, its helpers), and Claude's memory of the project."""
        out = [(at, at.name) for f, _ in self.mine(root) for at in (f, f.with_suffix("")) if at.exists()]
        memory = self.lands(root) / "memory"
        return out + ([(memory, "memory")] if memory.is_dir() else [])

    def lands(self, root):
        return self.records / re.sub(r"[^A-Za-z0-9]", "-", str(Path(root).resolve()))

    def spent(self, sid, since=0):
        """The chat's record and its subagents/ folder, each answer once by message id; helpers' files not changed since
        `since` are skipped (the same in both readings). None: no record of it."""
        if not sid:
            return 0
        seen, total = set(), 0
        if not next(self.records.glob(f"*/{sid}.jsonl"), None):
            return None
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
