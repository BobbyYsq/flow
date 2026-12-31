"""Read flow's project files. Mechanical only: it parses `key: value` header lines and `## ` sections.
It never decides anything about the work; it only reads what the AI wrote. What git says of a task (how far each
module got, the checks it changed) is module task-work, which reads the tasks here.
With lang (his language) and own (the language the project is written in) differing, a task or card is read from its
current translation when there is one (translations.py); each item then says "src": "translated" or "original"."""
import re
from pathlib import Path

import health_cards  # how a card's fields are read: the same for the ruler and the board
from health_cards import header
import taskbranches
import translations
import words  # a sentence this module writes itself, in his language

# the lines of a task file's header as RULES.md describes them (Task file header) and templates/task.md starts them: a new line goes into all three
HEADER_KEYS = ("state", "line", "needs-him", "queue", "step", "ai", "checks", "looks", "wishes", "redo", "broke", "repairs", "chat", "modules", "classes", "updated")
# every state a task can be in and what it means for the board, in the order tasks are listed (the one being built first,
# then those he approved in his order). "building": an AI works on it now; "held": begun, and standing still; "waiting":
# its turn comes; "his": he must judge it.
# Programs and pages ask the row (open, started, building, turn: tasks()), not the state's name, but for what only one state has:
# paused (card.py: change nothing; board/task.js: the button to go on), stuck (steps.py: in-progress again before work goes on), queued (card.py: its turn), awaiting-approval
# (health_verdict.py: the repair task waits for him). A new state: here, its name for him (STATE in plugin/board/words.js), the header in RULES.md, which
# tells the AIs what may be written, and those places when it is a kind of pause or of waiting for him.
UNREADABLE = "unreadable"  # only a program says it, never a header: the file cannot be used as a task (_faulty)
STATES = {"in-progress": "building", "paused": "held", "stuck": "held", UNREADABLE: "held", "queued": "waiting", "awaiting-acceptance": "his",
          "awaiting-approval": "his", "planning": "planned", "done": "closed", "stopped": "closed"}
FOLLOW = tuple(STATES)
BEGUN = ("building", "held")
TEMPLATES = Path(__file__).resolve().parent.parent / "templates"


def is_open(state):
    """Is a task in this state still to be worked on or judged: the one answer for the board, the card and git's count
    (how far a task got is counted whatever stage it is at: a rework waiting its turn keeps its branch)."""
    return bool(state) and STATES.get(state) != "closed"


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
    """A task header's `step:`, each step by itself: they are not always done in order. `2,3/6`: steps 2 and 3 of 6 are done, 1 was
    passed over and waits for a result, 4 is being done; `2,3/6 now 1`: 1 is being done after all; `3,/6`: only step 3; `3/6`: the
    first 3. finished: the numbers of those done; done: how many; waits: those passed over; now: the one being done: the one written,
    else the first after the last one done, else (only waiting ones left) the first of these; past the total when all are done."""
    m = re.match(r"^\s*(\d[\d\s,，、]*)/\s*(\d+)(?:[\s,，;；]*now\s*[:：]?\s*(\d+))?", value or "", re.I)
    if not m:
        return {"finished": [], "done": 0, "waits": [], "total": 0, "now": 1}
    ns, total, at = [int(n) for n in re.findall(r"\d+", m.group(1))], int(m.group(2)), int(m.group(3) or 0)
    ends = sorted(set(ns) - {0}) if re.search(r"[,，、]", m.group(1)) else list(range(1, ns[0] + 1))
    written = at if 0 < at <= total and at not in ends else 0
    last = max([written, *ends])
    waits = [n for n in range(1, last) if n not in ends and n != written]
    return {"finished": ends, "done": len(ends), "waits": waits, "total": total, "now": written or (last + 1 if last < total or not waits else waits[0])}


def queue(value):
    """A task header's `queue:` — its place in the order he approved several plans in (1 first); 0 when none."""
    m = re.match(r"^\s*(\d+)", value or "")
    return int(m.group(1)) if m else 0


REDO = ("bad", "aim", "wish", "unsure")  # not shown to him: what kind each thing was that he said after trying the work (RULES.md, Task file header); only bad is work done wrong


def redo(value):
    """A task header's `redo: bad 1, aim 0, wish 2` as {kind: how many}; {} while nobody judged. The AI judges; read here only."""
    return {k: int(n) for k, n in re.findall(r"([a-z]+) *(\d+)", value or "") if k in REDO}


# a task as every reader finds it (card.py, the board): a row that lacks something says it with these
ROW = {"id": "", "title": "", "state": "", "line": "", "needs": "-", "queue": None, **step(""), "ai": "", "chat": "-", "checks": 0, "looks": 0, "wishes": 0,
       "redo": {}, "broke": "", "repairs": "", "problem": "", "updated": "", "mtime": 0, "src": "", "modules": [], "classes": [], "unread": ""}


def _faulty(p, why):
    """A task file that cannot be used as one, as the board lists it, and why."""
    return {**ROW, "id": p.stem, "title": p.stem, "state": UNREADABLE, "line": why, "mtime": p.stat().st_mtime, "steps": [], "recent": []}


def _odd(h, lang):
    """Why the `state:` a header gives is none a task can be in; "" when it is one."""
    state = h.get("state", "")
    return "" if state in STATES and state != UNREADABLE else words.word("这个任务文件的 state 写成了「{state}」，没有这种状态：让 AI 改正", lang, state=state)


def chat_id(value):
    """The chat a header's `chat:` names, without the name written after it (「<id> 名字」 or 「<id>（名字）」); "-" when none."""
    return (re.split(r"[\s（(]", (value or "").strip(), maxsplit=1)[0]) or "-"  # not shown to him


def _record(root, p, kept, lang, own):
    """A task's text as the board shows it, where it came from (text_of), and as it was written. kept: its record on its branch, when
    that is the newest: the translations are those of the folder's, so it is read as it was written."""
    if kept:
        return kept[0], "original" if lang and lang != own else "", kept[0]
    return (*text_of(root, p.relative_to(root), lang, own), read(p))


def tasks(root, lang=None, own=None):
    """Every task, in the order they are worked on (FOLLOW, then `queue:`, then id). turn: its place among the tasks
    being built or waiting their turn (STATES: 1 is being built), 0 for the rest; open: still to be worked on or judged;
    started: begun, so its next step is the one being done; building: an AI works on it now; modules, classes: the ids the
    plan means to change. Each from its newest record, whichever branch the folder shows (taskbranches). This runs after every
    tool call (steps.py): nothing slow belongs here. Counted, never judged."""
    out, newer = [], taskbranches.newest(root)
    folder = Path(root) / "flow" / "tasks"
    for p in sorted({*folder.glob("*.md"), *(folder / f"{t}.md" for t in newer)}):
        kept = newer.get(p.stem)
        bad = not kept and unreadable(p)
        if bad:  # never left out as if it were no task: the card and the board show it, and why
            out.append(_faulty(p, words.word("读不出这个任务文件（{bad}）：修好它，任务才回到看板上", lang, bad=bad)))
            continue
        text, src, original = _record(root, p, kept, lang, own)
        h = header(text, HEADER_KEYS)
        if "state" not in h:
            if any(k in h for k in ("line", "step", "needs-him")):  # a task whose state was left out; a note kept beside the tasks has no header at all
                out.append(_faulty(p, words.word("这个任务文件缺了 state: 那一行，不知道它做到哪了：让 AI 补上", lang)))
            continue
        if _odd(h, lang):
            h.update(state=UNREADABLE, line=_odd(h, lang))
        own_parts = parts(text, original)
        live = is_open(h.get("state", ""))
        out.append({**ROW, "id": p.stem, "title": h.get("_title") or p.stem, "state": h.get("state", ""),
                    "line": h.get("line", ""), "needs": h.get("needs-him", "-"), "queue": queue(h.get("queue")), **step(h.get("step")),
                    "ai": h.get("ai", ""), "chat": chat_id(h.get("chat")), "checks": count(h.get("checks")), "looks": count(h.get("looks")), "wishes": count(h.get("wishes")), "redo": redo(h.get("redo")), "broke": h.get("broke", ""), "repairs": h.get("repairs", ""), "modules": planned(h.get("modules")), "classes": planned(h.get("classes")),
                    "problem": problem(own_parts.get("asked", "")),
                    "updated": h.get("updated", ""), "mtime": kept[1] if kept else p.stat().st_mtime, "src": src, **(outline(own_parts) if live else {})})
    out.sort(key=lambda t: (FOLLOW.index(t["state"]) if t["state"] in FOLLOW else len(FOLLOW), t["queue"] or 10**6, t["id"]))
    n = 0
    for t in out:
        kind = STATES.get(t["state"])
        n += kind in (*BEGUN, "waiting")
        t.update(turn=n if kind in (*BEGUN, "waiting") else 0, open=is_open(t["state"]), started=kind in BEGUN, building=kind == "building")
    return out


def problem(asked):
    """The problem a task exists to solve: the `**要解决的问题**：` line its 他要的 starts with (templates/task.md);
    "" when the task has none yet. Copied, never judged."""
    for line in asked.splitlines():
        m = re.match(r"^\*\*(要解决的问题|Problem to solve)\*\*[：:]\s*(.*)$", line.strip())  # not shown to him
        if m:
            return m.group(2).strip()
    return ""


def count(v):
    """A number a task's header keeps (none written: 0): `checks:`, how many checks of built work it has had; `looks:`, how often its screens were gone through; `wishes:`, how many of
    his wishes are noted and not in the plan yet. The AI writes them; read here, never judged."""
    m = re.match(r"\s*(\d+)", v or "")
    return int(m.group(1)) if m else 0


PARTS = {"asked": ("他要的", "What he wants", "What the owner asked for"), "plan": ("方案", "Plan"), "design": ("设计", "Design"), "summary": ("总结", "Summary"),  # not shown to him: a task file's sections (templates/task.md)
         "progress": ("进度", "Progress"), "handback": ("交付", "Handback", "Hand-back")}  # not shown to him: as a task written in Chinese or English names them, in any letters; RULES.md teaches the last English ones


TRY = ("怎么试", "How to try")  # not shown to him: the first part of 交付 (skill done), what he does to accept the work


def tried(body, original):
    """交付 as (how he tries it, the rest): the part under the heading of TRY, found by its place in the original, as a
    translation calls it something else. Without that heading (a task from before): ("", all of it)."""
    pieces, own = re.split(r"^### ", body, flags=re.M), re.split(r"^### ", original, flags=re.M)
    n = next((i for i, x in enumerate(own) if i and x.split("\n")[0].strip() in TRY), 0)
    if not n or n >= len(pieces):
        return "", body
    return pieces[n].partition("\n")[2].strip(), "### ".join(pieces[:n] + pieces[n + 1:]).strip()


def parts(text, original=None):
    """A task file's sections under the names of PARTS, the same in every language. A translation keeps its original's
    sections in their order, so each is named by its place there (original: that file's text), whatever it is called.
    "try" is there when 交付 says how he tries it (tried)."""
    sec, names = sections(text), list(sections(original if original is not None else text))
    if len(names) != len(sec):  # a translation not whole: by what its sections are called
        names = list(sec)
    key = {name.lower(): k for k, all_ in PARTS.items() for name in all_}
    out = {key[n.lower()]: body for n, body in zip(names, sec.values()) if n.lower() in key}
    if out.get("handback"):
        own = sections(original) if original is not None else sec
        how, rest = tried(out["handback"], next((body for n, body in own.items() if key.get(n.lower()) == "handback"), ""))
        out.update({"try": how, "handback": rest} if how else {})
    return out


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


def task(root, tid, lang=None, own=None):
    p = Path(root) / "flow" / "tasks" / f"{tid}.md"
    if not re.match(r"^[\w.\-]+$", tid):
        return None
    kept = taskbranches.newest(root).get(tid)
    if not kept and not p.is_file():
        return None
    text, src, original = _record(root, p, kept, lang, own)
    h = header(text, HEADER_KEYS)
    if "state" in h and _odd(h, lang):
        h.update(state=UNREADABLE, line=_odd(h, lang))
    return {"id": tid, "open": is_open(h.get("state")), "header": h, "sections": parts(text, original), "src": src,
            **step(h.get("step")), "checks": count(h.get("checks")), "looks": count(h.get("looks"))}


def rows_of(card):
    """The lines a card has, as its template (templates/module.md, class.md) names them: a line added there is read here."""
    return [k for k in header(read(TEMPLATES / f"{card}.md")) if k != "_title"]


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
    mods = cards(root, "map", rows_of("module"), lang, own)
    for m in mods:
        # each use may carry what flows: "card (status card text)" / "card（状态卡文字）"
        uses = health_cards.items(m["uses"])
        m["uses"], m["labels"] = [i for i, _ in uses], {i: r for i, r in uses if r}
        m["classes"] = [i for i, _ in health_cards.items(m["classes"])]
    return mods


def classes(root, lang=None, own=None):
    cls = cards(root, "classes", rows_of("class"), lang, own)
    for c in cls:
        c["instances"] = health_cards.parts(c["instances"])
        c["kind"] = "abstract" if c["kind"].strip().startswith("abstract") else "concrete"
        c["links"] = [f"{i}（{r}）" if r else i for i, r in health_cards.items(c["links"])]  # not shown to him: brackets the page reads the remark from
        c["fits"] = health_cards.verdict(c["fits"])  # yes, no, or "" (not written: the page says so)
    return cls


RELEASE = re.compile(r"^## +v?([0-9A-Za-z][\w.+-]*\d[\w.+-]*) +· +(\d{4}-\d{2}-\d{2})(?: +· +(.+?))? *$", re.M)


def release(root):
    """The newest version in the project's version history (CHANGELOG.md): {version, date, status}, or None.
    Copied from the first version heading as written; which version and what it says is the AI's to write."""
    p = Path(root) / "CHANGELOG.md"
    m = RELEASE.search(read(p)) if p.is_file() else None
    return {"version": m.group(1), "date": m.group(2), "status": m.group(3) or ""} if m else None
