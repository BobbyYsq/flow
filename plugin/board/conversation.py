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
from home import efforts, models, project, projects, roles  # noqa: E402
from sessions import background_chat, boards_own, note_chat, queue_change, queued, session, session_update, waiting  # noqa: E402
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
HELD = ("open", "background", "asks")  # nobody answers, but a process holds the chat: what would end it asks him first
STAYS = {"working": "busy", "unknown": "unread", "open": "open", "background": "background", "asks": "asks"}


def free(pid, take=False, rows=None):
    """The one rule for leaving the project's chat (a turn of its own, handing over, switching the developer, 「换成它」):
    its state now, after making way if he said yes. "working" (answering: never left mid-answer), one of HELD
    (open in his terminal, work it started still runs, or it waits for him to allow or choose something; with take, his yes, what holds it is stopped and it is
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


def let_go(ai, take=False):
    """Before he signs out of this AI: what of it is at work or held: projects (their names), others (how many chats of it he
    opened outside the board), unread (its list of chats cannot be read: there may be more). With take, his yes, those same ones are stopped and it is asked again, so what is told is what
    really goes on (a chat in a terminal window ends only with that window; what cannot be read he has said yes to). Nothing of it left: its program behind the chats is ended too."""
    tool = tools.of(ais.entries()[ai])
    mine = [p for p in projects() if roles(p["id"])["developer"] == ai]
    ours = {session(p["id"]).get(ais.sid_key(ai)) for p in mine}

    def on(rows):
        return [p for p in mine if state_now(p["id"], rows) in STAYS], [r for r in rows.get(tool.name) or [] if r["state"] in ("working", *HELD) and r["sid"] not in ours]
    rows = tools.running()
    unread = tool.background and rows.get(tool.name) is None and not take
    at, others = on(rows)
    if take:
        for p in at:
            stop(p["id"])
        for r in others:
            if r["shared"]:
                tool.stop(r["sid"])
        at, others = on(tools.running())
    if not at and not others and not unread:
        tool.close()
    return {"projects": [p["name"] for p in at], "others": len(others), "unread": unread}


def quiet():
    """No AI is answering in any project now (flow may restart itself); one whose state cannot be read may be."""
    rows = tools.running()
    return not any(state_now(p["id"], rows) in ("working", "unknown") for p in projects())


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
    """Not answering, but a process holds the chat (one of HELD); None otherwise."""
    if turns.running(pid):
        return None
    now = chat_state(pid, rows)
    return now if now in HELD else None


def left(pid, rows):
    """What still runs behind a chat that has answered, for the page: {what (the oldest, "" when it has no name), n (how many), took (seconds)};
    None when it is not so."""
    if held(pid, rows) != "background":
        return None
    _, tool, sid = background_chat(session(pid))
    try:
        on = tool.left(sid, (tool.row(rows.get(tool.name), sid) or {}).get("started") or 0)
    except OSError:  # its record cannot be read now: he is told without the name
        on = []
    return {"what": on[0]["what"], "n": len(on), "took": max(0, time.time() - on[0]["since"])} if on else {"what": "", "n": 0, "took": 0}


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


def command(text):
    """A command of the AI's own program (「/compact」), not one of flow's skills: only between turns, never typed into a
    chat at work."""
    return bool(re.match(r"\s*/[\w:-]+(\s|$)", text)) and slash(text) == text


def way(pid, now, rows=None, text=""):
    """Where what he says goes now: "turn" (into the turn the board runs: its input is open), "chat" (into the chat its
    program keeps, at work or held: Tool.into), "start" (nothing holds the chat: a turn of its own), or why it cannot go
    by itself: "working" (when this turn ends), one of HELD (what holds it ends, or he says yes: free; "asks": he answers it),
    "unknown". now: the state just read (free, state_now). The one answer for sending, for when what waits goes, and for
    what the page promises. Past his daily limit nothing goes into a turn at work: the gate a turn's start asks, on usage
    counted as the turn goes."""
    if now not in STAYS:
        return "start"
    ai = session(pid).get("ai")
    if now == "unknown" or quota.refuse(ai):
        return now
    if turns.running(pid):
        return "turn" if turns.takes_words(pid) else now
    _, tool, sid = background_chat(session(pid))
    row = tool and tool.row(tool.running() if rows is None else rows.get(tool.name), sid)
    return "chat" if row and tool.joins(row) and not command(text) else now


def state_now(pid, rows=None):
    """Its state as way() takes it: a turn of the board's own, else its background chat."""
    return "working" if turns.running(pid) else chat_state(pid, rows)


def waits(pid, rows=None):
    """Why what he sent waits: way()'s answer for the first line of the queue when it cannot go by itself now; "" when
    nothing waits, or it goes at the next look (chat-jobs)."""
    q = waiting(session(pid))
    to = way(pid, state_now(pid, rows), rows, q[0].get("text") or "") if q else ""
    return to if to in STAYS else ""


def taking_over(p, sess, text):
    """His words as the AI gets them when it takes the project over (a handover, another chat): told first to read the
    project's files, whichever way the words go. A slash command stays first (its skill reads the files); a chat project
    has no handover: its card says what to read."""
    return HANDOVER + text if sess.get("handover") and not text.startswith("/") and projectlist.kind(p) != "chat" else text


GIVEN = 6 * 3600  # seconds a line put in is kept for the page: far past any one step of an AI


def given(pid):
    """What went into the chat at work and its record may not show yet: it writes his words where the AI reads them, after the
    step at hand, which can take minutes. The page shows those it does not find in the chat, so he sees they are there."""
    sess = session(pid)
    return [x for x in sess.get("given") or [] if x["t"] > time.time() - GIVEN and x["sid"] == sess.get(ais.sid_key(sess["ai"]))]


def put_in(pid, p, sess, to, text, files, board):
    """His words into the turn or the chat at work (way said which): True when they went in, or may have (then a line in
    the chat says so with his words, and they are never sent again by themselves)."""
    entry = ais.entries().get(sess["ai"]) or {}
    if to == "turn":
        if not turns.interject(pid, worded(text, files, board)):  # read between its steps
            return False
        if not board:
            log_append(pid, {"who": "him", "text": text, "files": [f.name for f in files]})
        return True
    _, tool, sid = background_chat(sess)
    was = given(pid)
    if not board:  # kept before they go: never out of his sight, and a disk that takes nothing more stops here
        session_update(pid, given=[*was, {**queued(text, [f.name for f in files]), "sid": sid}])
    got = tool.into(p["path"], sid, taking_over(p, sess, worded(text, files, board, entry.get("skill_command", ""))))  # its record carries his words itself
    session_update(pid, **({"given": was} if got == "no" else {"handover": None}))
    if got == "unsure":
        log_append(pid, {"who": "note", **msg("这句送进去了，但还看不到 {ai} 收下：「{t}」。过一会儿没有回应，再发一次。", ai=entry.get("name", sess["ai"]), t=text[:300])})
    return got != "no"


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


def say(pid, text, take=False, board=False, files=(), queue=False, waited=False):
    """His words to the project's developer AI: "ok" (the AI has them: the same for every AI, so a caller may let go of
    them), "unread" (his chat list could not be read: nothing sent, nothing shown), "unsent" (not started: no such AI, not signed in, money or quota, its program did not take them;
    the reason is a line in the chat, his words are not), "busy"
    (answering), "queued" (it cannot go now, and queue: kept in session.json's queue and handed over once it can,
    see deliver), one of HELD (held, and words cannot go in (way); sent only with take, his yes to end what
    holds it, like "use here" in a messaging app open in two places), or "no such project". waited: these are the queue's
    own first lines (deliver); others go behind what waits, his order is kept. board: a command the board sends itself
    (a handover, a translation he asked for in settings): marked as the board's and not shown as his. files: the
    paths of what he attached (uploads.upload_path), one ATTACHED line each after his words."""
    p = project(pid)
    if not p:
        return "no such project"
    with lock(pid):
        sess = session(pid)
        rows = tools.running() if not turns.running(pid) else {}
        now, behind = free(pid, take, rows), bool(waiting(sess)) and not waited
        to = way(pid, now, rows, text)
        if to in ("turn", "chat") and not behind:
            if put_in(pid, p, sess, to, text, files, board):
                return "ok"
            now = state_now(pid)  # it did not take them: its turn ended meanwhile, or it asks him something
        if now == "working" or queue and (behind or now in STAYS and to in ("chat", "asks")):  # asks: only he can answer it, and Enter there would
            if not queue:
                return "busy"
            queue_change(pid, lambda q: [*q, queued(text, [f.name for f in files])])
            return "queued"
        ai, said = sess["ai"], text
        entry = ais.entries().get(ai)
        if not entry:
            log_unsent(pid, msg("选的 AI（{ai}）不在了：在项目设置里重新选一个。", ai=ai))
            return "unsent"
        why = quota.refuse(ai)  # money he did not allow (a subscription near its line, a paid API at his daily limit): not started, whichever way it goes, and said before who holds the chat
        if why:
            log_unsent(pid, why)
            return "unsent"
        if now in STAYS:  # "unknown" too; working was answered above
            return STAYS[now]
        text = worded(text, files, board, entry.get("skill_command", ""))
        text = taking_over(p, sess, text)  # the mark is cleared only once the words were handed over
        if entry.get("card") == "prepend":
            text = cardtext.before(card.status_card(Path(p["path"]), tools.board_chat(ai)), text)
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
        if i in HANDED.get(pid, ()) or i not in [qid(x) for x in session(pid).get("queue") or []]:
            return "gone"
        queue_change(pid, lambda q: [x for x in q if qid(x) != i])
        return "ok"


def unsent(pid):
    """The project goes off the board: what still waits is not sent by itself should it come back; its words stay, in the chat."""
    with lock(pid):
        left = session(pid).get("queue")
        if not left:
            return
        for x in left:
            log_append(pid, {"who": "note", **msg("项目移除时，这句还没发出去，以后也不会自己发：「{t}」", t=x.get("text") or "、".join(x.get("files") or []))})
        queue_change(pid, lambda q: [])


DELIVER_FILES = 10  # attachments in one message to an AI
HANDED = {}  # project -> the ids of the lines being handed over now


def queue_shown(pid):
    """What waits, for the page: {id, text, files, lost (it was being handed over when something broke: whether it arrived is not known)}.
    What is being handed over now is not among them."""
    return [{"id": qid(x), "text": x.get("text", ""), "files": x.get("files") or [], "lost": bool(x.get("going"))}
            for x in session(pid).get("queue") or [] if qid(x) not in HANDED.get(pid, ())]


def deliver(pid):
    """What he sent while it could not go, handed over as one message in his order (as Claude Code joins what was typed
    while it worked), once it can go by itself (waits): often into the turn at work. An attachment cleaned up meanwhile
    is left out; more than DELIVER_FILES go in several rounds. The lines stay in the file, marked, until the answer is there: when the board
    ends or something breaks in between, nobody knows whether they arrived, so they are neither lost nor sent a second time: he is shown them."""
    q = waiting(session(pid))
    if not q:
        return "ok"
    go, files = [], []
    for x in q:
        his = [f for f in (upload_path(pid, n) for n in x.get("files") or []) if f]
        if go and len(files) + len(his) > DELIVER_FILES:
            break  # this line and the later ones wait for the next round, whole
        go.append(x)
        files += his
    ids = {qid(x) for x in go}
    HANDED[pid] = ids
    try:
        queue_change(pid, lambda q: [{**x, "going": True} if qid(x) in ids else x for x in q])  # before they go: a disk that takes nothing more stops here
        r = say(pid, "\n\n".join(x["text"] for x in go if x.get("text")), files=files, waited=True)
        queue_change(pid, lambda q: [{k: v for k, v in x.items() if k != "going"} if qid(x) in ids else x for x in q if r != "ok" or qid(x) not in ids])
    finally:
        HANDED.pop(pid, None)
    return r


def stop(pid):
    """He pressed stop: the board's own process, or the project's background chat if a process holds it (working, or
    open in his terminal: his tap is his choice). Waits for a message still being handed over, then stops it.
    "ok", "not running", or "not stopped" (it did not let go: nothing is said to have stopped)."""
    with lock(pid):
        if turns.stop(pid):
            return "ok"
        _, tool, sid = background_chat(session(pid))
        if tools.state(tool, sid) in STAYS:  # unknown: his list unreadable, so stop to be sure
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
           "interject": not waiting(sess) and way(pid, state_now(pid, rows), rows) in ("turn", "chat", "start"),
           "waits": waits(pid, rows), "given": [{k: x[k] for k in ("text", "files", "t")} for x in given(pid)]}
    sid = sess.get(ais.sid_key(sess["ai"]))
    if entry.get("background"):
        tool = tools.of(entry)
        row = tool.row((rows or {}).get(tool.name), sid) or {}
        out.update(name=row.get("name", ""), started=row.get("started"), sees=bool(row))  # sees: the board knows when his terminal holds it
    out["attach"] = chatlist.attach(pid, sess.get("ai") or "", sid, rows)  # the same command, made in one place, for every AI
    return out
