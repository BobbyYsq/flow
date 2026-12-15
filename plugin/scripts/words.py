"""The board's words: every sentence the board shows him, the Chinese original as the key, and a file per other
language (~/.flow3/words/<language>.json, or shipped in plugin/board/words). Finds which sentences a language still
lacks, and Chinese written into a program instead of going through msg. Part of module translations."""
import ast
import json
import re

import language
from language import HOME, PLUGIN

CHINESE = re.compile(r"[\u3000-\u303f\u4e00-\u9fff\uff00-\uffef]")  # Chinese characters and full-width punctuation (：，「」); not shown to him


SAYERS = ("msg", "word", "refusal", "reason")  # the program-side ways to say something to him (scripts/msg.py, words.py, board/server.py, health.py)


def _programs():
    return sorted((PLUGIN / "board").glob("*.py")) + sorted((PLUGIN / "scripts").glob("*.py"))


def _said(tree):
    """The first argument of every msg("…") / word("…") / refusal("…") call: a sentence a program shows him."""
    for n in ast.walk(tree):
        if isinstance(n, ast.Call) and getattr(n.func, "id", getattr(n.func, "attr", None)) in SAYERS and n.args \
                and isinstance(n.args[0], ast.Constant) and isinstance(n.args[0].value, str):
            yield n.args[0]


def board_keys():
    """Every Chinese sentence the board shows: tr("…") in the page (index.html and its modules, plugin/board/*.js), what
    programs say through msg/word/refusal/reason, the skills' list (skills.json) and the AI registry's reasons."""
    page = "".join(f.read_text(encoding="utf-8") for f in sorted((PLUGIN / "board").iterdir()) if f.suffix in (".html", ".js"))
    keys = {k.replace("\\n", "\n").replace('\\"', '"') for k in re.findall(r'tr\("((?:[^"\\]|\\.)+)"', page)}
    for py in _programs():
        keys |= {c.value for c in _said(ast.parse(py.read_text(encoding="utf-8")))}
    try:  # the skills' short names, lines and groups in the 「/」 list
        groups = json.loads((PLUGIN / "board" / "skills.json").read_text(encoding="utf-8")).get("groups", [])
        keys |= {g["name"] for g in groups} | {s[k] for g in groups for s in g["skills"] for k in ("name", "desc")}
    except (OSError, ValueError, KeyError, TypeError):
        pass
    try:  # what the AI registry shows him (why an AI cannot do something)
        reg = json.loads((PLUGIN / "ais.json").read_text(encoding="utf-8"))
        keys |= {v["interject_why"] for k, v in reg.items() if isinstance(v, dict) and v.get("interject_why")}
    except (OSError, ValueError):
        pass
    return sorted(k for k in keys if CHINESE.search(k))


def hardcoded():
    """Chinese written straight into a program instead of going through msg/word/refusal: file:line and the text.
    Docstrings, comments and lines marked `# not shown to him` (words for an AI, patterns matched against output)
    are not counted. Mechanical: whether a listed one really reaches him is the AI's judgment."""
    out = []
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


def words_file(lang):
    """The board's words in a language: a file named after it, written by an AI into ~/.flow3/words (kept across
    updates) or shipped in the plugin; None when there is none (Chinese, the source, has none)."""
    if not lang or "/" in lang or lang.startswith("."):
        return None
    for d in (HOME / "words", PLUGIN / "board" / "words"):
        f = d / f"{lang}.json"
        if f.is_file():
            return f
    return None


def word(key, _in=None, **values):
    """One of the board's sentences in his language now, for what a program writes itself rather than through the page
    (the board's 401 page, the name of a chat it opens, the status card every AI reads). A language not translated
    yet gets the English that ships with flow (read by more people than the Chinese source), then the source.
    _in: say it in this language instead of his (the status card for someone who has not picked one: English)."""
    lang = _in or language.language()
    for f in (words_file(lang), words_file("English") if lang != language.DEFAULT_LANGUAGE else None):
        try:
            said = json.loads(f.read_text(encoding="utf-8")).get(key) if f else None
        except (OSError, ValueError):
            said = None
        if said:
            return said.format(**values)
    return key.format(**values)


def every_form(key):
    """One of the board's sentences in every language it has (the Chinese source first), its {placeholders} left in:
    to know the board's own words whatever language he had when they were written (a chat's name the board gave it)."""
    out = [key]
    for d in (HOME / "words", PLUGIN / "board" / "words"):
        for f in sorted(d.glob("*.json")) if d.is_dir() else []:
            try:
                v = json.loads(f.read_text(encoding="utf-8")).get(key)
            except (OSError, ValueError):
                v = None
            if v and v not in out:
                out.append(v)
    return out


def missing_words(lang):
    f = words_file(lang)
    have = json.loads(f.read_text(encoding="utf-8")) if f else {}
    return [k for k in board_keys() if k not in have]
