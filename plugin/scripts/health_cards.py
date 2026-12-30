"""Part of the ruler (health.py): reads the project's cards. Which module and class cards each file belongs to, what
each card names (`files:`, `instances:`, `uses:`, `classes:`), mechanical checks of class kinds, and whether what an
independent AI said of a module or a class still holds (judged). It only reads, but for stamp() and copy_verdict(), which keep what a checker said.
"""
import hashlib
import re
import subprocess
import time
from pathlib import Path

from health_folders import OUTPUT, PROVEN, REPORTS

CLASS = "class:"  # before a class's id where modules and classes stand in one list (a report, --look, --to-check): a module may have the same id

LIST = ",，"           # not shown to him; between the entries of `files:` and `instances:` (a path may hold 、 or ;)
IDS = ",，、；;"        # not shown to him; between the ids of `uses:`, `links:`, `classes:` and a task's `modules:`


def parts(text, seps=LIST):
    """A card field's value cut at seps; a separator inside （…） or (…) belongs to its part. "-" is none. The one
    way a card's list is cut, for the ruler and for the board alike."""
    if not text or text.strip() in ("-", "—"):
        return []
    out, cur, depth = [], "", 0
    for ch in text:
        depth += ch in "(（"  # not shown to him
        depth = max(0, depth - (ch in ")）"))  # not shown to him
        if ch in seps and depth == 0:
            out.append(cur.strip())
            cur = ""
        else:
            cur += ch
    out.append(cur.strip())
    return [p for p in out if p and p not in ("-", "—")]


def items(text):
    """An id list (`uses:`, `links:`, `classes:`, a task's `modules:`): [(id, remark)], the remark being what is in
    brackets after the id ("board-home（项目列表）" → ("board-home", "项目列表")), or ""."""
    out = []
    for p in parts(text, IDS):
        m = re.match(r"([^\s(（]+)\s*(?:[(（](.*?)[)）]?)?\s*$", p)  # not shown to him
        out.append((m.group(1), (m.group(2) or "").strip()) if m else (p.split()[0], ""))
    return out


def entries(card, key):
    """`files:` or `instances:` of a card: the last word of each entry ("看板服务 server.py" → server.py); remarks in
    full-width brackets are not entries (a file name may hold "(…)")."""
    for p in parts(re.sub(r"（[^）]*）", " ", field(card, key))):  # not shown to him
        if p.split():
            yield p.split()[-1]


def glob_rx(g):
    """A glob as git and shells read it: * and ? stay inside one folder, ** crosses folders."""
    out, i = "", 0
    while i < len(g):
        if g.startswith("**/", i):
            out, i = out + "(?:.*/)?", i + 3
        elif g.startswith("**", i):
            out, i = out + ".*", i + 2
        elif g[i] == "*":
            out, i = out + "[^/]*", i + 1
        elif g[i] == "?":
            out, i = out + "[^/]", i + 1
        else:
            out, i = out + re.escape(g[i]), i + 1
    return out


def match(entry, files):
    e = entry.strip("`")
    if e == "-":
        return []
    if any(c in e for c in "*?["):
        rx = re.compile(glob_rx(e))
        return [f for f in files if rx.fullmatch(f)]
    if e in files:
        return [e]
    if "/" not in e and "." in e:  # a bare file name (server.py): every tracked file of that name
        named = [f for f in files if f.rsplit("/", 1)[-1] == e]
        if named:
            return named
    prefix = e.rstrip("/") + "/"
    return [f for f in files if f.startswith(prefix)]


def owners(root, folder, key, files):
    owner = {}
    for card in sorted((root / "flow" / folder).glob("*.md")):
        for e in entries(card, key):
            for f in match(e, files):
                owner.setdefault(f, set()).add(card.stem)
    return owner


def owners_of(root, files):
    """Which module cards and which class cards each of these files belongs to: ({file: {module}}, {file: {class}}).
    The one mapping the board's task progress and this count both use."""
    root = Path(root)
    return owners(root, "map", "files", files), owners(root, "classes", "instances", files)


def key(card):
    """A card's id where modules and classes stand in one list."""
    return (CLASS if card.parent.name == "classes" else "") + card.stem


def all_cards(root):
    """{id: card} of every module and class of the project (key)."""
    return {key(c): c for folder in ("map", "classes") for c in sorted((Path(root) / "flow" / folder).glob("*.md"))}


def files_of(mod_of, cls_of):
    """owners_of the other way round: {id: [its files]}, modules and classes in one (key)."""
    out = {}
    for before, owner in (("", mod_of), (CLASS, cls_of)):
        for f in sorted(owner):
            for i in owner[f]:
                out.setdefault(before + i, []).append(f)
    return out


def module_classes(root, files):
    """Each module card's `classes:` against the classes its files really belong to."""
    cls = owners(root, "classes", "instances", files)
    out = []
    for card in sorted((root / "flow" / "map").glob("*.md")):
        listed = {i for i, _ in items(field(card, "classes"))}
        real = set()
        for e in entries(card, "files"):
            for f in match(e, files):
                real |= cls.get(f, set())
        if real - listed:
            out.append(f"{card.stem}: has files of {', '.join(sorted(real - listed))}, not in its classes")
        if listed - real:
            out.append(f"{card.stem}: lists {', '.join(sorted(listed - real))}, but no file of it")
    return out


def header(text, keys=None):
    """`key: value` lines right after the `# title` line, up to the first section: the one
    reading of a task's and a card's header, for the ruler and the board alike (the same line twice: the last counts)."""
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


def field(card, key):
    return header(card.read_text(encoding="utf-8")).get(key, "")


def waits(card):
    """What a card's fault waits for the owner to decide (`waits:`), "" when it waits for nothing: an AI's to repair."""
    w = field(card, "waits").strip()
    return "" if w in ("", "-") else w


def verdict(text):
    """A card's `fits` as the AI wrote it: its first word (yes, no; "" when not written). The one reading of it, for
    the ruler and the board alike."""
    m = re.match(r"[A-Za-z]+", text.strip())  # "no（…）" or "no, …" reads as no; anything else ("not yet") is not judged
    return m.group(0).lower() if m and m.group(0).lower() in ("yes", "no") else ""


def above(card):
    """The cards of the classes this one derives from, the nearest first."""
    out, up = [], card.with_name(field(card, "parent") + ".md")
    while up.is_file() and up != card and up not in out:
        out.append(up)
        up = card.with_name(field(up, "parent") + ".md")
    return out


RECORDS = "flow/"  # what flow writes all day as it works (tasks, cards, lessons): it makes no module "changed"


def content(files):
    """The files that make a module what it is, whatever their kind (a rules page is one module's whole content): the one
    answer to "did it change" (fingerprint, health_watch) and to "what is there to read" (health_look)."""
    return [f for f in files if not f.startswith(RECORDS)]


def fingerprint(root, card, files):
    """A module as it is now: the words of its card, but what is said of its health, and the content of its files, but
    flow's records. A class is its definition: the words of its card, the rules of every class above it, and which files are of
    it; what is in such a file is its module's, and whoever looks at a module holds it against its classes too."""
    words = [x for x in card.read_text(encoding="utf-8").splitlines() if not x.startswith(("judged:", "fits:", "gap:", "harm:"))]
    if key(card).startswith(CLASS):
        for up in above(card):
            words += [up.stem, field(up, "is"), field(up, "rules")]
        return hashlib.sha256("\n".join([*words, *sorted(content(files))]).encode()).hexdigest()[:12]
    h = hashlib.sha256("\n".join(words).encode())
    for f in sorted(content(files)):
        try:
            data = (Path(root) / f).read_bytes()
        except OSError:
            data = b""
        h.update(f"\0{f}\0{hashlib.sha256(data).hexdigest()}".encode())
    return h.hexdigest()[:12]


SAID = re.compile(r"^[\s>*`-]*RESULT\s*\|\s*([\w.:-]+)\s*\|\s*(?:(fits|not|unsure)\b|heavy\s+(\d+)\s*,\s*others\s+(\d+))\s*(?:\||$)([^|\n]*)\|?(.*)$", re.M)  # fits, not: reports from before 2026-12-23, which gave no counts
SEAL = re.compile(r"\n<!-- flow ([0-9a-f]{12}) (.*) -->\s*$")  # a report's last line: its own mark, and each module or class as it was when it was read


def verdicts(answer, mids):
    """What a checker's answer says of each id asked: {id: (fits | not | unsure, "2, 4", why, how many
    faults it lists; None: not counted, how the heavy ones end: harms(), [] when it did not say)}. fits: it called none heavy; not: at least one. Read from its RESULT lines alone; no line, or two that differ, is unsure."""
    out = {}
    for mid in mids:
        rows = set()
        for m in SAID.finditer(answer):
            _, word, heavy, others, broken, why = m.groups()
            if m.group(1) == mid:
                first, cut, rest = why.partition("|")  # reports from before 2026-12-26 have no field for how it ends
                end = harms(first) if cut else None
                why = why if end is None else rest
                rows.add((word or ("not" if int(heavy) else "fits"), ", ".join(re.findall(r"\d+", broken)), why.strip().strip("*`").strip(), None if word else int(heavy) + int(others), tuple(end or ())))
        out[mid] = rows.pop() if len(rows) == 1 else ("unsure", "", "", None, ())
    return out


HARMS = ("lost", "money", "leak", "locked", "guard", "silent")  # the six ways a heavy fault ends (health_look.WEIGHTS says each in words); the page has a word for each (HARM in board/health.js)


def harms(text):
    """The ends of a fault as a card's `harm:`, a line of proven.md or a checker writes them, comma-separated: [one of HARMS…];
    "-" is none; None: something else stands there."""
    said = [w for w in re.split(r"[\s,，、]+", re.sub(r"[(（][^)）]*[)）]", "", text).strip().strip("*`").lower()) if w and w != "-"]  # not shown to him
    return None if any(w not in HARMS for w in said) or not text.strip() else sorted(set(said), key=HARMS.index)


def sealed(words, now):
    return hashlib.sha256((words + now).encode()).hexdigest()[:12]


def stamp(root, prints, who, answer=""):
    """Keep a checker's answer word for word as a report: who, when, and the fingerprint of each module or class as it was when the
    checker began (prints: {id: fingerprint}). The report is the only place a verdict lives: nothing on a card, and no
    older report, can stand for the code as it is now. Returns its path in the project; "" when there is no answer."""
    if not answer:
        return ""
    words = f"# {', '.join(prints)}\n{time.strftime('%Y-%m-%d %H:%M')} · {who}\n\n{answer.strip()}\n"
    now = " ".join(f"{m}={p}" for m, p in prints.items())
    folder, at = Path(root) / REPORTS, time.time()
    folder.mkdir(parents=True, exist_ok=True)
    while True:  # several checkers end in the same second: the next free second, never over another's report
        path = folder / f"{time.strftime('%Y-%m-%d-%H%M%S', time.localtime(at))}.md"
        try:
            with open(path, "xb") as f:
                f.write(f"{words}\n<!-- flow {sealed(words, now)} {now} -->\n".encode())
            return path.relative_to(root).as_posix()
        except FileExistsError:
            at += 1


def reports(root):
    """The checkers' reports, newest first: [{"report", "by", "day", "whole", "prints", "says"}]. whole: it is as it was
    kept; one that was changed since proves nothing."""
    out = []
    for f in sorted((Path(root) / REPORTS).glob("*.md"), reverse=True):
        text = f.read_text(encoding="utf-8", errors="replace")
        end, head = SEAL.search(text), re.match(r"# (.*)\n(\S+) \S+ · (.*)\n", text)
        if not end or not head:
            continue
        prints = dict(x.split("=", 1) for x in end.group(2).split() if "=" in x)
        out.append({"report": REPORTS + f.name, "by": head.group(3), "day": head.group(2), "prints": prints,
                    "whole": sealed(text[:end.start()], end.group(2)) == end.group(1), "says": verdicts(text[:end.start()], prints)})
    return out


OPEN, REPAIRED, IF_CHANGED, FIXED, NOT_SEEN = "open", "repaired", "if-changed", "fixed", "not-seen"  # what doing its steps showed: happens today; who built it says repaired, nobody else did the steps again yet; only after a change made as the notes say; no more; could not be brought about


def proven(root):
    """The faults somebody really brought about, step by step (PROVEN, one line each: `PROVEN | <module or class:class> |
    open, repaired, if-changed, fixed or not-seen | <principles it breaks, or -> | <how it ends: HARMS, or -> | <what happens, one sentence> | <the file with the steps and what they showed>`):
    ({id: [{state, principles, harm, what, proof}]}, [lines that do not count, and why]). principles: None when the line does not say (lines from before 2026-12-26 lack the two fields; they count all the same). A line without its file proves nothing: it makes nothing
    red, and a fault said to be fixed without one is still open."""
    out, bad = {}, []
    p, cards = Path(root) / PROVEN, all_cards(root)
    for line in p.read_text(encoding="utf-8", errors="replace").splitlines() if p.is_file() else ():
        if not line.startswith("PROVEN"):
            continue
        x = [w.strip().strip("`") for w in line.split("|")]
        nums, end = ([int(n) for n in re.findall(r"\d+", x[3])], harms(x[4])) if len(x) == 7 else (None, [])
        if len(x) not in (5, 7) or x[2] not in (OPEN, REPAIRED, IF_CHANGED, FIXED, NOT_SEEN) or end is None:
            bad.append(f"not of the form PROVEN | id | state | principles | harm | what | file: {line[:80]}")
            if len(x) not in (5, 7) or x[2] not in (OPEN, REPAIRED):  # a wrong word for how it ends takes no red away
                continue
            end = []
        i, state, what, proof = x[1], x[2], x[-2], x[-1]
        if i not in cards:
            bad.append(f"no card of a module or class named {i}")
            continue
        if not proof or not (Path(root) / proof).is_file():
            bad.append(f"{i}: no file {proof or '(none named)'} that shows it")
            if state not in (FIXED, REPAIRED):
                continue
            state = OPEN
        out.setdefault(i, []).append({"state": state, "principles": nums, "harm": end, "what": what, "proof": proof})
    return out, bad


def _gap_parts(gap):
    """A card's `gap` as (the numbers of the principles it begins with, its words)."""
    m = re.match(r"\s*((?:\d+[\s,，、]*)+)[：:]\s*(.*)$", gap, re.S)  # not shown to him
    nums, text = (m[1], m[2]) if m else ("", gap)
    return [int(n) for n in re.findall(r"\d+", nums)], text.strip().strip("-").strip()


def copy_verdict(card, says, gap, harm=()):
    """Copy a checker's verdict onto the card (`fits`, `gap`, `harm`). A look puts a fault on the card and never takes one off: one
    look sees a part of what is there, so "none heavy this time" is no proof that a known fault went; who repaired it
    takes it off. What the board shows of the look itself is read from the report."""
    if says == "fits" and verdict(field(card, "fits")):
        return
    if says != "fits" and verdict(field(card, "fits")) == "no":  # what the card already tells of stays, behind the new
        old, ends = field(card, "gap"), harms(field(card, "harm")) or []
        (n1, new), (n2, had) = _gap_parts(gap), _gap_parts(old)
        if had and had not in new:
            nums = sorted(set(n1 + n2))
            gap = (", ".join(map(str, nums)) + "：" if nums else "") + "；".join(x for x in (new, had) if x)  # not shown to him
            harm = sorted({*harm, *ends}, key=HARMS.index)
    was = card.read_text(encoding="utf-8").splitlines()
    lines = [x for x in was if not x.startswith(("judged:", "fits:", "gap:", "harm:"))]
    at = next((i for i, x in enumerate(was) if x.startswith(("judged:", "fits:", "gap:", "state:"))), len(lines))  # where they stood
    lines[at:at] = [f"fits: {'yes' if says == 'fits' else 'no'}", f"gap: {gap}", f"harm: {', '.join(harm) or '-'}"]
    card.write_bytes(("\n".join(lines) + "\n").encode())


def gap_of(says, broken, why, *_):
    """A verdict as a card's `gap` holds it: the numbers of the principles first, as broken_principles reads them."""
    return "-" if says == "fits" else (f"{broken}：{why}" if broken else why) or "-"  # not shown to him


def judged(root, card, files, kept):
    """What the checker that did not build this module or class last said of it (kept: reports()): {"by", "day", "report",
    "whole", "holds", "says", "gap", "harm", "listed" (how many faults, None: not counted)}, or None when none has decided, or the last one was unsure where an older one said yes. holds: the report is whole, and is about the module as it is now."""
    i = key(card)
    seen = [r for r in kept if i in r["says"]]
    x = next((r for r in seen if r["says"][i][0] != "unsure"), None)
    if not x or (x is not seen[0] and x["says"][i][0] == "fits"):  # the last look was unsure: an older yes does not stand, an older no does
        return None
    says = x["says"][i][0]
    return {"by": x["by"], "day": x["day"], "report": x["report"], "whole": x["whole"], "says": says,
            "gap": gap_of(*x["says"][i]), "harm": list(x["says"][i][4]), "listed": x["says"][i][3],
            "holds": x["whole"] and x["prints"][i] == fingerprint(root, card, files)}


def class_kinds(root):
    """Mechanical checks of what he said a class is (2026-12-11): an abstract class is only a definition, so it holds
    no things itself and at least one class derives from it; a concrete class has at least one instance."""
    cards = sorted((root / "flow" / "classes").glob("*.md"))
    parents = {field(c, "parent") for c in cards}
    out = []
    for c in cards:
        kind, inst = field(c, "kind").split(" ")[0], [e for e in entries(c, "instances") if e != "-"]
        if kind not in ("abstract", "concrete"):
            out.append(f"{c.stem}: kind is not abstract or concrete")
        elif kind == "abstract" and inst:
            out.append(f"{c.stem}: abstract but lists instances of its own")
        elif kind == "abstract" and c.stem not in parents:
            out.append(f"{c.stem}: abstract but no class derives from it")
        elif kind == "concrete" and not inst:
            out.append(f"{c.stem}: concrete but no instance")
    return out


def count(root, folder, key, files):
    owner = owners(root, folder, key, files)
    nothing = [f"{card.stem}: {e}" for card in sorted((root / "flow" / folder).glob("*.md")) for e in entries(card, key)
               if e != "-" and not match(e, files)]
    missing = [f for f in files if f not in owner]
    twice = {f: sorted(c) for f, c in owner.items() if len(c) > 1}
    return missing, twice, nothing


def tracked(root):
    r = subprocess.run(["git", "-c", "core.quotepath=off", "ls-files", "-z"], cwd=root, capture_output=True, text=True)
    if r.returncode:  # not "no files": nothing can be said of the project
        raise OSError("git: " + r.stderr.strip()[:200])
    return counted(r.stdout.split("\0"))


def counted(names):
    """Of the files git names, now or at an old version, the ones that are measured: not what AIs made for him to look at."""
    return [f for f in names if f and not f.startswith(OUTPUT + "/")]


def uses_of(card):
    """The module ids a card's `uses:` names (a remark in brackets after an id is not an id)."""
    return {i for i, _ in items(field(card, "uses"))}


def faults(root):
    """What makes a module or class red, for its colour (health.label) and the first sentence (health_verdict) alike: ({id: [its lines of
    proven() that are open or repaired]}, [cards that cannot be read]). A card marked `state: broken` is a plain bug some task is at: his decision 37
    keeps those out of health; the map, the module's page and the task show it."""
    out, unread = {i: [p for p in ps if p["state"] in (OPEN, REPAIRED)] for i, ps in proven(root)[0].items()}, []
    for i, card in all_cards(root).items():
        try:
            field(card, "state")
        except (OSError, ValueError):
            unread.append(card.relative_to(root).as_posix())
    return {i: ps for i, ps in out.items() if ps}, unread


def class_rows(root, files, mod_of):
    """Each class card as data: {id: {name, parent, kind, instances, root, kind_problem, unowned}}.
    `unowned`: files among its instances that no module card holds. Mechanical."""
    root = Path(root)
    cards = sorted((root / "flow" / "classes").glob("*.md"))
    probs = {}
    for p in class_kinds(root):
        cid, _, why = p.partition(": ")
        probs.setdefault(cid, []).append(why)
    out = {}
    for c in cards:
        inst = [e for e in entries(c, "instances") if e != "-"]
        hit = sorted({f for e in inst for f in match(e, files)})
        parent = field(c, "parent") or "-"
        out[c.stem] = {"name": field(c, "name"), "parent": parent, "kind": (field(c, "kind").split(" ") or [""])[0],
                       "instances": len(inst), "files": len(hit), "root": parent == "-",
                       "kind_problem": probs.get(c.stem, []), "unowned": [f for f in hit if not mod_of.get(f)][:5]}
    return out
