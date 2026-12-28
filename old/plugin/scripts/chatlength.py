"""How long a chat is, and whether to hand over to a new one (module chat-length). The AI tools read the numbers from
each chat's own record (tools/base.py: length); this keeps where each record was read up to, and turns the numbers into
the bar and one of three pieces of advice. The lines below are the only place those lines are drawn: the status card
and the board both ask here, so they never say different things.

Advice is advice: nothing here stops a chat or hands it over (his decisions 18 and 30). At "switch" the AI, reading the
card, suggests it to him once when its work comes to a stop (rules: Changing chats); the board shows it beside the
Handover button."""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ais  # noqa: E402
import store  # noqa: E402
import tools  # noqa: E402
from tools.base import Tool  # noqa: E402
import flowhome  # noqa: E402
from msg import msg  # noqa: E402

COMPACTIONS = 3   # compacted this often: the earliest of the chat survives only as a summary of a summary
DAYS = 2          # open this long: the same, for a chat that is compacted rarely
SEEN = flowhome.USAGE / "length.json"   # can be read again from the records: lost_ok


def measure(tool, sid):
    """The chat's length as tool.length gives it, read on from last time; None when its tool does not say;
    {"missing": True} when the chat has no record (yet). Where a Claude chat will be compacted is known only after a
    compaction: until its own first one, the point last seen for the same model is used ("seen_full")."""
    return measures([(tool, sid)])[0]


def measures(chats):
    """measure for several (tool, chat id) at once. The records are read without holding the lock on what was seen
    (a first reading of a big project takes seconds, and the status card of a turn must not wait for it); the lock is
    held only to put the results in. A record that cannot be read: {"unreadable": why}."""
    says = [tool is not None and type(tool).length is not Tool.length for tool, _ in chats]  # its plug reads lengths
    found = [(tool, tool.record(sid) if ok and sid else None) for (tool, sid), ok in zip(chats, says)]
    seen = store.load(SEEN, {}, lost_ok=True)
    seen = seen if isinstance(seen, dict) else {}
    files, points = seen.get("files") or {}, seen.get("points") or {}
    got, new = [], {}
    for (tool, f), ok in zip(found, says):
        if not ok:
            got.append(None)
            continue
        if not f:
            got.append({"missing": True})
            continue
        was = files.get(str(f)) or {}
        if was.get("counted", 1) != tool.LENGTH:  # counted another way than its plug counts now: from the start
            was = {}
        try:
            m = tool.length(f, was)
        except OSError as e:
            got.append({"unreadable": type(e).__name__})
            continue
        if m is None:  # this tool's records do not say
            got.append(None)
            continue
        m = {**m, "counted": tool.LENGTH}
        if m != was:
            new[str(f)] = m
        before = (m.get("compactions") or [[None, None]])[-1][1]
        if isinstance(before, int) and m.get("model"):  # where this model was compacted: the bar for its chats not compacted yet
            points[m["model"]] = before
        got.append(m)
    got = [{**m, "seen_full": points.get(m.get("model"))} if m and "now" in m else m for m in got]

    def keep(d):
        d = d if isinstance(d, dict) else {}
        if not new and all(d.get("points", {}).get(k) == v for k, v in points.items()):
            return None  # nothing new: nothing written
        d.setdefault("files", {}).update(new)
        d.setdefault("points", {}).update(points)
        return d
    store.change(SEEN, keep, {}, lost_ok=True)
    return got


def of_chat(chat, sess):
    """The judged length of the chat the status card names: a chat id its tool gave (Claude's hook passes it), or
    board:<entry> for the board's turn-by-turn chat with that entry (its id is in the project's session, sess)."""
    ai = tools.board_ai(chat)
    if ai:
        e = ais.entries().get(ai)
        if not e:
            return judge({"missing": True})
        return judge(measure(tools.of(e), sess.get(ais.sid_key(ai))))
    tool = next((t for t in tools.ALL.values() if t.record(chat)), None)
    return judge(measure(tool, chat) if tool else {"missing": True})  # no tool has it (yet): never "does not say"


def judge(m, now=None):
    """The bar and the advice for a measure: {known, now, full, share (0..1 or None), compactions, last (time of the last
    one), days, level (ok | fine | switch | unknown), why (a msg for him and the AI)}."""
    if m and m.get("missing"):
        return {"known": False, "level": "unknown", "why": msg("还找不到这个对话的记录。")}
    if m and m.get("unreadable"):
        return {"known": False, "level": "unknown", "why": msg("这个对话的记录读不出来（{why}）。", why=m["unreadable"])}
    if not m:
        return {"known": False, "level": "unknown", "why": msg("这家 AI 不报对话长度。")}
    if m.get("now") is None:
        return {"known": False, "level": "unknown", "why": msg("这个对话还没有回答，长度还读不出来。")}
    full = m.get("full") or m.get("seen_full")
    n = len(m.get("compactions") or [])
    days = ((now or time.time()) - m["started"]) / 86400 if m.get("started") else 0
    if n >= COMPACTIONS or days >= DAYS:
        level = "switch"
        why = (msg("已压缩 {n} 次：最早的内容只剩摘要的摘要。手上这件告一段落时，建议你换新对话。", n=n) if n >= COMPACTIONS
               else msg("已经开了 {d} 天。手上这件告一段落时，建议你换新对话。", d=int(days)))
    elif n:
        level, why = "fine", msg("压缩过 {n} 次，还行。压缩到 {m} 次建议换。", n=n, m=COMPACTIONS)
    else:
        level, why = "ok", msg("还没压缩过，正常。")
    return {"known": True, "now": m["now"], "full": full, "share": min(1, m["now"] / full) if full else None,
            "compactions": n, "last": (m["compactions"][-1][0] if n else None), "days": round(days, 1),
            "level": level, "why": why}


def wan(tokens):
    """Tokens in 万 (ten thousands), as he reads them: 242737 → 24."""
    return round(tokens / 10000)


def card_line(j, word):
    """The status card's line for this chat (word: the card's translator)."""
    if not j["known"]:
        return word("这个对话的长度：{why}", why=word(j["why"]["key"], **j["why"]["vars"]))
    size = (word("装了 {now} 万 / 约 {full} 万就满（{p}%）", now=wan(j["now"]), full=wan(j["full"]), p=round(100 * j["share"]))
            if j["share"] is not None else word("装了 {now} 万", now=wan(j["now"])))
    age = word("开了 {d} 天", d=int(j["days"])) if j["days"] >= 1 else word("开了 {h} 小时", h=int(j["days"] * 24))
    return word("这个对话的长度：{size} · 已压缩 {n} 次 · {age} · {why}", size=size, n=j["compactions"], age=age,
                why=word(j["why"]["key"], **j["why"]["vars"]))
