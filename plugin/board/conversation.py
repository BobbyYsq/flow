"""A project's conversation with its developer AI, as the page uses it: send his words, stop, is it busy,
what to show. Nothing about a turn is kept here but when each project began to answer: a background chat is asked each time (its tool,
scripts/tools), a process the board runs is module turns; what the conversation is (which chat, where shown from) is
session.json (module board-sessions, its one writer).

Changing which chat that is (another developer, a handover, 「换成它」, a new chat) is module board-switch (switching.py),
by this module's one rule for when a chat may be left (free).

One project, one AI working at a time: the project's background chat counts whichever AI he chose afterwards. Sending,
stopping and a new conversation take the project's lock, ask, and act in one step, so two taps at once never both send,
and a stop tapped while a message is still being handed over waits for it and then stops it.
"""
import json
import re
import secrets
import shutil
import threading
import time
from pathlib import Path

import ais  # noqa: E402  (server.py put plugin/scripts on the path)

import ais_models  # noqa: E402
import card  # noqa: E402
import cardtext  # noqa: E402
import projectlist  # noqa: E402
import words  # noqa: E402
import language  # noqa: E402
import chatlist  # noqa: E402
import quota  # noqa: E402
import tools  # noqa: E402
import turns  # noqa: E402
from msg import msg  # noqa: E402
from chatlog import ATTACHED, BOARD_MARK, HANDOVER, STOPPED, log_append, log_unsent  # noqa: E402
from chatlist import running  # noqa: E402
from home import efforts, models, project, projects  # noqa: E402
from sessions import background_chat, boards_own, note_chat, session, session_update  # noqa: E402
from uploads import IMAGES, upload_path  # noqa: E402


_LOCKS, _LOCKS_LOCK = {}, threading.Lock()


def lock(pid):
    with _LOCKS_LOCK:
        return _LOCKS.setdefault(pid, threading.Lock())


def chat_state(pid, rows=None):
    """The project's background chat now (tools.state), "gone" if it has none."""
    _, tool, sid = background_chat(session(pid))
    return tools.state(tool, sid, rows)


# the states (free) in which the project's chat is not left, and the answer each gives the page: not known is said as
# that, never as busy
HELD = ("open", "background")  # nobody answers, but a process holds the chat: sending ends it, so he is asked first
STAYS = {"working": "busy", "unknown": "unread", "open": "open", "background": "background"}


def free(pid, take=False, rows=None):
    """The one rule for leaving the project's chat (sending to it, handing over, switching the developer, 「换成它」):
    its state now, after making way if he said yes. "working" (answering: never left mid-answer), "open" / "background"
    (held: open in his terminal, or work it started still runs; with take, his yes, what holds it is stopped and it is
    asked again, so a stop that did not take is never passed off as done), else what tools.state says ("idle",
    "off", "gone", "unknown"). Call it under lock(pid)."""
    if turns.running(pid):
        return "working"
    _, tool, sid = background_chat(session(pid))
    now = tools.state(tool, sid, rows)
    if take and now in HELD:
        tool.stop(sid)
        now = tools.state(tool, sid)
    return now


def quiet():
    """No AI is answering in any project now (flow may restart itself)."""
    rows = tools.running()
    return not any(busy(p["id"], rows) for p in projects())


def busy(pid, rows=None):
    """Is the project's AI answering now (rows: his chat list if already read). Only then the page shows it thinking
    and offers stop instead of send."""
    now = turns.running(pid) or chat_state(pid, rows) == "working"
    if now:
        BEGAN.setdefault(pid, time.time())
    else:
        BEGAN.pop(pid, None)
    return now


BEGAN = {}  # project -> when its AI was first seen answering this time (the board looks every second or two)


def took(pid):
    """For how many seconds its AI has been answering, 0 when it is not."""
    return time.time() - BEGAN[pid] if pid in BEGAN else 0


def held(pid, rows=None):
    """Not answering, but a process holds the chat, so sending here first ends it (he is asked): "open" (in his
    terminal) or "background" (work it started still runs); None otherwise."""
    if turns.running(pid):
        return None
    now = chat_state(pid, rows)
    return now if now in HELD else None


def chat_cmd(ai, sess, text, name, files=(), model="", effort=""):
    """A chat turn from the AI's entry in ais.json: resume its chat if it has one, else start one. files: his
    attachments; an AI that takes pictures with its own option (the entry's image_arg, at {images}) gets them that way
    too, all others read them from the paths after his words. model, effort: the ones he chose for the developer, at
    {model} and {effort}."""
    entry, sid = ais.entries()[ai], sess.get(ais.sid_key(ai))
    model, effort = ais_models.pick(ai, model, effort)  # nothing chosen: the default the board shows, named in the command
    form = entry["chat_resume"] if sid else entry["chat_new"]
    chat_name = words.word("flow·看板·{project}", project=name)  # what he sees in his chat list, in his language
    out = []
    for x in form:
        if x == "{images}":
            out += [a.replace("{file}", str(f)) for f in files if f.suffix.lower() in IMAGES for a in entry.get("image_arg", [])]
        elif x == "{model}":
            out += ais.model_words(entry, model)
        elif x == "{effort}":
            out += ais.effort_words(entry, effort)
        elif x == "{settings}":  # the entry's settings, with his language under its language_setting (ais.json _doc)
            lang = language.chosen_language()
            out.append(json.dumps({**entry.get("settings", {}), **({entry["language_setting"]: lang} if lang and entry.get("language_setting") else {})}, ensure_ascii=False))
        else:
            out.append(x.replace("{prompt}", text).replace("{sid}", sid or "").replace("{chat_name}", chat_name))
    return out


def slash(text, form=""):
    """「/plan 加一个导出按钮」: one of flow's skills, typed the way he would in a terminal. An AI that takes flow's
    skills as commands gets its own (form: its entry's skill_command, /flow:plan …); others the same request in words."""
    m = re.match(r"\s*/([a-z][a-z-]*)(?:\s+([\s\S]*))?$", text)
    skills = Path(__file__).resolve().parent.parent / "skills"
    if not m or not (skills / m.group(1) / "SKILL.md").is_file():
        return text
    rest = (m.group(2) or "").strip()
    return f"{form.replace('{skill}', m.group(1))} {rest}".rstrip() if form else f"用 {m.group(1)} 技能" + (f"：{rest}" if rest else "")  # not shown to him


def worded(text, files, board, form=""):
    """What he said as an AI gets it: a skill in the AI's own way (slash), the board's mark on what it sends itself, one
    ATTACHED line a file. chatlog.his_words takes it apart again."""
    said = slash(text + (" " + BOARD_MARK if board else ""), form)
    return said + ("\n\n" + "\n".join(ATTACHED + str(f) for f in files) if files else "")


def takes_words(pid, ai):
    """Whether what he says now goes into the turn running: its input still open (turns), nothing of his already
    waiting in the queue (his order is kept), and his daily limit not reached (the same gate a turn's start asks, on
    usage counted as the turn goes). The one answer for sending and for what the page promises."""
    return turns.takes_words(pid) and not session(pid).get("queue") and not quota.refuse(ai)


def send_background(pid, p, entry, sess, text, files, rows, now):
    """His words, made ready by say(), to the chat its program keeps: "ok", or "unsent" (the reason is a line in the
    chat). Under the lock. Only here he is asked for a login first: a program that keeps the chat takes the words and fails
    later, out of the board's sight; a turn the board runs itself says it when it ends (turns.py)."""
    ai, tool = sess["ai"], tools.of(entry)
    sid = sess.get(ais.sid_key(ai))
    row = tool.row(rows.get(tool.name), sid)
    if row and row["sid"] and row["sid"] != sid:  # only its short id was known: resume needs the full one
        note_chat(pid, row["sid"], opened=boards_own(pid, sid) or None)
        sid = session_update(pid, **{ais.sid_key(ai): row["sid"]})[ais.sid_key(ai)]
    if now == "gone" and not tool.record(sid):  # out of his list but its record kept: resumed, as in a terminal
        sid = None
    cmd = chat_cmd(ai, {ais.sid_key(ai): sid}, text, p.get("name") or pid, files, models(pid)["developer"], efforts(pid)["developer"])
    if not shutil.which(cmd[0]):
        log_unsent(pid, turns.no_program(cmd))
        return "unsent"
    signed = ais_models.signed_in(entry)
    if not ais_models.can_talk(entry, signed):
        log_unsent(pid, msg("{name} 还没登录，这次没有发出去。先在看板设置 → AI 账号里登录，再接着说。", name=entry["name"]))
        return "unsent"
    new, err = tool.send(p["path"], sid, cmd, now, signed is True)
    if new:
        if new != sid:
            note_chat(pid, new, opened=True)
        session_update(pid, **({ais.sid_key(ai): new, f"{ai}_from": 0} if new != sid else {}), handover=None)
    if err:
        log_unsent(pid, err)
    return "ok" if new else "unsent"


def say(pid, text, take=False, board=False, files=(), queue=False):
    """His words to the project's developer AI: "ok" (the AI has them: the same for every AI, so a caller may let go of
    them), "unread" (his chat list could not be read: nothing sent, nothing shown), "unsent" (not started: no such AI, not signed in, money or quota, its program did not take them;
    the reason is a line in the chat, his words are not), "busy"
    (answering), "queued" (answering, and queue: kept in session.json's queue and handed over when this round ends,
    see deliver), "open" / "background" (held: see free(); sent only with take, his yes to end what holds it, like
    "use here" in a messaging app open in two places), or "no such project". board: a command the board sends itself
    (a handover, a translation he asked for in settings): marked as the board's and not shown as his. files: the
    paths of what he attached (uploads.upload_path), one ATTACHED line each after his words."""
    p = project(pid)
    if not p:
        return "no such project"
    with lock(pid):
        sess = session(pid)
        rows = tools.running() if not turns.running(pid) else {}
        now = free(pid, take, rows)
        if now == "working" and takes_words(pid, sess["ai"]):
            if turns.interject(pid, worded(text, files, board)):  # straight into the turn running now, read between its steps
                if not board:
                    log_append(pid, {"who": "him", "text": text, "files": [f.name for f in files]})
                return "ok"
        if now == "working" or (queue and sess.get("queue")):  # behind what already waits: his order is kept
            if not queue:
                return "busy"
            session_update(pid, queue=(sess.get("queue") or []) + [{"id": secrets.token_hex(4), "text": text, "files": [f.name for f in files], "t": time.time()}])
            return "queued"
        if now in STAYS:  # "unknown" too; working was answered above
            return STAYS[now]
        ai, said = sess["ai"], text
        entry = ais.entries().get(ai)
        if not entry:
            log_unsent(pid, msg("选的 AI（{ai}）不在了：在项目设置里重新选一个。", ai=ai))
            return "unsent"
        text = worded(text, files, board, entry.get("skill_command", ""))
        if sess.get("handover") and not text.startswith("/") and projectlist.kind(p) != "chat":  # cleared only once the words were handed
            text = HANDOVER + text  # over; a slash command stays first (its skill reads the files). A chat project has no handover: its card says what to read
        if entry.get("card") == "prepend":
            text = cardtext.before(card.status_card(Path(p["path"]), tools.board_chat(ai)), text)
        why = quota.refuse(ai)  # money he did not allow (Codex credits, a paid API past his daily limit): not started, whichever way it goes
        if why:
            log_unsent(pid, why)
            return "unsent"
        if entry.get("background"):
            return send_background(pid, p, entry, sess, text, files, rows, now)
        def begun():
            session_update(pid, handover=None)
            if not board:
                log_append(pid, {"who": "him", "text": said, "files": [f.name for f in files]})  # a background chat's record carries his words itself
        cmd = chat_cmd(ai, sess, text, p.get("name") or pid, files, models(pid)["developer"], efforts(pid)["developer"])
        why = turns.start(pid, p["path"], ai, cmd, entry["events"], first=text if entry.get("stream_input") else None, begun=begun)
        if why:
            log_unsent(pid, why)
        return "unsent" if why else "ok"


def qid(x):
    """A queued line's id."""
    return str(x.get("id") or "")


def unqueue(pid, i):
    """He took back one of the lines waiting for this round to end, by its id: "ok", or "gone" if it was already
    handed over."""
    with lock(pid):
        q = list(session(pid).get("queue") or [])
        if i not in [qid(x) for x in q]:
            return "gone"
        session_update(pid, queue=[x for x in q if qid(x) != i])
        return "ok"


DELIVER_FILES = 10  # attachments in one message to an AI


def deliver(pid):
    """This round is over: what he sent meanwhile goes to the AI as one message, in his order (as Claude Code joins
    what was typed while it worked). Stays queued while the chat is held (open in his terminal, or work running):
    sending then needs his yes. An attachment cleaned up meanwhile is left out; more than
    DELIVER_FILES go in several rounds."""
    with lock(pid):
        q = list(session(pid).get("queue") or [])
        if not q:
            return "ok"
    go, files = [], []
    for x in q:
        his = [f for f in (upload_path(pid, n) for n in x.get("files") or []) if f]
        if go and len(files) + len(his) > DELIVER_FILES:
            break  # this line and the later ones wait for the next round, whole
        go.append(x)
        files += his
    r = say(pid, "\n\n".join(x["text"] for x in go if x.get("text")), files=files)  # the lines stay queued until they are handed over: nothing lost if this fails
    if r == "ok":  # only what was sent leaves; a line queued meanwhile (or taken back meanwhile) keeps its place
        with lock(pid):
            sent = {qid(x) for x in go}
            session_update(pid, queue=[x for x in session(pid).get("queue") or [] if qid(x) not in sent])
    return r


def stop(pid):
    """He pressed stop: the board's own process, or the project's background chat if a process holds it (working, or
    open in his terminal: his tap is his choice). Waits for a message still being handed over, then stops it.
    "ok", "not running", or "not stopped" (it did not let go: nothing is said to have stopped)."""
    with lock(pid):
        if turns.stop(pid):
            return "ok"
        _, tool, sid = background_chat(session(pid))
        if tools.state(tool, sid) in ("working", "open", "background", "unknown"):  # unknown: his list unreadable, so stop to be sure
            if not tool.stop(sid):
                return "not stopped"
            log_append(pid, dict(STOPPED))
            return "ok"
        return "not running"


def chat_info(pid, rows):
    """Who the page is talking to: the AI's name, model and effort, and the terminal command that opens the same chat
    (chatlist.attach, the same for every AI; a Claude background chat also its name and start from its chat list)."""
    sess = session(pid)
    entry = ais.entries().get(sess.get("ai") or "", {})
    run = running(pid)  # what the next turn runs with, named (the top bar shows it: he always sees the model and effort)
    out = {"ai": entry.get("name", sess.get("ai", "")), "name": "", "started": None, "attach": "", "sees": False,
           "model": run[0], "effort": run[1], "takes_effort": bool(entry.get("effort_arg") and entry.get("efforts")),
           # what he says while it works reaches this turn now (its input open), else it waits for the turn's end
           "interject": bool(entry.get("stream_input")) and (not turns.running(pid) or takes_words(pid, sess.get("ai", "")))}
    sid = sess.get(ais.sid_key(sess["ai"]))
    if entry.get("background"):
        tool = tools.of(entry)
        row = tool.row((rows or {}).get(tool.name), sid) or {}
        out.update(name=row.get("name", ""), started=row.get("started"), sees=bool(row))  # sees: the board knows when his terminal holds it
    out["attach"] = chatlist.attach(pid, sess.get("ai") or "", sid, rows)  # the same command, made in one place, for every AI
    return out
