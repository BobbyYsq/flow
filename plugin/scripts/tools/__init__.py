"""The AI tools flow can drive (Codex, Claude Code, Antigravity, GitHub Copilot, Grok): one class each, all with the same interface
(base.Tool). An AI entry (ais.json, or a paid key) says which tool runs it (runs_with); who pays and with which login is
the entry's, what the program does is the tool's, so one tool runs many accounts. Add a tool: one class here, its facts
in ais.json. Module ai-tools. This package knows nothing of flow's board or entries: it is given what it needs."""
from tools.antigravity import Antigravity
from tools.claude import Claude
from tools.codex import Codex
from tools.copilot import Copilot
from tools.grok import Grok

ALL = {t.name: t for t in (Codex(), Claude(), Antigravity(), Copilot(), Grok())}  # the order the board's quota rings show them in

if unsaid := [n for n, t in ALL.items() if (at := getattr(t, "line", "")) is not None and not (type(at) is int and 0 < at < 100)]:  # one left out or misspelled would read as "costs nothing"
    raise ValueError(f"line must be a percent below 100, or None: {unsaid}")


BOARD = "board:"  # before an entry's id: how a chat the board runs turn by turn is named, on its status card and as a task's `chat:`


def board_chat(ai):
    """The name of the board's own chat with this entry (such a chat gets none from its program before its first turn)."""
    return BOARD + ai


def board_ai(chat):
    """The entry a name made by board_chat stands for; "" for any other chat."""
    return chat[len(BOARD):] if chat.startswith(BOARD) else ""


def get(name):
    """The tool of this name (runs_with); None for an unknown one."""
    return ALL.get(name)


def of(entry):
    """The tool that runs this entry."""
    return ALL[entry["runs_with"]]


def speaking(fmt):
    """The tool that runs paid keys of this format (anthropic, openai, google); None for an unknown one."""
    return next((t for t in ALL.values() if t.format == fmt), None)


def reading(events):
    """The tool that reads a running turn's output of this kind (a turn's file names it); None for an unknown one."""
    return next((t for t in ALL.values() if t.events == events), None)


def running():
    """The chats the tools keep themselves, read now, by tool (Tool.running): asked once and handed to all who need it."""
    return {t.name: t.running() for t in ALL.values() if t.background}


def state(tool, sid, rows=None):
    """That chat's state now (Tool.running), or "gone" (none, or not in his list), or "unknown" (list unreadable).
    rows: running()'s answer when already asked."""
    if not tool or not sid:
        return "gone"
    mine = tool.running() if rows is None else rows.get(tool.name)
    if mine is None:
        return "unknown"
    return (tool.row(mine, sid) or {"state": "gone"})["state"]
