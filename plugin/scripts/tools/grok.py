"""Grok Build (xAI's command line, grok): everything flow knows of how it behaves. Its output was read here from the real
program (2.0.21, 2026-12-15) answered by a fixed model; never run on a real subscription, which its entry in ais.json
says (untested). Past the plan it stops by itself, unless he bought extra use (docs.x.ai/x-subscription/extra-usage)."""
import re

from msg import msg
from tools.base import MODEL_NAME, Tool


class Grok(Tool):
    line = None  # used up it stops, unless he turned on paid overage in his account there, which flow cannot see
    name = events = "grok"
    READ_ONLY = ("--permission-mode", "dontAsk")  # no command allowed beside what it takes for reading itself: `sort -o`, `uniq a b` and `sed -n w` write files

    def read(self, ev, mem):
        """--output-format stream-json: system/init (session_id), assistant (message.content, whole), tool_call/started
        (tool_call: {"shellToolCall": {args}}), result (is_error, usage). A turn that fails writes no result: why is in its
        notes, and the caller shows them."""
        kind = ev.get("type", "")
        if kind == "system" and ev.get("subtype") == "init" and ev.get("session_id"):
            return [{"sid": ev["session_id"]}]
        if kind == "assistant":
            parts = (ev.get("message") or {}).get("content") or []
            said = "".join(p.get("text") or "" for p in parts if isinstance(p, dict) and p.get("type") == "text").strip()
            return [{"say": said}] if said else []
        if kind == "tool_call" and ev.get("subtype") == "started":
            tool, call = next(((k, v) for k, v in (ev.get("tool_call") or {}).items() if k.endswith("ToolCall") and isinstance(v, dict)), ("", {}))
            given = call.get("args") if isinstance(call.get("args"), dict) else {}
            if given.get("command"):
                return [{"do": msg("运行：{t}", t=str(given["command"])[:120])}]
            return [{"do": msg("修改文件") if re.match(r"write|edit|strReplace|delete", tool) else msg("使用：{t}", t=(tool.removesuffix("ToolCall") or "?")[:120])}]
        if kind == "result":
            used = sum(int(v) for k, v in (ev.get("usage") or {}).items() if k in ("inputTokens", "outputTokens", "cacheReadTokens", "cacheWriteTokens"))
            failed = [{"failed": str(ev.get("result") or ev.get("subtype") or "")}] if ev.get("is_error") else []
            return failed + [{"used": used}, {"end": None if failed else used}]
        return []

    def models(self, said, levels):
        """`grok models`: "  * name (default)" or "  - name", one a line; signed out it lists only a placeholder."""
        if "not authenticated" in said.lower():
            return []
        ids = re.findall(r"^\s*[*\-•]\s+(\S+)", said, re.M)
        return [{"id": i, "efforts": levels} for i in ids if MODEL_NAME.fullmatch(i)]
