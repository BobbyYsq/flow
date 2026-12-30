"""The vital signs told by the saves (git), the task files and flow's records: pace, tasks, done right, faults, checks, versions
(module vitals). Counted, never judged: what kind of rework one was, an AI wrote into the task's header."""
import re
import time
from pathlib import Path

import flowfiles
import health_cards
import health_folders
import taskwork
import words
from health_code import CHECKS
from vitals_book import DAY, RECENT, day, last_days, middle, most

FAILED = re.compile(r"\W*FAIL\b")
MENDS = re.compile(r"\bfix(es|ed)?\b|\brepair|\bbug|修", re.I)  # not shown to him: how a save's note speaks of mending
UNDOES = re.compile(r"(\w+: *)?(revert\b|undo\b|撤|退回)", re.I)  # not shown to him: the same, of undoing
OF_TASK = re.compile(r"([a-z0-9][a-z0-9-]*)(?: [\d.,-]+)?:")
AGAIN = ("planning", "awaiting-approval", "queued", "in-progress", "stuck", "paused")  # states after a hand-over that say: back to work


def saves(root):
    """Every save of the project, the oldest first: [{t, note, files: [(how it changed: A, M, D…, lines added, removed, path)]}]."""
    out, how = [], {}
    for line in taskwork.git(root, "log", "--exclude=refs/stash", "--all", "--no-merges", "--raw", "--numstat", "--no-renames", "--format=@%ct %s").split("\n"):
        if line.startswith("@"):
            t, _, note = line[1:].partition(" ")
            how = {}
            out.append({"t": int(t), "note": note, "files": []})
        elif line.startswith(":"):
            head, _, path = line.partition("\t")
            how[path] = head[-1]
        elif line.count("\t") >= 2:
            more, less, path = line.split("\t", 2)
            out[-1]["files"].append((how.get(path, "M"), int(more) if more.isdigit() else 0, int(less) if less.isdigit() else 0, path))
    return sorted(out, key=lambda s: s["t"])


def told(root, *paths, rx):
    """The lines matching rx that saves added to these files, the oldest first: [(seconds, file, line)]."""
    out, t, f = [], 0, ""
    for line in taskwork.git(root, "log", "--exclude=refs/stash", "--all", "--no-merges", "--reverse", "-p", "-U0", "--format=@@@%ct", "--", *paths).split("\n"):
        if line.startswith("@@@") and line[3:].isdigit():
            t = int(line[3:])
        elif line.startswith("+++ b/"):
            f = line[6:].rstrip("\t")
        elif line.startswith("+") and rx.match(line[1:]):
            out.append((t, f, line[1:].strip()))
    return out


def pace(book, all_saves):
    if not all_saves:
        return
    by_day, hours, weekdays = {}, {}, {}
    for s in all_saves:
        at = time.localtime(s["t"])
        by_day[day(s["t"])] = by_day.get(day(s["t"]), 0) + 1
        hours[at.tm_hour] = hours.get(at.tm_hour, 0) + 1
        weekdays[at.tm_wday] = weekdays.get(at.tm_wday, 0) + 1
    noon = [time.mktime((*time.strptime(d, "%Y-%m-%d")[:3], 12, 0, 0, 0, 0, -1)) for d in sorted(by_day)]
    apart = [round((b - a) / DAY) for a, b in zip(noon, noon[1:])]
    run = best = 1
    for n in apart:
        run = run + 1 if n == 1 else 1
        best = max(best, run)
    book.put("start", min(by_day))
    book.put("age", round((time.time() - noon[0]) / DAY) + 1)
    book.put("active", len(by_day))
    book.put("streak", best)
    book.put("gap", max([n - 1 for n in apart], default=0))
    book.put("last", all_saves[-1]["t"])
    near = [by_day[d] for d in last_days(RECENT) if d in by_day]
    book.put("saves_day", sum(near) / len(near) if near else None, by_day)
    book.put("saves_week", sum(by_day.get(d, 0) for d in last_days(7)), by_day)
    book.put("busy_hour", max(hours, key=hours.get))
    book.put("busy_day", max(weekdays, key=weekdays.get))


def lives(root, tasks):
    """What each task went through, told by the saves of its file and by the file now: {task: [(seconds, state)]}."""
    out = {t["id"]: [] for t in tasks}
    for t, f, line in told(root, "flow/tasks/*.md", rx=re.compile(r"state: [\w-]+ *$")):
        i = Path(f).stem
        if i in out and (not out[i] or out[i][-1][1] != line[7:]):
            out[i].append((t, line[7:]))
    for t in tasks:
        if not out[t["id"]] or out[t["id"]][-1][1] != t["state"]:
            out[t["id"]].append((int(t["mtime"]), t["state"]))
    return out


def returns(life):
    """How often a task went back to work after it was handed over."""
    n, handed = 0, False
    for _, state in life:
        n += handed and state in AGAIN
        handed = state == "awaiting-acceptance" or handed and state not in AGAIN
    return n


def tasks_of(book, root, tasks, life):
    first = lambda i, *states: next((t for t, s in life[i] if s in states), None)  # noqa: E731
    in_state = lambda *states: [t["id"] for t in tasks if t["state"] in states]  # noqa: E731
    ended = {t["id"]: life[t["id"]][-1][0] for t in tasks if t["state"] == "done"}
    done = list(ended)
    book.tasks("t_all", [t["id"] for t in tasks], {i: x[0][0] for i, x in life.items()})
    book.tasks("t_done", done, ended)
    book.tasks("t_stopped", in_state("stopped"), {i: x[-1][0] for i, x in life.items()})
    for i, states in {"t_doing": ("in-progress", "stuck", "paused"), "t_queue": ("queued",), "t_look": ("awaiting-approval",), "t_try": ("awaiting-acceptance",)}.items():
        book.tasks(i, in_state(*states))
    week = [i for i, t in ended.items() if day(t) in last_days(7)]
    book.put("t_week", len(week), book.days.get("t_done"), week)

    def took(name, start, end):
        spans, days = {}, {}
        for i in life:
            a, b = first(i, *start), first(i, *end)
            if a and b and b > a:
                spans[i] = b - a
                days.setdefault(day(b), []).append(b - a)
        book.each[name] = spans
        book.put(name, middle(spans.values()), {d: middle(x) for d, x in days.items()}, spans)
    took("plan_time", ("planning",), ("awaiting-approval",))
    took("yes_time", ("awaiting-approval",), ("queued", "in-progress"))
    took("build_time", ("in-progress",), ("awaiting-acceptance",))
    took("accept_time", ("awaiting-acceptance",), ("done",))
    steps, mods = [t["total"] for t in tasks if t.get("total")], [len(t["modules"]) for t in tasks if t["modules"]]
    book.put("steps_each", sum(steps) / len(steps) if steps else None)
    book.put("mods_each", sum(mods) / len(mods) if mods else None)

    back = {i: returns(x) for i, x in life.items()}
    book.each["handed"] = {i: t for i in life if (t := first(i, "awaiting-acceptance"))}
    book.tasks("once", [i for i in done if first(i, "awaiting-acceptance") and not back[i]], ended)
    book.put("back_most", max(back.values(), default=0), of=[i for i, n in back.items() if n and n == max(back.values())])
    shown = {i: sum(s == "awaiting-approval" for _, s in x) for i, x in life.items()}
    book.put("rewrites", sum(max(0, n - 1) for n in shown.values()), of=[i for i, n in shown.items() if n > 1])
    broke = {t["id"]: re.match(r"\w*", t["broke"].strip())[0] for t in tasks}  # an older header tells more after the word
    kinds = {t["id"]: t["redo"] for t in tasks if t["redo"]}
    unjudged = [i for i in life if back[i] and i not in kinds]
    if kinds or not unjudged:  # none judged yet, though some went back: not known, never 0
        for kind in ("bad", "aim", "wish"):
            book.tasks("redo_" + kind, [i for i, k in kinds.items() if k.get(kind)], ended)
    book.of["redo_unjudged"] = unjudged
    book.tasks("broke_old", [i for i, b in broke.items() if b == "yes"], ended)
    book.of["broke_no"] = [i for i, b in broke.items() if b == "no"]
    book.tasks("broke_unknown", [i for i in done if broke[i] not in ("yes", "no")], ended)
    who = {}
    for t in tasks:
        name = re.split(r"[/\s（(]", t["ai"].strip(), maxsplit=1)[0].lower()  # not shown to him: how a header ends the name of the AI
        if name and name != "-":
            who[name] = who.get(name, 0) + 1
    book.put("ais", most(who) or None)
    chats = {t["chat"] for t in tasks} - {"-", ""}
    book.put("handovers", len(chats) - 1 if chats else None)
    return ended


def checks(book, root, tasks, ended, all_saves):
    fails = {"check": set(), "look": set()}
    number, all_ = dict.fromkeys(fails, 0), {"check": {}, "look": {}}
    for t in tasks:
        for kind in fails:
            for f in (Path(root) / "flow" / "tasks" / f"{t['id']}.walks").glob(f"{kind}*.md"):
                if re.fullmatch(kind + r"\d*", f.stem):
                    all_[kind][t["id"]] = all_[kind].get(t["id"], 0) + 1
                    if FAILED.match(f.read_text(encoding="utf-8", errors="replace")[:80]):
                        number[kind] += 1
                        fails[kind].add(t["id"])
    for i, kind, line in (("c_code", "check", "checks"), ("c_look", "look", "looks")):  # a task from before the header had the line has only its reports
        n = {t["id"]: max(t[line], all_[kind].get(t["id"], 0)) for t in tasks}
        book.put(i, sum(n.values()), of=[t for t, k in n.items() if k])
    book.put("c_code_bad", number["check"], of=fails["check"])
    book.put("c_look_bad", number["look"], of=fails["look"])
    mended = [t["id"] for t in tasks if t["id"] in fails["check"] | fails["look"] and t["state"] in ("done", "awaiting-acceptance")]
    book.tasks("self_fixed", mended, ended)
    reports = health_cards.reports(root)
    book.put("c_health", len(reports), {r["day"]: sum(x["day"] == r["day"] for x in reports) for r in reports})
    if reports:
        since = [i for i, t in ended.items() if day(t) > reports[0]["day"]]
        book.put("c_since", len(since), of=since)
    ids, changed = {t["id"] for t in tasks}, set()
    for s in all_saves:
        m = OF_TASK.match(s["note"])
        if m and m[1] in ids and any(how in "MD" and CHECKS.search(path) for how, _, _, path in s["files"]):
            changed.add(m[1])
    book.tasks("c_changed", list(changed), ended)


def faults(book, root, all_saves):
    known = [(i, p) for i, x in health_cards.proven(root)[0].items() for p in x]
    count = lambda *states: sum(p["state"] in states for _, p in known)  # noqa: E731
    real = [(i, p) for i, p in known if p["state"] not in (health_cards.NOT_SEEN, health_cards.IF_CHANGED)]
    book.put("f_open", count(health_cards.OPEN))
    book.put("f_unsure", count(health_cards.REPAIRED))
    where = {}
    for i, _ in real:
        where[i.replace(health_cards.CLASS, "", 1)] = where.get(i.replace(health_cards.CLASS, "", 1), 0) + 1
    book.put("f_where", most(where) or None)
    began, spans, days, first, over = {}, {}, {}, {}, {}
    for t, _, line in told(root, health_folders.PROVEN, rx=re.compile("PROVEN")):
        x = [w.strip() for w in line.split("|")]
        if len(x) not in (5, 7):
            continue
        key = (x[1], x[-2])
        if x[2] != health_cards.NOT_SEEN:
            first.setdefault(key, day(t))
        if x[2] == health_cards.FIXED:
            over.setdefault(key, day(t))
        if x[2] in (health_cards.OPEN, health_cards.REPAIRED):
            began.setdefault(key, t)
        elif x[2] == health_cards.FIXED and key in began and key not in spans:
            spans[key] = t - began[key]
            days.setdefault(day(t), []).append(spans[key])
    def dated(of, days):  # by the words the list holds now: a line put into other words since has only its new day
        out = {}
        for i, p in of:
            if d := days.get((i, p["what"])):
                out[d] = out.get(d, 0) + 1
        return out
    book.put("f_all", len(real), dated(real, first))
    book.put("f_fixed", count(health_cards.FIXED), dated([x for x in real if x[1]["state"] == health_cards.FIXED], over))
    book.put("f_time", middle(spans.values()), {d: middle(x) for d, x in days.items()})
    overview = flowfiles.read(Path(root) / "flow" / "overview.md")
    left = [text for name, text in re.findall(r"^## +(.+)\n((?:(?!## ).*\n?)*)", overview, re.M) if re.search("问题|problem", name, re.I)]  # not shown to him: the heading of templates/overview.md, in his words
    if left:
        book.put("f_left", sum(len(re.findall(r"^- *\S", x, re.M)) for x in left))
    lessons = re.findall(r"^- ((?:\[[\w-]+\])*)", flowfiles.read(Path(root) / "flow" / "lessons.md"), re.M)
    where = {}
    for tags in lessons:
        for m in re.findall(r"\[([\w-]+)\]", tags):
            if m != "all":
                where[m] = where.get(m, 0) + 1
    book.put("lessons", len(lessons))
    book.put("lessons_where", most({m: n for m, n in where.items() if n > 1}) or None)
    mends, all_, undone = {}, {}, {}
    for s in all_saves:
        d = day(s["t"])
        all_[d] = all_.get(d, 0) + 1
        mends[d] = mends.get(d, 0) + bool(MENDS.search(s["note"]))
        if UNDOES.match(s["note"]):
            undone[d] = undone.get(d, 0) + 1
    if all_saves:
        book.put("fix_share", sum(mends.values()) / len(all_saves), {d: mends[d] / n for d, n in all_.items()})
        book.put("undone", sum(undone.values()), undone)


def versions(book, root, done):
    p = Path(root) / "CHANGELOG.md"
    rows = [m.groups() for m in flowfiles.RELEASE.finditer(flowfiles.read(p))] if p.is_file() else []
    if not rows:
        return
    days = {}
    for _, d, _ in rows:
        days[d] = days.get(d, 0) + 1
    went = [w.lower() for w in words.every_form("已发布")] + ["published"]  # not shown to him: how a version history says it, in whatever language it was written
    out = sum(any(w in (status or "").lower() for w in went) for *_, status in rows)
    book.put("v_all", len(rows), days)
    book.put("v_tasks", done / len(rows))
    book.put("v_public", out)
    book.put("v_local", len(rows) - out)
    ends = [time.mktime(time.strptime(d, "%Y-%m-%d")) for d in sorted(d for _, d, _ in rows)[-10:]]
    book.put("v_every", (ends[-1] - ends[0]) / DAY / (len(ends) - 1) if len(ends) > 1 else None)
