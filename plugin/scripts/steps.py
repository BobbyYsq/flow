"""Which step a chat is on, the skill that step belongs to, and whether what that skill says is still in the chat.

Measured 2026-12-22: a chat that worked 3 hours without the owner's words, compacted 10 times, opened no skill at all:
its only reminder came with his words. The line told after every tool call kept his language; so the step's skill is
told there too, urgent until the skill is opened, short afterwards. The step and its skill are copied from the task
file ("8. [health] ..."). A skill is in the chat once a tool gave the AI its text (however it was read, whichever AI),
or a command of the owner's did, until the chat is compacted: nothing here judges, and nothing blocks."""
import re

import flowfiles
import flowhome
import store

SEEN = flowhome.HOME / "steps.json"  # {chat id: [skills whose text is in the chat]}, the newest KEEP chats; lost, they are only opened once more
KEEP = 50
TEXT = re.compile(r"(?:^|\n)\s*(?:\d+\t)?name: (?:flow-)?([\w-]+)\n\s*(?:\d+\t)?description: ")  # how every skill's file starts, with or without line numbers
COMMAND = re.compile(r"\s*[/$]flow[:-]([\w-]+)")


def now(root, chat, session):
    """{"task", "n", "name", "skill"} of the step this chat is on (skill "": the step names none); None when the task
    being built is not this chat's. session: the project's conversation (home.session), which knows the id of board:<ai>."""
    t = flowfiles.building(root)
    if not t or not chat or t["done"] >= len(t["steps"]) \
            or not (chat in t["chat"] or any(f"board:{k[:-4]}" in t["chat"] and v == chat for k, v in session.items() if k.endswith("_sid"))):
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
    gave back (any AI), or the owner's own command."""
    if event.get("tool_name") == "Skill":
        name = str((event.get("tool_input") or {}).get("skill") or "")
        return [name[5:]] if name.startswith("flow:") else []
    said = COMMAND.match(str(event.get("prompt") or ""))
    return [n for t in _texts(event.get("tool_response")) for n in TEXT.findall(t)] + ([said.group(1)] if said else [])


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
