"""How the project's development goes in the long run (module long-run): the six things that matter most, each made of a few vital signs
(module vitals counts them; nothing is counted here), with a tag and a sentence that are always the same words for the same case. And for
every other vital sign, whether it is as it usually is. Better or worse is said only of the six, whose good direction is plain; never one
mark for the whole. Too few to tell: said."""
import statistics
import time
from math import comb

import vitals
import vitals_list
import vitals_samples
from msg import msg
from vitals_book import RECENT, day, last_days

ENOUGH = 5       # on each side, before the newest are held against those before them
NEWEST = 10      # the newest tasks that are held against the ones before
CHANCE = 0.1     # a difference that comes about by chance more often than this proves nothing
APART = 0.1      # shares further apart than this are not "as before", proven or not
LONGER = 1.25    # the same for two times, one through the other
STILL = 14       # days without a change after which nothing moves any more
GOOD, BAD, SAME, FEW = "good", "bad", "same", "few"


def usual(days, today, gap):
    """How yesterday stands to the four weeks before it: {"tag": high | low | as, "low", "high", "day", "at"}. None: yesterday has no number,
    or fewer than ten of those days have. The usual range: from the 10th to the 90th of a hundred. gap: vitals_list.gap."""
    known, had = {}, None
    noon = time.mktime((*time.strptime(today, "%Y-%m-%d")[:3], 12, 0, 0, 0, 0, -1))
    start = min(days, default=today)
    for d in (day(noon - 86400 * n) for n in range(RECENT + 1, 0, -1)):
        if gap == "same" and had is None:
            had = next((days[x] for x in sorted(days, reverse=True) if x < d), None)
        n = days.get(d, had if gap == "same" else 0 if gap == "zero" and d >= start else None)
        if isinstance(n, (int, float)):
            known[d] = had = n
    yesterday = day(noon - 86400)
    before = sorted(n for d, n in known.items() if d != yesterday)
    if yesterday not in known or len(before) < 2 * ENOUGH:
        return None
    n, cut = known[yesterday], statistics.quantiles(before, n=10, method="inclusive")
    return {"tag": "high" if n > cut[-1] else "low" if n < cut[0] else "as", "low": cut[0], "high": cut[-1], "day": yesterday, "at": n}


def by_chance(a, n, b, m):
    """How likely a or more of these n, when a + b of all n + m are spread by chance (Fisher's exact test, one side)."""
    return sum(comb(a + b, k) * comb(n + m - a - b, n - k) for k in range(a, min(n, a + b) + 1)) / comb(n + m, n)


def slower(new, old):
    """How likely the new ones are this much larger by chance alone (Mann and Whitney's test, one side)."""
    n, m = len(new), len(old)
    u = sum((x > y) + (x == y) / 2 for x in new for y in old)
    return 1 - statistics.NormalDist(n * m / 2, (n * m * (n + m + 1) / 12) ** 0.5).cdf(u - 0.5)


def split(tasks, when):
    """(the newest NEWEST, those before them) of these tasks, by the day they were handed over."""
    row = sorted((t for t in tasks if t in when), key=when.get)
    return row[-NEWEST:], row[:-NEWEST]


def _maybe():
    return msg("差得有点多，但件数还少，也可能是碰巧。再做几件才看得准。")


def _row(i, name, asks, value, unit, tone, tag, say, more, of=(), notes=()):
    return {"id": i, "name": name, "asks": asks, "value": value, "unit": unit, "tone": tone, "tag": tag, "say": say, "more": list(more), "of": list(of), "notes": list(notes)}


def moving(k):
    now, finished = k["now"], k["days"].get("t_done", {})
    week = now.get("t_week", 0)
    if not now.get("last"):
        tone, tag, say = FEW, msg("还没有记录"), msg("还没有存过档。")
    elif time.time() - now["last"] > STILL * 86400:
        tone, tag, say = BAD, msg("停住了"), msg("超过 {n} 天没有改动。", n=STILL)
    else:
        weeks = [sum(finished.get(d, 0) for d in last_days(28)[a:a + 7]) for a in (0, 7, 14)]
        weeks = weeks[next((n for n, x in enumerate(weeks) if x), 3):]  # not the weeks before the first task was finished
        usually = sum(weeks) / len(weeks) if weeks else 0
        if sum(weeks) < ENOUGH:
            tone, tag, say = SAME, msg("在往前走"), msg("最近 7 天做完 {n} 件。以前的还太少，比不出快慢。", n=week)
        else:
            tone, tag = (GOOD, msg("比平时快")) if week > usually * 1.5 else (SAME, msg("比平时慢")) if week < usually / 1.5 else (SAME, msg("平时水平"))
            say = msg("最近 7 天做完 {n} 件，之前平均每周 {k} 件。", n=week, k=round(usually, 1))
    return _row("moving", msg("还在往前走吗"), msg("项目是活的，还是停了"), week, "n", tone, tag, say, ("t_week", "last", "active", "saves_week"), k["of"].get("t_week", ()))


def share(i, name, asks, hit, all_, when, more, say, none):
    """A row told by how many of the tasks something happened to: the newest against those before."""
    new, old = split(all_, when)
    a, b = len(hit & set(new)), len(hit & set(old))
    if len(new) < ENOUGH:
        return _row(i, name, asks, None, "pct", FEW, msg("还太少"), none(len(new)), more, sorted(hit))
    notes, apart = [], a / len(new) - b / len(old) if old else 0
    if len(old) < ENOUGH:
        tone, tag = SAME, msg("还比不出")
    elif by_chance(a, len(new), b, len(old)) < CHANCE:
        tone, tag = BAD, msg("变差")
    elif by_chance(len(new) - a, len(new), len(old) - b, len(old)) < CHANCE:
        tone, tag = GOOD, msg("变好")
    elif abs(apart) > APART:
        tone, tag, notes = SAME, msg("看着多了，还说不准") if apart > 0 else msg("看着少了，还说不准"), [_maybe()]
    else:
        tone, tag = SAME, msg("和以前差不多")
    return _row(i, name, asks, a / len(new), "pct", tone, tag, say(len(new), a, len(old), b), more, sorted(hit), notes)


def right(k):
    of, when = k["of"], k["each"].get("handed", {})
    unjudged = set(of.get("redo_unjudged", ()))
    r = share("right", msg("做得对吗"), msg("AI 说做好了，是不是真的好"), set(of.get("redo_bad", ())), set(when) - unjudged, when, ("redo_bad", "redo_aim", "redo_wish", "once", "self_fixed", "back_most"),
              lambda n, a, m, b: msg("最近交回的 {n} 件里，{a} 件做坏了要重做；再往前的 {m} 件里是 {b} 件。", n=n, a=a, m=m, b=b) if m >= ENOUGH else msg("最近交回的 {n} 件里，{a} 件做坏了要重做。", n=n, a=a),
              lambda n: msg("交回过、又判得清的才 {n} 件，要 {m} 件才看得出。", n=n, m=ENOUGH))
    if unjudged:
        r["notes"].append(msg("还有 {n} 件退回过，没人判过是哪种，没算进来。", n=len(unjudged)))
    return r


def speed(k):
    took, when = k["each"].get("build_time", {}), k["each"].get("handed", {})
    new, old = split(took, when)
    row = lambda *x: _row("speed", msg("越做越慢吗"), msg("结构变乱时，同样的事会越做越久"), *x, ("build_time", "plan_time", "yes_time", "accept_time", "steps_each", "mods_each"), new)  # noqa: E731
    if len(new) < ENOUGH:
        return row(None, "secs", FEW, msg("还太少"), msg("数得出用时的才 {n} 件，要 {m} 件才看得出。", n=len(new), m=ENOUGH))
    a, b = [took[t] for t in new], [took[t] for t in old]
    times = statistics.median(a) / (statistics.median(b) or 1) if b else 1
    notes = []
    if len(old) < ENOUGH:
        tone, tag = SAME, msg("还比不出")
    elif slower(a, b) < CHANCE:
        tone, tag = BAD, msg("变慢了")
    elif slower(b, a) < CHANCE:
        tone, tag = GOOD, msg("变快了")
    elif not 1 / LONGER <= times <= LONGER:
        tone, tag, notes = SAME, msg("看着慢了，还说不准") if times > 1 else msg("看着快了，还说不准"), [_maybe()]
    else:
        tone, tag = SAME, msg("和以前差不多")
    r = row(statistics.median(a), "secs", tone, tag, msg("从开工到交回，最近 {n} 件的中间那一件用了这么久。睡觉、排队也算在里面，任务大小也没分开。", n=len(new)))
    return {**r, "notes": notes, "each": {t: took[t] for t in new}, "was": statistics.median(b) if len(old) >= ENOUGH else None}


def safe(k):
    of, when = k["of"], k["each"].get("handed", {})
    broke = set(of.get("broke_old", ()))
    return share("safe", msg("会弄坏旧的吗"), msg("敢不敢放心让 AI 接着改"), broke, broke | set(of.get("broke_no", ())), when, ("broke_old", "broke_unknown", "h_red", "f_open", "undone"),
                 lambda n, a, m, b: msg("最近查过的 {n} 件里，{a} 件途中弄坏过旧功能；再往前的 {m} 件里是 {b} 件。", n=n, a=a, m=m, b=b) if m >= ENOUGH else msg("最近查过的 {n} 件里，{a} 件途中弄坏过旧功能。", n=n, a=a),
                 lambda n: msg("查过的才 {n} 件，要 {m} 件才看得出。", n=n, m=ENOUGH))


def clearing(k):
    now, near = k["now"], last_days(RECENT)
    open_ = now.get("f_open")
    found, fixed = (sum(k["days"].get(i, {}).get(d, 0) for d in near) for i in ("f_all", "f_fixed"))
    if open_ is None or not now.get("f_all"):
        open_ = None  # nobody looked: not the same as none
        tone, tag, say = FEW, msg("还没有记录"), msg("还没有哪处毛病被人照步骤做出来过。没查过，不等于没有。")
    else:
        tone, tag = (GOOD, msg("都清掉了")) if not open_ else (BAD, msg("越积越多")) if found > fixed else (GOOD, msg("越来越少")) if fixed > found else (SAME, msg("差不多"))
        say = msg("最近 28 天证实了 {a} 处，修好 {b} 处，还剩 {c} 处没修。", a=found, b=fixed, c=open_)
    return _row("clearing", msg("毛病清得掉吗"), msg("毛病是越积越多，还是越来越少"), open_, "n", tone, tag, say, ("f_open", "f_all", "f_fixed", "f_unsure", "f_time", "f_left"))


def tiring(k):
    said, done = k["days"].get("said", {}), k["days"].get("t_done", {})
    half = last_days(RECENT)
    (sa, da), (sb, db) = ((sum(said.get(d, 0) for d in x), sum(done.get(d, 0) for d in x)) for x in (half[14:], half[:14]))
    row = lambda *x: _row("tiring", msg("你累不累"), msg("是你在管 AI，还是 AI 在拖着你"), *x, ("said_task", "said_day", "wait_you", "wait_ai", "midway", "compactions"))  # noqa: E731
    if da < ENOUGH or not sa:
        return row(None, "n", FEW, msg("还太少"), msg("最近 14 天收下 {n} 件，要 {m} 件才看得出。", n=da, m=ENOUGH))
    a = sa / da
    if db < ENOUGH or not sb:
        return row(a, "n", SAME, msg("还比不出"), msg("最近 14 天，做完一件你平均说这么多句。"))
    b = sb / db
    tone, tag = (BAD, msg("更累了")) if a > b * 1.25 else (GOOD, msg("更省心了")) if a < b / 1.25 else (SAME, msg("和以前差不多"))
    return row(a, "n", tone, tag, msg("最近 14 天，做完一件你平均说这么多句；再往前 14 天是 {k} 句。", k=round(b, 1)))


def whole(value, days):
    """[the first day, the last]: when the number is all its days together. None: it is something else (a middle one, how it is now)."""
    n = [x for x in days.values() if isinstance(x, (int, float))]
    return [min(days), max(days)] if len(n) > 1 and isinstance(value, (int, float)) and abs(sum(n) - value) < 1 else None


def shown(pid, seen=0):
    """What the page asks for while he has it open: {watched, at}, and all the rest when something was counted since what it has (seen)."""
    kept, there = vitals.looked_at(pid)
    out = {"watched": there, "at": (kept or {}).get("t")}
    return {**out, **page(kept)} if kept and kept["t"] != seen else out


def page(kept):
    """The page's whole data from what the last counting kept (vitals.count): {at, untold, key: the six, groups: every vital sign}."""
    k = {**{x: kept.get(x) or {} for x in ("now", "days", "of", "each")}}
    today = day(time.time())
    groups = [{"id": g, "name": name, "rows": [
        {"id": i, "name": called, "unit": unit, "source": source, "sure": sure, "says": says, "value": k["now"].get(i), "days": k["days"].get(i), "of": k["of"].get(i),
         "each": k["each"].get(i), "over": whole(k["now"].get(i), k["days"].get(i) or {}) if i not in vitals_samples.WATCHED else None, "gap": vitals_list.gap(i, unit, vitals_samples.WATCHED),
         "usual": usual(k["days"].get(i) or {}, today, vitals_list.gap(i, unit, vitals_samples.WATCHED)) if i not in vitals_samples.QUOTA else None} for i, called, unit, source, sure, says in rows]}
        for g, name, rows in vitals_list.GROUPS]
    return {"at": kept.get("t"), "cannot": bool(kept.get("cannot")), "untold": kept.get("untold") or [], "key": [f(k) for f in (moving, right, speed, safe, clearing, tiring)], "groups": groups}
