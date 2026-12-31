"""How far each task got, told by git: which modules and classes its commits changed, which checks it changed, and a
fingerprint of flow's records with the work on the open tasks. Module task-work. What the task files themselves say is
flowfiles, which this reads and never the other way round: the status card asks git only which record is the newest.
Mechanical only: counted, never judged."""
import zlib
from pathlib import Path

import documents
import health_folders
import health_cards  # which module and class each file belongs to: the same for the ruler and the board
from flowfiles import header, is_open, read
import flowfiles
import taskbranches
from taskbranches import Unread, git
from health_code import CHECKS  # which files are checks, by name: the same for the ruler and the board
from health import reason  # a word the board shows him translated

TODO, CHANGING, DONE, NEW, BROKEN, UNREAD = reason("还没动"), reason("在改"), reason("改完"), reason("新建"), reason("有问题"), reason("读不到")  # how far each module got: the page shows them translated

PLAN = ("planning", "awaiting-approval", "queued")  # nothing of it is built yet: what a commit with its plan also holds is another's work


def began(root, tid):
    """Where a task's work begins: (has it a branch, the commit after which its work comes: the one that added its task file, or the one before that when the file came with work; "": not known). Everything counted
    for a task starts here."""
    if not git(root, "rev-parse", "--verify", "--quiet", f"refs/heads/{tid}"):
        return False, ""
    added = git(root, "log", tid, "--diff-filter=A", "--format=%H", "--", f"flow/tasks/{tid}.md").split()
    if not added:
        return True, ""
    first = added[-1]
    if header(git(root, "show", f"{first}:./flow/tasks/{tid}.md"), ("state",)).get("state") not in PLAN:  # written down only once work was under way, or over: what the same commit did is the task's too
        first = git(root, "rev-parse", "--verify", "--quiet", f"{first}^").strip() or first
    return True, first


def span(tid, first):
    """The task's own commits; its file not saved yet: the whole branch."""
    return f"{first}..{tid}" if first else tid


def changed(root, tid):
    """The files a task has changed, from git (mechanical): (saved, unsaved). saved: every file a commit of the task's
    branch changed since the commit that added its task file (merges from develop left out); unsaved: what is changed
    in the folder now, when the folder is on that branch. Every file counts, records too: what git says changed is what
    is shown, with no exceptions to keep in step."""
    branch, first = began(root, tid)
    if not branch:
        return set(), set()
    saved = set(git(root, "log", "--first-parent", "--no-merges", "--name-only", "--format=", span(tid, first)).split("\n"))
    unsaved = set()
    if git(root, "branch", "--show-current").strip() == tid:
        for line in git(root, "status", "--porcelain", "--untracked-files=all").splitlines():
            unsaved.add(line[3:].split(" -> ")[-1].strip('"'))
    return saved - {""}, unsaved - {""}


def checks_changed(root, tid):
    """The checks (tests, the ruler, their settings: told by name) that were there before this task and that it changed
    or took away: what finds faults must not go soft unseen (his decision 40). A check it added is not listed. None: not known (no
    branch of the task's name, its file is not saved yet, or the history cannot be read)."""
    try:
        _, first = began(root, tid)
        if not first:  # not known, said so: against the whole branch every check would look changed
            return None
        here = git(root, "branch", "--show-current").strip() == tid
        out = git(root, "diff", "--name-only", "--no-renames", "--diff-filter=MD", first, *([] if here else [tid]))
        return [f for f in out.splitlines() if CHECKS.search(f)]
    except Unread:
        return None


def added_cards(root, tid):
    """Class cards a task's branch added: classes it created."""
    branch, first = began(root, tid)
    if not branch:
        return set()
    out = git(root, "log", "--first-parent", "--no-merges", "--diff-filter=A", "--name-only", "--format=", span(tid, first), "--", "flow/classes/")
    return {Path(f).stem for f in out.split() if f.endswith(".md")}


def progress(root, t):
    """How far a task (a row of flowfiles.tasks) got, per module and per class: {modules: [{id, st}], classes: [{id, st}], unread: git's reason when
    the history could not be read, else ""}; st is 还没动, 在改
    (changed, not saved yet), 改完 (saved on the task's branch), 新建 (a class card the branch added) or 有问题 (a module
    card `state: broken`, written by check or fix; a class card's `fits: no` is a structure gap, not progress). Planned ones come first, in the
    header's order; ones changed but not planned follow. Counted from git and the cards, never written by hand."""
    mods, cls = t["modules"], t["classes"]
    st_m, st_c, unread = {}, {}, ""
    if is_open(t["state"]):
        try:
            saved, unsaved = changed(root, t["id"])
            if saved or unsaved:
                files = sorted(saved | unsaved)
                own_m, own_c = health_cards.owners_of(root, files)
                for f in files:
                    st = CHANGING if f in unsaved else DONE
                    for m in own_m.get(f, ()):
                        st_m[m] = CHANGING if CHANGING in (st, st_m.get(m)) else st
                    for c in own_c.get(f, ()):
                        st_c[c] = CHANGING if CHANGING in (st, st_c.get(c)) else st
            for c in added_cards(root, t["id"]):
                if st_c.get(c) != CHANGING:
                    st_c[c] = NEW
        except (Unread, ValueError) as e:  # ValueError: a card with letters that cannot be read
            unread = str(e)
            st_m, st_c = dict.fromkeys(mods, UNREAD), dict.fromkeys(cls, UNREAD)
    broken_m = {m for m in mods + list(st_m) if header(read(Path(root) / "flow" / "map" / f"{m}.md")).get("state") == "broken"}
    def rows(plan, st, broken):
        ids = plan + [x for x in sorted(st) if x not in plan]
        return [{"id": x, "st": BROKEN if x in broken else st.get(x, TODO)} for x in ids]
    return {"modules": rows(mods, st_m, broken_m), "classes": rows(cls, st_c, set()), "unread": unread}  # a class is not broken itself: code breaks in modules; fits: no is a structure gap from map, not this task's state


def tasks(root, lang=None, own=None):
    """Every task (flowfiles.tasks), each with how far its modules and classes got (progress)."""
    return [{**t, **progress(root, t)} for t in flowfiles.tasks(root, lang, own)]


def task(root, tid, lang=None, own=None):
    """One task whole (flowfiles.task), with the checks it changed."""
    t = flowfiles.task(root, tid, lang, own)
    return t and {**t, "checks_changed": checks_changed(root, tid)}


def version(root):
    """A cheap fingerprint of flow's own records and of the work on open tasks: it changes when one of them does. Two
    readers: the board adds what else its page shows (boarddata.version: anything new on the page that is not a record
    must be added there, or an open page keeps showing the old), and the health page measures again when it changes
    (health_board), so whatever is added here makes that run more often."""
    folder = Path(root) / "flow"
    newest, count = 0.0, 0
    for sub in ("tasks", "map", "classes"):
        d = folder / sub
        if d.is_dir():
            for p in d.glob("*.md"):
                newest = max(newest, p.stat().st_mtime)
                count += 1
    for p in [Path(root) / f for f in (*documents.AGREED.values(), "CHANGELOG.md", health_folders.PROVEN)] + [*(folder / "health").glob("2*.md")]:
        if p.is_file():
            newest = max(newest, p.stat().st_mtime)
            count += 1
    for p in (folder / "translations").rglob("*") if (folder / "translations").is_dir() else ():
        newest = max(newest, p.stat().st_mtime)  # a translation arriving changes what the board shows
        count += 1
    work = ""  # a task being built changes what the board shows with every commit and every changed file
    newer = {t: text for t, (text, _) in taskbranches.newest(root).items()}  # the board shows these, not the folder's
    for tid, text in {**{p.stem: read(p) for p in (folder / "tasks").glob("*.md")}, **newer}.items():
        work += str(zlib.crc32(text.encode())) if tid in newer else ""
        if is_open(header(text, ("state",)).get("state")):
            try:
                work += git(root, "rev-parse", "--verify", "--quiet", f"refs/heads/{tid}").strip()
                if git(root, "branch", "--show-current").strip() == tid:
                    work += git(root, "status", "--porcelain", "--untracked-files=all")
            except Unread as e:
                work += str(e)
    return f"{newest:.3f}-{count}-{zlib.crc32(work.encode()):x}"
