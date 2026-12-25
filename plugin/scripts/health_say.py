"""Part of the ruler (health.py): what an AI types and reads. The commands (main; health.py lists them), a measure printed
in words, and what changed between two measures (compare)."""
import json
import subprocess
import sys
from pathlib import Path

import health_look
from health import BROKEN, CALLS, CYCLE, DUPS, GHOSTS, LETTERS, LIMIT, MENDED, MISCLASSED, NOTED, SHOWN_TRUE, TOO_BIG, UNREAD, at, measure, who
from health_cards import CLASS, class_kinds, count, module_classes, tracked
from health_code import CHECKS

TOLD = {BROKEN, CALLS, CYCLE, DUPS, GHOSTS, MISCLASSED, NOTED, TOO_BIG, UNREAD}  # a module's reasons compare() has better words for than the label's; any other is said as it is


def compare(old, new):
    """(worse, better, sizes) between two measures: mechanical; the AI judges. Size alone is neither. One that was not measured
    whole is worse, and nothing else is said: half a measure would read as nothing wrong."""
    half = [f"nothing is compared, {when} could not be measured: {'; '.join(h['cannot'])}" for h, when in ((old, "the project then"), (new, "the project now")) if h.get("cannot")]
    if half:
        return half, [], []
    worse, better, sizes = [], [], []
    for mid in sorted(set(old.get("modules", {})) | set(new.get("modules", {}))):
        o, n = old["modules"].get(mid), new["modules"].get(mid)
        if not o or not n:
            sizes.append(f"{mid}: module {'gone' if o else 'new'}")
            if not n:
                continue
            o = {"extra": {}, "oversize": [], "lines": 0}
        for key, what in (("ghosts", "its card names modules that do not exist"), ("misclassed", "its card's classes"), ("unread", "cannot be read whole")):
            worse += [f"{mid}: {what}: {x}" for x in n.get(key, []) if x not in o.get(key, [])]
            better += [f"{mid}: no longer: {what}: {x}" for x in o.get(key, []) if x not in n.get(key, [])]
        if n["fits"] == "no" and o.get("fits") != "no":
            worse.append(f"{mid}: does not fit now: {n['gap']}")
        if n["fits"] != "no" and o.get("fits") == "no":
            better.append(f"{mid}: no longer: does not fit: {o['gap']}")
        if BROKEN in n["reasons"] and BROKEN not in o.get("reasons", ()):
            worse.append(f"{mid}: its card is marked broken now")
        for other in sorted(set(n["extra"]) - set(o["extra"])):
            worse.append(f"{mid} now uses {other}, not in its card: {', '.join(n['extra'][other][:3])}")
        for other in sorted(set(o["extra"]) - set(n["extra"])):
            better.append(f"{mid} no longer uses {other} outside its card")
        ob = {x["file"]: (x["lines"], x["letters"]) for x in o["oversize"]}
        nb = {x["file"]: (x["lines"], x["letters"]) for x in n["oversize"]}
        for f in sorted(nb):
            if f not in ob:
                worse.append(f"{f}: {nb[f][0]} lines, {nb[f][1]} letters, past {LIMIT} or {LETTERS} now")
            elif nb[f][0] > ob[f][0] or nb[f][1] > ob[f][1]:
                worse.append(f"{f}: {ob[f]} -> {nb[f]} lines and letters (already past {LIMIT} or {LETTERS}, grew)")
        for f in sorted(set(ob) - set(nb)):
            better.append(f"{f}: under {LIMIT} lines and {LETTERS} letters now")
        if n["lines"] != o["lines"]:
            sizes.append(f"{mid}: {o['lines']} -> {n['lines']} lines of code")
    oc = {tuple(c["modules"]) for c in old.get("cycles", [])}
    for c in new.get("cycles", []):
        if tuple(c["modules"]) not in oc:
            worse.append(f"modules now call each other round: {', '.join(c['modules'])} ({c['where'][0]})")
    for c in oc - {tuple(c["modules"]) for c in new.get("cycles", [])}:
        better.append(f"no longer call each other round: {', '.join(c)}")
    def pieces(h):  # by the files they are in: line numbers move; two pieces in the same files count as two
        out = {}
        for d in h.get("dups", []):
            out.setdefault(frozenset(w.rsplit(":", 1)[0] for w in d["at"]), []).append(d)
        return out
    od, nd = pieces(old), pieces(new)
    for at_ in od.keys() | nd.keys():
        was, now = od.get(at_, []), nd.get(at_, [])
        if len(now) > len(was):
            worse += [f"the same {d['lines']} lines in {len(d['at'])} places now: {', '.join(d['at'][:4])}" for d in now[len(was):]]
        elif len(now) < len(was):
            better.append(f"{len(was) - len(now)} repeated piece(s) less in: {', '.join(sorted(at_)[:4])}")
    oroots = {c for c, x in old.get("classes", {}).items() if x["root"]}
    for c, x in sorted(new.get("classes", {}).items()):
        if x["root"] and oroots and c not in oroots:  # no class cards before: a first class map adds no roots
            worse.append(f"class {c} is a new root (principle 6: derive from an existing class unless nothing fits)")
        if x["fits"] == "no" and old.get("classes", {}).get(c, {}).get("fits") != "no":
            worse.append(f"class {c}: does not fit now: {x['gap']}")
        was = old.get("classes", {}).get(c, {}).get("reasons", [])
        worse += [f"class {c}: {why}" for why in added(x["reasons"], was) if why != NOTED]  # said above, with what does not fit
        better += [f"class {c}: no longer: {why}" for why in was if why not in x["reasons"]]
    for key, what in (("unmapped", "in no module"), ("noclass", "in no class"), ("twice", "in two modules")):
        o, n = set(old.get(key, [])), set(new.get(key, []))
        worse += [f"{what} now: {', '.join(sorted(n - o)[:10])}"] if n - o else []
        better += [f"no longer {what}: {', '.join(sorted(o - n)[:10])}"] if o - n else []
    for mid, m in new.get("modules", {}).items():
        worse += [f"{mid}: {why}" for why in added(m["reasons"], old.get("modules", {}).get(mid, {}).get("reasons", [])) if why not in TOLD]
    return worse, better, sizes


def added(now, was):
    """The reasons that are new; a proven fault that is repaired and waits to be confirmed is no new one."""
    return [w for w in now if w not in was and not (w == MENDED and SHOWN_TRUE in was)]


def main():
    if "--broke" in sys.argv:
        i = sys.argv.index("--broke")
        return health_look.broke(Path(sys.argv[1] if i > 1 else ".").resolve(), (sys.argv[i + 1:] or [""])[0])
    if "--look" in sys.argv:
        i = sys.argv.index("--look")
        root = Path(sys.argv[1] if i > 1 else ".").resolve()
        health_look.look(root, sys.argv[i + 1:])
        files = tracked(root)
        print(f"next: {len(health_look.to_check(root, measure(root, files), files))} modules and classes still not looked at. Tidying a whole project: change nothing until all are looked at and the owner approved one plan. "
              "Go through every fault listed; a heavy one, called so or not, is brought about first, then repaired with skill fix if the plan covers it; do not look again.")
        return None
    args = [a for i, a in enumerate(sys.argv[1:], 1) if not a.startswith("--") and sys.argv[i - 1] != "--base"]
    root = Path(args[0] if args else ".").resolve()
    try:
        files = tracked(root)
    except OSError as e:
        print(f"cannot list the project's files ({e}); nothing measured")
        return
    h = measure(root, files)
    if "--to-check" in sys.argv:
        try:
            rows = health_look.to_check(root, h, files, sys.argv[sys.argv.index("--base") + 1] if "--base" in sys.argv[:-1] else None)
        except ValueError as e:
            return print(f"cannot tell what is to be checked: {e}")
        print(f"not looked at by an independent AI as they are now: {len(rows)} modules and classes (skill health)")
        for mid, why, n, fault in rows:
            print(f"  {mid}: {why}; about {n} letters" + ("; its card notes a fault: read it before you change that part" if fault else ""))
        return
    if "--base" in sys.argv:
        i = sys.argv.index("--base")
        ref = sys.argv[i + 1] if i + 1 < len(sys.argv) else "develop"
        try:
            old = at(root, ref)
        except Exception as e:  # never stops the work
            old = {"cannot": [f"{type(e).__name__}: {e}"], "modules": {}}
        worse, better, sizes = compare(old, h)
        print(f"since {ref}: {len(worse)} worse, {len(better)} better (the AI judges each: code or card to change)")
        for w in worse:
            print("  worse:  " + w)
        for b in better:
            print("  better: " + b)
        for z in sizes:
            print("  size:   " + z)
        there = subprocess.run(["git", "-c", "core.quotepath=off", "diff", "--name-only", "--no-renames", "--diff-filter=MD", ref], cwd=root, capture_output=True, text=True).stdout
        for f in filter(CHECKS.search, there.splitlines()):
            print("  check changed: " + f + " (tell the owner at handing back: what changed in it, and that it still finds what it found)")
        return
    if "--json" in sys.argv:
        print(json.dumps(h, ensure_ascii=False, indent=1))
        return
    print(f"tracked files: {len(files)}")
    for folder, key, what in (("map", "files", "module"), ("classes", "instances", "class")):
        missing, twice, nothing = count(root, folder, key, files)
        print(f"\n{what}: {len(files) - len(missing)} covered, {len(missing)} in no {what}, {len(twice)} in two or more")
        for f in missing[:50]:
            print(f"  no {what}: {f}")
        for f, c in list(twice.items())[:50]:
            print(f"  twice: {f} -> {', '.join(c)}")
        for n in nothing[:50]:
            print(f"  matches no file (a thing, or a typo?): {n}")
    kinds = class_kinds(root)
    print(f"\nclass kinds: {len(kinds)} problems (abstract: a definition only, no things of its own, at least one class")
    print("  derived from it; concrete: at least one instance)")
    for k in kinds:
        print("  " + k)
    wrong = module_classes(root, files)
    print(f"\nmodule classes: {len(wrong)} module cards whose classes do not match their files")
    for w in wrong:
        print("  " + w)
    print(f"\nmodules that call each other round (principle 3): {len(h['cycles'])}")
    for c in h["cycles"]:
        print(f"  {', '.join(c['modules'])}: {'; '.join(c['where'][:4])}")
    print(f"\nrepeated code (principle 5: the same 8 lines in 3 places or more): {len(h['dups'])}")
    for d in h["dups"][:30]:
        print(f"  {d['lines']} lines x{len(d['at'])}: {', '.join(d['at'][:6])}")
    roots = sorted(c for c, x in h["classes"].items() if x["root"])
    print(f"\nroot classes (principle 6): {len(roots)}: {', '.join(roots)}")
    bad = {k: v for k, v in [*h["modules"].items(), *h["classes"].items()] if v.get("label") != "ok"}
    unseen = [k for k, m in [*h["modules"].items(), *((CLASS + c, x) for c, x in h["classes"].items())] if m.get("unjudged")]  # as --to-check counts them, whatever colour they have
    print(f"\nnot looked at by an independent AI as they are now: {len(unseen)} modules and classes: {', '.join(unseen)}")
    print(f"\nlabels: {len(bad)} modules or classes not ok")
    for k, v in bad.items():
        print(f"  {k}: {v['label']}: {', '.join(v['reasons'])}" + {"": "", "ai": "; yours to repair", "owner": f"; waits for the owner: {v['waits']}"}[who(v)])
    print("\ncalls between modules (principle 3: a module uses only what its card's uses: names):")
    for mid, m in h["modules"].items():
        for other, where in m["extra"].items():
            print(f"  {mid} uses {other}, not in its card: {', '.join(where[:3])}{' …' if len(where) > 3 else ''}")
        for other in m["ghosts"]:
            print(f"  {mid}'s card names {other}: there is no such module")
    print("  (a card that names a module no import shows is listed under --json as not_seen: maybe used over the")
    print("   network or as a command; the AI judges)")
    print(f"\nsize (principle 9: under {LIMIT} lines and {LETTERS} letters a file):")
    for mid, m in h["modules"].items():
        for o in m["oversize"]:
            print(f"  {o['file']}: {o['lines']} lines, {o['letters']} letters ({mid})")
    if h["unread"]:
        print(f"\ncalls not measured ({len(h['unread'])} files in a language it cannot read, or that did not parse; their")
        print("modules cannot be said to match their cards — the checker reads them):")
        for f in h["unread"][:30]:
            print(f"  {f}")
    for w in h["unproven"]:
        print(f"\na line of flow/health/proven.md that does not count: {w}")
    for c in h["cannot"]:
        print(f"\ncould not measure: {c}")
