"""What the page asks about chats: what was said, sending, stopping, choosing the chat and the AI it talks to, and a chat
project's own texts and files (module answers-chat). Each answer is one function, (h, pid, q) for what the
page reads and (h, pid, body) for what he does: h is the open request (server.Handler), h.send and h.send_file answer it.
LOOK, DO and TAKE (h, pid, name, bytes: a file he sends) at the end say which address each one is; the page calls them by it (plugin/board/*.js)."""
import functools
import time

import ais  # (server.py put plugin/scripts on the path)
import ais_models
import chatlist
import chatproj
import conversation
import switching
import tools
from chatlog import chat_entries, last_part, log_append
import projectlist
from home import choice, project, set_role
from sessions import session
from uploads import UPLOAD_COUNT, UPLOAD_DAYS, UPLOAD_MAX, save_upload, shown_name, upload_path
from msg import msg, refusal

SAY_MAX = 20_000  # letters in one thing he says (it goes to some AIs on a command line, which a computer cuts off)
TEXT_MAX = 100_000  # letters in one of a chat project's own texts


def of_chat_project(answer):
    """An answer only a chat project has (module chat-project): refused for any other, so none of its writing ever reaches
    a software project."""
    @functools.wraps(answer)
    def asked(h, pid, *said):
        return answer(h, pid, *said) if chatproj.is_chat(pid) else h.send(404, {"error": "not a chat project"})
    return asked


def chat(h, pid, q):
    """What was said since the page last asked, and whether the AI is working. A chat read from its start: only its last lines
    (last: how many; from: when the words he waits for were sent), with how many came before them; those, when he scrolls up (first: how many)."""
    conv, asked = session(pid), lambda k: q.get(k, [""])[0]
    since, earlier = asked("since") or "0", 0
    entries, nxt, reset = chat_entries(pid, since, conv)
    rows, took = tools.running(), conversation.took(pid)
    now_with = conversation.chat_info(pid, rows)
    if asked("first"):
        entries = entries[:int(asked("first"))]
    elif asked("last") and (reset or since == "0"):  # not cut off: this round, and what the page looks for in the chat (compose.js settle, givenNow, under)
        needed = [time.time() - took if took else time.time(), *(g["t"] for g in now_with["given"]), float(asked("from") or time.time())]
        entries, earlier = last_part(entries, int(asked("last")), min(needed) - 6)
    return h.send(200, {"entries": entries, "earlier": earlier, "next": nxt, "reset": reset, "running": conversation.busy(pid, rows), "took": took,
                           "open": conversation.held(pid, rows), "left": conversation.left(pid, rows), "handover": bool(session(pid).get("handover_wanted")), "ai": conv["ai"],
                           "queue": [{"id": conversation.qid(q), "text": q.get("text", ""), "files": q.get("files") or []} for q in session(pid).get("queue") or []],
                           "with": now_with})


def chats(h, pid, q):
    """The Claude and Codex chats working in this project's folder (his own too)."""
    return h.send(200, {"chats": chatlist.chats(pid, limit=200)})  # the page groups them by AI, 5 shown each


def say(h, pid, body):
    """Send his words."""
    text = str(body.get("text", "")).strip()
    if len(text) > SAY_MAX:
        return h.send(400, refusal("太长了：一次最多 {n} 万字，这里有 {m} 字。把长的那部分存成一个文件，当附件发。", n=SAY_MAX // 10_000, m=len(text)))
    names = [str(f) for f in body.get("files") or []]
    if len(names) > UPLOAD_COUNT:
        return h.send(400, refusal("一次最多 {n} 个附件。", n=UPLOAD_COUNT))
    files = [upload_path(pid, f) for f in names]
    if None in files:
        return h.send(400, refusal("附件「{name}」已经不在了（超过 {days} 天会清掉），拿掉它再发。", name=shown_name(names[files.index(None)]), days=UPLOAD_DAYS))
    if not text and not files:
        return h.send(400, {"error": "empty"})
    return h.send(200, {"result": conversation.say(pid, text, bool(body.get("take")), files=files,
                                                      queue=bool(body.get("queue")))})


def queue(h, pid, body):
    """What he sent while the AI answered: take one back, or stop now so it goes at once."""
    if body.get("now"):
        return h.send(200, {"result": conversation.stop(pid)})
    return h.send(200, {"result": conversation.unqueue(pid, str(body.get("drop", "")))})


def stop(h, pid, body):
    """Stop the AI."""
    return h.send(200, {"result": conversation.stop(pid)})


def adopt(h, pid, body):
    """「换成它」: a chat of the project's list (any AI's) becomes the board's chat for this project."""
    if not project(pid):
        return h.send(400, {"error": "no such project"})
    return h.send(200, {"result": switching.adopt(pid, str(body.get("chat", "")), bool(body.get("take")))})  # anything but ok: nothing changed


def role(h, pid, body):
    """Who fills a role, with which model and effort ("" = that AI's own default)."""
    role, ai = body.get("role"), body.get("ai")
    model, effort = str(body.get("model") or "").strip(), str(body.get("effort") or "").strip()
    if role not in projectlist.ROLES or ai not in ais.entries() or not project(pid) or (model and not ais.MODEL_NAME.fullmatch(model)):
        return h.send(400, {"error": "bad role or ai"})
    entry = ais.entries()[ai]
    model, effort = ais_models.takes(ai, model, effort)
    why = ais_models.usable(ai, model)
    if why:  # an AI or model that cannot run here is never chosen
        return h.send(200, {"result": "unavailable", "why": why})
    his = {"ai": ai, "model": model, "effort": effort}
    if choice(pid, role) == his:
        return h.send(200, {"result": "ok"})
    if role == "developer":  # the chat now is parked; never while it works; held: his yes first (take)
        return h.send(200, {"result": switching.switch_developer(pid, ai, model, effort, bool(body.get("take")))})
    set_role(pid, role, **his)
    log_append(pid, {"who": "note", **msg("以后代码审查由 {ai} 来做。", ai=entry["name"] + "".join(f" · {x}" for x in (model, effort) if x))})
    return h.send(200, {"result": "ok"})


def handover(h, pid, body):
    """His 「交接」: a fresh chat continues from the files at once (a chat project: "chat", none)."""
    return h.send(200, {"result": switching.handover(pid, bool(body.get("take")))})


@of_chat_project
def chat_new(h, pid, body):
    """「＋」: a new chat, the one now stays in the list."""
    return h.send(200, {"result": chatproj.new_chat(pid, bool(body.get("take")))})


@of_chat_project
def chat_doc(h, pid, body):
    """His about text, instructions or what is remembered, written back whole."""
    which, text = str(body.get("doc", "")), str(body.get("text", ""))
    if len(text) > TEXT_MAX:
        return h.send(400, refusal("太长了，{n} 万字以内", n=TEXT_MAX // 10_000))
    return h.send(200, {"result": chatproj.set_doc(pid, which, text, body.get("was"))})


@of_chat_project
def chat_file_remove(h, pid, body):
    """Take a file out of a chat project."""
    return h.send(200, {"result": chatproj.remove_file(pid, str(body.get("f", "")))})


@of_chat_project
def chat_note(h, pid, body):
    """「…」: rename, hide, show."""
    return h.send(200, {"result": chatproj.note(pid, str(body.get("chat", "")), None if body.get("name") is None else str(body["name"]),
                                                   body.get("hidden"))})


def upload(h, pid, name, data):
    """One file he attached in the chat."""
    return h.send(200, {"f": save_upload(pid, name, data)}) if project(pid) else h.send(404, {"error": "no such project"})


@of_chat_project
def chat_file(h, pid, name, data):
    """A file he puts into a chat project."""
    return h.send(200, dict(zip(("f", "kept"), chatproj.add_file(pid, name, data))))


def too_big(name):
    return refusal("「{name}」超过 {mb}MB，没加上。", name=name[:80], mb=UPLOAD_MAX // 1048576)


LOOK = {"/api/chat": chat,
        "/api/chats": chats}
DO = {"/api/say": say,
      "/api/queue": queue,
      "/api/stop": stop,
      "/api/adopt": adopt,
      "/api/role": role,
      "/api/handover": handover,
      "/api/chat-new": chat_new,
      "/api/chat-doc": chat_doc,
      "/api/chat-file/remove": chat_file_remove,
      "/api/chat-note": chat_note}
TAKE = {"/api/upload": (upload, too_big),
        "/api/chat-file": (chat_file, too_big)}
