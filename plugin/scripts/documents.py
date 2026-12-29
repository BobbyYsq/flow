"""His documents: the one place that says which documents a project has, what each is and which pictures belong to it.
Module documents. Every drawer of the board's documents page (the version history, what AIs made for him, the agreed
records, the documents for others) is listed and opened through here. A document is one original; its versions are module
doc-versions, the form he sees and keeps (pictures in it, a PDF) module doc-make, its languages module translations, which
uses this module (never the other way round). Nothing here judges meaning.
"""
import json
import re
from pathlib import Path

import docversions
from health_folders import OUTPUT, REPORTS  # what AIs made for him, and the checkers' reports
from docversions import git

AGREED = {"decisions": "flow/decisions.md", "lessons": "flow/lessons.md", "how": "flow/how-we-build.md",
          "overview": "flow/overview.md"}
RULES = "flow-rules"  # the rules page's id among his documents
PRINCIPLES = "flow-principles"  # why each engineering principle (the health page explains them from it)
CHAT_RULES = "flow-chat-rules"  # how an AI behaves in a chat project (his decision 38)
PLUGIN_DOCS = {RULES: "RULES.md", PRINCIPLES: "principles.md", CHAT_RULES: "CHAT.md"}  # flow's own documents he reads
# every ending flow knows is in one table, the page's (plugin/board/filekinds.js says what each word in it means)
KINDS = json.loads((Path(__file__).resolve().parent.parent / "board" / "filekinds.js").read_text(encoding="utf-8").split("FILE_KINDS =", 1)[1])
def _ends(*docs):
    return tuple("." + x for k in KINDS if k["doc"] in docs for x in k["ext"].split())


WORDS = _ends("words")  # documents the page shows from their text
TEXT = _ends("words", "read")  # documents made to be read as words, whatever the format: read in a language
TABLES = _ends("other")  # documents too: tables, slides, old Word
PICTURES = {"." + x: k["mime"] for k in KINDS if k["draw"] == "image" for x in k["ext"].split()}  # the pictures a document can carry: listed under it, put into it when shown or kept
SENT_AS_PICTURES = {"." + x: k["mime"] for k in KINDS if k["attach"] == "image" for x in k["ext"].split()}  # attachments shown as pictures, given to an AI as images
LISTED = tuple("." + x for k in KINDS if k["doc"] for x in k["ext"].split())  # the ones that can be a document of his
OUTWARD = "flow/outward.md"  # which files are for others, as the project's AI judged: one path (a file or a folder) per "- " line
FOR_AIS = ("AGENTS.md", "CLAUDE.md", "GEMINI.md", "SKILL.md")  # instructions to AIs, not documents of his


def files_in(root, folder):
    """Every file under a folder of the project, its path in the project; hidden ones (.git, .DS_Store) left out."""
    if not (root / folder).is_dir():
        return []
    return sorted(str(f.relative_to(root)) for f in (root / folder).rglob("*")
                  if f.is_file() and not any(x.startswith(".") for x in f.relative_to(root).parts))


_TIMES = {}


def changed(root):
    """A function path -> when that file last changed: its newest commit (a copied or cloned project gives every file
    the day of the copy), or the file's own time while it has changes not committed yet, or outside git."""
    root = Path(root)
    head = git(root, "rev-parse", "HEAD").strip()
    if _TIMES.get(str(root), ("",))[0] != head or not head:
        times, t = {}, 0
        for line in git(root, "log", "--format=@%ct", "--name-only", "--no-renames").splitlines() if head else []:
            if re.fullmatch(r"@\d+", line):
                t = int(line[1:])
            elif line:
                times.setdefault(line, t)
        _TIMES[str(root)] = (head, times)
    times = _TIMES[str(root)][1]
    dirty = {x[3:] for x in git(root, "status", "--porcelain", "-z", "-uno", "--no-renames").split("\0")}
    return lambda path: times[path] if path in times and path not in dirty else (root / path).stat().st_mtime


def outward(root):
    """The documents for others, {path: the one it is a part of, or None}: what flow/outward.md names (the AI's judgment),
    else README and docs/. A path written indented under a file's line is a part of that file (an appendix), not a
    document by itself. Only kinds he can read, look at or listen to: no program file, no leftovers of one."""
    root = Path(root)
    try:
        lines = re.findall(r"^([ \t]*)[-*]\s+`?([^`\n（]+?)`?\s*(?:（.*)?$", (root / OUTWARD).read_text(encoding="utf-8"), re.M)  # not shown to him
    except OSError:
        lines = [("", "README.md"), ("", "docs")]
    out, above = {}, None
    for indent, n in lines:
        n = n.strip().strip("/")
        inside = (root / n).resolve().is_relative_to(root.resolve())
        found = [] if not inside else [n] if (root / n).is_file() else files_in(root, n)
        found = [p for p in found if p.lower().endswith(LISTED)]
        if not indent:
            above = n if found == [n] else None  # under a folder nothing says which file is meant
        for p in found:
            out.setdefault(p, None)
            if indent and above and p != above and not out[above] and p not in out.values():
                out[p] = above
    return out


def _source_first(end):
    """Which of the same document's formats is its original: the web page, then what is plain words, a print of it (PDF) last."""
    return (end not in (".html", ".htm"), end not in WORDS, end == ".pdf", TEXT.index(end))


def _as_one(rows, named=()):
    """Mark, among documents listed together, the files that are one document: the same name in the same folder, only the
    format differs (报告.html, 报告.pdf). Which is the original: one that is named, then _source_first. A copy: "copy"
    (its original); every file that is not a document by itself: "of" ([the document]), and the document names them in "parts"."""
    same, by = {}, {d["id"]: d for d in rows}
    for d in rows:
        if d["path"].lower().endswith(TEXT):
            same.setdefault(str(Path(d["path"]).with_suffix("")), []).append(d)
    for many in same.values():
        first, *more = sorted(many, key=lambda d: (d["id"] not in named, _source_first(Path(d["path"]).suffix.lower())))
        whole = first.get("of") or [first["id"]]
        for d in more:
            if not d.get("of") and not any(x.get("of") == [d["id"]] for x in rows):  # one the AI placed, or that has parts of its own, stays so
                d.update(copy=first["id"], of=whole)
    for d in rows:
        if d.get("of"):
            by[d["of"][0]].setdefault("parts", []).append(d["id"])
    return rows


def rest(root):
    """Every other document of the project, wherever it sits: the kinds of TEXT and TABLES among the files git knows
    or would take (nothing ignored), without flow's own records, what docs() lists, and instructions to AIs. A big
    project has over a thousand, so the board asks for these only when he opens Documents."""
    root = Path(root)
    listed = {d["path"] for d in docs(root)}
    names = git(root, "ls-files", "-z", "-co", "--exclude-standard").split("\0")
    when = changed(root)
    return _as_one([{"id": p, "path": p, "group": "rest", "text": is_text(p), "t": when(p)} for p in sorted(set(names))
            if p.lower().endswith((*TEXT, *TABLES)) and p not in listed and not p.startswith(("flow/", OUTPUT + "/"))
            and p.split("/")[-1] not in FOR_AIS and (root / p).is_file() and not (root / p).is_symlink()])


def has(root, doc):
    """Whether doc is one of his documents, by the id the lists give it, or a health report: what the board may open."""
    return bool(re.fullmatch(REPORTS + r"[\w-]+\.md", doc)) or any(d["id"] == doc for d in docs(root)) or any(d["id"] == doc for d in rest(root))


def path_of(doc):
    """A document's path in the project ("decisions" and the other agreed records by their id)."""
    return AGREED.get(doc, doc)


def is_text(doc):
    """Whether a document is made to be read as words (md, txt, a web page, Word, PDF): read in his language."""
    return doc in PLUGIN_DOCS or path_of(doc).lower().endswith(TEXT)


def docs(root):
    """His documents (the board's pages only draw what this says):
    group: the version history (CHANGELOG.md, shown first), what AIs made for him (output: output/, newest first),
    the agreed records (agreed) or the documents for others (outward()); every other one is in rest();
    text: made to be read as words (is_text); flow: one of flow's own documents (it lives in the plugin);
    t: when it last changed (changed()).
    One document is one row, whatever files it has: what is part of another carries of (_as_one, outward), and that one
    names them in parts. A document for others carries the pictures beside it: pictures in the same folder as one or more documents in
    words belong to them (pics on the document, of on the picture) and are not listed on their own; a picture in a
    folder without one is a document by itself. A picture among what AIs made for him is always one thing on its own."""
    root = Path(root)
    when = changed(root)
    out = [{"id": "CHANGELOG.md", "path": "CHANGELOG.md", "group": "history"}] if (root / "CHANGELOG.md").is_file() else []
    out += _as_one(sorted(({"id": p, "path": p, "group": "output"} for p in files_in(root, OUTPUT)), key=lambda d: -when(d["path"])))
    out += [{"id": k, "path": v, "group": "agreed"} for k, v in AGREED.items() if (root / v).is_file()]
    out += [{"id": k, "path": v, "group": "agreed", "flow": True} for k, v in PLUGIN_DOCS.items()]
    named = outward(root)
    others = [{"id": p, "path": p, "group": "outward", **({"of": [of]} if of else {})} for p, of in named.items()]
    stems = {(str(Path(p).parent), Path(p).stem) for p in named if is_text(p)}
    beside = {str(f.relative_to(root)) for folder in {x for x, _ in stems} for f in (root / folder).iterdir()
              if (folder, f.stem) in stems and f.suffix.lower() in TEXT and f.is_file()} - set(named)  # the same document in a format the list does not name
    others = _as_one([*others, *({"id": p, "path": p, "group": "outward"} for p in sorted(beside))], named)
    by = {d["id"]: d for d in others}
    texts = {}
    for d in others:
        if is_text(d["id"]):
            texts.setdefault(str(Path(d["path"]).parent), []).append(d["id"])
    for d in others:
        folder = str(Path(d["path"]).parent)
        if Path(d["path"]).suffix.lower() in PICTURES and texts.get(folder):
            d["of"] = list(dict.fromkeys(by[x].get("of", [x])[0] for x in texts[folder]))
        elif d["id"] in texts.get(folder, []):
            d["pics"] = [x["id"] for x in others if str(Path(x["path"]).parent) == folder and Path(x["path"]).suffix.lower() in PICTURES]
    out += others
    for d in out:
        d["text"] = is_text(d["id"])
        if not d.get("flow"):
            d["t"] = when(d["path"])
    return out


def history(root, doc):
    """A document's versions, newest first: [{v, t}]; flow's own documents have none here."""
    return [] if doc in PLUGIN_DOCS else docversions.history(root, path_of(doc))


def remove_output(root, doc):
    """Take something an AI made for the owner out of output/ (swiped away on the board), its copies in other formats with it:
    docversions.take_out's answers."""
    made = [d for d in docs(root) if d["group"] == "output" and doc in (d["id"], d.get("copy"))]
    if doc not in {d["id"] for d in made}:
        return "gone"
    done = [docversions.take_out(root, d["id"], f"board: output {d['id']} removed by the owner") for d in sorted(made, key=lambda d: d["id"] == doc)]
    return "failed" if "failed" in done else "ok"
