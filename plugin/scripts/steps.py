"""Which step a chat is on, the skill that step belongs to, and whether what that skill says is still in the chat.

Measured 2026-12-22: a chat that worked 3 hours without the owner's words, compacted 10 times, opened no skill at all:
its only reminder came with his words. The line told after every tool call kept his language; so the step's skill is
told there too, urgent until the skill is opened, short afterwards. The step and its skill are copied from the task
file ("8. [health] ..."). A skill is in the chat once a tool gave the AI its text (however it was read, whichever AI),
or a command of the owner's did, until the chat is compacted: nothing here judges, and nothing blocks.
The rules page is kept the same way (2026-12-26: Claude Code shows an AI only the start of a long page at the chat's
start; after 14 of 67 compactions nobody opened it)."""
import hashlib
import re

import ais
import flowfiles
import flowhome
import flowtexts
import store
from tools.base import skills_in, texts

SEEN = flowhome.HOME / "steps.json"  # {chat id: {a skill whose text is in the chat, or one of RULES: which text it was (_text)}}, the newest KEEP chats; lost, they are only opened once more
USED = flowhome.HOME / "skills-used.json"  # {project id: {task id: {step number: [the skills opened at it, the last opened last]}}}, each project's newest KEEP_TASKS; for him to see, no reminder reads it
KEEP, KEEP_TASKS = 50, 30
COMMAND = re.compile(r"\s*[/$]flow[:-]([\w-]+)")

RULES = ("rules page: top", "rules page: principles")  # its two ends, which may come in two readings; both: the page is in the chat


def now(root, chat, session):
    """{"task", "n", "name", "skill", "finished", "waits"} of the step this chat is on (skill "": the step names none; finished, waits: flowfiles.step); None when the task
    being built is not this chat's. session: the project's conversation (sessions.session), which knows the id of board:<ai>."""
    t = next((t for t in flowfiles.tasks(root) if t["building"]), None)
    if not t or not chat or ais.chat_of(t["chat"], session) != chat or t["now"] > len(t["steps"]):
        return None
    m = re.match(r"(?:\[([\w-]+)\]\s*)?(.*)", t["steps"][t["now"] - 1])
    return {"task": t["id"], "n": t["now"], "name": m.group(2), "skill": m.group(1) or "", "finished": t["finished"], "waits": t["waits"]}


def waiting(root, chat, session, state="awaiting-approval"):
    """The tasks of this chat that wait for him in this state: plans for his yes, or (stuck) what he must do something for: their ids, or ""."""
    return "、".join(t["id"] for t in flowfiles.tasks(root) if t["state"] == state and chat and ais.chat_of(t["chat"], session) == chat)


def given(event):
    """The flow skills a hook's event put into the chat: the skill command (Claude), the skill's text in what a tool
    gave back (any AI), or the owner's own command. A helper's (Claude: agent_id) are in the helper's chat, not in this one."""
    if event.get("agent_id"):
        return []
    if event.get("tool_name") == "Skill":
        name = str((event.get("tool_input") or {}).get("skill") or "")
        return [name[5:]] if name.startswith("flow:") else []
    said = COMMAND.match(str(event.get("prompt") or ""))
    got = event.get("tool_response")
    return skills_in(got) + ([said.group(1)] if said else []) + _rules(texts(got))


def _rules(parts):
    """Which ends of the rules page these texts hold: its first line, and every row of its table of principles."""
    parts = [t for t in parts if "**" in t]
    if not parts:  # nearly every call: the page is not even read
        return []
    page = (flowtexts.plugin() / "RULES.md").read_text(encoding="utf-8")
    ends = (page.split("\n", 1)[0], [m[0] for m in flowtexts.ROW.finditer(page)])
    return [mark for mark, there in zip(RULES, (any(ends[0] in t for t in parts), any(all(r in t for r in ends[1]) for t in parts))) if there]


def _text(name):
    """Which text the installed flow has under this name now: another one after an update, and what a chat read before is old.
    Told by flow's original: the same page in another language, or translated anew, says nothing new."""
    f = flowtexts.original("RULES.md" if name in RULES else f"skills/{name}/SKILL.md")
    return hashlib.sha256(f.read_bytes()).hexdigest()[:12] if f.is_file() else ""


def _kept(d, chat):
    """What this chat read. Kept as a list by flow before 3.51.0: read, but not known which text."""
    mine = d.get(chat) or {}
    return mine if isinstance(mine, dict) else dict.fromkeys(mine, "old")


def outdated(chat):
    """The chat read the rules page, and flow has another one since (2026-12-27: a chat left open went on by the old rules)."""
    mine = _kept(store.load(SEEN, {}, lost_ok=True), chat)
    return any(mine.get(r, _text(r)) != _text(r) for r in RULES)


def opened(chat, new=()):
    """The skills in the chat as they are now, with those given to it just now."""
    mine = _kept(store.load(SEEN, {}, lost_ok=True), chat)
    now_ = {n: _text(n) for n in new}
    if any(mine.get(n) != t for n, t in now_.items()):
        mine = {**mine, **now_}
        store.change(SEEN, lambda d: dict([*((k, v) for k, v in d.items() if k != chat), (chat, {**_kept(d, chat), **now_})][-KEEP:]), {}, lost_ok=True)
    return sorted(n for n, t in mine.items() if t == _text(n))


def note(pid, step, new, has):
    """Which skills were opened while this step (now) was being done: those given just now, and the step's own when its text is
    still in the chat from the step before (it is not opened again then). A step with none is kept too: it shows none was opened."""
    new = [n for n in dict.fromkeys(new) if n not in RULES]
    task, n = step["task"], str(step["n"])

    def after(d):
        was = d.get(pid, {}).get(task, {}).get(n)
        out = [x for x in was or [] if x not in new]
        own = [step["skill"]] if step["skill"] in has and step["skill"] not in out + new else []
        return was, out + own + new

    def put(d):  # worked out again from what is there now: an AI may open two at the same moment
        mine = d.get(pid) or {}
        d[pid] = dict([*((k, v) for k, v in mine.items() if k != task), (task, {**mine.get(task, {}), n: after(d)[1]})][-KEEP_TASKS:])
        return d
    was, now_ = after(store.load(USED, {}, lost_ok=True))
    if was != now_:
        store.change(USED, put, {}, lost_ok=True)


def used(pid):
    """{task id: {step number, as text: the skills opened at it}} of a project; a step flow did not see being done is not there."""
    return store.load(USED, {}, lost_ok=True).get(pid) or {}


def forget(chat):
    """The chat was compacted: what its skills said is gone from it."""
    if chat in store.load(SEEN, {}, lost_ok=True):
        store.change(SEEN, lambda d: {k: v for k, v in d.items() if k != chat}, {}, lost_ok=True)
