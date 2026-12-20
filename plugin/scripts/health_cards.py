"""Part of the ruler (health.py): reads the project's cards. Which module and class cards each file belongs to, what
each card names (`files:`, `instances:`, `uses:`, `classes:`), mechanical checks of class kinds, and whether what an
independent AI said of a module still holds (judged). It only reads, but for stamp(), which writes that one line.
"""
import hashlib
import re
import subprocess
import time
from pathlib import Path

from documents import OUTPUT  # what AIs made for him to look at: not the project's code, never measured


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


def module_classes(root, files):
    """Each module card's `classes:` against the classes its files really belong to."""
    cls = owners(root, "classes", "instances", files)
    out = []
    for card in sorted((root / "flow" / "map").glob("*.md")):
        listed = set(e for e in entries(card, "classes") if e != "-")
        real = set()
        for e in entries(card, "files"):
            for f in match(e, files):
                real |= cls.get(f, set())
        if real - listed:
            out.append(f"{card.stem}: has files of {', '.join(sorted(real - listed))}, not in its classes")
        if listed - real:
            out.append(f"{card.stem}: lists {', '.join(sorted(listed - real))}, but no file of it")
    return out


def field(card, key):
    for line in card.read_text(encoding="utf-8").splitlines():
        if line.startswith(key + ":"):
            return line[len(key) + 1:].strip()
    return ""


def waits(card):
    """What a card's fault waits for the owner to decide (`waits:`), "" when it waits for nothing: an AI's to repair."""
    w = field(card, "waits").strip()
    return "" if w in ("", "-") else w


def verdict(text):
    """A card's `fits` as the AI wrote it: its first word (yes, no; "" when not written). The one reading of it, for
    the ruler and the board alike."""
    m = re.match(r"[A-Za-z]+", text.strip())  # "no（…）" or "no, …" reads as no; anything else ("not yet") is not judged
    return m.group(0).lower() if m and m.group(0).lower() in ("yes", "no") else ""


RECORDS = "flow/"  # what flow writes all day as it works (tasks, cards, lessons): it makes no module "changed"


def fingerprint(root, card, files):
    """A module as it is now: the words of its card (but `judged`) and the content of its files (but flow's records)."""
    words = [x for x in card.read_text(encoding="utf-8").splitlines() if not x.startswith("judged:")]
    h = hashlib.sha256("\n".join(words).encode())
    for f in sorted(f for f in files if not f.startswith(RECORDS)):
        try:
            data = (Path(root) / f).read_bytes()
        except OSError:
            data = b""
        h.update(f"\0{f}\0{hashlib.sha256(data).hexdigest()}".encode())
    return h.hexdigest()[:12]


def judged(root, card, files):
    """Who looked at this module without having built it (`judged: <fingerprint> <day> <who>`, written by stamp() for
    skill health): {"by", "day", "holds"}, or None when nobody did. holds: nothing of it changed since."""
    m = re.match(r"([0-9a-f]{12}) (\S+) (.+)", field(card, "judged"))
    return {"by": m.group(3), "day": m.group(2), "holds": m.group(1) == fingerprint(root, card, files)} if m else None


def stamp(root, mid, who):
    """Write on a module's card that an independent AI (who: its vendor and model) has just looked at it as it is now.
    False: no such card."""
    card = Path(root) / "flow" / "map" / f"{mid}.md"
    if not card.is_file():
        return False
    files = [f for f, ids in owners(Path(root), "map", "files", tracked(root)).items() if mid in ids]
    lines = [x for x in card.read_text(encoding="utf-8").splitlines() if not x.startswith("judged:")]
    at = next((i + 1 for i, x in enumerate(lines) if x.startswith("fits:")), len(lines))
    lines.insert(at, f"judged: {fingerprint(root, card, files)} {time.strftime('%Y-%m-%d')} {who}")
    card.write_bytes(("\n".join(lines) + "\n").encode())
    return True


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
    owner, nothing = {}, []
    for card in sorted((root / "flow" / folder).glob("*.md")):
        for e in entries(card, key):
            hit = match(e, files)
            if not hit and e != "-":
                nothing.append(f"{card.stem}: {e}")
            for f in hit:
                owner.setdefault(f, set()).add(card.stem)
    missing = [f for f in files if f not in owner]
    twice = {f: sorted(c) for f, c in owner.items() if len(c) > 1}
    return missing, twice, nothing


def tracked(root):
    r = subprocess.run(["git", "-c", "core.quotepath=off", "ls-files", "-z"], cwd=root, capture_output=True, text=True)
    if r.returncode:  # not "no files": nothing can be said of the project
        raise OSError("git: " + r.stderr.strip()[:200])
    return [f for f in r.stdout.split("\0") if f and not f.startswith(OUTPUT + "/")]


def uses_of(card):
    """The module ids a card's `uses:` names (a remark in brackets after an id is not an id)."""
    return {i for i, _ in items(field(card, "uses"))}


def class_rows(root, files, mod_of):
    """Each class card as data: {id: {name, parent, kind, instances, root, fits, gap, kind_problem, unowned}}.
    `unowned`: files among its instances that no module card holds. Mechanical; whether it fits is the AI's word on the card."""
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
                       "fits": verdict(field(c, "fits")), "gap": field(c, "gap"), "waits": waits(c),
                       "kind_problem": probs.get(c.stem, []), "unowned": [f for f in hit if not mod_of.get(f)][:5]}
    return out
