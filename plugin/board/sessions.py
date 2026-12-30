"""What the board keeps about a project's chats, beside the records the AIs keep themselves: the conversation it is in now
(session.json) and its notes on each chat (chat-notes.json), both in chats/<project>/. Module board-sessions. Only reading
and writing: sending, switching and handing over are conversation.py and switching.py."""
import secrets
import time

import ais  # noqa: E402  (server.py put plugin/scripts on the path)
import flowhome  # noqa: E402
import store  # noqa: E402
import tools  # noqa: E402
from home import roles  # noqa: E402


def session(pid):
    """The project's conversation (chats/<project>/session.json, read now): the developer's chat now under its entry's
    id, <entry>_sid (the chat's full id; for a background chat also <entry>_from, where in its record the page starts
    showing), handover_wanted, handover_to, handover_said (a handover a chat
    asked for on his words, waiting for its turn to end: who to, and those words), handover (the next turn first takes
    over from the project files), conversation (its number), queue (what he said while the AI answered, not handed over
    yet: his words, never to be dropped; changed only by queue_change; a line with going was being handed over: conversation.deliver), given (what went into a chat at work, until its
    record shows it: conversation.given), translating (the language a translation the board sent is into, until that
    turn ends); parked (the chats of the developers he switched away from, by chat_key, each
    with its CHAT_FIELDS, kept to be taken up again when he switches back; <entry>_opened: written by flow 3.29 and earlier only); plus "ai", his developer now."""
    s = store.load(flowhome.chat_dir(pid) / "session.json", {})
    s["ai"] = roles(pid)["developer"]
    return s


CHAT_FIELDS = (ais.SID, "_from", "_opened")  # after an entry's id: what belongs to one chat. A field named so is parked and taken up with its chat (switching.leave, take_up); any other stays with the project


def chat_fields(sess):
    """What session.json holds of the developer's chat now."""
    return {k: v for k, v in sess.items() if k.endswith(CHAT_FIELDS)}


def background_chat(sess):
    """The chat of this conversation that its program keeps itself (an entry with background): (entry id, its tool, the
    chat's full id), or (None, None, None)."""
    for k, e in ais.entries().items():
        if e.get("background") and sess.get(ais.sid_key(k)):
            return k, tools.of(e), sess[ais.sid_key(k)]
    return None, None, None


def chat_notes(pid):
    """What a chat's own record cannot say, by chat id (chats/<project>/chat-notes.json): entry (which AI ran it: the
    subscription one or which paid key), name (his name for it), hidden (he asked it out of the list; nothing deleted),
    tasks (the tasks it worked on, from the task files' headers: board/chatlist.worked_on), opened (the board started
    this background chat itself: boards_own), reread (when it was last seen to have flow's skills as they are: chatjobs.reread)."""
    return store.load(flowhome.chat_dir(pid) / "chat-notes.json", {})


def note_chat(pid, sid, **fields):
    """The one place chat-notes.json is written: these fields of one chat (None removes one)."""
    store.change(flowhome.chat_dir(pid) / "chat-notes.json", lambda notes: {
        **notes, sid: {k: v for k, v in {**notes.get(sid, {}), **fields}.items() if v is not None}}, {})


def boards_own(pid, sid):
    """A background chat the board opened itself: the board ends it when it is replaced. Chats he opened and the board
    adopted are his. Known by its note, never by name: the name is in whatever language he had then."""
    sess = session(pid)
    return bool(sid) and bool(chat_notes(pid).get(sid, {}).get("opened")
                              or sid == sess.get(f"{sess['ai']}_opened"))  # flow 3.29 and earlier noted it in the session


def session_update(pid, **changes):
    """The one place session.json is written: read now, change these keys (None removes one), save. The keys given
    here are set in one step; the others are left as they are. A new value worked out from the old one (parked:
    read, changed, set) is safe only under conversation.lock, which lives in the board: a program outside
    it (scripts/handover.py) only sets keys to values of its own. A chat id set here (<entry>_sid) is noted with its
    entry (chat-notes.json): the record itself never says which paid key ran it."""
    def put(s):
        for k, v in changes.items():
            if k.endswith(ais.SID) and isinstance(v, str) and v and s.get(k) != v:
                note_chat(pid, v, entry=k.removesuffix(ais.SID))
        return {k: v for k, v in {**s, **changes}.items() if v is not None and k != "ai"}
    return {**store.change(flowhome.chat_dir(pid) / "session.json", put, {}), "ai": roles(pid)["developer"]}


def queued(text, files=()):
    """One line of the queue: his words and the stored names of what he attached."""
    return {"id": secrets.token_hex(4), "text": text, "files": list(files), "t": time.time()}


def waiting(sess):
    """The lines of the queue still to go. One with going was being handed over: it may have arrived, so it is never sent by itself again."""
    return [x for x in sess.get("queue") or [] if not x.get("going")]


def queue_change(pid, new):
    """The one way what waits (session.json queue) changes: new(the lines now) -> the lines to keep, in one step, so a
    turn that hands words back and his own tap never lose each other's."""
    store.change(flowhome.chat_dir(pid) / "session.json", lambda s: {**s, "queue": new(list(s.get("queue") or []))}, {})
