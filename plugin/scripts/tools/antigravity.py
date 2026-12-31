"""Antigravity (Google's command line, agy): everything flow knows of how it behaves. Written from its documents
(antigravity.google/docs/cli); never run signed in on this computer yet, which its entry in ais.json says (untested)."""
import json
import os
import shutil
import subprocess
import time

from msg import msg
from tools.base import Tool, tokens_of, window


class Antigravity(Tool):
    line = None  # used up it stops, unless he turned on paid overage in his account there, which flow cannot see
    READ_ONLY = ("--mode", "plan")
    OPEN = ()
    name = events = "antigravity"
    format = "google"
    # where it records what a chat used was never seen here: open in a terminal, it could spend past his limit unseen
    no_open = msg("Gemini 的接口对话还不能在终端里打开：看板数不出它在终端里用了多少，可能超过你的每天上限。在看板上和它说。")

    def read(self, ev, mem):
        """stream-json events (docs/cli/headless): init; step_update (conversation_id, step_index, state ACTIVE|DONE,
        step_type user_input|agent_response|tool|checkpoint, text_delta, tool_name); result (status SUCCESS|ERROR|…,
        response, error). An answer comes in pieces: the chat shows it whole."""
        kind = ev.get("event", "")
        body = ev.get(kind) or {}
        said, out = mem.setdefault("said", {}), []  # step index (a word: the caller keeps mem as JSON) -> the answer so far
        if body.get("conversation_id") and mem.get("sid") != body["conversation_id"]:
            mem["sid"] = body["conversation_id"]
            out.append({"sid": body["conversation_id"]})
        if kind == "step_update":
            i, typ, done = str(body.get("step_index")), body.get("step_type"), body.get("state") == "DONE"
            if typ == "agent_response":
                sofar, delta = said.get(i, ""), str(body.get("text_delta") or "")
                said[i] = delta if done and delta.startswith(sofar) and delta else sofar + delta  # DONE may carry the whole text
                text = said.pop(i).strip() if done else ""
                if text:
                    out.append({"say": text})
            elif typ == "tool" and done:
                out.append({"do": msg("使用：{t}", t=str(body.get("tool_name", ""))[:120])})
        elif kind == "result":
            out += [{"say": t.strip()} for t in said.values() if t.strip()]
            said.clear()
            if body.get("status") != "SUCCESS":
                err = body.get("error")
                out.append({"failed": (err.get("message") if isinstance(err, dict) else err) or body.get("status")})
            used = tokens_of(body.get("usage"))
            out += [{"used": used}, {"end": used}]
        return out

    def usage(self):
        """agy usage --json (docs/cli/commands/usage): one row per quota limit, with how much is left. limit: the one
        used most (what stops him first). Which row is the weekly and which the five-hour one is in no documented field,
        so it is not guessed from names (it once was: a name with "week" in it)."""
        limit = self._limit()
        return {"limit": limit, "at": time.time() if limit else None,
                "note": None if limit else msg("读不到：在电脑终端运行一次 agy 登录；登录后这里显示。")}

    def _limit(self):
        agy = shutil.which("agy") or os.path.expanduser("~/.local/bin/agy")
        if not os.path.exists(agy):
            return None
        try:
            r = subprocess.run([agy, "usage", "--json"], capture_output=True, text=True, timeout=20, stdin=subprocess.DEVNULL, env=self.own_env())
            data = json.loads(r.stdout)
        except (OSError, ValueError, subprocess.SubprocessError):
            return None
        rows = data if isinstance(data, list) else next((v for v in data.values() if isinstance(v, list)), []) if isinstance(data, dict) else []
        most = None
        for row in rows:
            if not isinstance(row, dict):
                continue
            left = row.get("remaining_fraction", row.get("remainingFraction"))
            left = left * 100 if isinstance(left, (int, float)) else row.get("remaining_percent", row.get("remainingPercent"))
            if isinstance(left, (int, float)) and (most is None or 100 - left > most["used"]):
                most = window(100 - left, row.get("reset_time") or row.get("resetTime"))
        return most

    PAID = ["--settings", '{"modelProvider":"gemini"}']  # answers with the key, not his sign-in

    def paid_entry(self, url, own):
        return {k: own[k] + self.PAID for k in ("chat_new", "chat_resume")} | {k: own[k] for k in ("events", "model_arg")}

    def paid_env(self, url, key, model, window=0):
        return {"GEMINI_API_KEY": key}

    def ask_cmd(self, url, words, prompt):
        return ["agy", "-p", prompt, "--output-format", "stream-json", *self.PAID, *words]
