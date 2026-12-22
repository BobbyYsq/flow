"""What the board page is sent: the projects list (home_data), one project's whole state (project_data: its tasks,
modules, classes, health, documents), one of his documents (doc), each AI's state for the settings page (ai_states),
what switching language leaves untranslated (language_preview), and the version an open page polls to know something changed. Reads only.
Module board-data; module board-server (server.py) is the network side."""
import re
import threading
import time
from pathlib import Path

import ais  # noqa: E402  (server.py put plugin/scripts on the path)
import ais_setup  # noqa: E402
import ais_keys  # noqa: E402
import ais_models  # noqa: E402
import ais_usage  # noqa: E402
import words  # noqa: E402
import language  # noqa: E402
import conversation  # noqa: E402
import flowfiles  # noqa: E402
import health_board  # noqa: E402
import chatlist  # noqa: E402
import chatlength  # noqa: E402
import flowhome  # noqa: E402
import store  # noqa: E402
import documents  # noqa: E402
import translations  # noqa: E402
import remote  # noqa: E402
import feedback  # noqa: E402
import update  # noqa: E402
import tools  # noqa: E402
from chatlog import log_len  # noqa: E402
from home import UPLOADS, background_chat, efforts, models, project, projects, roles, session  # noqa: E402

BOARD = Path(__file__).resolve().parent
PLUGIN = BOARD.parent


def settings():
    """What the page shows of the board's settings: his language, and whether he (or the first visit) ever picked one."""
    return {"chosen": bool(language.chosen_language()), "language": language.language(), "default_language": language.DEFAULT_LANGUAGE}


def board_words(lang):
    """The board's labels in his language for the page: Chinese is the source (no file); a language without a file
    falls back to English, saying which was missing."""
    if lang == language.DEFAULT_LANGUAGE:
        return {"code": "zh", "words": {}, "language": lang}
    f = words.words_file(lang)
    if f:
        w = store.load(f, {}, lost_ok=True)
        return {"code": w.get("_code", lang), "words": w, "language": lang}
    w = store.load(words.words_file("English"), {}, lost_ok=True)
    return {"code": "en", "words": w, "language": "English", "missing": lang}


def who(t, board_sid, rows):
    """The chat a task's `chat:` names, as the page shows it: its name, whether it is the board's chat, whether it is
    a background chat in his list (then the board can switch to it)."""
    c = str(t.get("chat") or "-").split()[0] if str(t.get("chat") or "-").split() else "-"
    if c in ("-", ""):
        return None
    if c.startswith("board:"):
        return {"name": "board", "board": True, "id": ""}
    row = next((r for name, mine in rows.items() for r in [tools.get(name).row(mine, c)] if r), None)  # the full id a task card names; nothing guessed
    sid = (row or {}).get("sid") or c
    return {"name": (row or {}).get("name") or c[:8], "board": bool(board_sid) and sid == board_sid,
            "id": sid if row else "", "live": bool(row)}


def langs(p):
    """(his language now, the language the project is written in): the project's is kept when it is added (his
    language then); projects added before that are in the board's first language."""
    return settings().get("language") or language.DEFAULT_LANGUAGE, p.get("language") or language.DEFAULT_LANGUAGE


def language_preview(lang, ids=None):
    """What switching to lang leaves untranslated or stale: board sentences, flow's own documents (the rules page, the
    principles explained), and per project its documents and its tasks and cards (counted, never judged: decision
    30), and which AI would translate them, paid per use or not (he sees the cost before he says yes: decision 11).
    ids: only these projects (the ones he ticked), else all. Chat projects are left out: their AI uses no skills, and
    what they hold (his instructions, what was remembered) is his own words, never translated (his decision 38)."""
    n_words = 0 if lang == language.DEFAULT_LANGUAGE else len(words.missing_words(lang))
    out, known = [], ais.entries()
    dev = [p for p in projects() if flowhome.kind(p) != "chat"]
    n_flow = translations.plugin_pending(dev[0]["path"], lang) if dev else 0
    for p in dev:
        if ids is not None and p["id"] not in ids:
            continue
        n = translations.pending(p["path"], lang, langs(p)[1])
        ai = known.get(roles(p["id"])["developer"]) or {}
        out.append({"id": p["id"], "name": p.get("name") or p["id"], "ai": ai.get("name") or roles(p["id"])["developer"],
                    "paid": ais.metered(ai), **n})
    # one project's chat also writes the board's words and flow's own documents (one copy on this computer: two chats
    # never write the same file): the first one that translates anyway, else the first project; the page lists it
    # with its AI and cost like the others
    by = next((x for x in out if x["docs"] or x["shown"]), out[0] if out else None) if n_words or n_flow else None
    for x in out:
        x["words"], x["flow"] = x is by and bool(n_words), n_flow if x is by else 0
    return {"language": lang, "words": n_words, "flow": n_flow, "projects": out}


def summary(p, rows):
    tasks = flowfiles.tasks(p["path"], *langs(p))
    board_sid = background_chat(session(p["id"]))[2]
    for t in tasks:
        t["who"] = who(t, board_sid, rows)
    open_tasks = [t for t in tasks if t["state"] not in ("done", "stopped")]
    return {"id": p["id"], "name": p.get("name") or p["id"], "path": p["path"], "tasks": tasks,
            "open": len(open_tasks), "needs": [t for t in tasks if t["needs"] not in ("", "-")
                                               and t["state"] not in ("done", "stopped")],
            "running": conversation.busy(p["id"], rows), "ai": roles(p["id"])["developer"], "roles": roles(p["id"]), "models": models(p["id"]), "efforts": efforts(p["id"]),
            "ais": {k: v["name"] for k, v in ais.entries().items()},
            "reads": ais.entries().get(roles(p["id"])["developer"], {}).get("reads", ["text"]),  # what the developer AI sees of an attachment
            "uploads": UPLOADS, "project_keys": p.get("project_keys") or [],
            # 产品网页: where his phone opens this project's own web product (Tailscale serve, set in project settings)
            "web": {"port": p["web_port"], "url": remote.web(p["web_port"])} if p.get("web_port") else None,
            # his paid keys as this project's settings list them: env = the name its program reads it by from key_file
            "keys": [{"id": e["id"], "name": ais.entry_name(e), "env": ais.env_name(e)}
                     for e in ais.paid() if not ais.is_plan(e)],
            "key_file": flowhome.tilde(ais_keys.project_file(p["id"])),
            "flow": (Path(p["path"]) / "flow").is_dir(), "gone": not Path(p["path"]).is_dir(), "language": langs(p)[1],
            "release": flowfiles.release(p["path"]),
            "translating": session(p["id"]).get("translating") == langs(p)[0],
            "kind": flowhome.kind(p), "last": last_chat(p)}


def last_chat(p):
    """A chat project's row on the home page shows its last chat (name and when): None for a software project (its row
    shows its task) or a chat project with no chat yet."""
    if flowhome.kind(p) != "chat":
        return None
    c = (chatlist.chats(p["id"], limit=1) or [None])[0]
    return {"name": c["name"], "last": c["last"]} if c else None


def ai_states():
    """What the settings page offers for each AI (ais_models.available, model_list, probes), asked of all AIs at once."""
    out, threads = {}, []

    def one(k, v):
        a = ais_models.available(k)
        out[k] = {"name": v["name"], **a, "old": ais_models.older(a["version"], a["latest"]), "login": v.get("login", ""),
                  "paid": ais.metered(v), "has_models": bool(v.get("model_arg")), "efforts": v.get("efforts", []),
                  # each model with the effort it runs at when he picks none; default: what runs when he picks no model (ais_models.defaults: the board names it)
                  "models": [{**x, "default_effort": ais_models.defaults(k, x["id"])[1]} for x in ais_models.model_list(k)] if a["installed"] and a["logged_in"] is not False else [],
                  "unlisted": ais_models.unlisted(k),
                  "default": dict(zip(("model", "effort"), ais_models.defaults(k))) if a["installed"] and a["logged_in"] is not False else {"model": "", "effort": ""},
                  "probes": ais_models.probes(k), "can": ais_models.can(k, v), "why_not": ais_models.why_not(v),
                  "reads": v.get("reads", ["text"])}
    for k, v in ais.entries().items():
        t = threading.Thread(target=one, args=(k, v))
        t.start()
        threads.append(t)
    end = time.time() + 60
    for t in threads:
        t.join(max(0, end - time.time()))
    late = {"late": True, "installed": False, "logged_in": None}  # not answered in a minute: still listed, and said
    return {k: out.get(k) or {"name": v["name"], **late} for k, v in ais.entries().items()}


def skills():
    """flow's skills as the 「/」 list shows them: the groups of skills.json, each with the skills installed (a folder
    with SKILL.md); one installed but not in skills.json goes in the last group under its id."""
    have = sorted(d.name for d in (PLUGIN / "skills").iterdir() if (d / "SKILL.md").is_file())
    groups = [{"name": g["name"], "skills": [s for s in g["skills"] if s["id"] in have]}
              for g in store.load(BOARD / "skills.json", {}).get("groups", [])] or [{"name": "", "skills": []}]
    listed = {s["id"] for g in groups for s in g["skills"]}
    groups[-1]["skills"] += [{"id": i, "name": i, "desc": ""} for i in have if i not in listed]
    return [g for g in groups if g["skills"]]


def home_data():
    rows = tools.running()  # his chat list, read once for this answer
    return {"projects": [summary(p, rows) for p in projects()], "settings": settings(),
            "paid": [{**ais.shown(e), "used_today": ais_usage.used_today(e["id"]), "turns": ais_usage.turns_estimate(e["id"])} for e in ais.paid() if not ais.is_plan(e)],
            "presets": ais.PRESETS, "ready": ais.ready(), "guide": ais_setup.guide(), "feedback": feedback.settings()["on"], "update": update.about()}


def plugin_text(root, doc, lang):
    """One of flow's own documents (the rules page, the principles' explanations) in his language when translated
    and current, else as written: the health page lists the principles and explains each. (text, shown as written:
    no current translation into a language other than flow's own; the page marks it 「原文」)."""
    text = translations.text_in(root, doc, lang)
    if text is not None:
        return text, False
    try:
        return translations.source(root, doc).read_text(encoding="utf-8"), lang != translations.PLUGIN_LANGUAGE
    except OSError:
        return "", False


def doc_file(root, d, lang="", v=""):
    """What is shown of one of his documents: (file name, bytes or None) of the original, or of its translation in lang;
    as it is now, or as it was in version v of the project (translations travel with the project, so an old version
    has the translations it had then)."""
    if lang:
        f = translations.target(root, d, lang)
        data = documents.at(root, f"flow/translations/{lang}/{translations.rel(d)}", v) if v else (f.read_bytes() if f.is_file() else None)
        return f.name, data
    f = translations.source(root, d)
    return f.name, documents.at(root, documents.path_of(d), v) if v else (f.read_bytes() if f.is_file() else None)


def doc(root, d, lang, v=""):
    """One of his documents as the page shows it, now or in version v: in lang when there is a translation (current
    or stale: the page marks it), else as written (lang ""). file: the name of what is shown (its kind says how the
    page draws it); text: only for one in words (md, html, txt), its pictures put in (documents.with_pictures); any
    other kind the page fetches whole (doc_file). flow's principles explained carry each one's name in its heading
    (「## 2. 单一职责」): the names live only in the rules page's table, taken from it in the same language (its
    original when that has no current translation), so a renamed principle never disagrees with this page."""
    name, data = doc_file(root, d, lang, v) if lang else (None, None)
    if data is None:
        (name, data), lang = doc_file(root, d, "", v), ""
    text = None
    if data is not None and name.lower().endswith(documents.WORDS):
        text = data.decode("utf-8", "replace")
        if lang and v:  # a translation from before its stamp moved into the record (translations.adopt) carries it on its first line
            text = translations.STAMP.sub("", text, count=1)
        if d == translations.PRINCIPLES:
            names = {p["n"]: p["name"] for p in health_board.principles(plugin_text(root, translations.RULES, lang or translations.PLUGIN_LANGUAGE)[0])}
            text = re.sub(r"^## +(\d+)[ \t]*$", lambda m: f"## {m[1]}. {names[int(m[1])]}" if int(m[1]) in names else m[0], text, flags=re.M)
        if d not in documents.PLUGIN_DOCS:
            text = documents.with_pictures(root, documents.path_of(d), text, v or None)
    return {"file": name, "text": text, "lang": lang, "v": v, "gone": data is None, "translated": translations.translated(d),
            "own": translations.own_of(root, d), **({"langs_at": translations.langs_at(root, d, v)} if v else {})}


def doc_rows(root, docs, lang):
    """His documents as the page lists them: each with its own title and the languages it has."""
    return [{**d, "langs": translations.languages(root, d["id"]) if d["text"] else {}, "own": translations.own_of(root, d["id"]),
             "title": translations.title(root, d["id"], lang)} for d in docs]


def project_files(pid):
    """Every other document of the project (documents.rest): asked for when he opens Documents, not with each refresh."""
    p = project(pid)
    return doc_rows(p["path"], documents.rest(p["path"]), langs(p)[0]) if p else []


def project_data(pid):
    p = project(pid)
    if not p:
        return None
    root = p["path"]
    data = summary(p, tools.running())
    (rules, r_orig), (why, w_orig) = (plugin_text(root, d, langs(p)[0]) for d in (translations.RULES, translations.PRINCIPLES))
    data.update({"modules": flowfiles.modules(root, *langs(p)), "classes": flowfiles.classes(root, *langs(p)),
                 "health": {**health_board.board(root, flowfiles.version(root), rules, why),
                            "as_written": [d for d, o in ((translations.RULES, r_orig), (translations.PRINCIPLES, w_orig)) if o]},
                 "skills": skills(),
                 "docs": doc_rows(root, documents.docs(root), langs(p)[0])})
    data["outputs"] = [d for d in data["docs"] if d["group"] == "output"]  # what AIs made for him: the page's shared file parts read this
    sess = session(pid)  # the board's chat now: how long it is and whether to switch (the chat page's bar)
    data["length"] = chatlength.of_chat("board:" + (sess.get("ai") or ""), sess)
    return data


def version(pid=None):
    parts = [str(f.stat().st_mtime) if f.exists() else "0" for f in (flowhome.PROJECTS, ais.KEYS)]  # his paid entries are AIs a project can pick
    rows = tools.running()
    for p in projects():
        if pid and p["id"] != pid:
            continue
        parts.append(flowfiles.version(p["path"]))
        parts.append(health_board.version(p["path"]))  # the health check measures in its own process: its result arriving is a change
        parts.append(str(log_len(p["id"])))
        _, tool, sid = background_chat(session(p["id"]))
        f = tool.record(sid) if sid else None
        parts.append(str(f.stat().st_size) if f else "")
        parts.append("r" if conversation.busy(p["id"], rows) else (conversation.held(p["id"], rows) or "-")[0])
        parts.append(str(len(session(p["id"]).get("queue") or [])))
    return "|".join(parts)
