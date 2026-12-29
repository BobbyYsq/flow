"""The vital signs told by the project's files as they are now, and by the health page's last measure (module vitals)."""
import re
from pathlib import Path

import documents
import flowfiles
import health_board
import health_cards
import health_code
import translations
from vitals_book import day, last_days, most

LANGUAGES = {".py": "Python", ".js": "JavaScript", ".mjs": "JavaScript", ".jsx": "JavaScript", ".ts": "TypeScript", ".tsx": "TypeScript", ".css": "CSS", ".html": "HTML", ".sh": "Shell",
             ".ps1": "PowerShell", ".swift": "Swift", ".go": "Go", ".rs": "Rust", ".java": "Java", ".kt": "Kotlin", ".vue": "Vue", ".sql": "SQL", ".rb": "Ruby", ".php": "PHP"}


def is_code(f):
    """The project's own code; what lies in flow/ is records, and proof kept beside them."""
    return not f.startswith("flow/") and health_code.ext_of(f) in health_code.CODE and not health_code.VENDOR.search(f)


def files(book, root, all_saves):
    root = Path(root)
    names = health_cards.tracked(root)
    lines = {f: health_code.lines_of(root, f) for f in names if is_code(f)}
    langs = {}
    for f, n in lines.items():
        name = LANGUAGES.get(health_code.ext_of(f), health_code.ext_of(f).lstrip(".").upper())
        langs[name] = langs.get(name, 0) + n
    tests = [f for f in lines if health_code.CHECKS.search(f)]
    total = sum(lines.values())
    more, less, net, touched, moved = {}, {}, {}, {}, {}
    for s in all_saves:
        d = day(s["t"])
        for _, a, b, f in s["files"]:
            more[d], less[d] = more.get(d, 0) + a, less.get(d, 0) + b
            if is_code(f):
                net[d] = net.get(d, 0) + a - b
            if f in lines:
                touched[f], moved[f] = touched.get(f, 0) + 1, s["t"]
    book.put("files", len(names))
    book.put("lines", total)
    book.put("langs", most(langs) or None)
    book.put("biggest", max(lines.values(), default=None))
    book.put("c_files", len(tests))
    book.put("c_share", sum(lines[f] for f in tests) / total if total else None)
    if all_saves:
        book.put("added", sum(more.values()), more)
        book.put("deleted", sum(less.values()), less)
        book.put("net_week", sum(net.get(d, 0) for d in last_days(7)), net)
    book.put("hot", most(touched) or None)
    book.put("cold", [[f, t] for f, t in sorted(moved.items(), key=lambda x: x[1])[:10]] or None)
    cards = {sub: len([*(root / "flow" / sub).glob("*.md")]) for sub in ("map", "classes")}
    book.put("modules", cards["map"])
    book.put("classes", cards["classes"])
    book.put("lines_each", total / cards["map"] if cards["map"] else None)


def health(book, root):
    c = health_board.counted(root)
    if not c:
        return
    both = lambda x, *names: sum(x[kind].get(n, 0) for kind in ("modules", "classes") for n in names)  # noqa: E731
    book.put("h_red", both(c, "problem"))
    book.put("h_orange", both(c, "warn"))
    book.put("h_green", both(c, "ok"))
    book.put("h_grey", both(c, "changed", "unseen"))
    book.put("h_extra", c["extra"])
    book.put("h_cycles", c["cycles"])
    book.put("h_dups", c["dups"])
    book.put("h_homeless", c["unmapped"])
    book.put("h_rules", most(c["rules"], 12))
    book.put("oversize", c["oversize"])
    book.put("cards_old", c["cards_old"])
    if c["before"]:
        book.put("h_since", both(c, "problem", "warn") - both(c["before"], "problem", "warn"))


def records(book, root, all_saves, tasks, language):
    root = Path(root)
    decided = documents.AGREED["decisions"]
    if (root / decided).is_file():
        book.put("d_all", len(re.findall(r"^\d+\. ", flowfiles.read(root / decided), re.M)))
        days = {}
        for s in all_saves:
            if any(f == decided and how == "M" for how, _, _, f in s["files"]):
                days[day(s["t"])] = days.get(day(s["t"]), 0) + 1
        book.put("d_changed", sum(days.values()), days)
    book.put("docs_out", sum(d["group"] == "outward" and d["text"] and not d.get("of") for d in documents.docs(root)))
    if (root / translations.IN_PROJECT).is_dir():
        book.put("docs_old", translations.pending(root, language)["docs"])
    book.put("notes_long", sum(len(flowfiles.read(root / "flow" / "tasks" / f"{t['id']}.md")) for t in tasks))
