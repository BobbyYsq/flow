"""Which step a chat is on, the skill that step belongs to, and whether what that skill says is still in the chat.

Measured 2026-12-22: a chat that worked 3 hours without the owner's words, compacted 10 times, opened no skill at all:
its only reminder came with his words. The line told after every tool call kept his language; so the step's skill is
told there too, urgent until the skill is opened, short afterwards. The step and its skill are copied from the task
file ("8. [health] ..."). A skill is in the chat once a tool gave the AI its text (however it was read, whichever AI),
or a command of the owner's did, until the chat is compacted: nothing here judges, and nothing blocks.
The rules page is kept the same way (2026-12-26: Claude Code shows an AI only the start of a long page at the chat's
start; after 14 of 67 compactions nobody opened it)."""
import re

import ais
import flowfiles
import flowhome
import flowtexts
import store

SEEN = flowhome.HOME / "steps.json"  # {chat id: [skills whose text is in the chat, and RULES]}, the newest KEEP chats; lost, they are only opened once more
KEEP = 50
TEXT = re.compile(r"(?:^|\n)\s*(?:\d+\t)?name: (?:flow-)?([\w-]+)\n(?:\s*(?:\d+\t)?[\w-]+: .*\n)*?\s*(?:\d+\t)?description: ")  # how every skill's file starts, with or without line numbers
COMMAND = re.compile(r"\s*[/$]flow[:-]([\w-]+)")

RULES = ("rules page: top", "rules page: principles")  # its two ends, which may come in two readings; both: the page is in the chat


def now(root, chat, session):
    """{"task", "n", "name", "skill"} of the step this chat is on (skill "": the step names none); None when the task
    being built is not this chat's. session: the project's conversation (sessions.session), which knows the id of board:<ai>."""
    t = next((t for t in flowfiles.tasks(root) if t["building"]), None)
    if not t or not chat or ais.chat_of(t["chat"], session) != chat or t["done"] >= len(t["steps"]):
        return None
    m = re.match(r"(?:\[([\w-]+)\]\s*)?(.*)", t["steps"][t["done"]])
    return {"task": t["id"], "n": t["done"] + 1, "name": m.group(2), "skill": m.group(1) or ""}


def _texts(x):
    if isinstance(x, str):
        yield x
    elif isinstance(x, (dict, list)):
        for y in x.values() if isinstance(x, dict) else x:
            yield from _texts(y)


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
    texts = [] if isinstance(got, dict) and got.get("persistedOutputPath") else list(_texts(got))  # too long for Claude Code: the AI was shown only its start
    return [n for t in texts for n in TEXT.findall(t)] + ([said.group(1)] if said else []) + _rules(texts)


def _rules(texts):
    """Which ends of the rules page these texts hold: its first line, and every row of its table of principles."""
    texts = [t for t in texts if "**" in t]
    if not texts:  # nearly every call: the page is not even read
        return []
    page = (flowtexts.plugin() / "RULES.md").read_text(encoding="utf-8")
    ends = (page.split("\n", 1)[0], [m[0] for m in flowtexts.ROW.finditer(page)])
    return [mark for mark, there in zip(RULES, (any(ends[0] in t for t in texts), any(all(r in t for r in ends[1]) for t in texts))) if there]


def opened(chat, new=()):
    """The skills in the chat, with those given to it just now."""
    mine = store.load(SEEN, {}, lost_ok=True).get(chat, [])
    if set(new) <= set(mine):
        return mine
    return store.change(SEEN, lambda d: dict([*((k, v) for k, v in d.items() if k != chat), (chat, sorted({*d.get(chat, []), *new}))][-KEEP:]), {}, lost_ok=True)[chat]


def forget(chat):
    """The chat was compacted: what its skills said is gone from it."""
    if chat in store.load(SEEN, {}, lost_ok=True):
        store.change(SEEN, lambda d: {k: v for k, v in d.items() if k != chat}, {}, lost_ok=True)
