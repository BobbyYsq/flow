"""flow's own texts that exist in more than one language: the pages he reads and the skills, where the English originals are,
and putting what an AI reads of them (the rules page, the chat rules, the skills) into every installed copy of flow, the
principles written into the skills that need them. Module flow-texts. Which translation is current is module translations'."""
import re
import shutil
import sys
from pathlib import Path

import flowhome
import intoais
from documents import CHAT_RULES, PLUGIN_DOCS, RULES

SKILL = "flow-skill-"  # a skill's id: flow-skill-plan is skills/plan/SKILL.md
ORIGINALS = "originals"  # in an installed copy of flow: the English files an AI reads, before put() laid his language in their place
PLUGIN_LANGUAGE = "English"  # flow's own files (the rules page, skills) are written in it; a project's records are in its own language; not shown to him

HERE = re.compile(r"^<!-- principles -->.*$", re.M)  # a skill's line that the principles take the place of; what is written behind the mark says where they are, should it ever stay
ROW = re.compile(r"\|\s*(\d+)\s*\|\s*(\*\*.+?)\s*\|")  # a principle in the rules page's table, whatever the page's language: its number, its name and what it says


def principles(rules):
    """The engineering principles as a skill holds them, copied from the rules page (rules: its text): each with its number and
    what it says, without why and who checks it, then the paragraph under the table (which one wins); "" when no table is found."""
    lines = rules.splitlines()
    rows = [(i, m) for i, m in ((i, ROW.match(x)) for i, x in enumerate(lines)) if m]
    if not rows:
        return ""
    after = next((x for x in lines[rows[-1][0] + 1:] if x.strip()), "")
    return "\n".join([f"{m[1]}. {m[2]}" for _, m in rows] + (["", after] if after.startswith("**") else []))


def plugin():
    """The flow whose English is the source of the translations: the installed one, whoever runs this (put() compares with it;
    a stamp made from a newer code folder would put the pages back into English); before an install, the one this is part of."""
    return flowhome.PLUGIN if (flowhome.PLUGIN / "RULES.md").is_file() else Path(__file__).resolve().parent.parent


def flow_files():
    """flow's own files that are translated, {id: path in the plugin}: the documents he reads and the skills."""
    skills = next(d for d in (plugin() / ORIGINALS / "skills", plugin() / "skills") if d.is_dir())
    return {**PLUGIN_DOCS, **{SKILL + f.parent.name: f"skills/{f.parent.name}/SKILL.md" for f in sorted(skills.glob("*/SKILL.md"))}}


def flow_file(doc):
    """The path in the plugin of one of flow's own files, None for a project's document (asked for every document of a
    list: the skills folder is only looked at for an id that can be flow's)."""
    return flow_files().get(doc) if doc in PLUGIN_DOCS or doc.startswith(SKILL) else None


def ai_files(files):
    """Of flow's own files, the ones an AI reads: the rules page, the chat rules, the skills (not principles.md)."""
    return {k: v for k, v in files.items() if k in (RULES, CHAT_RULES) or k.startswith(SKILL)}


def original(rel):
    """The English file (rel: its path in the plugin): an installed copy keeps flow's originals apart (put)."""
    kept = plugin() / ORIGINALS / rel
    return kept if kept.is_file() else plugin() / rel


def delivered():
    """Every installed copy of flow an AI reads: ~/.flow3/plugin (the board, Codex's and Antigravity's skill links, paid
    API runs; where a system makes no links, put() writes their copies too) and Claude Code's own copy of the plugin (it reads its skills and hooks there). Never this
    project's plugin/ folder: that holds the originals."""
    out = [flowhome.PLUGIN, *intoais.claude_copies()]
    return [p for p in dict.fromkeys(out) if (p / "RULES.md").is_file()]


def put(text_of):
    """Put flow's files an AI reads in his language into every installed copy, so what surrounds an AI is his language,
    whichever AI it is (not a reminder to write in it); a skill with the mark HERE gets the principles of the same copy's
    rules page (one text, in RULES.md: the skills hold copies made here, never typed). text_of(rel, original) gives a file's text in his language, None:
    it stays in English; the English originals are kept in the copy's originals/ (the source of the translations'
    fingerprints). Mechanical: copying files. Returns how many files are in his language."""
    n = 0
    for copy in delivered():
        list_ = None  # the principles of this copy, read once its rules page is written (first in ai_files)
        for doc, rel in ai_files(flow_files()).items():
            dest, orig = copy / rel, copy / ORIGINALS / rel
            if not orig.is_file():
                if not dest.is_file():
                    continue
                orig.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(dest, orig)
            text = text_of(rel, orig)
            want = text if text is not None else orig.read_text(encoding="utf-8")
            if text is not None and doc != RULES and HERE.search(orig.read_text(encoding="utf-8")) and not HERE.search(text):
                text = None  # translated without the line the principles go in: they would be gone from the skill without a word
                want = orig.read_text(encoding="utf-8")
                print(f"{copy / rel}: in English, its translation lacks the line <!-- principles -->", file=sys.stderr)
            n += text is not None
            if doc == RULES:
                list_ = principles(want)
            elif HERE.search(want):
                want = HERE.sub(lambda _: list_, want) if list_ else want
                if not list_:
                    print(f"{copy / rel}: no table of principles found in the rules page beside it, so the skill only says where they are", file=sys.stderr)
            if dest.read_text(encoding="utf-8") != want:
                dest.write_text(want, encoding="utf-8")
    for folder, name in intoais.copied_skills().items():  # the other AIs' links show it by themselves, a copy does not
        new = flowhome.PLUGIN / "skills" / name / "SKILL.md"
        if new.is_file():
            shutil.copy2(new, folder / "SKILL.md")
    return n
