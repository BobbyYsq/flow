"""GitHub Copilot (its command line, copilot): everything flow knows of how it behaves. Its output was read here from the
real program (1.0.127, 2026-12-15) answered by a fixed model; never run on a real subscription, which its entry in
ais.json says (untested). Past the plan it stops by itself, unless he allowed extra use on GitHub (copilot help billing)."""
import json

from msg import msg
from tools.base import MODEL_NAME, Tool

WRITES = ("create", "edit", "apply_patch", "str_replace_editor")


class Copilot(Tool):
    line = None  # used up it stops, unless he turned on paid overage in his account there, which flow cannot see
    name = events = "copilot"
    READ_ONLY = ("--plan", "--no-ask-user")

    def read(self, ev, mem):
        """--output-format json: session.start (sessionId; a chat gone on with has none), assistant.message (content whole, outputTokens),
        tool.execution_start (toolName, arguments), session.error (message), result (exitCode: the last line). Lines of
        a helper of its own carry parentToolCallId: not shown."""
        kind, data = ev.get("type", ""), ev.get("data") or {}
        if kind == "result":
            # the only line there is when no chat began (not signed in): why is in its notes, and the caller shows them
            return [{"used": mem.get("used", 0)}, {"end": None if ev.get("exitCode") else mem.get("used", 0)}] if mem.get("began") else []
        mem["began"] = True
        if data.get("parentToolCallId"):
            return []
        if kind == "session.start" and data.get("sessionId"):
            return [{"sid": data["sessionId"]}]
        if kind == "assistant.message":
            mem["used"] = mem.get("used", 0) + int(data.get("outputTokens") or 0)
            said = str(data.get("content") or "").strip()
            return [{"say": said}] if said else []
        if kind == "tool.execution_start":
            tool, given = str(data.get("toolName") or ""), data.get("arguments")
            if isinstance(given, dict) and given.get("command") and tool in ("bash", "powershell"):
                return [{"do": msg("运行：{t}", t=str(given["command"])[:120])}]
            return [{"do": msg("修改文件") if tool in WRITES else msg("使用：{t}", t=tool[:120])}]
        if kind == "session.error":
            return [{"failed": str(data.get("message") or "")}]
        return []

    def models(self, said, levels):
        """Its editor interface (--acp), asked to open a chat: the models this account may use, beside "auto"."""
        for line in said.splitlines():
            try:
                rows = ((json.loads(line).get("result") or {}).get("models") or {}).get("availableModels") or []
            except (ValueError, AttributeError):
                continue
            if rows:
                return [{"id": m["modelId"], "efforts": levels} for m in rows if MODEL_NAME.fullmatch(str(m.get("modelId") or ""))]
        return []
