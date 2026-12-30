"""The board's words: every sentence the board shows him, the Chinese original as the key, and a file per other
language (~/.flow3/words/<language>.json, or shipped in plugin/board/words). Finds which sentences a language still
lacks, and Chinese written into a program instead of going through msg. Part of module translations."""
import ast
import json
import re
import string

import language
import store
import flowhome
from language import PLUGIN

CHINESE = re.compile(r"[\u3000-\u303f\u4e00-\u9fff\uff00-\uffef]")  # Chinese characters and full-width punctuation (：，「」); not shown to him


SAYERS = ("msg", "word", "refusal", "reason")  # the program-side ways to say something to him (scripts/msg.py, words.py, health.py)


def _programs():
    return [PLUGIN / "install.py", *sorted((PLUGIN / "board").glob("*.py")), *sorted((PLUGIN / "scripts").rglob("*.py"))]


def _either(n):
    """The sentences an argument can be: itself, or each side of an "a if … else b"."""
    if isinstance(n, ast.IfExp):
        return _either(n.body) + _either(n.orelse)
    return [n] if isinstance(n, ast.Constant) and isinstance(n.value, str) else []


def _said(tree):
    """The first argument of every msg("…") / word("…") / refusal("…") call: a sentence a program shows him."""
    for n in ast.walk(tree):
        if isinstance(n, ast.Call) and getattr(n.func, "id", getattr(n.func, "attr", None)) in SAYERS and n.args:
            yield from _either(n.args[0])


def board_keys():
    """Every Chinese sentence the board shows: tr("…") in the page (index.html and its modules, plugin/board/*.js), what
    programs say through msg/word/refusal/reason, the skills' list (skills.json) and the AI registry's sentences (the
    fields its _shown names)."""
    page = "".join(f.read_text(encoding="utf-8") for f in sorted((PLUGIN / "board").iterdir()) if f.suffix in (".html", ".js"))
    keys = {k.replace("\\n", "\n").replace('\\"', '"') for k in re.findall(r'tr\("((?:[^"\\]|\\.)+)"', page)}
    for py in _programs():
        keys |= {c.value for c in _said(ast.parse(py.read_text(encoding="utf-8")))}
    keys |= {name for _, name in flowhome.HIS.values()}  # what taking flow off deletes
    try:  # the skills' short names, lines and groups in the 「/」 list
        groups = json.loads((PLUGIN / "board" / "skills.json").read_text(encoding="utf-8")).get("groups", [])
        keys |= {g["name"] for g in groups} | {s[k] for g in groups for s in g["skills"] for k in ("name", "desc")}
    except (OSError, ValueError, KeyError, TypeError):
        pass
    try:  # what the AI registry shows him (why an AI cannot do something)
        reg = json.loads((PLUGIN / "ais.json").read_text(encoding="utf-8"))
        keys |= {v[x] for k, v in reg.items() if not k.startswith("_") for x in reg["_shown"] if v.get(x)}
    except (OSError, ValueError, KeyError):
        pass
    return sorted(k for k in keys if CHINESE.search(k))


TR = re.compile(r'\btr\("(?:[^"\\]|\\.)*"')  # the one way the page's code says something: double quotes, or board_keys does not find it


HAN = re.compile(r"[\u4e00-\u9fff]{2,}")


def _page():
    """Chinese words in the page's own code outside tr("…") and outside comments, also inside a tr('…') or tr(`…`):
    (file, line, the text). Single marks between words (、：) are not counted."""
    for f in sorted((PLUGIN / "board").glob("*.js")):
        lines = f.read_text(encoding="utf-8").split("\n")
        bare = re.sub(r"/\*.*?\*/", lambda m: "\n" * m[0].count("\n"), "\n".join(lines), flags=re.S).split("\n")
        for n, line in enumerate(bare, 1):
            found = HAN.search(TR.sub("", line))
            if found and "not shown to him" not in lines[n - 1]:
                yield f, n, TR.sub("", line)[max(0, found.start() - 20):found.end() + 30]


def hardcoded():
    """Chinese written straight into a program instead of going through msg/word/refusal, or into the page's code instead of
    tr("…"): file:line and the text.
    Docstrings, comments and lines marked `# not shown to him` (words for an AI, patterns matched against output)
    are not counted. Mechanical: whether a listed one really reaches him is the AI's judgment."""
    out = [f"{f.relative_to(PLUGIN)}:{n}: {said!r}" for f, n, said in _page()]
    for py in _programs():
        src = py.read_text(encoding="utf-8")
        tree, lines = ast.parse(src), src.splitlines()
        skip = {id(c) for c in _said(tree)}
        for n in ast.walk(tree):
            if isinstance(n, ast.Expr) and isinstance(n.value, ast.Constant):
                skip.add(id(n.value))  # a docstring
        for n in ast.walk(tree):
            if isinstance(n, ast.Constant) and isinstance(n.value, str) and id(n) not in skip and CHINESE.search(n.value) \
                    and not any("# not shown to him" in lines[i - 1] for i in range(n.lineno, n.end_lineno + 1)):
                out.append(f"{py.relative_to(PLUGIN)}:{n.lineno}: {n.value[:70]!r}")
    return out


def words_files(lang):
    """The board's words in one language, the first asked first: what an AI wrote for him in ~/.flow3/words (kept across
    updates; it may hold only a few sentences), and beneath it what ships in the plugin. None for Chinese, the source."""
    if not lang or "/" in lang or lang.startswith("."):
        return []
    return [f for d in (flowhome.WORDS, PLUGIN / "board" / "words") if (f := d / f"{lang}.json").is_file()]


def files_for(lang):
    """Where a sentence is looked for, in this order: his language, then English (read by more people than the Chinese
    source); in none: the source as written. The one rule, for programs (word) and the page (boarddata)."""
    return list(dict.fromkeys([*words_files(lang), *(words_files("English") if lang != language.DEFAULT_LANGUAGE else [])]))


def fits(key, said):
    """A translation that can stand for the sentence: filled in with what the sentence leaves open, it comes out. One that does not
    counts as not translated (a program would end on it: the sign-in page did not open)."""
    try:
        return bool(said.format(**{name: "x" for _, name, _, _ in string.Formatter().parse(key) if name}))
    except (ValueError, LookupError, AttributeError, TypeError):
        return False


def word(key, _in=None, **values):
    """One of the board's sentences in his language now, for what a program writes itself rather than through the page
    (the board's 401 page, the name of a chat it opens, the status card every AI reads). Not translated yet: files_for.
    _in: say it in this language instead of his (the status card for someone who has not picked one: English)."""
    for f in files_for(_in or language.language()):
        said = store.load(f, {}, lost_ok=True).get(key)
        if fits(key, said):
            return said.format(**values)
    return key.format(**values)


def every_form(key):
    """One of the board's sentences in every language it has (the Chinese source first), its {placeholders} left in:
    to know the board's own words whatever language he had when they were written (a chat's name the board gave it)."""
    out = [key]
    for d in (flowhome.WORDS, PLUGIN / "board" / "words"):
        for f in sorted(d.glob("*.json")) if d.is_dir() else []:
            v = store.load(f, {}, lost_ok=True).get(key)
            if v and v not in out:
                out.append(v)
    return out


def missing_words(lang, shipped=False):
    """The board's sentences this language has nowhere. shipped: that flow itself does not bring (tools/release.py)."""
    have = {k for f in words_files(lang) if not shipped or f.is_relative_to(PLUGIN) for k, v in store.load(f, {}).items() if fits(k, v)}
    return [k for k in board_keys() if k not in have]
