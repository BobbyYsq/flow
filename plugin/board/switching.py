"""Which chat a project's conversation is, and changing it: another developer, a handover to a fresh chat, 「换成它」 on a
chat of the list, a chat project's 「＋」. Module board-switch. When a chat may be left is conversation.free, asked here
under the same lock; what a chat takes with it is sessions.chat_fields and the board's own lines
(put_away, bring_back): every way of leaving goes through leave() and every way back through take_up().

Each developer he chose keeps its own chat: switching the developer parks the chat of the old one (its ids and the
board's notes, under session.json's parked) and takes up the chat of the new one if he had it before, so switching
back continues where it was; nothing is ended or forgotten. Only a handover (his 「交接」, or his yes in the chat) replaces
the developer's chat with a fresh one.
"""
import re
import time

import ais  # noqa: E402  (server.py put plugin/scripts on the path)
import ais_models  # noqa: E402
import ais_keys  # noqa: E402
import chatlist  # noqa: E402
import handover as asked  # noqa: E402  (scripts/handover.py: a chat's request)
import projectlist  # noqa: E402
import tools  # noqa: E402
from msg import msg  # noqa: E402
from chatlog import log_append  # noqa: E402
from chatlist import chat_key, running  # noqa: E402
from conversation import STAYS, free, lock, say  # noqa: E402
from flowhome import chat_dir  # noqa: E402
from home import efforts, project, projects, roles, set_role  # noqa: E402
from sessions import background_chat, boards_own, chat_fields, note_chat, session, session_update  # noqa: E402


def adopt(pid, chat, take=False):
    """He pressed 「换成它」 on a chat of this project's list (chatlist: every AI's chats from their own records). The
    chat's AI (the entry that ran it: subscription or which paid key) becomes the developer and that chat the board's
    chat, so the board and his terminal talk to the same chat. The chat the board had is parked like any switch
    (switching back takes it up again), but for one of the same AI, model and effort: this chat takes its place there, and
    it stays in the list. Nothing is ended. A Claude subscription chat keeps the model and effort it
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
        if sess["ai"] == ai and sess.get(ais.sid_key(ai)) == chat:
            return "ok"
        now = free(pid, take)
        if now in STAYS:
            return STAYS[now]
        was = sess["ai"]
        leave(pid)
        set_role(pid, "developer", ai=ai, **dict(zip(("model", "effort"), tool.ran_with(chat))) if tool else {})  # what it runs, not the default
        f = tool.record(chat) if tool else None
        take_up(pid, chat, (max(0, f.stat().st_size - 200_000) if f else 0) if tool else None)  # the last part of a long chat is enough to see where it is
        # another AI takes over: its next turn first reads the project's files (the handover note), the same for every AI
        fresh(pid, handover=was != ai)
        log_append(pid, {"who": "note", **msg("看板换成了对话「{name}」：在这里说的话都交给它。", name=row["name"])})
        if was != ai:
            names = {"old": ais.entries().get(was, {}).get("name") or was, "new": ais.entries()[ai]["name"]}
            log_append(pid, {"who": "note", **(msg("回答的 AI 从 {old} 换成了 {new}：「换成它」的那个对话是 {new} 的。", **names) if projectlist.kind(project(pid)) == "chat"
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


def leave(pid, keep=True):
    """The developer's chat now is no longer the board's: the one way out of a chat, whoever asked. Its lines are kept
    under it (put_away) and its fields leave session.json: to `parked` under its chat_key (keep: switching back takes it
    up again), or for good (a handover, a new chat: that chat has ended, found again only in the list). What must stay
    true of a chat however it is left (the board opened it) is noted on the chat (sessions.note_chat), never a field here.
    The caller takes one up or a fresh one starts. Under the lock."""
    sess, key = session(pid), chat_key(pid)
    fields = chat_fields(sess)
    if sess.get(f"{sess['ai']}_opened"):  # noted in the session by flow 3.29 and earlier
        note_chat(pid, sess[f"{sess['ai']}_opened"], opened=True)
    put_away(pid, sess.get(ais.sid_key(sess["ai"])))
    if keep:
        parked = dict(sess.get("parked") or {})
        if fields:
            parked[key] = fields
        session_update(pid, parked=parked, **dict.fromkeys(fields))
    else:
        session_update(pid, **dict.fromkeys(fields))


def fresh(pid, handover):
    """The page starts an empty screen (a new conversation number); handover: the next turn first reads the project's
    files, since this chat does not know what was done meanwhile."""
    session_update(pid, conversation=str(int(time.time() * 1000)), handover=True if handover else None)


def take_up(pid, chat=None, start=None):
    """A chat becomes the developer's again as it was left, whoever asked: the one parked under the developer's chat_key,
    or this one (chat: 「换成它」; the one it replaces under that key stays in his list). Never parked: only its id, shown
    from `start` of its record. Under the lock."""
    sess = session(pid)
    parked, sid = dict(sess.get("parked") or {}), ais.sid_key(sess["ai"])
    if chat:
        was = next((k for k, v in parked.items() if v.get(sid) == chat), None)
        keep = {**({f"{sess['ai']}_from": start} if start is not None else {}), **(parked.pop(was, None) or {}), sid: chat}
        session_update(pid, **{sid: chat})  # its key is named by what this chat runs with
        parked.pop(chat_key(pid), None)
    else:
        keep = parked.pop(chat_key(pid), None) or {}
    key = chat_key(pid)
    bring_back(pid, keep.get(sid))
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
    model, effort = ais_models.takes(ai, model, effort)
    with lock(pid):
        now = free(pid, take)
        if now in STAYS:
            return STAYS[now]
        old = chat_key(pid)
        leave(pid)
        set_role(pid, "developer", ai=ai, model=model, effort=effort)
        take_up(pid)
        if chat_key(pid) != old:
            fresh(pid, handover=True)
        say_who(pid)
    return "ok"


def say_who(pid):
    """A line in the chat: who answers from now on."""
    who = ais.entries()[session(pid)["ai"]]["name"] + "".join(f" · {x}" for x in running(pid) if x)  # named, defaults included: the same as the top bar
    log_append(pid, {"who": "note", **(msg("已换成 {ai} 来回答。下一句话由它接着聊，它会先读这个项目的指令和记忆。", ai=who) if projectlist.kind(project(pid)) == "chat"
                                       else msg("已换成 {ai} 来开发。下一句话由它接着做，它会先读项目文件接手。", ai=who))})


def delete_key(eid):
    """He took a paid key away (ais_keys.delete_entry): a project it developed goes to its default AI, left and taken up
    like any switch. It never waits: the key is gone the moment he says so."""
    left = [p["id"] for p in projects() if roles(p["id"])["developer"] == "api:" + eid]
    for pid in left:
        with lock(pid):
            leave(pid)
    ais_keys.delete_entry(eid)
    for pid in left:
        with lock(pid):
            take_up(pid)
            fresh(pid, handover=True)
            say_who(pid)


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
    if projectlist.kind(project(pid)) == "chat":  # his decision 38: a chat project has many chats and no handover
        asked.answered(pid)
        return "chat"
    to = session(pid).get("handover_to")  # the chat asked for another developer on his words (scripts/handover.py)
    r = switch_developer(pid, to["ai"], to.get("model", ""), efforts(pid)["developer"], take) if to and to.get("ai") in ais.entries() else new_conversation(pid, take)
    if r != "ok":
        return r
    asked.answered(pid)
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
        if now != "gone" and boards_own(pid, sid):  # only a chat the board opened leaves his list; one he opened
            tool.remove(sid)                             # himself and the board adopted stays his (decision 18)
        leave(pid, keep=False)
        fresh(pid, handover)
        if handover:
            log_append(pid, {"who": "note", **msg("交接给了新对话：它先读项目文件，再接着做没做完的任务。")})
        return "ok"
