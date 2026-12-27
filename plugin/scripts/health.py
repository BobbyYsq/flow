"""The ruler (his decision 37): measures a project against its own cards, and reports. Mechanical only (decision 30):
it counts and compares; whether a difference means the code or the card is wrong is the AI's call. It never blocks
anything and always exits 0; what it cannot read it names and moves on (an error means one more remark, never a
dead end). The one judgment here is not its own: a module's or class's verdict is read from a checker's report. Reading cards is in health_cards.py, reading code in health_code.py; this file puts them together and
labels; health_say.py prints it and compares two measures, health_look.py asks the checker, health_board.py is what the board shows.
Every health*.py is the ruler: after any change run tools/ruler_exam.py and add a line to flow/ruler-approved.md (flow/how-we-build.md,
"测试"), else no version of flow can be released.

    python3 health.py [project folder] [--json]
    python3 health.py [project folder] --base <git ref>   # what changed since that commit (e.g. develop)
    python3 health.py [project folder] --to-check [--base <git ref>]   # what nobody independent has looked at as it is
    python3 health.py [project folder] --look <module | class:<class>> [...]   # skill health: ask the checker the owner chose
    python3 health.py [project folder] --broke <task>   # skill check: whether the task broke something that worked, from the report of its check into its header

What it measures:
- every tracked file is in exactly one module card (`files:`) and one class card (`instances:`); class kinds; each
  module's `classes:` against its files' classes; each class: its parent, whether it is a root, its instances;
- calls between modules: the project's own files each file imports, runs or loads (health_code.py says in which
  languages), grouped by module, against the module card's `uses:` (principle 3). An import of a module the card does not name is "extra" (with
  file:line); a named module with no import seen is "not seen" (it may be used over the network); a named module that has no card is "ghosts";
  modules that call each other round are a "cycle";
- size: lines and letters of each code file; past LIMIT lines or LETTERS letters it is "oversize" (principle 9). Vendored code is not counted;
- repeated code: the same 8 lines in 3 places or more (principle 5).
Each module and class gets a label, with the reasons (label): red only for a fault somebody really brought about, orange for a
hazard (counted here, or said by an AI that looked: it finds faults well and weighs them badly, 2026-12-23: 3 of 7 known heavy ones),
else ok. `shown`, what he sees (SHOWN), is ok only when an AI that did not build it has looked at it as it is now
(health_cards.judged), else changed or unseen. ok means looked at and none of these found, no promise.

A card entry is a path, a glob (`src/*.js`, `docs/**`) or a folder (`data/` or `data`); words before it are ignored
(`看板服务 server.py`); a bare file name matches every tracked file of that name. An entry that matches no tracked file
is listed (maybe a thing that is not a file, maybe a typo).
"""
import re
import subprocess
from pathlib import Path

from health_cards import CLASS, IF_CHANGED, OPEN, REPAIRED, class_rows, counted, faults, field, files_of, harms, judged, module_classes, owners_of, proven, reports, tracked, uses_of, verdict, waits
from health_code import CODE, VENDOR, calls, cycles, dups, ext_of, lines_of, size_of

LIMIT = 500  # lines; principle 9 ("small files"): an AI must read a file whole before changing it
LETTERS = 30000  # 500 lines of 60 letters: the same size, however the lines are cut
# which of numbers() measures which principle of the rules page's table (the board shows them under it); a file in
# no module or class is not a principle's measure: the board lists those files on their own
RULERS = {3: ("extra", "cycles"), 5: ("dups",), 6: ("roots",), 9: ("oversize",)}


def measure(root, files=None):
    """The whole measure, as data (the board reads this). Never raises: what fails is named in `cannot`."""
    root = Path(root)
    out = {"modules": {}, "classes": {}, "cycles": [], "dups": [], "unmapped": [], "twice": {}, "noclass": [], "unread": [],
           "cannot": [], "limit": LIMIT, "unproven": []}
    try:
        files = files if files is not None else tracked(root)
        fileset = set(files)
        mod_of, cls_of = owners_of(root, files)
        out["noclass"] = [f for f in files if not cls_of.get(f)]
        cards = {c.stem: c for c in sorted((root / "flow" / "map").glob("*.md"))}
        kept, own = reports(root), files_of(mod_of, cls_of)
        shown, out["unproven"] = proven(root)
        red, _ = faults(root)
        for mid, card in cards.items():
            out["modules"][mid] = {"declared": sorted(uses_of(card)), "actual": {}, "lines": 0, "files": 0, "oversize": [],
                                   "unread": [], "faults": red.get(mid, []),
                                   "proven": shown.get(mid, []), **stands(root, card, own.get(mid, []), kept)}
        for f in files:
            owners = mod_of.get(f, set())
            if not owners:
                out["unmapped"].append(f)
                continue
            if len(owners) > 1:
                out["twice"][f] = sorted(owners)
            mid = sorted(owners)[0]
            m = out["modules"][mid]
            m["files"] += 1
            if ext_of(f) not in CODE or VENDOR.search(f):
                continue
            n = lines_of(root, f)
            m["lines"] += n
            size = size_of(root, f)
            if n > LIMIT or size > LETTERS:
                m["oversize"].append({"file": f, "lines": n, "letters": size})
            targets = calls(root, f, files, fileset)
            if targets is None:  # a language it cannot read, or a file it could not parse: its calls are unknown
                m["unread"].append(f)
                out["unread"].append(f)
                continue
            for line, t in sorted(set(targets)):  # `from x import a, b` is one call
                for other in sorted(mod_of.get(t, set())):
                    where = m["actual"].setdefault(other, [])
                    if other != mid and f"{f}:{line}" not in where:
                        where.append(f"{f}:{line}")
        for m in out["modules"].values():
            m["actual"] = {k: v for k, v in m["actual"].items() if v}
        for mid, m in out["modules"].items():
            m["extra"] = {k: v for k, v in sorted(m["actual"].items()) if k not in m["declared"]}
            m["ghosts"] = [d for d in m["declared"] if d not in out["modules"]]
            m["not_seen"] = [d for d in m["declared"] if d not in m["actual"] and d not in m["ghosts"]]
            m["uses"] = len(set(m["declared"]) | set(m["actual"]))
            # False: a call outside the card was seen; None: some code's calls could not be read, so it cannot say
            m["matches"] = False if m["extra"] else (None if m["unread"] else True)
        out["cycles"] = cycles({mid: m["actual"] for mid, m in out["modules"].items()})
        out["dups"] = dups(root, files)
        for d in out["dups"]:
            d["modules"] = sorted({sorted(mod_of[f])[0] for f in (w.rsplit(":", 1)[0] for w in d["at"]) if mod_of.get(f)})
        out["classes"] = class_rows(root, files, mod_of)
        for cid, c in out["classes"].items():
            c.update(proven=shown.get(CLASS + cid, []), faults=red.get(CLASS + cid, []), **stands(root, root / "flow" / "classes" / f"{cid}.md", own.get(CLASS + cid, []), kept))
        for w in module_classes(root, files) if out["classes"] else []:  # no class cards yet: nothing to compare with
            mid, _, why = w.partition(": ")
            out["modules"][mid].setdefault("misclassed", []).append(why)
        label(out)
    except Exception as e:  # a ruler never stops the work: say what failed and go on
        out["cannot"].append(f"{type(e).__name__}: {e}")
    return out


def stands(root, card, files, kept):
    """What is said of a module or a class: {fits, gap, harm, waits} as its card has them, words (whose the gap is: card or report), and judged. A checker's no that still holds
    counts, whatever the card says; so does a gap that names principles it breaks."""
    x = {"fits": verdict(field(card, "fits")), "gap": field(card, "gap"), "harm": harms(field(card, "harm")), "words": "card", "waits": waits(card), "judged": judged(root, card, files, kept)}
    if x["judged"] and x["judged"]["holds"] and x["judged"]["says"] == "not":
        if x["fits"] != "no" or not broken_principles(x["gap"]):  # a card that says no itself may say it in plainer words; it never says less than no
            x["gap"], x["harm"], x["words"] = x["judged"]["gap"], x["judged"]["harm"] or None, "report"
        x["fits"] = "no"
    elif x["fits"] == "yes" and broken_principles(x["gap"]):
        x["fits"] = "no"
    return x


def reason(text):
    """A label's reason: a short Chinese word the board shows him translated (words.SAYERS lists this name, so the
    board's word lists count it)."""
    return text


# the reasons a label gives; health_watch tells by them how a fault went, so they are written once, here
CALLS, GHOSTS, SHOWN_TRUE = reason("卡上没写的调用"), reason("卡上写了不存在的模块"), reason("有证实过的毛病，还没修")
MENDED, NOTED, ONCE_CHANGED = reason("修好了，等没参与的 AI 确认"), reason("AI 看出的，不急着修"), reason("照说明加新功能会坏")
MISCLASSED, KIND = reason("卡上的类和文件对不上"), reason("种类用错")
TOO_BIG, CYCLE, DUPS, UNREAD, UNOWNED = reason("太大"), reason("互相调用"), reason("重复的代码"), reason("没法全量"), reason("有文件不归任何模块")
NEW_ROOT = reason("新加的根类")
NEVER_SEEN, CHANGED, NO_REPORT = reason("从没查过"), reason("改过，还没复查"), reason("没有对得上的检查报告")  # why nothing found is not yet healthy; the first two are the page's own words for the two gray kinds
OF_THE_CARD = (GHOSTS, MISCLASSED, KIND, UNOWNED)  # goes away by changing a card only
THE_AIS_WORD = (SHOWN_TRUE, MENDED, NOTED, ONCE_CHANGED)  # goes away by what an AI says; the reasons in neither go away by changing the code (CALLS also by writing
# the call on its card: health_watch.gone looks which); a new reason: decide here which it is, and, if the comparison has better words for it than the label, take it into health_say.TOLD (else it is said by the label)


def unseen(x):
    """Why a module or class in which nothing was found is not healthy yet: nobody independent said it fits, as it is now. "" when one did."""
    j = x["judged"]
    return NEVER_SEEN if not j or x["fits"] == "" else "" if j["holds"] else CHANGED if j["whole"] else NO_REPORT


def label(h):
    """Each module's and class's label and reasons: the one place a colour is decided (his yes: 2026-12-24, and 2026-12-25 for the hazards, which were green before). In words it is in
    skill health (skills/health/SKILL.md, Labels) and on the page (LABELS in board/health.js): the three are changed together. problem: a fault somebody really brought about, until an
    AI that did not repair it saw it gone (health_cards.faults); warn, a hazard: what is counted here, what a
    checker or its card says does not fit (NOTED), and what breaks once a feature is added (ONCE_CHANGED). How many small things a report lists is
    only said beside it. A hazard comes before "changed": what is known counts for more than that it was not looked at again. The reasons are short words the board translates. NEW_ROOT is added by the board's half (health_board.board), which knows the last version's roots."""
    def put(x, red, orange):
        x["reasons"] = [w for w, yes in (*red, *orange) if yes]
        x["label"] = "problem" if any(yes for _, yes in red) else "warn" if x["reasons"] else "ok"
        x["unjudged"] = unseen(x)
        x["problems"] = problems(x)
        x["shown"] = x["label"] if x["label"] != "ok" or not x["unjudged"] else "changed" if x["unjudged"] == CHANGED else "unseen"
    def red(x):  # health_cards.faults, which the first sentence counts too: another kind of red goes in there
        return (SHOWN_TRUE, any(p["state"] == OPEN for p in x["faults"])), (MENDED, any(p["state"] == REPAIRED for p in x["faults"]))
    def hazards(x):  # what an AI said, of a module and a class alike
        return (NOTED, x["fits"] == "no"), (ONCE_CHANGED, any(p["state"] == IF_CHANGED for p in x["proven"]))
    for mid, m in h["modules"].items():
        put(m, red(m),
            [(CALLS, m["extra"]), (GHOSTS, m["ghosts"]), (TOO_BIG, m["oversize"]), (CYCLE, any(mid in c["modules"] for c in h["cycles"])),
             (DUPS, any(mid in d["modules"] for d in h["dups"])), (UNREAD, m["unread"]), (MISCLASSED, m.get("misclassed")), *hazards(m)])
    for c in h["classes"].values():
        put(c, red(c), [(KIND, c["kind_problem"]), (UNOWNED, c["unowned"]), *hazards(c)])
    return h


BREAKS = {CALLS: [3], GHOSTS: [3], CYCLE: [3], DUPS: [5], TOO_BIG: [9], KIND: [6], NEW_ROOT: [6]}  # which principle a thing the ruler counts breaks; the rest (a card that does not match, code it cannot read) breaks none


def counted_problem(why):
    """What the ruler counted, as one of problems()."""
    return {"state": "counted", "principles": BREAKS.get(why, []), "harm": [], "what": why, "proof": ""}


def problems(x):
    """Every known fault of a module or class in one form, for the page and for each principle's count alike: [{state (open, repaired,
    if-changed; noted: an AI's word; counted: the ruler's), principles, harm (None: not written down), what, proof; words: noted alone, "card" when the sentence is the card's, which
    has a translation the page takes instead}], the red ones first. A card whose gap names
    principles and says no more (`4, 7：-`) leaves the words to its lines in proven.md: not told twice."""
    out = [p for s in (OPEN, REPAIRED, IF_CHANGED) for p in x["proven"] if p["state"] == s]
    if x["fits"] == "no":
        nums = broken_principles(x["gap"])
        what = re.split("[：:]", x["gap"], maxsplit=1)[1].strip().strip("-") if nums else x["gap"]  # not shown to him
        if what or not nums <= {n for p in out for n in p["principles"] or []}:
            out.insert(sum(p["state"] in (OPEN, REPAIRED) for p in out), {"state": "noted", "principles": sorted(nums) or None, "harm": x["harm"], "words": x["words"], "what": what, "proof": (x["judged"] or {}).get("report", "")})
    return out + [counted_problem(why) for why in x["reasons"] if why not in THE_AIS_WORD]


def who(x):
    """Who settles a module's or class's problem: "" (no problem), "owner" (its card says what waits for his decision), "ai"."""
    return "" if x["label"] != "problem" else "owner" if x["waits"] else "ai"


def broken_principles(gap):
    """The principle numbers a card's `gap` names first ("2, 4：…", "原则 2、4：…" → {2, 4}): written by the AI, read mechanically."""
    m = re.match(r"\s*(?:违反)?\s*(?:原则|principles?)?\s*([\d\s,，、]+)[：:]", gap or "")  # not shown to him
    return {int(n) for n in re.findall(r"\d+", m.group(1))} if m else set()


SHOWN = ("problem", "warn", "changed", "unseen", "ok")  # what he sees of a module or a class, the first that holds; the page has a word and a colour for each (LABELS in board/health.js; tests/labels_walk.py holds the two together)


def numbers(h):
    """The few numbers a version is remembered by (the health page's 「变化」)."""
    ms, cs = h.get("modules", {}).values(), h.get("classes", {}).values()
    return {"extra": sum(len(m["extra"]) for m in ms), "oversize": sum(len(m["oversize"]) for m in ms),
            "cycles": len(h.get("cycles", [])), "dups": len(h.get("dups", [])),
            "roots": sum(1 for c in cs if c["root"]), "unread": len(h.get("unread", [])),
            "unmapped": len(h.get("unmapped", [])), "twice": len(h.get("twice", {})), "noclass": len(h.get("noclass", [])),
            "modules": {k: sum(1 for m in ms if m.get("shown") == k) for k in SHOWN},
            "classes": {k: sum(1 for c in cs if c.get("shown") == k) for k in SHOWN}}


def at(root, ref):
    """The measure of the project as it was at a commit (read from git, the working folder untouched)."""
    import tarfile, tempfile, io
    names = subprocess.run(["git", "-c", "core.quotepath=off", "ls-tree", "-r", "-z", "--name-only", ref], cwd=root,
                           capture_output=True, text=True)
    if names.returncode:
        return {"cannot": [f"no commit {ref}: {names.stderr.strip()}"], "modules": {}}
    blob = subprocess.run(["git", "archive", "--format=tar", ref], cwd=root, capture_output=True).stdout
    with tempfile.TemporaryDirectory() as t:
        with tarfile.open(fileobj=io.BytesIO(blob)) as tar:
            tar.extractall(t, filter="data") if hasattr(tarfile, "data_filter") else tar.extractall(t)
        return measure(t, counted(names.stdout.split("\0")))


if __name__ == "__main__":
    try:
        import health_say  # what an AI types: asking and printing
        health_say.main()
    except Exception as e:  # a ruler never stops the work (decision 30): say what failed, exit 0
        print(f"could not measure: {type(e).__name__}: {e}")
