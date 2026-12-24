"""The first sentence of a project's health, worked out here alone: the health page, the overview, the status card and skill
status all show this one. Two facts, no promise: how many faults somebody really brought about are not repaired yet
(health_cards.proven, cards marked broken), and how many of the last tasks a checker was asked about broke something that worked before (a
task's `broke:`, written by health_look from the checker's answer). It never says "safe to go on": tried on 2026-12-24, a
project known to be messy broke no more often than flow did (0 of 14, 5 of 42), so the count cannot tell the two apart.
Reads files only: the status card needs it every turn. Module health-board."""
import flowfiles
from health_cards import CLASS, all_cards, faults, proven, reports
from msg import msg

LAST, ENOUGH = 10, 3  # so many tasks are looked back at; under so many nothing is said of them
REPAIRS = "health"  # a task whose header says `repairs: health` is the one repair task, until it is handed back


def unlooked(root):
    """Whether most modules were never looked at by an AI that did not build them: then "nothing proven" says nothing."""
    mods = {i for i in all_cards(root) if not i.startswith(CLASS)}
    seen = {i for r in reports(root) if r["whole"] for i, says in r["says"].items() if says[0] != "unsure"}
    return len(mods - seen) * 2 > len(mods) or not mods


def verdict(root):
    """{"say": msg, "record": msg, "unsure": msg or None (what could not be counted: never left out in silence), "faults": [...], "repair": {id, title, state} or None, "seen": n, "broke": n, "tasks": [ids that broke something]}."""
    tasks, (red, unread) = flowfiles.tasks(root), faults(root)
    bad = [{"id": i, **p} for i, ps in red.items() for p in ps]
    lost = len(unread) + len(proven(root)[1])
    unsure = msg("另有 {n} 处读不出或对不上，没算进去：看健康页", n=lost) if lost else None
    repair = next(({k: t[k] for k in ("id", "title", "state")} for t in tasks if t["open"] and t["repairs"] == REPAIRS and t["state"] != "awaiting-acceptance"), None)  # handed back: what is still open is not in it
    if not bad:
        say = msg("多半还没查过，说不准有没有严重问题") if unlooked(root) else msg("没有已经证实的严重问题")
    elif not repair:
        say = msg("先修这 {n} 处，修复任务还没写", n=len(bad))
    elif repair["state"] == "awaiting-approval":
        say = msg("先修这 {n} 处，修复任务已写好，等你看", n=len(bad))
    elif repair["state"] == "planning":
        say = msg("先修这 {n} 处，修复任务正在写", n=len(bad))
    else:
        say = msg("先修这 {n} 处，修复任务已经批了", n=len(bad))
    told = sorted((t for t in tasks if t["broke"] in ("yes", "no")), key=lambda t: t["updated"], reverse=True)[:LAST]
    broke = [t["id"] for t in told if t["broke"] == "yes"]
    record = msg("最近 {n} 件任务，{k} 件弄坏过旧功能", n=len(told), k=len(broke)) if len(told) >= ENOUGH else \
        msg("弄坏旧功能的记录还不够：有 {n} 件，满 {m} 件才写", n=len(told), m=ENOUGH)
    return {"say": say, "record": record, "unsure": unsure, "unread": unread, "faults": bad, "repair": repair, "seen": len(told), "broke": len(broke), "tasks": broke}
