"""A project's conversation with its developer AI, as the page uses it: send his words, stop, start a new conversation,
is it busy, what to show. Nothing about a turn is kept here: a background chat is asked each time (its tool,
scripts/tools), a process the board runs is module turns; what the conversation is (which chat, where shown from) is
session.json (module home, its one writer).

Each developer he chose keeps its own chat: switching the developer parks the chat of the old one (its ids and the
board's notes, under session.json's parked) and takes up the chat of the new one if he had it before, so switching
back continues where it was; nothing is ended or forgotten. Only a handover (his 「交接」, or his yes in the chat) replaces
the developer's chat with a fresh one.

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
import flowhome  # noqa: E402
import words  # noqa: E402
import language  # noqa: E402
import chatlist  # noqa: E402
import quota  # noqa: E402
import tools  # noqa: E402
import turns  # noqa: E402
from msg import msg  # noqa: E402
from chatlog import ATTACHED, BOARD_MARK, HANDOVER, STOPPED, log_append, log_unsent  # noqa: E402
from chatlist import chat_key, running  # noqa: E402
from home import IMAGES, background_chat, chat_dir, efforts, models, project, projects, session, session_update, set_role, upload_path  # noqa: E402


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
    if take and now in ("open", "background"):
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
    return now if now in ("open", "background") else None




def chat_cmd(ai, sess, text, name, files=(), model="", effort=""):
    """A chat turn from the AI's entry in ais.json: resume its chat if it has one, else start one. files: his
    attachments; an AI that takes pictures with its own option (the entry's image_arg, at {images}) gets them that way
    too, all others read them from the paths after his words. model, effort: the ones he chose for the developer, at
    {model} and {effort}."""
    entry, sid = ais.entries()[ai], sess.get(f"{ai}_sid")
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


def takes_words(pid, ai):
    """Whether what he says now goes into the turn running: its input still open (turns), nothing of his already
    waiting in the queue (his order is kept), and his daily limit not reached (the same gate a turn's start asks, on
    usage counted as the turn goes). The one answer for sending and for what the page promises."""
    return turns.takes_words(pid) and not session(pid).get("queue") and not quota.refuse(ai)


def send_background(pid, p, entry, sess, text, files, rows, now):
    """His words, made ready by say(), to the chat its program keeps: "ok", or "unsent" (the reason is a line in the
    chat). Under the lock."""
    ai, tool = sess["ai"], tools.of(entry)
    sid = sess.get(f"{ai}_sid")
    row = tool.row(rows.get(tool.name), sid)
    if row and row["sid"] and row["sid"] != sid:  # only its short id was known: resume needs the full one
        sid = session_update(pid, **{f"{ai}_sid": row["sid"]},
                             **({f"{ai}_opened": row["sid"]} if sess.get(f"{ai}_opened") == sid else {}))[f"{ai}_sid"]
    if now == "gone" and not tool.record(sid):  # out of his list but its record kept: resumed, as in a terminal
        sid = None
    cmd = chat_cmd(ai, {f"{ai}_sid": sid}, text, p.get("name") or pid, files, models(pid)["developer"], efforts(pid)["developer"])
    if not shutil.which(cmd[0]):
        log_unsent(pid, msg("这台电脑上找不到 {cmd}。", cmd=cmd[0]))
        return "unsent"
    signed = ais_models.signed_in(entry)
    if signed is False and not tool.afar():
        log_unsent(pid, msg("{name} 还没登录，这次没有发出去。先在看板设置 → AI 账号里登录，再接着说。", name=entry["name"]))
        return "unsent"
    new, err = tool.send(p["path"], sid, cmd, now, signed is True)
    if new:
        session_update(pid, **({f"{ai}_sid": new, f"{ai}_from": 0, f"{ai}_opened": new} if new != sid else {}), handover=None)
    if err:
        log_unsent(pid, err)
    return "ok" if new else "unsent"


def say(pid, text, take=False, board=False, files=(), queue=False):
    """His words to the project's developer AI: "ok" (handed over, or shown in the chat with the error that stopped
    them), "unread" (his chat list could not be read: nothing sent, nothing shown), "unsent" (its program did not take them;
    the reason is a line in the chat, his words are not), "busy"
    (answering), "queued" (answering, and queue: kept in session.json's queue and handed over when this round ends,
    see deliver), "open" / "background" (held: see free(); sent only with take, his yes to end what holds it, like
    "use here" in a messaging app open in two places), or "no such project". board: a command the board sends itself
    (a handover, a translation he asked for in settings): marked as the board's and not shown as his. files: the
    paths of what he attached (home.upload_path), one ATTACHED line each after his words."""
    p = project(pid)
    if not p:
        return "no such project"
    with lock(pid):
        sess = session(pid)
        rows = tools.running() if not turns.running(pid) else {}
        now = free(pid, take, rows)
        if now == "working" and takes_words(pid, sess["ai"]):
            words = slash(text + (" " + BOARD_MARK if board else ""))  # as any turn's words
            words += "\n\n" + "\n".join(ATTACHED + str(f) for f in files) if files else ""
            if turns.interject(pid, words):  # straight into the turn running now, read between its steps
                if not board:
                    log_append(pid, {"who": "him", "text": text, "files": [f.name for f in files]})
                return "ok"
        if now == "working" or (queue and sess.get("queue")):  # behind what already waits: his order is kept
            if not queue:
                return "busy"
            session_update(pid, queue=(sess.get("queue") or []) + [{"id": secrets.token_hex(4), "text": text, "files": [f.name for f in files], "t": time.time()}])
            return "queued"
        if now in ("open", "background"):
            return now
        ai, said = sess["ai"], text
        entry = ais.entries().get(ai)
        if not entry:
            if not board:
                log_append(pid, {"who": "him", "text": said, "files": [f.name for f in files]})
            log_append(pid, {"who": "error", **msg("选的 AI（{ai}）不在了：在项目设置里重新选一个。", ai=ai)})
            log_append(pid, {"who": "end"})
            return "ok"
        text = slash(text + (" " + BOARD_MARK if board else ""), entry.get("skill_command", ""))
        if sess.get("handover") and not text.startswith("/") and flowhome.kind(p) != "chat":  # cleared only once the words were handed
            text = HANDOVER + text  # over; a slash command stays first (its skill reads the files). A chat project has no handover: its card says what to read
        if files:
            text += "\n\n" + "\n".join(ATTACHED + str(f) for f in files)
        if entry.get("card") == "prepend":
            text = card.status_card(Path(p["path"]), f"board:{ai}") + "\n\n" + text
        if entry.get("background"):
            return "unread" if now == "unknown" else send_background(pid, p, entry, sess, text, files, rows, now)
        if not board:
            log_append(pid, {"who": "him", "text": said, "files": [f.name for f in files]})  # a background chat's record carries his words itself
        why = quota.refuse(ai)  # money he did not allow (Codex credits, a paid API past his daily limit): not started
        if why:
            log_append(pid, {"who": "error", **why})
            log_append(pid, {"who": "end"})
            return "ok"
        session_update(pid, handover=None)
        cmd = chat_cmd(ai, sess, text, p.get("name") or pid, files, models(pid)["developer"], efforts(pid)["developer"])
        if not shutil.which(cmd[0]):
            log_append(pid, {"who": "error", **msg("这台电脑上找不到 {cmd}。先装好它（见 flow 的技术手册），再发。", cmd=cmd[0])})
            log_append(pid, {"who": "end"})
            return "ok"
        turns.start(pid, p["path"], ai, cmd, entry["events"], first=text if entry.get("stream_input") else None)
        return "ok"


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


def adopt(pid, chat, take=False):
    """He pressed 「换成它」 on a chat of this project's list (chatlist: every AI's chats from their own records). The
    chat's AI (the entry that ran it: subscription or which paid key) becomes the developer and that chat the board's
    chat, so the board and his terminal talk to the same chat. The chat the board had is parked like any switch
    (switching back takes it up again; nothing is ended). A Claude subscription chat keeps the model and effort it
    really runs (its record says: it keeps the ones it was started with); another AI's takes his choice or its default.
    When the developer changes to another AI, its next turn first reads the project's files (handover), whichever AI.
    The chat the board had is left by the same rule as sending (free): "busy" while it answers, "open" / "background"
    while held unless take, "unread" when its state cannot be read. Else "ok" or "gone"."""
    with lock(pid):
        row = chatlist.find(pid, chat)
        if not row or row["ai"] not in ais.entries():
            return "gone"
        ai, sess = row["ai"], session(pid)
        tool = tools.of(ais.entries()[ai]) if ais.entries()[ai].get("background") else None
        if sess["ai"] == ai and sess.get(f"{ai}_sid") == chat:
            return "ok"
        now = free(pid, take)
        if now in STAYS:
            return STAYS[now]
        was = sess["ai"]
        park(pid)
        set_role(pid, "developer", ai, *(tool.ran_with(chat) if tool else ("", "")))  # what it runs, not the default
        drop = {k: v for k, v in (session(pid).get("parked") or {}).items() if k != chat_key(pid)}  # the adopted chat is this AI's chat now; one it replaced stays in the list
        f = tool.record(chat) if tool else None
        start = {f"{ai}_from": max(0, f.stat().st_size - 200_000) if f else 0} if tool else {}  # the last part of a long chat is enough to see where it is
        # another AI takes over: its next turn first reads the project's files (the handover note), the same for every AI
        session_update(pid, parked=drop, **{f"{ai}_sid": chat}, **start, handover=True if was != ai else None,
                       conversation=str(int(time.time() * 1000)))
        bring_back(pid, chat)  # its lines as he left it
        log_append(pid, {"who": "note", **msg("看板换成了对话「{name}」：在这里说的话都交给它。", name=row["name"])})
        if was != ai:
            names = {"old": ais.entries().get(was, {}).get("name") or was, "new": ais.entries()[ai]["name"]}
            log_append(pid, {"who": "note", **(msg("回答的 AI 从 {old} 换成了 {new}：「换成它」的那个对话是 {new} 的。", **names) if flowhome.kind(project(pid)) == "chat"
                                               else msg("开发从 {old} 换成了 {new}：「换成它」的那个对话是 {new} 的。", **names))})
        return "ok"


def old_log(pid, sid):
    """The one place the board's own lines of a chat it left are kept, by the chat's id, however it was left (another
    developer, a new chat, 「换成它」 to another): an AI whose turns the board runs (Codex, Antigravity, a paid key)
    has its lines only there, so going back to that chat, however, must find them."""
    return chat_dir(pid) / "old" / ("chat-" + re.sub(r"[^\w.-]", "_", sid) + ".jsonl")


def put_away(pid, sid):
    """The board's lines now leave the screen: kept under the chat they belong to (none yet: kept by time)."""
    log = chat_dir(pid) / "log.jsonl"
    if log.exists():
        log.parent.joinpath("old").mkdir(exist_ok=True)
        log.rename(old_log(pid, sid) if sid and not old_log(pid, sid).exists() else log.parent / "old" / f"log-{time.time_ns()}.jsonl")


def bring_back(pid, sid):
    """A chat is the board's again: its lines come back on screen as he left them."""
    if sid and old_log(pid, sid).exists() and not (chat_dir(pid) / "log.jsonl").exists():
        old_log(pid, sid).rename(chat_dir(pid) / "log.jsonl")


def old_is_boards(pid, sid):
    """A chat the board opened itself (it notes each one it starts): the board ends it when it is replaced. Chats he
    opened and the board adopted are his. Known by id, never by name: the name is in whatever language he had then."""
    sess = session(pid)
    return bool(sid) and sid == sess.get(f"{background_chat(sess)[0]}_opened")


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
    sid = sess.get(f"{sess.get('ai')}_sid")
    if entry.get("background"):
        tool = tools.of(entry)
        row = tool.row((rows or {}).get(tool.name), sid) or {}
        out.update(name=row.get("name", ""), started=row.get("started"), sees=bool(row))  # sees: the board knows when his terminal holds it
    out["attach"] = chatlist.attach(pid, sess.get("ai") or "", sid, rows)  # the same command, made in one place, for every AI
    return out


CHAT_FIELDS = ("_sid", "_pos", "_from", "_opened")  # after an entry's id: what belongs to the developer's chat now


def chat_fields(sess):
    return {k: v for k, v in sess.items() if k.endswith(CHAT_FIELDS)}


def park(pid):
    """Put the developer's chat now aside under its chat_key (ids in session.json's parked, the board's lines kept by
    its chat: put_away), leaving no chat as the developer's: the caller takes one up or a fresh one starts. Under the lock."""
    sess, key = session(pid), chat_key(pid)
    keep = chat_fields(sess)
    put_away(pid, sess.get(f"{sess.get('ai')}_sid"))
    parked = dict(sess.get("parked") or {})
    if keep:
        parked[key] = keep
    session_update(pid, parked=parked, **{k: None for k in chat_fields(sess)})


def take_up(pid):
    """The developer's chat_key had a chat before: it becomes the developer's chat again, as it was. Under the lock."""
    sess, key = session(pid), chat_key(pid)
    parked = dict(sess.get("parked") or {})
    keep = parked.pop(key, None) or {}
    bring_back(pid, keep.get(f"{sess.get('ai')}_sid"))
    before = chat_dir(pid) / "parked" / (re.sub(r"[^\w.-]", "_", key) + ".jsonl")  # kept by flow 3.16 and earlier, by AI and model
    if keep.pop("log", None) and before.exists() and not (chat_dir(pid) / "log.jsonl").exists():
        before.rename(chat_dir(pid) / "log.jsonl")
    session_update(pid, parked=parked, **keep)


def switch_developer(pid, ai, model="", effort="", take=False):
    """Another developer AI, model or effort (his choice in settings, or his words to the AI, carried out by handover).
    Not while the project's AI is answering ("busy"): the new one would work in the same folder at the same time.
    The chat now is parked, never ended; the new developer's chat is taken up if he had it before, else it starts at
    its first turn. Either way that turn first reads the project files (handover), since the other developer may have
    worked meanwhile. A Claude chat keeps the model and effort it was started with, so each of those is its own chat
    (chatlist.chat_key); Codex takes them each turn. A chat held (open in his terminal, or work it started still running)
    is left by the same rule as sending (free): "open" / "background" unless take, his yes; else the new developer would
    work in the same folder at the same time. Returns "ok" or one of STAYS'
    answers; on anything but "ok" nothing changed."""
    entry = ais.entries()[ai]
    model = model if entry.get("model_arg") else ""
    effort = effort if entry.get("effort_arg") else ""
    with lock(pid):
        now = free(pid, take)
        if now in STAYS:
            return STAYS[now]
        old = chat_key(pid)
        park(pid)
        set_role(pid, "developer", ai, model, effort)
        take_up(pid)
        if chat_key(pid) != old:
            session_update(pid, handover=True, conversation=str(int(time.time() * 1000)))
        m, e = running(pid)  # named, defaults included: the same as the top bar
        who = entry["name"] + "".join(f" · {x}" for x in (m, e) if x)
        log_append(pid, {"who": "note", **(msg("已换成 {ai} 来回答。下一句话由它接着聊，它会先读这个项目的指令和记忆。", ai=who) if flowhome.kind(project(pid)) == "chat"
                                           else msg("已换成 {ai} 来开发。下一句话由它接着做，它会先读项目文件接手。", ai=who))})
    return "ok"


def handover(pid, take=False, said=""):
    """Hand the project over to a fresh chat (rules: Changing chats): the old chat ends, a new one starts at once with
    skill next, which reads the project files and continues; he does nothing else. When the chat asked for another
    developer on his words, it is a switch instead (the old chat parked, the new developer's taken up or started). One way for both his 「交接」 button
    and a chat's request on his words (said; scripts/handover.py, carried out by the board when that chat's turn is over);
    a line in the new chat says which of the two it was.
    "ok"; "unsent": the new chat is there but its AI did not start, a line in it says why; or one of STAYS' answers: nothing changed ("open" / "background": done only with take, his yes to end what holds
    it)."""
    if not project(pid):
        return "no such project"
    if flowhome.kind(project(pid)) == "chat":  # his decision 38: a chat project has many chats and no handover
        session_update(pid, handover_wanted=None, handover_to=None, handover_said=None)
        return "chat"
    to = session(pid).get("handover_to")  # the chat asked for another developer on his words (scripts/handover.py)
    r = switch_developer(pid, to["ai"], to.get("model", ""), efforts(pid)["developer"], take) if to and to.get("ai") in ais.entries() else new_conversation(pid, take)
    if r != "ok":
        return r
    session_update(pid, handover_wanted=None, handover_to=None, handover_said=None)
    log_append(pid, {"who": "note", **(msg("因为你说了「{said}」。", said=said) if said else msg("因为你点了「交接」。"))})
    r = say(pid, "/next", board=True)  # a slash command opens skill next for sure; plain words did not
    if r in STAYS.values():
        log_append(pid, {"who": "error", **msg("新的 AI 还没开始接手：它原来的对话正在答话、在你的终端里开着、后台还有事在跑，或者状态读不到。过一会儿在这里说一句话，它就接着做。")})
        return "unsent"
    return r


def new_conversation(pid, take=False, handover=True):
    """The first half of a handover: an empty screen, the developer's chat now ended (parked chats of other developers
    are not touched). handover=False: only a new chat (a chat project's 「＋」): its first turn reads no project
    files and no handover line is shown; the old chat stays in the list to go back to. Not while the project's AI is answering or its
    chat is held (open in his terminal, or work still running) unless take (STAYS). The used Claude chat
    leaves his list if the board opened it (its record stays resumable); the old notes are kept in old/."""
    with lock(pid):
        sess = session(pid)
        _, tool, sid = background_chat(sess)
        now = free(pid, take)
        if now in STAYS:
            return STAYS[now]
        if now == "idle":
            tool.stop(sid)
        if now != "gone" and old_is_boards(pid, sid):  # only a chat the board opened leaves his list; one he opened
            tool.remove(sid)                             # himself and the board adopted stays his (decision 18)
        put_away(pid, sess.get(f"{sess['ai']}_sid"))  # kept under its chat, so 「换成它」 back to it shows it again (adopt)
        forget = {k: None for k in sess if k.endswith(("_sid", "_pos", "_from"))}
        session_update(pid, **forget, conversation=str(int(time.time() * 1000)), handover=True if handover else None)
        if handover:
            log_append(pid, {"who": "note", **msg("交接给了新对话：它先读项目文件，再接着做没做完的任务。")})
        return "ok"
