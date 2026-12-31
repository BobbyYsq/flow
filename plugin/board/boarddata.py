"""What the board page is sent: the projects list (home_data), one project's whole state (project_data: its tasks,
modules, classes, health, documents), one of his documents (doc), each AI's state for the settings page (ai_states),
and the version an open page polls to know something changed. Reads only.
Module board-data; module board-server (server.py) is the network side."""
import re
import threading
import time
from pathlib import Path

import ais  # noqa: E402  (server.py put plugin/scripts on the path)
import ais_keys  # noqa: E402
import ais_setup  # noqa: E402
import projectkeys  # noqa: E402
import ais_models  # noqa: E402
import ais_usage  # noqa: E402
import words  # noqa: E402
import language  # noqa: E402
import conversation  # noqa: E402
import flowfiles  # noqa: E402
import steps  # noqa: E402
import taskwork  # noqa: E402
import health_board  # noqa: E402
import chatlist  # noqa: E402
import chatlength  # noqa: E402
import flowhome  # noqa: E402
import projectlist  # noqa: E402
import store  # noqa: E402
import documents  # noqa: E402
import docmake  # noqa: E402
import docversions  # noqa: E402
import translations  # noqa: E402
import remote  # noqa: E402
import feedback  # noqa: E402
import backup  # noqa: E402
import learn  # noqa: E402
import update  # noqa: E402
import versionnotes  # noqa: E402
import tools  # noqa: E402
from chatlog import log_len  # noqa: E402
from home import choices, project, projects  # noqa: E402
from sessions import background_chat, session  # noqa: E402
from uploads import UPLOADS  # noqa: E402

BOARD = Path(__file__).resolve().parent
PLUGIN = BOARD.parent


def settings():
    """What the page shows of the board's settings: his language, and whether he (or the first visit) ever picked one."""
    return {"chosen": bool(language.chosen_language()), "language": language.language(), "default_language": language.DEFAULT_LANGUAGE}


def board_words(lang):
    """The board's labels in his language for the page, looked for where every program looks (words.files_for). A language
    without any file says so (missing)."""
    if lang == language.DEFAULT_LANGUAGE:
        return {"code": "zh", "words": {}, "language": lang}
    said = {}
    for f in reversed(words.files_for(lang)):  # the one asked first is laid over the others
        said.update({k: v for k, v in store.load(f, {}, lost_ok=True).items() if v})
    if words.words_files(lang):
        return {"code": said.get("_code", lang), "words": said, "language": lang}
    return {"code": "en", "words": said, "language": "English", "missing": lang}


def who(t, board_sid, rows):
    """The chat a task's `chat:` names, as the page shows it: its name, whether it is the board's chat, whether it is
    a background chat in his list (then the board can switch to it)."""
    c = t["chat"]
    if c == "-":
        return None
    if tools.board_ai(c):
        return {"name": "board", "board": True, "id": ""}
    row = next((r for name, mine in rows.items() for r in [tools.get(name).row(mine, c)] if r), None)  # the full id a task card names; nothing guessed
    sid = (row or {}).get("sid") or c
    return {"name": (row or {}).get("name") or c[:8], "board": bool(board_sid) and sid == board_sid,
            "id": sid if row else "", "live": bool(row)}


def langs(p):
    """(his language now, the language the project is written in): the project's is kept when it is added (his
    language then); projects added before that are in the board's first language."""
    return language.language(), translations.written_in(p)


def summary(p, rows):
    tasks = taskwork.tasks(p["path"], *langs(p))
    board_sid = background_chat(session(p["id"]))[2]
    used = steps.used(p["id"])
    for t in tasks:
        t["who"], t["used"] = who(t, board_sid, rows), used.get(t["id"], {})  # used: the skills really opened at each step
    open_tasks = [t for t in tasks if t["open"]]
    return {"id": p["id"], "name": p.get("name") or p["id"], "path": p["path"], "tasks": tasks,
            "open": len(open_tasks), "needs": [t for t in tasks if t["needs"] not in ("", "-")
                                               and t["open"]],
            "running": conversation.busy(p["id"], rows), "ai": choices(p)["roles"]["developer"], **choices(p),
            "ais": {k: v["name"] for k, v in ais.entries().items()},
            "reads": ais.entries().get(choices(p)["roles"]["developer"], {}).get("reads", ["text"]),  # what the developer AI sees of an attachment
            "uploads": UPLOADS, "project_keys": [eid for eid, _ in projectkeys.names(p)],
            # 产品网页: where his phone opens this project's own web product (Tailscale serve, set in project settings)
            "public": remote.public(),  # his products are then at a web address behind the board's password, not in his own network
            "web": {"port": p["web_port"], "url": remote.web(p["web_port"])} if p.get("web_port") else None,
            # his paid keys as this project's settings list them: env = the name its program reads it by from key_file
            "keys": [{"id": e["id"], "name": ais.entry_name(e), "env": ais.env_name(e)}
                     for e in ais.program_keys()],
            "key_file": flowhome.tilde(projectkeys.file_of(p["id"])),
            "flow": (Path(p["path"]) / "flow").is_dir(), "gone": not Path(p["path"]).is_dir(), "language": langs(p)[1],
            "release": flowfiles.release(p["path"]),
            "translating": session(p["id"]).get("translating") == langs(p)[0],
            "kind": projectlist.kind(p), "last": last_chat(p)}


def last_chat(p):
    """A chat project's row on the home page shows its last chat (name and when): None for a software project (its row
    shows its task) or a chat project with no chat yet."""
    if projectlist.kind(p) != "chat":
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
                  "models": [{**x, "default_effort": ais_models.defaults(k, x["id"])[1]} for x in ais_models.model_list(k)] if a["ready"] else [],
                  "unlisted": ais_models.unlisted(k),
                  "default": dict(zip(("model", "effort"), ais_models.defaults(k))) if a["ready"] else {"model": "", "effort": ""},
                  "probes": ais_models.probes(k), "can": ais_models.can(k, v), "why_not": ais_models.why_not(v),
                  "reads": v.get("reads", ["text"])}
    for k, v in ais.entries().items():
        t = threading.Thread(target=one, args=(k, v))
        t.start()
        threads.append(t)
    end = time.time() + 60
    for t in threads:
        t.join(max(0, end - time.time()))
    late = {"late": True, "installed": False, "logged_in": None, "ready": False}  # not answered in a minute: still listed, and said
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
    """The home page: every project's row, and what is his on this computer. What says it changed: home_marks, and each project's."""
    rows = tools.running()  # his chat list, read once for this answer
    return {"projects": [summary(p, rows) for p in projects()], "settings": settings(),
            "paid": [{**ais.shown(e), "used_today": ais_usage.used_today(e["id"]), "turns": ais_usage.turns_estimate(e["id"])} for e in ais.metered_keys()],
            "presets": ais.PRESETS, "new_cap": ais_keys.NEW_CAP, "ready": ais.ready(), "guide": ais_setup.guide(), "feedback": feedback.settings()["on"], "update": update.about(), "news": versionnotes.news(), "learn": learned()}


def at_work():
    """What the notices compare (scripts/notices.py): each project's tasks and whether its AI is at work. It changes with version()."""
    rows = tools.running()
    return [{"id": p["id"], "name": p.get("name") or p["id"], "running": conversation.busy(p["id"], rows),
             "ai": ais.entries().get(choices(p)["roles"]["developer"], {}).get("name") or "AI",
             "tasks": taskwork.tasks(p["path"], *langs(p))} for p in projects()]


def learned():
    """How far he has learned flow (learn.state), brief: he has made programs before, so the course says less."""
    return {**learn.state(), "brief": ais_setup.guide() == "all"}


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
        data = translations.at(root, d, lang, v) if v else (f.read_bytes() if f.is_file() else None)
        return f.name, data
    f = translations.source(root, d)
    return f.name, docversions.at(root, documents.path_of(d), v) if v else (f.read_bytes() if f.is_file() else None)


def doc(root, d, lang, v=""):
    """One of his documents as the page shows it, now or in version v: in lang when there is a translation (current
    or stale: the page marks it), else as written (lang ""). file: the name of what is shown (its kind says how the
    page draws it); text: only for one in words (md, html, txt), its pictures put in (docmake.with_pictures); any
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
        if d == documents.PRINCIPLES:
            names = {p["n"]: p["name"] for p in health_board.principles(plugin_text(root, documents.RULES, lang or translations.PLUGIN_LANGUAGE)[0])}
            text = re.sub(r"^## +(\d+)[ \t]*$", lambda m: f"## {m[1]}. {names[int(m[1])]}" if int(m[1]) in names else m[0], text, flags=re.M)
        if d not in documents.PLUGIN_DOCS:
            text = docmake.with_pictures(root, documents.path_of(d), text, v or None)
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


def page_data(p):
    """What the page of every kind of project shows: something each project has is added here, never in one kind's own
    data (project_data for a software project, chatproj.data for a chat project). What says it changed: page_marks."""
    sess, known = session(p["id"]), learned()
    if "backup" not in known["tips"]:  # only while the page may still tell him of backups: Git is asked
        known["backed"] = bool(backup.target(p["path"])[0])
    return {**summary(p, tools.running()), "learn": known, "news": versionnotes.news(),
            "outputs": doc_rows(p["path"], [d for d in documents.docs(p["path"]) if d["group"] == "output"], langs(p)[0]),  # what AIs made for him: the page's shared file parts read this
            "length": chatlength.of_chat(tools.board_chat(sess.get("ai") or ""), sess)}  # the board's chat now: how long it is and whether to switch (the chat page's bar)


def project_data(pid):
    """Everything a software project's page shows (a chat project's: chatproj.data). What says it changed: project_marks."""
    p = project(pid)
    if not p:
        return None
    root = p["path"]
    data = page_data(p)
    (rules, r_orig), (why, w_orig) = (plugin_text(root, d, langs(p)[0]) for d in (documents.RULES, documents.PRINCIPLES))
    data.update({"modules": flowfiles.modules(root, *langs(p)), "classes": flowfiles.classes(root, *langs(p)),
                 "health": {**health_board.board(root, taskwork.version(root), rules, why),
                            "as_written": [d for d, o in ((documents.RULES, r_orig), (documents.PRINCIPLES, w_orig)) if o]},
                 "skills": skills(),
                 "docs": doc_rows(root, documents.docs(root), langs(p)[0])})
    return data


def _when(*files):
    """When each was last written, "0" for one that is not there."""
    return [str(f.stat().st_mtime) if f.exists() else "0" for f in files]


def home_marks():
    """What says that home_data's own part changed (his AIs and keys, the settings, the update)."""
    return _when(projectlist.PROJECTS, ais.KEYS, ais.READY, language.SETTINGS, feedback.SETTINGS, update.STATE, ais_usage.USAGE, learn.STATE, ais_setup.GUIDE)


def page_marks(p, rows):
    """What says that something page_data shows changed: flow's records, the chats and what they are doing."""
    sess = session(p["id"])
    _, tool, sid = background_chat(sess)
    f = tool.record(sid) if sid else None
    return [taskwork.version(p["path"]), *_when(flowhome.chat_dir(p["id"]) / "chat-notes.json", steps.USED),  # names, hidden ones; the skills opened
            str(log_len(p["id"])), str(f.stat().st_size) if f else "",
            "r" if conversation.busy(p["id"], rows) else (conversation.held(p["id"], rows) or "-")[0],
            str([(q["id"], q["lost"]) for q in conversation.queue_shown(p["id"])]), str(sess.get("translating") or "")]


def project_marks(p):
    """What says that something only project_data shows changed: the health check measures in its own process."""
    return [health_board.version(p["path"])]


# a kind of project (projectlist.kind): what its page is sent, and what says that this changed. The two are written next to
# each other wherever they are; a kind that is a module of its own puts its pair in here itself (chatproj).
KINDS = {"": (project_data, project_marks)}


def version(pid=None):
    """Changes when what a page shows changes: put together from the marks beside each part of the data. Not counted: a file
    of the project that is no record (an output, a README), seen at the next change."""
    parts, rows = home_marks(), tools.running()
    for p in [project(pid)] if pid else projects():
        if p:
            parts += page_marks(p, rows) + KINDS[projectlist.kind(p)][1](p)
    return "|".join(parts)
