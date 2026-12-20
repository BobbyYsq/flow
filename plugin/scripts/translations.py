"""What he reads in other languages: his documents in words (module documents says which), the tasks and cards the
board shows, flow's own pages and skills; where each translation lives and whether it is current. The module's other files: words.py (the board's words), language.py
(his language), msg.py (a sentence a program says to him).
Mechanical only (decision 30): the AI translates (skill language), in the document's own format (Word as Word; a PDF
with no original in the project as a web page of the same sections); this lists what to translate, records which
version of the source each translation was made from (its fingerprint, in the language's _stamps.json, so a file of
any format can be recorded), and says when a source changed since (the translation is then stale).

  Project documents, tasks and cards: flow/translations/<language>/<path in the project> (travels with the project);
                      a card or task keeps its field names (state:, does:, …) and values like in-progress untranslated.
  flow's own documents (the rules page, principles.md, the chat rules, each skill): ~/.flow3/translations/<language>/
                      <its file> (one per computer, like the board's words). What an AI reads of them (the rules page,
                      the chat rules, the skills) is put where every AI reads it, in his language: render().
  Board words:        ~/.flow3/words/<language>.json (Chinese is the source; English ships with flow).

  <project>: its folder, or its id on the board (projects.json); anything else is refused, never read as empty.
  python3 translations.py todo <project> <language>      what is missing or stale, one per line
  python3 translations.py words <language>               board words without a translation, as JSON
  python3 translations.py stamp <project> <doc> <language>   after writing a translation: stamp it current
  python3 translations.py render [<language>]            put flow's files an AI reads in his language (done by itself
                                                         on install, when he switches language and after a stamp)
  python3 translations.py hardcoded                      Chinese written into a program, not through msg (should be none)
"""
import hashlib
import json
import re
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import documents  # noqa: E402
import flowhome  # noqa: E402
import language  # noqa: E402
import store  # noqa: E402
import words  # noqa: E402
from language import HOME, PLUGIN  # noqa: E402
RULES, PRINCIPLES, CHAT_RULES, PLUGIN_DOCS = documents.RULES, documents.PRINCIPLES, documents.CHAT_RULES, documents.PLUGIN_DOCS
SKILL = "flow-skill-"  # a skill's id: flow-skill-plan is skills/plan/SKILL.md
ORIGINALS = "originals"  # in an installed copy of flow: the English files an AI reads, before render() put his language in their place
RECORD = "_stamps.json"  # in each language's folder: {translation's path: fingerprint of the source it was made from}
PLUGIN_LANGUAGE = "English"  # flow's own files (the rules page, skills) are written in it; a project's records are in its own language; not shown to him
STAMP = re.compile(r"^<!-- flow translation of (.+?) from ([0-9a-f]{12}) -->\n?")  # how a translation used to be stamped (first line); adopt() moves it to RECORD


def own_language(root):
    """The language a project is written in: kept in projects.json when it was added (his language then); the board's
    first language for a project added before that."""
    return (flowhome.project_at(root) or {}).get("language") or language.DEFAULT_LANGUAGE


def own_of(root, doc):
    """The language one document is written in: flow's own documents in flow's language, the rest in the project's."""
    return PLUGIN_LANGUAGE if doc in PLUGIN_DOCS else own_language(root)


def shown(root):
    """What the board shows from a project besides his documents: task files, module cards, class cards (paths)."""
    root = Path(root)
    return [str(p.relative_to(root)) for sub in ("tasks", "map", "classes")
            for p in sorted((root / "flow" / sub).glob("*.md")) if not p.name.startswith("_")]


def fresh(root, path, lang):
    """The current translation of a project file (path in the project) without its stamp, or None (none, or its
    source changed since it was translated)."""
    st = languages(root, path).get(lang)
    return read(root, path, lang) if st and not st["stale"] else None


def translated(doc):
    """Whether a document is kept in his language: every one made to be read as words, whatever the format (md, txt,
    a web page, Word, PDF; module documents), and flow's own pages. Pictures, tables, slides, sound are kept as they
    are (an AI translates one when he asks, into the same place, and it then shows like any other)."""
    return doc.startswith(SKILL) or documents.is_text(doc)


def translatable(root):
    return [d for d in documents.docs(root) if d["text"]]


def text_in(root, doc, lang):
    """A document's text in lang from a current translation (flow's own documents: this computer's), else None (show
    the original)."""
    if doc in PLUGIN_DOCS:
        st = languages(root, doc).get(lang) if lang != PLUGIN_LANGUAGE else None
        return read(root, doc, lang) if st and not st["stale"] else None
    return fresh(root, doc, lang) if lang != own_language(root) else None


def title(root, doc, lang):
    """A document's own title in lang, for the board to show instead of its file name: the first `# ` heading (an
    HTML page: its <title>, else its first <h1>), from the current translation in lang when there is one, else from
    the original. "" when it has none (the board then shows the file name)."""
    if not path_of(doc).lower().endswith((".md", ".markdown", ".html", ".htm")):  # Word, PDF, plain text, a picture: the board shows its file name
        return ""
    text = text_in(root, doc, lang)
    if text is None:
        try:
            text = source(root, doc).read_text(encoding="utf-8", errors="replace")
        except OSError:
            return ""
    if path_of(doc).lower().endswith((".html", ".htm")):
        m = re.search(r"<title[^>]*>(.*?)</title>", text, re.S | re.I) or re.search(r"<h1[^>]*>(.*?)</h1>", text, re.S | re.I)
        return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", m.group(1))).strip()[:80] if m else ""
    m = re.search(r"^# +(.+)$", text, re.M)
    return m.group(1).strip()[:80] if m else ""


def pending(root, lang, own):
    """How much of a project is not (or no longer) in lang: {"docs": n, "shown": n}; nothing when lang is the language
    the project is written in (own)."""
    if lang == own:
        return {"docs": 0, "shown": 0}
    def missing(ids):
        return sum(1 for i in ids if not fresh(root, i, lang))
    return {"docs": missing(d["id"] for d in translatable(root) if d["id"] not in PLUGIN_DOCS), "shown": missing(shown(root))}


def plugin_pending(root, lang):
    """How many of flow's own files (the rules page, the principles explained, the chat rules, the skills) are not, or
    no longer, in lang: one translation per computer, so one chat translates them when he switches (none in flow's own
    language)."""
    if lang == PLUGIN_LANGUAGE:
        return 0
    return sum(1 for d in flow_files() if (languages(root, d).get(lang) or {"stale": True})["stale"])


def flow_files():
    """flow's own files that are translated, {id: path in the plugin}: the documents he reads and the skills."""
    skills = PLUGIN / ORIGINALS / "skills" if (PLUGIN / ORIGINALS / "skills").is_dir() else PLUGIN / "skills"
    return {**PLUGIN_DOCS, **{SKILL + f.parent.name: f"skills/{f.parent.name}/SKILL.md" for f in sorted(skills.glob("*/SKILL.md"))}}


def flow_file(doc):
    """The path in the plugin of one of flow's own files, None for a project's document (asked for every document of a
    list: the skills folder is only looked at for an id that can be flow's)."""
    return flow_files().get(doc) if doc in PLUGIN_DOCS or doc.startswith(SKILL) else None


def ai_files(files):
    """Of flow's own files, the ones an AI reads: the rules page, the chat rules, the skills (not principles.md)."""
    return {k: v for k, v in files.items() if k in (RULES, CHAT_RULES) or k.startswith(SKILL)}


path_of = documents.path_of


def source(root, doc):
    """The original a translation is made from (an installed copy keeps flow's originals apart: render())."""
    rel = flow_file(doc)
    if rel:
        return PLUGIN / ORIGINALS / rel if (PLUGIN / ORIGINALS / rel).is_file() else PLUGIN / rel
    return Path(root) / path_of(doc)


def rel(doc):
    """A translation's path inside its language's folder: the source's path (flow's own: in the plugin), and a PDF's
    as a web page beside it (a PDF's words cannot be put back into its pages)."""
    r = flow_file(doc) or path_of(doc)
    return r + ".html" if r.lower().endswith(".pdf") else r


def base(root, doc):
    """Where the language folders of a document's translations are: this computer's for flow's own, else the project's."""
    return HOME / "translations" if flow_file(doc) else Path(root) / "flow" / "translations"


def target(root, doc, lang):
    if "/" in lang or lang.startswith("."):
        raise ValueError("bad language")
    return base(root, doc) / lang / rel(doc)


def fingerprint(path):
    try:
        return hashlib.sha1(Path(path).read_bytes()).hexdigest()[:12]
    except OSError:
        return ""


def record(folder):
    """A language folder's record {translation's path: source's fingerprint}; a damaged one: all shown as out of date,
    and stamp() will not write over it."""
    return store.load(Path(folder) / RECORD, {}, lost_ok=True, **_whose(folder))


def _whose(folder):
    """In a project its history keeps the record, and nothing of flow's is put beside it (store: theirs)."""
    return {} if Path(folder).resolve().is_relative_to(HOME.resolve()) else {"theirs": HOME}


def _note(folder, marks):
    """Put these fingerprints {translation's path: source's fingerprint} into a language folder's record."""
    store.change(Path(folder) / RECORD, lambda rec: dict(sorted({**rec, **marks}.items())), {}, **_whose(folder))


def languages(root, doc):
    """{language: {"stale": bool}} for the translations of one document."""
    b, r = base(root, doc), rel(doc)
    has = [d for d in sorted(b.iterdir()) if (d / r).is_file()] if b.is_dir() else []
    src = fingerprint(source(root, doc)) if has else ""
    return {d.name: {"stale": record(d).get(r) != src} for d in has}


def langs_at(root, doc, v):
    """The languages a project document had a translation in, in version v of the project."""
    pre = "flow/translations/"
    return sorted({p[len(pre):].split("/", 1)[0] for p in documents.paths_at(root, v, pre) if p.split("/", 3)[3:] == [rel(doc)]})


def read(root, doc, lang):
    """A translation's text (one in words: md, html, txt); None if there is none or it is a file of another kind."""
    f = target(root, doc, lang)
    return f.read_text(encoding="utf-8", errors="replace") if f.is_file() and f.suffix.lower() in documents.WORDS else None


def stamp(root, doc, lang):
    """Record that the translation of doc in lang is made from its source as it is now."""
    target(root, doc, lang)  # refuses a bad language name
    folder = base(root, doc) / lang
    _note(folder, {rel(doc): fingerprint(source(root, doc))})
    if doc in ai_files(flow_files()):
        render()


def adopt(folder):
    """Translations stamped the old way (a first line naming the source's fingerprint) moved into their language's
    record, the line taken out; a stale one stays stale. Run by install on this computer's and each project's
    translations. Returns how many were moved."""
    n = 0
    for lang in sorted(Path(folder).iterdir()) if Path(folder).is_dir() else ():
        marks = {}
        for f in sorted(lang.rglob("*")):
            if f.suffix.lower() not in (".md", ".html") or not f.is_file():
                continue
            text = f.read_text(encoding="utf-8", errors="replace")
            m = STAMP.match(text)
            if m:
                marks[str(f.relative_to(lang))] = m.group(2)
        if marks:
            _note(lang, marks)  # the record first: a stop in between loses no fingerprint
        for r in marks:
            store.write(lang / r, STAMP.sub("", (lang / r).read_text(encoding="utf-8", errors="replace"), count=1))
        n += len(marks)
    return n


def delivered():
    """Every installed copy of flow an AI reads: ~/.flow3/plugin (the board, Codex's and Antigravity's skill links,
    paid API runs) and Claude Code's own copy of the plugin (it reads its skills and hooks there). Never this
    project's plugin/ folder: that holds the originals."""
    out = [language.HOME / "plugin"]
    try:
        reg = json.loads((Path.home() / ".claude" / "plugins" / "installed_plugins.json").read_text())
        out += [Path(i["installPath"]) for i in (reg.get("plugins") or {}).get("flow@flow3", []) if i.get("installPath")]
    except (OSError, ValueError, TypeError, KeyError):
        pass
    return [p for p in dict.fromkeys(out) if (p / "RULES.md").is_file()]


def render(lang=None):
    """Put flow's files an AI reads (the rules page, the chat rules, the skills) in his language into every installed
    copy, so what surrounds an AI is his language, whichever AI it is (not a reminder to write in it). A file with no
    current translation stays in English; the English originals are kept in the copy's originals/ (the source of the
    translations' fingerprints). Mechanical: copying files. Returns how many files are in his language."""
    lang = lang or language.language()
    n = 0
    for plugin in delivered():
        for doc, rel in ai_files(flow_files()).items():
            dest, orig = plugin / rel, plugin / ORIGINALS / rel
            if not orig.is_file():
                if not dest.is_file():
                    continue
                orig.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(dest, orig)
            text = None
            f = HOME / "translations" / lang / rel
            if lang != PLUGIN_LANGUAGE and f.is_file() and record(HOME / "translations" / lang).get(rel) == fingerprint(orig):
                text = f.read_text(encoding="utf-8")
            want = text if text is not None else orig.read_text(encoding="utf-8")
            n += text is not None
            if dest.read_text(encoding="utf-8") != want:
                dest.write_text(want, encoding="utf-8")
    return n


def todo(root, lang):
    out = []
    n = 0 if lang == language.DEFAULT_LANGUAGE else len(words.missing_words(lang))
    if n:
        out.append(f"board words: {n} missing (python3 translations.py words {lang}; write ~/.flow3/words/{lang}.json)")
    own = own_language(root)
    flows = [i for i in flow_files() if i not in PLUGIN_DOCS] if lang != PLUGIN_LANGUAGE else []  # the skills
    for i in [d["id"] for d in translatable(root) if own_of(root, d["id"]) != lang] + flows + (shown(root) if own != lang else []):
        st = languages(root, i).get(lang)
        if not st:
            out.append(f"missing: {i} -> {target(root, i, lang)}")
        elif st["stale"]:
            out.append(f"stale: {i} -> {target(root, i, lang)}")
    return out


def project_root(arg):
    """A project's folder from what the AI typed: the folder itself, or the project's id on the board. Anything else
    stops with a message: a wrong name once listed nothing and read as "nothing to translate"."""
    if (Path(arg) / "flow").is_dir():
        return str(Path(arg).resolve())
    for p in flowhome.projects():
        if arg in (p.get("id"), p.get("name")):
            return p["path"]
    sys.exit(f"no such project: {arg} (give its folder, or its id on the board)")


def main(args):
    if args[:1] == ["todo"] and len(args) == 3:
        print("\n".join(todo(project_root(args[1]), args[2])) or "nothing to translate")
    elif args[:1] == ["words"] and len(args) == 2:
        print(json.dumps(words.missing_words(args[1]), ensure_ascii=False, indent=1))
    elif args[:1] == ["hardcoded"]:
        found = words.hardcoded()
        print("\n".join(found) or "none")
        return 1 if found else 0
    elif args[:1] == ["render"] and len(args) <= 2:
        print(f"in his language: {render(args[1] if len(args) == 2 else None)} files")
    elif args[:1] == ["stamp"] and len(args) == 4:
        stamp(project_root(args[1]), args[2], args[3])
        print("stamped")
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
