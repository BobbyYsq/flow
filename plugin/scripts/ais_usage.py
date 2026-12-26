"""What paid runs used, per day and entry (~/.flow3/usage/paid.json), toward his daily limit and the board's
「大约够几句」. Part of module ai-usage."""
import time

import ais  # scripts folder, beside it
import flowhome
import store
from msg import msg

USAGE = flowhome.USAGE / "paid.json"


def today():
    return time.strftime("%Y-%m-%d")


def used_today(eid):
    return int((store.load(USAGE, {}).get(today()) or {}).get(eid, 0))


USAGE_DAYS = 7  # days of use kept: today's counts toward the limit, all of them toward 「大约够几句」


def usage_days(kept=None):
    """The usage file's days still kept (the last USAGE_DAYS; kept: what it holds, when read already), {date: {entry id: tokens, "#turns": {...}}}."""
    oldest = time.strftime("%Y-%m-%d", time.localtime(time.time() - USAGE_DAYS * 86400))
    return {d: v for d, v in (store.load(USAGE, {}) if kept is None else kept).items() if d > oldest and isinstance(v, dict)}


def add_usage(eid, tokens, turn_tokens=None):
    """Count what a paid run used (tokens), per day; days older than USAGE_DAYS are dropped. turn_tokens: one of his
    turns on the board ended (one sentence of his and the AI's whole answer) having used this many, toward the average
    turn (turns_estimate). Read, add and write under one lock, so two runs ending together both count (his daily limit
    relies on it)."""
    turn = turn_tokens is not None
    if not tokens and not turn:
        return

    def count(kept):
        u = usage_days(kept)
        day = dict(u.get(today()) or {})
        day[eid] = int(day.get(eid, 0)) + int(tokens)
        if turn:  # "#turns" is not an entry id (ids are [a-z0-9-]): {id: [turns, their tokens]}
            t = dict(day.get("#turns") or {})
            n, k = (t.get(eid) or [0, 0])[:2]
            t[eid] = [int(n) + 1, int(k) + int(turn_tokens)]
            day["#turns"] = t
        u[today()] = day
        return u
    store.change(USAGE, count, {})


def left_over(tool, sid, before, used, since):
    """What a run on a paid key used beyond what its output said (used), when it ended without saying it (stopped, failed,
    cut off): from the program's own record of the chat, which held `before` when the run began; nothing when it ended before it had a chat. None: it cannot be told,
    which the caller says to him (UNCOUNTED), never counts as nothing."""
    try:
        return max(0, tool.spent(sid or "", since) - before - used)
    except NotImplementedError:
        return None


LOOK = 2  # seconds between two looks into the record of a run at work


def to_count(tool, sid, before, said, used, since):
    """What a run at work on a paid key has used and nobody counted yet, asked every LOOK seconds and at each word of it:
    said, what its output told so far; one that told nothing yet (codex exec, only at its end) has it in its own record."""
    return max(0, said - used if said else left_over(tool, sid, before, used, since) or 0)


def before(tool, sid, since):
    """What the chat a run goes on with held already (left_over); 0 for a new one or a tool that cannot say."""
    try:
        return tool.spent(sid, since) if sid else 0
    except NotImplementedError:
        return 0


def uncounted(name):
    """Said wherever a run that costs money by use ended and nobody can tell what it used."""
    return msg("{name} 这一次用了多少，数不出来，所以没有算进你的每天上限。到它的网站上看一下实际花了多少；一直这样，就先换一个 AI。", name=name)


def turns_estimate(eid):
    """About how many of his turns a day the entry's daily limit covers, at the average turn of the days kept on this
    computer (mechanical); None before any turn was counted or without a limit."""
    e = next((r for r in ais.paid() if r["id"] == eid), None)
    cap = int((e or {}).get("daily_tokens") or 0)
    n = k = 0
    for day in usage_days().values():
        t = (day.get("#turns") or {}).get(eid)
        if isinstance(t, list) and len(t) >= 2:
            n, k = n + int(t[0]), k + int(t[1])
    return int(cap * n / k) if cap and n and k else None
