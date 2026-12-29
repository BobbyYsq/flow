"""A project's vital signs: every number that tells how its development goes, watched while flow runs (module vitals). The list of
them is vitals_list.py. The counting runs as a program of its own beside the board, so the page never waits for it.

  vitals.py [up <seconds>]       count now, for every project on the board, and note it; up: since when the board runs
  vitals.py one <project id> [<seconds>]   count now, for one project whose page he has open
  vitals.py show <project id>    count one and print it, noting nothing"""
import os
import subprocess
import sys
import time
from pathlib import Path

import language
import projectlist
import store
import taskwork
import tools
import vitals_ai
import vitals_code
import vitals_list
import vitals_records
import vitals_samples
import vitals_work
from vitals_book import Book

EVERY = 600
OPEN = 5  # while he looks at the numbers: counted again when they are older than this, or than four times what one counting takes
STARTED = time.time()  # of the board, when it is the board that loaded this
_open = {}  # project id: the counting that runs for his page


def whole(p, up=None):
    """Every vital sign of a project (a row of projects.json) now: (Book, {part: why it could not be counted}). A part that fails leaves
    its numbers out and never takes the others along."""
    book, cannot, root = Book(), {}, Path(p["path"])

    def part(name, fn, *args):
        try:
            return fn(*args)
        except Exception as e:  # its type alone: the text may hold a name of his
            cannot[name] = type(e).__name__
            return None
    tasks = part("tasks", taskwork.flowfiles.tasks, root) or []
    tasks = [t for t in tasks if t["state"] != taskwork.flowfiles.UNREADABLE]
    saves = part("saves", vitals_work.saves, root) or []
    part("pace", vitals_work.pace, book, saves)
    ended = (part("lives", vitals_work.tasks_of, book, root, tasks, part("lives", vitals_work.lives, root, tasks)) if tasks else None) or {}
    part("checks", vitals_work.checks, book, root, tasks, ended, saves)
    part("faults", vitals_work.faults, book, root, saves)
    part("versions", vitals_work.versions, book, root, len(ended))
    part("files", vitals_code.files, book, root, saves)
    part("health", vitals_code.health, book, root)
    part("records", vitals_code.records, book, root, saves, tasks, language.language())
    part("chats", vitals_ai.chats, book, part("chats", vitals_records.read, p["id"], root) or {})
    part("chat", vitals_ai.newest, book, root)
    kept = part("samples", vitals_samples.read, p["id"]) or {"since": None, "rows": []}
    part("quota", vitals_ai.used, book, kept)
    part("computer", vitals_ai.computer, book, root, up)
    for i, days in vitals_samples.by_day(kept["rows"]).items():
        if i in book.now:
            book.days[i] = {**days, vitals_samples.day(time.time()): book.now[i]}
    return book, cannot


def watched():
    """The projects that are watched: software projects whose folder is there."""
    return [p for p in projectlist.projects() if not projectlist.kind(p) and p.get("path") and Path(p["path"]).is_dir()]


def place(pid):
    return vitals_records.place(pid) / "now.json"


def count(p, up=None):
    """Count one project, note what is only true now, and keep the whole for the page: {t, took, now, days, of, each, cannot,
    untold: the AIs that did tasks here and whose chats cannot be counted}."""
    began = time.time()
    book, cannot = whole(p, up)
    vitals_samples.note(p["id"], {**book.now, vitals_samples.PAID: book.days.get("paid_day") or {}})
    out = {"t": time.time(), "took": round(time.time() - began, 2), "now": book.now, "days": book.days, "of": book.of, "each": book.each, "cannot": cannot,
           "untold": sorted(t.name for t in tools.ALL.values() if t.name in {a for a, _ in book.now.get("ais") or ()} and t.tallied(p["path"]) is None)}
    store.save(place(p["id"]), out, indent=None)
    return out


def collect(up=None, only=None):
    """Every project (only: this one), one after the other. One that fails is said and never keeps the others from being counted."""
    ok = True
    for p in watched():
        if only and p["id"] != only:
            continue
        try:
            cannot = count(p, up)["cannot"]
        except Exception as e:
            cannot = {"all": type(e).__name__}
        if cannot:
            ok = False
            print(f"vitals: {p['id']}: not counted: {cannot}", file=sys.stderr, flush=True)
    return ok


def _start(*args):
    return subprocess.Popen([sys.executable, __file__, *args], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                            **({"creationflags": subprocess.CREATE_NO_WINDOW} if os.name == "nt" else {}))


def looked_at(pid):
    """He has the numbers of this project open: ({what was counted last}, None before the first time; whether it is watched at all). When
    they are older than a moment, one counting starts beside it."""
    p = next((p for p in watched() if p["id"] == pid), None)
    kept = store.load(place(pid), lost_ok=True) if p else None
    if p and time.time() - (kept or {}).get("t", 0) > max(OPEN, 4 * (kept or {}).get("took", 0)) and not (pid in _open and _open[pid].poll() is None):
        try:
            _open[pid] = _start("one", pid, str(STARTED))
        except OSError as e:
            print(f"vitals: the counting did not start: {type(e).__name__}", file=sys.stderr, flush=True)
    return kept, bool(p)


def watch():
    """While the board runs: count every few minutes, one counting at a time."""
    while True:
        try:
            _start("up", str(STARTED)).wait()
        except OSError as e:
            print(f"vitals: the counting did not start: {type(e).__name__}", file=sys.stderr, flush=True)
        time.sleep(EVERY)


def show(pid):
    p = next((p for p in watched() if p["id"] == pid), None)
    if not p:
        sys.exit(f"no such project: {pid}")
    book, cannot = whole(p)
    for _, name, rows in vitals_list.GROUPS:
        print(f"== {name}")
        for i, called, unit, *_ in rows:
            print(f"{i:14} {called}: {book.now.get(i)} {unit}" + (f"  ({len(book.days[i])} days)" if i in book.days else "") + (f"  {len(book.of[i])} tasks" if i in book.of else ""))
    print("cannot:", cannot)


if __name__ == "__main__":
    os.umask(0o077)
    if sys.argv[1:2] == ["show"]:
        sys.exit(show(sys.argv[2]))
    if sys.argv[1:2] == ["one"]:  # he waits for it: not put behind other work
        sys.exit(0 if collect(float(sys.argv[3]) if sys.argv[3:] else None, sys.argv[2]) else 1)
    if hasattr(os, "nice"):
        os.nice(10)  # his own work goes first
    sys.exit(0 if collect(float(sys.argv[2]) if sys.argv[1:2] == ["up"] else None) else 1)
