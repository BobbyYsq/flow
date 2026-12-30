"""Who watches the ruler, and how a fault went (module health-board; his decision 40). Mechanical, only reports:

- tampered(): the ruler's own files against the marks flow was published with (plugin/ruler.json, written by the
  release): a ruler changed on this computer cannot be believed;
- touched(), gone(): the faults of the last version that are no longer there, and whether the code changed or only the
  words on a card did;
- unplanned(): commits since the last version that name no task and are no small change (`quick:`, an undo)."""
import hashlib
import io
import json
import re
import subprocess
import tarfile
import tempfile
from pathlib import Path

from health import CALLS, MENDED, OF_THE_CARD, SHOWN_TRUE, THE_AIS_WORD
from health_cards import IF_CHANGED, OPEN, REPAIRED, content, owners_of
from health_code import RULER

STANDS = (OPEN, REPAIRED, IF_CHANGED)  # a line of proven.md that says a fault is there; it goes by saying otherwise, never by going itself
HERE = Path(__file__).resolve().parent
MARKS = HERE.parent / "ruler.json"


def marks(folder=HERE):
    """Each of the ruler's files and its fingerprint, as they are now in this folder (plugin/scripts/ or tools/)."""
    return {f.name: hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(Path(folder).glob("*.py")) if re.search(RULER, f.resolve().as_posix()) or re.search(RULER, f"plugin/scripts/{f.name}")}


def tampered():
    """The ruler's files that are not as published; [] when all are, or when this flow was not put in from a release
    (a folder of someone changing flow carries no marks)."""
    try:
        was = json.loads(MARKS.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    now = marks()
    return sorted(f for f in was.keys() | now.keys() if was.get(f) != now.get(f))


def _git(root, *args):
    r = subprocess.run(["git", "-c", "core.quotepath=off", *args], cwd=root, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode:  # never "nothing changed": the page says it could not be told
        raise OSError(f"git {args[0]}: {r.stderr.strip()[:200]}")
    return r.stdout


def touched(root, tag):
    """The modules and classes with a file changed since this version that is not a flow record (health_cards.content): {"modules": [...], "classes": [...]}."""
    files = content(f for f in _git(root, "diff", "--name-only", "--no-renames", "-z", tag, "--").split("\0") if f)
    with tempfile.TemporaryDirectory() as t:  # by the cards of then too: a file that went is on none of today's
        had = _git(root, "ls-tree", "--name-only", tag, "flow/map", "flow/classes").split()  # a version from before one of them has only the other
        if had:
            blob = subprocess.run(["git", "archive", "--format=tar", tag, *had], cwd=root, capture_output=True, check=True).stdout
            with tarfile.open(fileobj=io.BytesIO(blob)) as tar:
                tar.extractall(t, filter="data") if hasattr(tarfile, "data_filter") else tar.extractall(t)
        both = [owners_of(root, files), owners_of(t, files)]
    return {k: sorted({i for o in both for ids in o[n].values() for i in ids}) for n, k in enumerate(("modules", "classes"))}


def faults(h):
    """What a version is remembered by to say later how its faults went: {modules: {id: {reasons, extra, shown}}, classes: …}.
    shown: what each fault somebody brought about does, as proven.md says it: one of several may go."""
    return {k: {i: {"reasons": x["reasons"], "extra": sorted(x.get("extra", {})), "shown": [p["what"] for p in x.get("proven", []) if p["state"] in STANDS]} for i, x in h[k].items() if x["reasons"]}
            for k in ("modules", "classes")}


def gone(was, h, moved):
    """Faults of the last version no longer there: [{kind, id, reason, how, what (a line taken out of proven.md: what it said, else "")}]. how: "code" (its files changed), "card"
    (only the words on its card), "judged" (its code changed, and an independent AI then found it to fit), "claimed"
    (its code changed, and so far only who changed it says it fits),
    "left" (the module or class itself is no longer there). A fault of the card itself, and a call that was outside the
    card and is still in the code, went by the card, whatever else changed: never "code" when that is not what did it."""
    out = []
    for kind in ("modules", "classes"):
        for i, x in was.get(kind, {}).items():
            now = h[kind].get(i)
            told = {p["what"] for p in (now or {}).get("proven", [])}
            out += (lost := [{"kind": kind, "id": i, "reason": SHOWN_TRUE, "how": "card", "what": w} for w in x.get("shown", []) if now and w not in told])
            for why in x["reasons"]:
                if lost and why in (SHOWN_TRUE, MENDED):  # said above, line by line
                    continue
                if now and (why in now["reasons"] or why == SHOWN_TRUE and MENDED in now["reasons"]):  # repaired, not confirmed: still there
                    continue
                how = "left" if not now else "code" if i in moved[kind] else "card"
                if now and (why in OF_THE_CARD or why == CALLS and set(x["extra"]) & set(now["actual"])):
                    how = "card"
                elif how == "code" and why in THE_AIS_WORD:
                    how = "judged" if not now["unjudged"] else "claimed"
                out.append({"kind": kind, "id": i, "reason": why, "how": how, "what": ""})
    return out


def unplanned(root, tag, n=20):
    """Commits since this version that changed the project (more than its flow records) and name no task (its id first
    in the message, or its file in the same commit; skill do) nor are marked as a small change: {count, newest: [{id,
    date, what}]}. It says what the commit does not say, not that nobody approved it."""
    out, ids = [], {f.stem for f in (Path(root) / "flow" / "tasks").glob("*.md")} - {"fixes"}
    for c in _git(root, "log", "--no-merges", "--name-only", "--format=%x01%h%x00%cs%x00%s%x00", f"{tag}..HEAD").split("\1")[1:]:
        i, date, what, files = c.split("\0", 3)
        files = files.split("\n")
        tasks = [f for f in files if re.fullmatch(r"flow/tasks/(?!fixes\.md$)[^/]+\.md", f)]
        first = re.split(r"[\s:：]", what, maxsplit=1)[0]  # not shown to him: the task's id ends there
        known = tasks or first in ids or re.match(r"(quick:|Revert )", what)
        if known or not any(f and f != "CHANGELOG.md" for f in content(files)):
            continue
        out.append({"id": i, "date": date, "what": what})
    return {"count": len(out), "newest": out[:n]}
