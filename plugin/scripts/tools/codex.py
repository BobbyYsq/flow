"""Codex (OpenAI's command line, open source): everything flow knows of how it behaves. Its commands are facts in
ais.json; with a paid key of OpenAI format the same ones are used, with the key's address put in here."""
import json
import os
import re
import sys
import time
from pathlib import Path

from msg import msg
from tools.base import Tool, home, json_lines, lines_from, mtime, obj, opened, skills_in, tokens_of, utc, window
from tools.tally import Tally


class Codex(Tool):
    line = 90  # signed in with his account it charges his credits past 100; a check used 5-7% of the 5 hours (2026-12-11)
    READ_ONLY = ("--sandbox", "read-only")
    OPEN = ("resume", "--no-daemon")  # let go when he closes it (ais.json resume_cmd)
    name = events = "codex"
    format = "openai"
    records = home(".codex", "sessions")
    index = home(".codex", "session_index.jsonl")  # its own thread names (the chats he opens in Codex)

    def __init__(self):
        self._names = (None, {})
        self._runs = {}  # record file -> (the folder it ran in, "chat" | "helper", its id)

    def _files(self, pattern="rollout-*.jsonl"):
        return sorted(map(str, self.records.glob(f"*/*/*/{pattern}")), key=mtime, reverse=True)

    # a turn's output

    def read(self, ev, mem):
        """codex exec --json, and codexlive.py in the same words: thread.started (thread_id), item.completed (messages, commands, file changes), error
        (also while it retries, so only the turn's end decides whether it failed), turn.failed, turn.completed (usage)."""
        kind, item = ev.get("type", ""), ev.get("item") or {}
        if kind == "thread.started" and ev.get("thread_id"):
            return [{"sid": ev["thread_id"]}]
        if kind == "item.completed":
            it = item.get("type") or item.get("item_type")
            if it in ("agent_message", "assistant_message") and item.get("text"):
                return [{"say": item["text"]}]
            if it == "command_execution":
                return [{"do": msg("运行：{t}", t=str(item.get("command", ""))[:120])}, *opened(item.get("aggregated_output"))]
            if it == "file_change":
                return [{"do": msg("修改文件")}]
        elif kind == "error":
            mem["error"] = str(ev.get("message") or "")
        elif kind == "turn.failed":
            said = (ev.get("error") or {}).get("message") or ev.get("message") or mem.get("error")
            return [{"failed": said}, {"end": None}]
        elif kind in ("turn.usage", "turn.completed"):  # the turn's total: so far as it goes (codexlive.py), or at its end
            total, had = tokens_of(ev.get("usage")), mem.get("used")
            mem["used"] = max(total or 0, had or 0) if total is not None or had is not None else None
            more = [] if total is None and had is not None else [{"used": None if total is None else mem["used"] - (had or 0)}]
            return more + ([{"end": mem["used"]}] if kind == "turn.completed" else [])
        elif kind == "unread":
            return [{"unread": str(ev.get("text") or "")}]
        return []

    def input_line(self, text):
        return (json.dumps({"text": text}, ensure_ascii=False) + "\n").encode()

    def live(self, cmd):
        """`codex exec` reads nothing while it works, so its turn runs through codexlive.py, which writes the same lines."""
        return [sys.executable, str(Path(__file__).with_name("codexlive.py")), *cmd]

    def explain(self, text):
        if re.search(r"already has an active writer", text):  # held elsewhere: its app, a terminal, its background server
            return msg("{err}\n\n这个对话还在别处开着（Codex App、终端，或 Codex 自己的后台服务）。关掉那边再发；Codex 的后台服务过几分钟会自己放开。", err=text)
        return None

    # its chats

    def record(self, sid):
        """Its record files are named after the thread: rollout-<time>-<id>.jsonl, in folders by date."""
        found = self._files(f"rollout-*-{sid}.jsonl") if sid and re.fullmatch(r"[0-9a-f-]{8,}", sid) else []
        return Path(found[0]) if found else None

    def length(self, f, seen):
        """Each answer writes event_msg token_count: info.last_token_usage.input_tokens (what it holds now) and
        info.model_context_window (what it can hold). A compaction writes a "compacted" line (and the event
        context_compacted); its record says no size before and after, so those are the last count before it and the
        next one after (checked against a real compacted record once one exists here: none had been, 2026-12-21)."""
        lines, pos, again = lines_from(f, seen.get("pos", 0))
        out = self.length_start(seen, again)
        for line in lines:
            if out["started"] is None and '"timestamp"' in line:
                out["started"] = utc(obj(line).get("timestamp"))
            if '"compacted"' in line or "context_compacted" in line:
                d = obj(line)
                if d.get("type") == "compacted" or (d.get("payload") or {}).get("type") == "context_compacted":
                    if not out["compactions"] or out["compactions"][-1][0] != utc(d.get("timestamp")):
                        out["compactions"].append([utc(d.get("timestamp")), out["now"], None])
            elif "token_count" in line:
                info = (obj(line).get("payload") or {}).get("info") or {}
                held = (info.get("last_token_usage") or {}).get("input_tokens")
                if isinstance(held, int):
                    out["now"] = held
                    if out["compactions"] and out["compactions"][-1][2] is None:
                        out["compactions"][-1][2] = held
                if isinstance(info.get("model_context_window"), int):
                    out["full"] = info["model_context_window"]
            elif '"turn_context"' in line:
                out["model"] = (obj(line).get("payload") or {}).get("model") or out["model"]
        return {**out, "pos": pos}

    def tallied(self, root):
        """Its records say on their first line where they ran; one started by another chat, by itself (a review) or by `codex exec` is a helper's."""
        here, out = str(Path(root).resolve()), []
        for f in self._files():
            if f not in self._runs:
                try:
                    with open(f, encoding="utf-8", errors="replace") as h:
                        m = obj(h.readline()).get("payload") or {}
                except OSError:
                    continue
                if not m.get("id") or not m.get("cwd"):
                    continue
                self._runs[f] = (str(Path(m["cwd"]).resolve()), "helper" if m.get("source") == "exec" or not isinstance(m.get("source"), str) or m.get("parent_thread_id") else "chat", m["id"])
            cwd, whose, sid = self._runs[f]
            if cwd == here:
                out.append((Path(f), whose, sid))
        return out

    def tally(self, f, seen):
        """item_completed: one thing said or done; token_count: what the last answer used, written again without a new answer (then its
        running total stands still); task_complete: a turn's length. Its input holds what came from the cache. Measured 2026-12-28 on 401 records."""
        lines, pos, again = lines_from(f, seen.get("pos", 0))
        t = Tally(None if again else seen)
        for line in lines:
            if not any(k in line for k in ('"item_completed"', '"token_count"', '"task_complete"', '"turn_context"', '"compacted"')):
                continue
            d = obj(line)
            p = d.get("payload") if isinstance(d.get("payload"), dict) else {}
            kind, it = p.get("type"), p.get("item") if isinstance(p.get("item"), dict) else {}
            if not t.when(d.get("timestamp")):
                continue
            if d.get("type") == "turn_context":
                t.at["model"] = p.get("model") or t.at.get("model")
            elif d.get("type") == "compacted":
                t.add("compactions")
            elif kind == "token_count":
                info = p.get("info") or {}
                total, u = (info.get("total_token_usage") or {}).get("total_tokens"), info.get("last_token_usage") or {}
                if total and total != t.at.get("total"):
                    t.at["total"], again_read = total, u.get("cached_input_tokens") or 0
                    t.add("answers")
                    t.add("models", 1, t.at.get("model") or "?")
                    t.add("wrote", u.get("output_tokens") or 0)
                    t.add("read", max(0, (u.get("input_tokens") or 0) - again_read))
                    t.add("read_again", again_read)
            elif kind == "task_complete":
                t.turn((p.get("duration_ms") or 0) / 1000)
            elif kind == "item_completed" and it.get("type") == "UserMessage":
                said = [c for c in it.get("content") or [] if isinstance(c, dict)]
                t.his("".join(str(c.get("text") or "") for c in said), sum("image" in str(c.get("type")).lower() for c in said))
            elif kind == "item_completed":
                t.answered()
                if it.get("type") in self.TOOLS:
                    t.tool("mcp__" if it["type"] == "McpToolCall" else it["type"])
                    t.add("tool_errors", int(bool(it.get("exit_code")) or it.get("status") == "failed"))
                    if it["type"] == "CommandExecution":
                        for name in dict.fromkeys(skills_in(it.get("aggregated_output"))):
                            t.skill(name)
        return t.kept(pos)

    TOOLS = ("CommandExecution", "FileChange", "McpToolCall", "ImageView", "Extension")  # an item that is work, not words

    def chats(self, here):
        return self._files()  # its folders are by date, not by project: the record says where the chat ran

    def summary(self, f):
        """None too for `codex exec` read-only: a checker's."""
        with open(f, encoding="utf-8", errors="replace") as fh:
            meta = json.loads(fh.readline()).get("payload") or {}
            if not meta.get("id"):
                return None
            by_exec = meta.get("source") == "exec" or not isinstance(meta.get("source"), str)
            sandbox, model, said = "", "", []
            for i, line in enumerate(fh):
                if i > 80:
                    break
                turn, his = '"turn_context"' in line, '"role":"user"' in line
                if not turn and not his:
                    continue
                try:
                    p = json.loads(line).get("payload") or {}
                except ValueError:  # the line being written now
                    continue
                if turn:
                    model = model or str(p.get("model") or "")
                    sp = p.get("sandbox_policy")
                    sandbox = sandbox or str((sp or {}).get("type") if isinstance(sp, dict) else sp or "")
                if p.get("role") == "user":
                    said.append(next((c.get("text") for c in p.get("content") or [] if isinstance(c, dict)), "") or "")
        if by_exec and sandbox in (self.READ_ONLY[1], ""):
            return None
        return {"id": meta["id"], "program": self.name, "cwd": meta.get("cwd") or "", "started": utc(meta.get("timestamp")),
                "model": model, "said": said}

    def names(self):
        """Read again only when its index changes."""
        at = mtime(self.index)
        if self._names[0] != at:
            self._names = (at, {d["id"]: d["thread_name"] for d in json_lines(self.index) if d.get("id") and d.get("thread_name")})
        return self._names[1]

    rules = (".codex/AGENTS.md", ".codex/prompts", ".agents/skills")

    def carried(self, root):
        return [(f, f.relative_to(self.records).as_posix()) for f, _ in self.mine(root)]

    def closed(self):
        return any(next(self.records.parent.glob(p), None) for p in ("archived_sessions/*", self.records.name + "/*/*/*/*.zst"))

    def rename(self, names):
        new = {i: n for i, n in names.items() if i not in self.names()}
        if new:
            with open(self.index, "a", encoding="utf-8") as h:
                h.writelines(json.dumps({"id": i, "thread_name": n}, ensure_ascii=False) + "\n" for i, n in new.items())

    # quota and use

    def _limits(self):
        """(the last rate-limit numbers Codex itself wrote into its session files that can be read here, or {}; whether it wrote newer ones that cannot be: a new version of it). Runs on a paid key
        write none, so it looks back past them, as far as a quota window lasts (a week)."""
        unread = False
        for f in self._files("*.jsonl"):
            if mtime(f) < time.time() - 7 * 86400:
                break
            try:
                with open(f, encoding="utf-8", errors="replace") as h:
                    first = h.readline()
                    if obj(first).get("payload", {}).get("model_provider") == self.PROVIDER:
                        continue
                    said = first + h.read()
                    found = re.findall(r'"rate_limits":(\{.*?"plan_type":[^}]*\})', said)
            except OSError:
                continue
            if found:
                try:
                    return json.loads(found[-1]), unread
                except ValueError:
                    pass
            if '"rate_limits":{' in said:  # an older one it can read still holds until its window begins anew
                unread = True
        return {}, unread

    def usage(self):
        (r, unread), files = self._limits(), self._files("*.jsonl")
        first, second = r.get("primary") or {}, r.get("secondary") or {}
        five, seven = window(first.get("used_percent"), first.get("resets_at")), window(second.get("used_percent"), second.get("resets_at"))
        return {"five_hour": five, "seven_day": seven,
                "at": os.path.getmtime(files[0]) if files else None,
                "note": msg("读不懂 Codex 记下的额度（可能是它更新了），所以快到线时 flow 拦不住，再用可能花你的 credits（那是钱）。用之前先到它自己的页面看一眼。") if unread or r and not (five or seven) else None if five or seven else msg("还没有记录：Codex 在这台电脑上跑过一次以后就有。")}

    def refuse(self):
        why = super().refuse()
        if not why and self._limits()[0].get("rate_limit_reached_type"):
            return msg("Codex 额度已用完，再用会花你的 credits（那是钱），所以没有开始。等额度恢复，或在项目设置里换别家 AI。")
        return why

    def at_line(self, window, p, when):
        if window == "five_hour":
            return msg("Codex 5 小时额度已用 {p}%，再用可能花你的 credits（那是钱），所以没有开始。{when} 额度恢复；或在项目设置里换别家 AI 接着做。", p=p, when=when)
        return msg("Codex 每周额度已用 {p}%，再用可能花你的 credits（那是钱），所以没有开始。{when} 额度恢复；或在项目设置里换别家 AI 接着做。", p=p, when=when)

    def spent(self, sid, since=0):
        """0 for no chat, None: no record of it. The chat's session file and those whose parent_thread_id is it, at any depth (a helper writes its own), each
        one's last running total. Helpers' files not changed since `since` are skipped (the same in both readings)."""
        if not sid:
            return 0
        threads, files = {sid}, []
        for f in self._files():
            if f.endswith(sid + ".jsonl"):
                files.append((f, sid, sid))
            elif mtime(f) >= since:
                meta = next(json_lines(f), {}).get("payload")
                if isinstance(meta, dict) and isinstance(meta.get("parent_thread_id"), str):
                    files.append((f, meta.get("id"), meta["parent_thread_id"]))
        if not any(tid == sid for _, tid, _ in files):
            return None
        grew = True
        while grew:  # a helper of a helper belongs to the chat too
            grew = False
            for _, tid, parent in files:
                if parent in threads and tid not in threads:
                    threads.add(tid)
                    grew = True
        total = 0
        for f in [f for f, tid, _ in files if tid in threads]:
            last = 0
            for d in json_lines(f):
                p = d.get("payload")
                if isinstance(p, dict) and p.get("type") == "token_count" and p.get("info"):  # no info: only its limits
                    try:
                        last = int(p["info"]["total_token_usage"]["total_tokens"])
                    except (KeyError, TypeError, ValueError):  # words not known here: never "used nothing"
                        raise NotImplementedError(self.name) from None
            total += last
        return total

    def opened(self, pid, root, since):
        """Its records do not name the process: the chats on a paid key that were written in this folder since then."""
        out = set()
        for f in self._files():
            if mtime(f) < since:
                break
            meta = next(json_lines(f), {}).get("payload")
            if isinstance(meta, dict) and meta.get("model_provider") == self.PROVIDER and not isinstance(meta.get("parent_thread_id"), str) \
                    and meta.get("id") and os.path.realpath(meta.get("cwd") or "") == os.path.realpath(root):
                out.add(meta["id"])
        return out

    def models(self, said, levels):
        """`codex debug models`: its catalog, the models it shows this account."""
        try:
            rows = json.loads(said).get("models") or []
        except ValueError:
            return []
        return [{"id": m["slug"], "efforts": [x.get("effort") for x in m.get("supported_reasoning_levels") or [] if x.get("effort")] or levels,
                 "def": m.get("default_reasoning_level") or ""}
                for m in rows if isinstance(m, dict) and m.get("slug") and m.get("visibility") == "list"]

    # with a paid key

    NETWORK = "sandbox_workspace_write.network_access"  # the setting's name, whatever it is set to: in ais.json's commands with a -c before it: what the commands Codex runs may reach

    PROVIDER = "flowapi"  # the name a paid key's address goes by in its settings, and in the records of its chats

    def _provider(self, url):
        """Sends its requests to the key's address, with the key from FLOW_API_KEY."""
        prov = f'model_providers.{self.PROVIDER}={{name="{self.PROVIDER}",base_url="{url}",env_key="FLOW_API_KEY",wire_api="responses"}}'
        return ["-c", prov, "-c", f'model_provider="{self.PROVIDER}"']

    def paid_entry(self, url, own):
        """His subscription's commands with the key's address put in before --json, and without NETWORK: a paid Codex chat
        has never had it, so its own commands cannot reach the net (kept as it is; flow/overview.md lists it)."""
        def paid(form):
            form = list(form)
            for n in reversed([n for n, x in enumerate(form) if x.startswith(self.NETWORK)]):
                del form[n - 1:n + 1]  # with the -c before it
            i = form.index("--json")
            return form[:i] + self._provider(url) + form[i:]
        return {"chat_new": paid(own["chat_new"]), "chat_resume": paid(own["chat_resume"]), "stream_input": True, **{k: own[k] for k in ("events", "model_arg", "image_arg")}}

    def paid_env(self, url, key, model, window=0):
        return {"FLOW_API_KEY": key}

    def ask_cmd(self, url, words, prompt):
        return ["codex", "exec", "--json", "--skip-git-repo-check", *self._provider(url), *words, prompt]

    def open_cmd(self, url, words, sid):
        return ["codex", *self._provider(url), *words, *self.OPEN, sid]
