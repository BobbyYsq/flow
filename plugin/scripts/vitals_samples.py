"""What is only true now and written nowhere: quota, how full the chat is, how long the board takes, what the disk has left (module vitals).
Looked at every few minutes and noted when it changed, so that how it went can be told later: ~/.flow3/vitals/<id>/samples.json,
{"since": the first look, "rows": [{t, id: its new value}]}, the oldest first."""
import time

import store
import vitals_records
from vitals_book import day

QUOTA = ("q_five", "q_week")
PAID = "paid_days"  # {day: tokens}: flow itself keeps these for a week only
WATCHED = (*QUOTA, "full", "f_open", "f_left", "lessons", "d_all", "c_files", "c_share", "files", "lines", "biggest", "oversize", "modules", "classes", "lines_each",
           "h_red", "h_orange", "h_green", "h_grey", "h_extra", "h_cycles", "h_dups", "h_homeless", "b_behind", "docs_out", "docs_old", "cards_old", "notes_long", "rules_long",
           "p_open", "p_errors", "p_stuck", "p_size", "p_flow", "p_free")
WHOLE = 2  # days whose every look is kept; of older ones each day's last value, and every change of the quota
STEP = {"p_size": 1e7, "p_flow": 1e7, "p_free": 1e8, "full": 0.01, "notes_long": 100}  # less than this is no change


def _file(pid):
    return vitals_records.place(pid) / "samples.json"


def read(pid):
    return {"since": None, "rows": [], **store.load(_file(pid), {})}


def _same(i, a, b):
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return abs(a - b) < STEP[i] if i in STEP else a == b
    return a == b


def thin(rows, now):
    """Of days gone by only each day's last value of everything, and every change of the quota (what a day used is told from them)."""
    old, out, last = day(now - WHOLE * 86400), [], set()
    for r in reversed(rows):
        d = day(r["t"])
        if d < old:
            r = {"t": r["t"], **{i: v for i, v in r.items() if i != "t" and (i in QUOTA or (d, i) not in last)}}
            last |= {(d, i) for i in r}
        if len(r) > 1:
            out.append(r)
    return out[::-1]


def note(pid, values):
    """Keep those of WATCHED, and PAID, that are not as they were noted last."""
    now = int(time.time())

    def add(kept):
        rows, was = kept.get("rows") or [], {}
        for r in rows:
            was.update(r)
        new = {i: values[i] for i in (*WATCHED, PAID) if i in values and not (i in was and _same(i, was[i], values[i]))}
        if not new and kept:
            return None
        return {"since": kept.get("since") or now, "rows": thin([*rows, {"t": now, **new}], now)}
    store.change(_file(pid), add, {}, indent=None)


def by_day(rows):
    """{id: {day: that day's last value}}; of the quota the highest of the day, by the AI's name."""
    out = {}
    for r in rows:
        d = day(r["t"])
        for i, v in r.items():
            if i in QUOTA:
                top = dict(out.setdefault(i, {}).get(d) or [])
                out[i][d] = [[name, max(n, top.get(name, 0))] for name, n in v]
            elif i not in ("t", PAID):
                out.setdefault(i, {})[d] = v
    return out


def spent(rows):
    """{day: how much of the weekly quota went}, 1 = a whole week of one AI. Less than the time before: the week began anew."""
    out, was = {}, {}
    for r in rows:
        for name, n in r.get("q_week") or ():
            if name in was:
                d = day(r["t"])
                out[d] = out.get(d, 0) + (n - was[name] if n >= was[name] else n) / 100
            was[name] = n
    return out


def hits(rows, stops):
    """How often a quota came to its line, {day: times}. stops: {the AI's name: its line in percent}."""
    out, over = {}, set()
    for r in rows:
        for i in QUOTA:
            for name, n in r.get(i) or ():
                if n < stops.get(name, 101):
                    over.discard((i, name))
                elif (i, name) not in over:
                    over.add((i, name))
                    out[day(r["t"])] = out.get(day(r["t"]), 0) + 1
    return out
