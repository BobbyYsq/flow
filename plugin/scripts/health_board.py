"""What the board's health page shows: whether the ruler itself was changed, the last measure of a project kept for it, how the last version's faults went, the numbers of the newest version
tags, the principles with who checks each, the last check. The board never measures itself: a separate process does
(`health_board.py <project> --now <stamp>` or `--history`), and the board shows it at its next ask. Module
health-board; the measuring is module health (health.py)."""
import hashlib
import re
import subprocess
import sys
from pathlib import Path

import flowhome
import health_verdict
import health_watch
import store
from health_cards import CLASS, OPEN, REPAIRED
from health import LETTERS, LIMIT, NEW_ROOT, RULERS, at, counted_problem, measure, numbers, who

def tags(root, n=6):
    """The newest n version tags on this computer (versions he accepted or that went out), newest first."""
    out = subprocess.run(["git", "tag", "--sort=-creatordate"], cwd=root, capture_output=True, text=True).stdout.split()
    return out[:n]


def _ruler():
    """Which ruler measured: a measure kept by another version of it (flow was updated) is not read, only made again."""
    return hashlib.sha1(repr(health_watch.marks()).encode()).hexdigest()[:12]


RULER = _ruler()


def _store(root):
    return flowhome.HEALTH / (hashlib.sha1(str(Path(root).resolve()).encode()).hexdigest()[:16] + ".json")


def history(root, wait=False):
    """[{tag, numbers, faults, roots}] for the newest version tags. A tag never moves, so each is measured once per ruler and kept in
    ~/.flow3/health/. Missing ones are measured by a separate process (`health_board.py <root> --history`; wait=True: now,
    in this one), so the board never measures old versions itself (that slowed its answers); they show at the next ask."""
    p = _store(root)
    kept = store.load(p, {}, lost_ok=True)
    want = tags(root)
    kept = {t: k for t, k in kept.items() if k.get("ruler") == RULER}  # two versions are compared only as one ruler measured both
    todo = [t for t in want if t not in kept]
    if todo and wait:
        for t in todo:
            try:
                h = at(root, t)
            except Exception as e:  # one version that cannot be read (a link out of the project…) stops no other
                h = {"cannot": [f"{type(e).__name__}: {e}"]}
            kept[t] = {"ruler": RULER, "cannot": h["cannot"]} if h.get("cannot") else \
                {"ruler": RULER, "numbers": numbers(h), "faults": health_watch.faults(h), "roots": sorted(c for c, x in h["classes"].items() if x["root"])}  # a version it cannot measure is not tried again
        try:
            store.save(p, kept)
        except OSError:
            pass
    elif todo:
        _spawn(root, "--history")
    return [{"tag": t, **kept[t]} for t in want if t in kept]  # a version it could not measure says why ("cannot")


_FILLING = {}


_LAST = {}


def principles(text):
    """The rules page's principles table (its text, in his language when translated): [{n, name, says, by}]: says is
    the rest of its rule with the source, `by` as the table's last column says who checks it."""
    out = []
    for line in text.splitlines():
        m = re.match(r"\|\s*(\d+)\s*\|\s*\*\*(.+?)\*\*(.*?)\|.*\|\s*(.+?)\s*\|\s*$", line)
        if m:
            out.append({"n": int(m.group(1)), "name": m.group(2).rstrip("：:"), "says": m.group(3).strip().lstrip("：:").strip(), "by": m.group(4)})  # not shown to him: a colon to strip
    return out


def last_check(root):
    """The newest check report (flow/tasks/*.walks/check*.md, newest by commit): kept there by skill check: PASS or FAIL as written in its first
    lines, its task and date. Finding the word is mechanical; what the report says is the checker's."""
    log = subprocess.run(["git", "-c", "core.quotepath=off", "log", "--format=@%cs", "--name-only", "--",
                          "flow/tasks/*.walks/check*.md"], cwd=root, capture_output=True, text=True).stdout
    date = ""
    for line in log.splitlines():
        if line.startswith("@"):
            date = line[1:]
        elif line.strip() and (Path(root) / line).is_file():
            head = (Path(root) / line).read_text(encoding="utf-8", errors="replace")[:400]
            m = re.search(r"\b(PASS|FAIL)\b", head)
            return {"verdict": m.group(1) if m else "", "task": line.split("/")[2][:-len(".walks")], "date": date}
    return None


def _spawn(root, *args):
    """Start this file on the project (its last lines) in its own process, once at a time per job: the board never measures itself
    (a big project takes seconds, and the board's answers waited for it)."""
    job = (str(root), args[0])
    if job in _FILLING and _FILLING[job].poll() is None:
        return
    try:
        log = _store(root).with_suffix(".log")  # what the last measure that broke down said: the page only says it is measuring
        log.parent.mkdir(parents=True, exist_ok=True)
        with open(log, "w", encoding="utf-8") as err:
            _FILLING[job] = subprocess.Popen([sys.executable, __file__, str(root), *args], stdout=subprocess.DEVNULL,
                                             stderr=err, stdin=subprocess.DEVNULL, start_new_session=True)
    except OSError:
        pass


def _head(root):
    return subprocess.run(["git", "rev-parse", "HEAD"], cwd=root, capture_output=True, text=True).stdout.strip()


def version(root):
    """Changes when a measure kept for the board changed (the board then asks again, as for any change it shows)."""
    p = _store(root)
    return ",".join(str(f.stat().st_mtime) if f.exists() else "0" for f in (p, p.with_suffix(".now.json")))


def _key(root, stamp):
    """What a kept measure was made of. The last version is of it: what went since then is told against that one version,
    named here alone, so a new version makes a new measure."""
    return [RULER, _head(root), stamp, next(iter(tags(root, 1)), "")]


def _since(root, tag):
    """What happened since the last version (health_watch): {tag, moved, unplanned}, or {tag, cannot: why}; {} before the first version."""
    if not tag:
        return {}
    try:
        return {"tag": tag, "moved": health_watch.touched(root, tag), "unplanned": health_watch.unplanned(root, tag)}
    except (OSError, ValueError, subprocess.SubprocessError) as e:
        return {"tag": tag, "cannot": f"{type(e).__name__}: {e}"}


def measure_now(root, stamp):
    """Measure the project and keep the result for the board, under the commit and flow files it was measured at."""
    p = _store(root).with_suffix(".now.json")
    try:
        key = _key(root, stamp)
        store.save(p, {"key": key, "h": measure(root), "since": _since(root, key[-1])})
    except OSError:
        pass


def explained(text):
    """flow's principles explained (plugin/principles.md, in his language when translated): its title, the part before
    the first principle, and each principle's section by its number (`## <n>`). Cutting at headings is mechanical."""
    title = re.search(r"^# +(.+)$", text, re.M)
    parts = re.split(r"^## +(\d+)\b[^\n]*\n", text, flags=re.M)  # not shown to him
    intro = re.sub(r"^# +.+\n", "", parts[0], count=1).strip()
    return {"title": title.group(1).strip() if title else "", "intro": intro,
            "why": {int(parts[i]): parts[i + 1].strip() for i in range(1, len(parts) - 1, 2)}}


def _kept(root):
    """The last measure kept for the board by this ruler, {} when there is none: reads only, starts nothing."""
    p = _store(root).with_suffix(".now.json")
    try:
        mt = p.stat().st_mtime
        if _LAST.get(str(p), (None,))[0] != mt:
            _LAST[str(p)] = (mt, store.load(p, {}, lost_ok=True))
        kept = _LAST[str(p)][1]
        return kept if kept.get("key", [""])[0] == RULER else {}
    except (OSError, ValueError):
        return {}


def _last(root, kept):
    """The newest version as this ruler measured it, None before the first or while it is not measured: what `kept` is held against."""
    tag = kept["key"][-1]
    was = store.load(_store(root), {}, lost_ok=True).get(tag) or {}
    return {"tag": tag, **was} if was.get("ruler") == RULER and "numbers" in was else None


def _classes(root, kept):
    """Each class as last measured, with what only the version before tells: a root is new against its class map; a version
    with no class cards yet has none to compare with."""
    last, out = _last(root, kept), {}
    for cid, c in kept["h"]["classes"].items():
        x = {k: c[k] for k in ("parent", "kind", "instances", "root", "label", "shown", "unjudged", "judged", "fits", "gap", "reasons", "unowned", "proven", "problems")}
        if x["root"] and last and last["roots"] and cid not in last["roots"]:
            x["reasons"] = x["reasons"] + [NEW_ROOT]
            x["problems"] = x["problems"] + [counted_problem(NEW_ROOT)]
            x["label"] = "warn" if x["label"] == "ok" else x["label"]
            x["shown"] = "warn" if x["shown"] != "problem" else x["shown"]
        x.update(waits=c["waits"], who=who({**x, "waits": c["waits"]}))
        out[cid] = x
    return out


def _breaks(h, classes, n, red):
    """Who breaks a principle: [id], a class written class:<id>; one with a red fault against it is not counted among the orange again."""
    all_ = {**h["modules"], **{CLASS + c: x for c, x in classes.items()}}
    by = {i: {p["state"] in (OPEN, REPAIRED) for p in x["problems"] if n in (p["principles"] or [])} for i, x in all_.items()}
    return sorted(i for i, s in by.items() if s and (True in s) == red)


def counted(root):
    """The numbers of the last measure, for whoever counts how the project goes (module vitals): numbers(), with rules ({principle: how many
    modules and classes break it}), cards_old (how many modules' cards say something else than the code) and before (the newest version's
    numbers, None when not known). None: not measured yet. Reads only, measures nothing."""
    kept = _kept(root)
    h = kept.get("h") or {}
    if not h or h.get("cannot"):
        return None
    classes, last = _classes(root, kept), _last(root, kept)
    rules = sorted({n for x in [*h["modules"].values(), *classes.values()] for p in x["problems"] for n in p["principles"] or []})
    return {**numbers({**h, "classes": classes}), "rules": {n: len(_breaks(h, classes, n, True)) + len(_breaks(h, classes, n, False)) for n in rules},
            "cards_old": sum(bool(m["extra"] or m["ghosts"] or m.get("misclassed")) for m in h["modules"].values()), "before": last and last["numbers"]}


def first(root):
    """The first sentence (health_verdict.verdict) with all the numbers the health page shows below it, as last measured: the page,
    the overview and the status card say the same."""
    kept = _kept(root)
    h = kept.get("h") or {}
    if not h or h.get("cannot"):
        return health_verdict.verdict(root)
    h = {**h, "classes": _classes(root, kept)}
    return health_verdict.verdict(root, numbers(h), sum(bool(x["unjudged"]) for x in [*h["modules"].values(), *h["classes"].values()]))


def board(root, stamp="", rules="", explain=""):
    """What the board shows (_shown), with whether the ruler itself was changed on this computer, whatever else is known."""
    return {"tampered": health_watch.tampered(), "verdict": first(root), **_shown(root, stamp, rules, explain)}


def _shown(root, stamp, rules, explain):
    """What the board shows: each module's and class's label with its numbers, the cycles and repeated code, files
    without a home, the principles with who checks them, the last check, and each recent version's numbers. It reads
    what was last measured; when the last commit or `stamp` (the flow files' fingerprint) changed since, another
    process measures again (`measuring` is true meanwhile) and the next ask shows it."""
    try:
        key = _key(root, stamp)
    except OSError:
        return {}
    kept = _kept(root)
    measuring = kept.get("key") != key
    if measuring:
        _spawn(root, "--now", stamp)
    h = kept.get("h")
    if not h:
        return {"measuring": True} if measuring else {}
    if h.get("cannot"):  # say why, never show an empty page as if nothing was wrong
        return {"cannot": h["cannot"], "measuring": measuring}
    hist = history(root)
    pending = len(hist) < len(tags(root))  # old versions still being measured: which roots are new is not known yet
    measuring = measuring or pending
    last = _last(root, kept)
    classes = _classes(root, kept)
    now = numbers({**h, "classes": classes})
    for x in classes.values():  # the page knows one label: what he sees
        x["label"] = x.pop("shown")
    roots = sum(NEW_ROOT in x["reasons"] for x in classes.values())
    found = {n: sum({**now, "roots": roots}[k] for k in keys) for n, keys in RULERS.items()}
    unseen = sum(bool(x["unjudged"]) for x in [*h["modules"].values(), *h["classes"].values()])
    ex, since = explained(explain), kept.get("since") or {}
    untold = since.get("cannot") or ("" if last or pending or not hist else "；".join(hist[0].get("cannot", [])))  # why it cannot be told what went since the last version: said, never an empty list
    gone = health_watch.gone(last["faults"], h, since["moved"]) if last and not untold and since.get("tag") == last["tag"] else []
    return {"gone": gone, "untold": untold, "unplanned": since.get("unplanned") or {}, "since": since.get("tag", ""), "modules": {mid: {"uses": m["uses"], "lines": m["lines"], "files": m["files"], "oversize": m["oversize"],
                              "extra": {k: v[:3] for k, v in m["extra"].items()}, "matches": m["matches"],
                              "unread": m["unread"], "ghosts": m["ghosts"], "misclassed": m.get("misclassed", []), "label": m["shown"], "reasons": m["reasons"],
                              "fits": m["fits"], "proven": m["proven"], "problems": m["problems"], "unjudged": m["unjudged"], "judged": m["judged"],
                              "waits": m["waits"], "who": who(m)}
                        for mid, m in h["modules"].items()},
            "classes": classes, "cycles": h["cycles"], "dups": h["dups"][:20],
            "unproven": h["unproven"], "homeless": {"unmapped": h["unmapped"][:20], "twice": dict(list(h["twice"].items())[:20]), "noclass": h["noclass"][:20]},
            "explain": {k: v for k, v in ex.items() if k != "why"},
            "principles": [{**p, "why": ex["why"].get(p["n"], ""), "found": found.get(p["n"], 0), "unjudged": unseen, "red": _breaks(h, classes, p["n"], True), "orange": _breaks(h, classes, p["n"], False)}
                           for p in principles(rules)] if rules else [], "rulers": RULERS, "limits": {"lines": LIMIT, "letters": LETTERS}, "check": last_check(root), "now": now, "history": [{k: x[k] for k in ("tag", "numbers", "cannot") if k in x} for x in hist],
            "measuring": measuring}


if __name__ == "__main__":  # the board's background runs
    _root = Path(sys.argv[1]).resolve()
    if sys.argv[2:3] == ["--history"]:  # measure the version tags not measured yet
        history(_root, wait=True)
    elif sys.argv[2:3] == ["--now"]:  # measure now, keep it for the board
        measure_now(_root, sys.argv[3] if len(sys.argv) > 3 else "")
