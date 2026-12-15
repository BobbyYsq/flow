"""What paid runs used, per day and entry (~/.flow3/usage/paid.json), toward his daily limit and the board's
「大约够几句」. Part of module ai-usage."""
import time

import ais  # scripts folder, beside it

USAGE = ais.HOME / "usage" / "paid.json"


def today():
    return time.strftime("%Y-%m-%d")


def used_today(eid):
    return int((ais.jload(USAGE, {}).get(today()) or {}).get(eid, 0))


USAGE_DAYS = 7  # days of use kept: today's counts toward the limit, all of them toward 「大约够几句」


def usage_days():
    """The usage file's days still kept (the last USAGE_DAYS), {date: {entry id: tokens, "#turns": {...}}}."""
    oldest = time.strftime("%Y-%m-%d", time.localtime(time.time() - USAGE_DAYS * 86400))
    return {d: v for d, v in ais.jload(USAGE, {}).items() if d > oldest and isinstance(v, dict)}


def add_usage(eid, tokens, turn_tokens=None):
    """Count what a paid run used (tokens), per day; days older than USAGE_DAYS are dropped. turn_tokens: one of his
    turns on the board ended (one sentence of his and the AI's whole answer) having used this many, toward the average
    turn (turns_estimate). Read, add and write under one lock, so two runs ending together both count (his daily limit
    relies on it)."""
    turn = turn_tokens is not None
    if not tokens and not turn:
        return
    USAGE.parent.mkdir(parents=True, exist_ok=True)
    with ais.locked(USAGE.with_name(USAGE.name + ".lock")):
        u = usage_days()
        day = dict(u.get(today()) or {})
        day[eid] = int(day.get(eid, 0)) + int(tokens)
        if turn:  # "#turns" is not an entry id (ids are [a-z0-9-]): {id: [turns, their tokens]}
            t = dict(day.get("#turns") or {})
            n, k = (t.get(eid) or [0, 0])[:2]
            t[eid] = [int(n) + 1, int(k) + int(turn_tokens)]
            day["#turns"] = t
        u[today()] = day
        ais.jsave_private(USAGE, u)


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
