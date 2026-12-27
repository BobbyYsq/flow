"""The first sentence of a project's health, worked out here alone: the health page, the overview, the status card and skill
status all show this one. Facts, no promise: how many faults somebody really brought about are not repaired yet, or repaired and
not yet seen gone by another AI (health_cards.faults), how many modules hold something that can wait (orange, counted by the ruler: health_board gives the number), and how many of the last tasks a checker was asked about broke something that worked before (a
task's `broke:`, written by health_look from the report of its check). It never says "safe to go on": tried on 2026-12-24, a
project known to be messy broke no more often than flow did (0 of 14, 5 of 42), so the count cannot tell the two apart.
Reads files only: the status card needs it every turn. Module health-board."""
import flowfiles
from health_cards import CLASS, REPAIRED, all_cards, faults, proven, reports
from msg import msg

LAST, ENOUGH = 10, 3  # so many tasks are looked back at; under so many nothing is said of them
REPAIRS = "health"  # a task whose header says `repairs: health` is the one repair task, until it is handed back


def unlooked(root):
    """Whether most modules were never looked at by an AI that did not build them: then "nothing proven" says nothing."""
    mods = {i for i in all_cards(root) if not i.startswith(CLASS)}
    seen = {i for r in reports(root) if r["whole"] for i, says in r["says"].items() if says[0] != "unsure"}
    return len(mods - seen) * 2 > len(mods) or not mods


def verdict(root, hazards=None):
    """hazards: how many modules are orange as last measured (health_board.first), None: not known, and then not said.
    {"stands": how the whole project stands, by its red faults alone (red, ok; unknown: most of it never looked at): the page's one big word and its colour, "say": msg, "line": [msg] (all of it, in the order it is said: say, waits: what is repaired and not confirmed, noted: the hazards, record, unsure), "waits", "noted", "todo": how many are still to be repaired, "record": msg, "unsure": msg or None (what could not be counted: never left out in silence), "faults": [...], "repair": {id, title, state} or None, "seen": n, "broke": n, "tasks": [ids that broke something]}."""
    tasks, (red, unread) = flowfiles.tasks(root), faults(root)
    bad = [{"id": i, **p} for i, ps in red.items() for p in ps]
    lost = len(unread) + len(proven(root)[1])
    unsure = msg("另有 {n} 处读不出或对不上，没算进去：看健康页", n=lost) if lost else None
    repair = next(({k: t[k] for k in ("id", "title", "state")} for t in tasks if t["open"] and t["repairs"] == REPAIRS and t["state"] != "awaiting-acceptance"), None)  # handed back: what is still open is not in it
    mended = [p for p in bad if p["state"] == REPAIRED]
    todo = len(bad) - len(mended)
    unknown = not bad and unlooked(root)
    if not bad:
        say = msg("多半还没查过，说不准") if unknown else msg("没有发现影响开发的问题")
    elif not todo:
        say = msg("{n} 处严重毛病修好了，等没参与的 AI 确认", n=len(mended))
    elif not repair:
        say = msg("有 {n} 处要先修，修复任务还没写", n=todo)
    elif repair["state"] == "awaiting-approval":
        say = msg("有 {n} 处要先修，修复任务已写好，等你看", n=todo)
    elif repair["state"] == "planning":
        say = msg("有 {n} 处要先修，修复任务正在写", n=todo)
    else:
        say = msg("有 {n} 处要先修，修复任务已经批了", n=todo)
    told = sorted((t for t in tasks if t["broke"] in ("yes", "no")), key=lambda t: t["updated"], reverse=True)[:LAST]
    broke = [t["id"] for t in told if t["broke"] == "yes"]
    record = msg("最近查过的 {n} 件任务，{k} 件弄坏过旧功能", n=len(told), k=len(broke)) if len(told) >= ENOUGH else \
        msg("弄坏旧功能的记录还不够：有 {n} 件，满 {m} 件才写", n=len(told), m=ENOUGH)
    waits = msg("另有 {n} 处修好了，等没参与的 AI 确认", n=len(mended)) if todo and mended else None
    noted = msg("{n} 个模块有不急着修的地方，不用清零", n=hazards) if hazards else None
    return {"stands": "red" if bad else "unknown" if unknown else "ok", "say": say, "line": [x for x in (say, waits, noted, record, unsure) if x], "waits": waits, "noted": noted, "todo": todo, "record": record, "unsure": unsure, "unread": unread, "faults": bad, "repair": repair, "seen": len(told), "broke": len(broke), "tasks": broke}
