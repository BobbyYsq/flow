"""Read flow's project files. Mechanical only: it parses `key: value` header lines and `## ` sections.
It never decides anything about the work; it only reads what the AI wrote.
With lang (his language) and own (the language the project is written in) differing, a task or card is read from its
current translation when there is one (translations.py); each item then says "src": "translated" or "original"."""
import re
import os
import subprocess
import zlib
from pathlib import Path

import health_cards  # how a card's fields are read: the same for the ruler and the board
from health_code import CHECKS  # which files are checks, by name: the same for the ruler and the board
from health import reason  # a word the board shows him translated
import translations
import words  # a sentence this module writes itself, in his language

HEADER_KEYS = ("state", "line", "needs-him", "queue", "step", "ai", "checks", "chat", "modules", "classes", "updated")
FOLLOW = ("in-progress", "paused", "stuck", "queued", "awaiting-acceptance", "awaiting-approval", "planning", "done", "stopped")  # the order tasks are listed in: the one being built first, then those he approved in his order
OPEN = ("planning", "awaiting-approval", "queued", "in-progress", "paused", "stuck", "awaiting-acceptance")  # not done or stopped: how far it got is counted from git whatever stage it is at (a rework waiting its turn keeps its branch)
TODO, CHANGING, DONE, NEW, BROKEN, UNREAD = reason("还没动"), reason("在改"), reason("改完"), reason("新建"), reason("有问题"), reason("读不到")  # how far each module got: the page shows them translated


def read(path):
    try:
        return Path(path).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return ""


def unreadable(path):
    """Why a file that is there cannot be read as text ("" when it can, or is not there): read() gives "" for both."""
    try:
        Path(path).read_text(encoding="utf-8")
        return ""
    except FileNotFoundError:
        return ""
    except (OSError, UnicodeDecodeError) as e:
        return type(e).__name__


def header(text, keys=None):
    """`key: value` lines right after the `# title` line, up to the first blank-then-## or section."""
    out = {}
    title = ""
    for line in text.splitlines():
        if line.startswith("# ") and not title:
            title = line[2:].strip()
            continue
        if line.startswith("## "):
            break
        m = re.match(r"^([a-z][a-z0-9-]*):\s*(.*)$", line)
        if m and (keys is None or m.group(1) in keys):
            out[m.group(1)] = m.group(2).strip()
    out["_title"] = title
    return out


def sections(text):
    out, cur, buf = {}, None, []
    for line in text.splitlines():
        if line.startswith("## "):
            if cur is not None:
                out[cur] = "\n".join(buf).strip()
            cur, buf = line[3:].strip(), []
        elif cur is not None:
            buf.append(line)
    if cur is not None:
        out[cur] = "\n".join(buf).strip()
    return out


def text_of(root, path, lang=None, own=None):
    """A task or card file's text as the board shows it, and where it came from ("" when no translation is wanted)."""
    if not lang or lang == own:
        return read(Path(root) / path), ""
    t = translations.fresh(root, str(path), lang)
    return (t, "translated") if t is not None else (read(Path(root) / path), "original")


def step(value):
    m = re.match(r"^\s*(\d+)\s*/\s*(\d+)", value or "")
    return (int(m.group(1)), int(m.group(2))) if m else (0, 0)


def queue(value):
    """A task header's `queue:` — its place in the order he approved several plans in (1 first); 0 when none."""
    m = re.match(r"^\s*(\d+)", value or "")
    return int(m.group(1)) if m else 0


def _faulty(p, why):
    """A task file that cannot be used as one, as the board lists it: stuck, and why."""
    return {"id": p.stem, "title": p.stem, "state": "stuck", "line": why, "needs": "-", "queue": None, "done": 0, "total": 0, "ai": "", "chat": "-",
            "checks": 0, "problem": "", "updated": "", "mtime": p.stat().st_mtime, "src": "", "modules": [], "classes": [], "steps": [], "recent": []}


def tasks(root, lang=None, own=None):
    """Every task, in the order they are worked on (FOLLOW, then `queue:`, then id). turn: its place among the tasks
    being built or waiting their turn (in-progress, stuck, queued: 1 is being built), 0 for the rest. Counted, never judged."""
    out = []
    folder = Path(root) / "flow" / "tasks"
    if not folder.is_dir():
        return out
    for p in sorted(folder.glob("*.md")):
        bad = unreadable(p)
        if bad:  # never left out as if it were no task: the card and the board show it, and why
            out.append(_faulty(p, words.word("读不出这个任务文件（{bad}）：修好它，任务才回到看板上", lang, bad=bad)))
            continue
        text, src = text_of(root, p.relative_to(root), lang, own)
        h = header(text, HEADER_KEYS)
        if "state" not in h:
            if any(k in h for k in ("line", "step", "needs-him")):  # a task whose state was left out; a note kept beside the tasks has no header at all
                out.append(_faulty(p, words.word("这个任务文件缺了 state: 那一行，不知道它做到哪了：让 AI 补上", lang)))
            continue
        own_parts = parts(text, read(p))
        done, total = step(h.get("step"))
        live = h.get("state", "") not in ("done", "stopped")
        out.append({"id": p.stem, "title": h.get("_title") or p.stem, "state": h.get("state", ""),
                    "line": h.get("line", ""), "needs": h.get("needs-him", "-"), "queue": queue(h.get("queue")), "done": done, "total": total,
                    "ai": h.get("ai", ""), "chat": h.get("chat", "-"), "checks": checks(h.get("checks")), **progress(root, p.stem, h),
                    "problem": problem(own_parts.get("asked", "")),
                    "updated": h.get("updated", ""), "mtime": p.stat().st_mtime, "src": src, **(outline(own_parts) if live else {})})
    out.sort(key=lambda t: (FOLLOW.index(t["state"]) if t["state"] in FOLLOW else len(FOLLOW), t["queue"] or 10**6, t["id"]))
    n = 0
    for t in out:
        n += t["state"] in ("in-progress", "paused", "stuck", "queued")
        t["turn"] = n if t["state"] in ("in-progress", "paused", "stuck", "queued") else 0
    return out


def building(root):
    """The task being built (in-progress), only what tells its step: id, chat, steps done, step names; None when none.
    Read after every tool call, so without what tasks() asks git for."""
    for p in sorted((Path(root) / "flow" / "tasks").glob("*.md")):
        text = read(p)
        h = header(text, HEADER_KEYS)
        if h.get("state") == "in-progress":
            return {"id": p.stem, "chat": h.get("chat", ""), "done": step(h.get("step"))[0], "steps": outline(parts(text))["steps"]}
    return None


def problem(asked):
    """The problem a task exists to solve: the `**要解决的问题**：` line its 他要的 starts with (templates/task.md);
    "" when the task has none yet. Copied, never judged."""
    for line in asked.splitlines():
        m = re.match(r"^\*\*(要解决的问题|Problem to solve)\*\*[：:]\s*(.*)$", line.strip())
        if m:
            return m.group(2).strip()
    return ""


def checks(v):
    """How many checks of built work a task has had (header `checks:`; none written: 0). Counted, never judged."""
    m = re.match(r"\s*(\d+)", v or "")
    return int(m.group(1)) if m else 0


PARTS = {"asked": ("他要的", "What he wants"), "plan": ("方案", "Plan"), "design": ("设计", "Design"), "summary": ("总结", "Summary"),  # not shown to him: a task file's sections (templates/task.md)
         "progress": ("进度", "Progress"), "handback": ("交付", "Handback")}  # not shown to him: as a task written in Chinese or English names them


def parts(text, original=None):
    """A task file's sections under the names of PARTS, the same in every language. A translation keeps its original's
    sections in their order, so each is named by its place there (original: that file's text), whatever it is called."""
    sec, names = sections(text), list(sections(original if original is not None else text))
    if len(names) != len(sec):  # a translation not whole: by what its sections are called
        names = list(sec)
    key = {name: k for k, all_ in PARTS.items() for name in all_}
    return {key[n]: body for n, body in zip(names, sec.values()) if n in key}


def outline(sec):
    """For the overview of an open task, from its sections (parts): its steps (the last numbered list of 设计, which is where the template puts
    the steps: a numbered list earlier in 设计 is something else; each cut to its name before the first （ or ：) and
    the last 5 lines of 进度, newest first. Copied, never judged."""
    design = sec.get("design", "")
    steps = []
    for line in design.splitlines():
        m = re.match(r"^(\d+)\.\s+(.*)$", line)
        if m:
            if m.group(1) == "1":
                steps = []
            steps.append(re.split(r"[（(：:]", m.group(2), maxsplit=1)[0].strip()[:40] or m.group(2)[:40])  # not shown to him: a pattern
    prog = sec.get("progress", "")
    recent = [re.sub(r"^-\s*", "", x).strip() for x in prog.splitlines() if x.startswith("- ")][-5:][::-1]
    return {"steps": steps, "recent": recent}


def planned(value):
    """A task header's `modules:` or `classes:` — the ids the plan means to change ("ais, turns"); words in brackets
    after an id ("task-file（改）") are notes for him and are not read."""
    out = []
    for i, _ in health_cards.items(value):
        if i not in out:
            out.append(i)
    return out


class Unread(Exception):
    """The history could not be read (no git, not a repository, damaged): never taken for "nothing there"."""


def git(root, *args):
    """What git says, "" when it says no (1: no such branch). It could not answer at all: Unread, with its reason."""
    try:
        r = subprocess.run(["git", "-c", "core.quotepath=off", *args], cwd=root, capture_output=True, text=True,
                           env={**os.environ, "GIT_OPTIONAL_LOCKS": "0"})  # only reads: never takes the lock an AI committing needs
    except OSError as e:
        raise Unread(str(e)) from e
    if r.returncode not in (0, 1):
        raise Unread((r.stderr.strip().splitlines() or [f"git: {r.returncode}"])[0][:200])
    return r.stdout if r.returncode == 0 else ""


def changed(root, tid):
    """The files a task has changed, from git (mechanical): (saved, unsaved). saved: every file a commit of the task's
    branch changed since the commit that added its task file (merges from develop left out); unsaved: what is changed
    in the folder now, when the folder is on that branch. Every file counts, records too: what git says changed is what
    is shown, with no exceptions to keep in step."""
    if not git(root, "rev-parse", "--verify", "--quiet", f"refs/heads/{tid}"):
        return set(), set()
    first = git(root, "log", tid, "--diff-filter=A", "--format=%H", "--", f"flow/tasks/{tid}.md").split()
    span = f"{first[-1]}..{tid}" if first else tid
    saved = set(git(root, "log", "--first-parent", "--no-merges", "--name-only", "--format=", span).split("\n"))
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
        if not git(root, "rev-parse", "--verify", "--quiet", f"refs/heads/{tid}"):
            return None
        first = git(root, "log", tid, "--diff-filter=A", "--format=%H", "--", f"flow/tasks/{tid}.md").split()
        if not first:
            return None
        here = git(root, "branch", "--show-current").strip() == tid
        out = git(root, "diff", "--name-only", "--no-renames", "--diff-filter=MD", first[-1], *([] if here else [tid]))
        return [f for f in out.splitlines() if CHECKS.search(f)]
    except Unread:
        return None


def added_cards(root, tid):
    """Class cards a task's branch added: classes it created."""
    if not git(root, "rev-parse", "--verify", "--quiet", f"refs/heads/{tid}"):
        return set()
    first = git(root, "log", tid, "--diff-filter=A", "--format=%H", "--", f"flow/tasks/{tid}.md").split()
    span = f"{first[-1]}..{tid}" if first else tid
    out = git(root, "log", "--first-parent", "--no-merges", "--diff-filter=A", "--name-only", "--format=", span, "--", "flow/classes/")
    return {Path(f).stem for f in out.split() if f.endswith(".md")}


def progress(root, tid, h):
    """How far a task got, per module and per class: {modules: [{id, st}], classes: [{id, st}], unread: git's reason when
    the history could not be read, else ""}; st is 还没动, 在改
    (changed, not saved yet), 改完 (saved on the task's branch), 新建 (a class card the branch added) or 有问题 (a module
    card `state: broken`, written by check or fix; a class card's `fits: no` is a structure gap, not progress). Planned ones come first, in the
    header's order; ones changed but not planned follow. Counted from git and the cards, never written by hand."""
    mods, cls = planned(h.get("modules", "")), planned(h.get("classes", ""))
    st_m, st_c, unread = {}, {}, ""
    if h.get("state") in OPEN:
        try:
            saved, unsaved = changed(root, tid)
            if saved or unsaved:
                files = sorted(saved | unsaved)
                own_m, own_c = health_cards.owners_of(root, files)
                for f in files:
                    st = CHANGING if f in unsaved else DONE
                    for m in own_m.get(f, ()):
                        st_m[m] = CHANGING if CHANGING in (st, st_m.get(m)) else st
                    for c in own_c.get(f, ()):
                        st_c[c] = CHANGING if CHANGING in (st, st_c.get(c)) else st
            for c in added_cards(root, tid):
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


def task(root, tid, lang=None, own=None):
    p = Path(root) / "flow" / "tasks" / f"{tid}.md"
    if not re.match(r"^[\w.\-]+$", tid) or not p.is_file():
        return None
    text, src = text_of(root, p.relative_to(root), lang, own)
    return {"id": tid, "header": header(text, HEADER_KEYS), "sections": parts(text, read(p)), "src": src, "checks_changed": checks_changed(root, tid)}


def cards(root, sub, keys, lang=None, own=None):
    out = []
    folder = Path(root) / "flow" / sub
    if not folder.is_dir():
        return out
    for p in sorted(folder.glob("*.md")):
        bad = unreadable(p)
        if bad:  # said on the card itself, never shown as an empty one
            why = words.word("读不出这张卡（{bad}）：修好它", lang, bad=bad)
            out.append({**dict.fromkeys(keys, ""), "id": p.stem, "title": p.stem, "src": "", **{k: why for k in ("does", "is", "gap") if k in keys}, **({"state": "broken"} if "state" in keys else {"fits": "no"})})
            continue
        text, src = text_of(root, p.relative_to(root), lang, own)
        h = header(text)
        item = {"id": p.stem, "title": h.get("_title") or p.stem, "src": src}
        for k in keys:
            item[k] = h.get(k, "")
        out.append(item)
    return out


def modules(root, lang=None, own=None):
    mods = cards(root, "map", ("name", "group", "does", "inputs", "outputs", "uses", "classes", "files", "gap", "waits", "state"), lang, own)
    for m in mods:
        # each use may carry what flows: "card (status card text)" / "card（状态卡文字）"
        uses = health_cards.items(m["uses"])
        m["uses"], m["labels"] = [i for i, _ in uses], {i: r for i, r in uses if r}
        m["classes"] = [i for i, _ in health_cards.items(m["classes"])]
    return mods


def classes(root, lang=None, own=None):
    cls = cards(root, "classes", ("name", "is", "rules", "kind", "parent", "links", "instances", "fits", "gap", "waits"), lang, own)
    for c in cls:
        c["instances"] = health_cards.parts(c["instances"])
        c["kind"] = "abstract" if c["kind"].strip().startswith("abstract") else "concrete"
        c["links"] = [f"{i}（{r}）" if r else i for i, r in health_cards.items(c["links"])]  # not shown to him: brackets the page reads the remark from
        c["fits"] = health_cards.verdict(c["fits"])  # yes, no, or "" (not written: the page says so)
    return cls


def version(root):
    """A cheap fingerprint of everything the board shows: newest mtime and file count of flow/."""
    folder = Path(root) / "flow"
    newest, count = 0.0, 0
    for sub in ("tasks", "map", "classes"):
        d = folder / sub
        if d.is_dir():
            for p in d.glob("*.md"):
                newest = max(newest, p.stat().st_mtime)
                count += 1
    for p in [folder / n for n in ("decisions.md", "lessons.md", "overview.md", "how-we-build.md")] + [Path(root) / "CHANGELOG.md"]:
        if p.is_file():
            newest = max(newest, p.stat().st_mtime)
            count += 1
    for p in (folder / "translations").rglob("*") if (folder / "translations").is_dir() else ():
        newest = max(newest, p.stat().st_mtime)  # a translation arriving changes what the board shows
        count += 1
    work = ""  # a task being built changes what the board shows with every commit and every changed file
    for p in (folder / "tasks").glob("*.md") if (folder / "tasks").is_dir() else ():
        if header(read(p), ("state",)).get("state") in OPEN:
            try:
                work += git(root, "rev-parse", "--verify", "--quiet", f"refs/heads/{p.stem}").strip()
                if git(root, "branch", "--show-current").strip() == p.stem:
                    work += git(root, "status", "--porcelain", "--untracked-files=all")
            except Unread as e:
                work += str(e)
    return f"{newest:.3f}-{count}-{zlib.crc32(work.encode()):x}"


RELEASE = re.compile(r"^## +v?([0-9A-Za-z][\w.+-]*\d[\w.+-]*) +· +(\d{4}-\d{2}-\d{2})(?: +· +(.+?))? *$", re.M)


def release(root):
    """The newest version in the project's version history (CHANGELOG.md): {version, date, status}, or None.
    Copied from the first version heading as written; which version and what it says is the AI's to write."""
    p = Path(root) / "CHANGELOG.md"
    m = RELEASE.search(read(p)) if p.is_file() else None
    return {"version": m.group(1), "date": m.group(2), "status": m.group(3) or ""} if m else None
