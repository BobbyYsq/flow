"""What the page asks about flow itself on this computer: the AIs, accounts, keys and their use, the board on his phone, the
language, updates, feedback, taking flow off (module answers-flow). Each answer is one function, (h, pid, q) for what the
page reads and (h, pid, body) for what he does: h is the open request (server.Handler), h.send and h.send_file answer it.
LOOK and DO at the end say which address each one is; the page calls them by it (plugin/board/*.js)."""
import threading
import time

import ais  # (server.py put plugin/scripts on the path)
import ais_keys
import ais_models
import ais_setup
import chatjobs
import switching
import conversation
import feedback
import language
import learn
import login
import movelink
import moving
import newproject
import notices
import os
import phones
import quota
import remote
import signin
import translations
import uninstall
import update
import versionnotes
from boarddata import ai_states, board_words
from flowhome import PORT
from flowhome import token
from home import project, project_key, projects
from msg import msg, refusal, refused
import projectkeys

def at_rest():
    """Nothing is cut off when flow restarts or goes now: no AI is answering, no move and no project is on its way."""
    return conversation.quiet() and not movelink.busy() and not newproject.busy()


USAGE_CACHE, USAGE_LOCK = {}, threading.Lock()


def usage(h, pid, q):
    """Every AI's quota for the rings; read at most once a minute (agy usage runs a program), and at once after any
    change of his keys file (a key added or gone, a limit), whoever made it."""
    with USAGE_LOCK:
        keys = ais.KEYS.stat().st_mtime_ns if ais.KEYS.exists() else 0
        if time.time() - USAGE_CACHE.get("t", 0) > 60 or USAGE_CACHE["keys"] != keys:
            USAGE_CACHE.update(t=time.time(), keys=keys, rows=quota.usage())
        return h.send(200, {"rows": USAGE_CACHE["rows"], "line": quota.LINE})


def ais_now(h, pid, q):
    """Each AI: can it be used here now, its version, its models for his account, last probes."""
    return h.send(200, {"ais": ai_states()})


def remote_step(h, pid, q):
    """「在手机上用」: the step he is at (module remote)."""
    return h.send(200, {**remote.status(PORT, make=True), "devices": login.devices() if remote.public() else 0})


def language_would(h, pid, q):
    """What changing the language would translate."""
    only = q.get("only", [""])[0]
    return h.send(200, chatjobs.language_preview(q.get("lang", [""])[0][:40] or language.language(), only.split(",") if only else None))


def page_words(h, pid, q):
    """The page's words in a language."""
    return h.send(200, board_words(q.get("lang", [""])[0] or language.language()))


def probe(h, pid, body):
    """His 「检测」: one short read-only line to that AI with that model and effort."""
    ai, model, effort = body.get("ai"), str(body.get("model") or ""), str(body.get("effort") or "")
    if ai not in ais.entries() or (model and not ais.MODEL_NAME.fullmatch(model)) or (effort and effort not in ais_models.efforts_of(ai, model)):
        return h.send(400, {"error": "bad ai"})
    why = quota.refuse(ai)  # the same gate as a chat turn, asked here so its reason reaches him in his language
    if why:
        return h.send(200, {"s": "refused", "said": why})
    return h.send(200, ais_models.probe(ai, model, effort))


def apikey(h, pid, body):
    """One of his paid-API entries: saved (another key for one he has: only once it has answered), or deleted (his yes, decision 11)."""
    if body.get("delete"):
        switching.delete_key(str(body["delete"]))
        return h.send(200, {"result": "ok"})
    e, why = ais_setup.save_key(body)
    return h.send(400, {"error": why["text"], "said": why}) if why else h.send(200, {"result": "ok", "entry": ais.shown(e)})


def cap(h, pid, body):
    """His daily limit for one paid entry, changed on its own (decision 11: he sets it), or (monthly) his word that the key is his monthly plan's, which has none."""
    if "monthly" in body:
        e = ais_keys.set_monthly(str(body.get("id") or ""), body["monthly"] is True)
        return h.send(200, {"result": "ok", "entry": ais.shown(e)}) if e else h.send(400, refusal("这条 API 密钥已经不在了"))
    cap, why = ais_keys.cap_of(body.get("daily_tokens"))
    if why:
        return h.send(400, refused(why))
    if not ais_keys.set_cap(str(body.get("id") or ""), cap):
        return h.send(400, refusal("这条 API 密钥已经不在了"))
    return h.send(200, {"result": "ok"})


def past_quota(h, pid, body):
    """Whether Claude goes on past its line, which may cost him money: his switch (decision 11), only his tap changes it."""
    quota.go_past(body.get("on"))
    return h.send(200, {"result": "ok", "on": quota.goes_past()})


def projectkey(h, pid, body):
    """A paid key he switches on or off for this project's own program (his yes, decision 11). Another one is on under the
    same name: nothing is changed and it is named, until he says this one instead."""
    eid = str(body.get("id") or "")
    if not any(e["id"] == eid for e in ais.program_keys()):
        return h.send(400, refusal("这条 API 密钥已经不在了"))
    other = projectkeys.in_its_place(project(pid) or {}, eid) if body.get("on") and body.get("instead") is not True else None
    if other:
        return h.send(200, {"result": "same", "name": ais.entry_name(other), "env": ais.env_name(other), "end": ais.shown(other)["key_end"]})
    project_key(pid, eid, bool(body.get("on")))
    return h.send(200, {"result": "ok"})


def account(h, pid, body):
    """「AI 账号」: install, sign in, one real question, or sign out (module ais-setup). Signing out ends what still runs on
    that login, after his yes (take)."""
    if body.get("do") == "logout" and (ais.entries().get(body.get("ai")) or {}).get("logout") and not body["ai"].startswith("api:"):
        left = conversation.let_go(body["ai"], body.get("take") is True)
        if left["projects"] or left["others"] or left["unread"]:
            return h.send(200, {"said": None, "line": "", "state": ais_setup.state(body["ai"]), "busy": left})
        out = ais_setup.pressed(body)
        if not out["said"]:
            conversation.let_go(body["ai"], True)  # a line that waited may have begun a turn on the old login meanwhile
        return h.send(200, out)
    return h.send(200, ais_setup.pressed(body))


def remote_do(h, pid, body):
    """One step of 「在手机上用」 done for him, or the address his phone scans."""
    do = body.get("do")
    if do == "address":
        at = remote.address(PORT)
        if not at:
            return h.send(400, refusal("还没有手机能用的地址"))
        return h.send(200, {"url": at if remote.public() else f"{at}?token={token()}"})  # a public address asks for the password instead
    if do == "signout":
        login.sign_out_all()
        phones.remove(*phones.ends())  # a lost phone is not told either
        return h.send(200, {"said": None})
    if do == "install":
        return h.send(200, {"said": remote.install()})
    if do in ("login", "https", "wake"):
        {"login": remote.login, "https": lambda: remote.allow_https(PORT), "wake": remote.wake}[do]()
        return h.send(200, {"said": None})
    return h.send(400, {"error": "unknown"})


def phone_key(h, pid, q):
    """What his phone needs to sign up for notices."""
    try:
        return h.send(200, {"key": phones.public()})
    except OSError as e:
        return h.send(200, {"key": "", "said": msg("电脑上没准备好：{why}", why=str(e)[:160])})


def phone(h, pid, body):
    """His phone: wants to be told (on; new: only just now, so one is shown to try), no more (off), one to try, or it was woken and asks for the news."""
    end, do = str(body.get("end") or ""), body.get("do")
    if do == "off":
        phones.remove(end)
        return h.send(200, {"said": None})
    if not phones.allowed(end):
        return h.send(200, {"said": msg("这个浏览器的提醒 flow 还送不到。iPhone 从主屏幕的图标打开，安卓手机用 Chrome 打开看板。")})
    if do == "news":
        return h.send(200, {"news": notices.for_phone(end)})
    if do == "on":
        if end not in phones.ends():
            phones.add(end)
            notices.joined(end)
        return h.send(200, {"said": None, "again": end in phones.refused()})
    if do == "try":
        notices.to_try(end)
        return h.send(200, {"said": phones.wake(end)})
    return h.send(400, {"error": "unknown"})


def language_set(h, pid, body):
    """The language he reads from now on; translate: also have the projects he ticked (projects) translated."""
    lang = str(body.get("language") or language.DEFAULT_LANGUAGE)[:40]
    if "/" in lang or lang.startswith("."):
        return h.send(400, refusal("这个语言名字不能用"))
    ticked = body.get("projects")
    if body.get("translate") and not (isinstance(ticked, list) and ticked):  # some translate with an AI paid by use: never "all" by default
        return h.send(400, refusal("没说清翻译哪几个项目，所以什么都没有做。"))
    language.set_language(lang)
    translations.render(lang)  # the rules page and skills every AI reads, in the language he now reads
    return h.send(200, {"result": "ok", "sent": chatjobs.translate_all(lang, ticked)
                                       if body.get("translate") else {}})


def feedback_do(h, pid, body):
    """「反馈」: his yes or no, his own words, one taken back (module feedback)."""
    return h.send(200, feedback.act(body))


def version(about):
    """What the page of flow's version shows: the version (module update), and whether flow opens at sign-in (module signin)."""
    return {**about, "startup": signin.works()}


def update_do(h, pid, body):
    """One thing he pressed about flow's version."""
    return h.send(200, version(update.act(body.get("do"), body.get("on"))))


def notes(h, pid, q):
    """What every version brought, in his language, and which of them are new to him."""
    return h.send(200, versionnotes.about(language.language()))


def notes_do(h, pid, body):
    """He was told of the update, or whether that page opens by itself (module version-notes)."""
    return h.send(200, versionnotes.act(body.get("do"), body.get("on")))


def uninstall_do(h, pid, body):
    """「卸载 flow」, after his yes."""
    return h.send(200, uninstall.start(body.get("all") is True, at_rest()))


def learn_do(h, pid, body):
    """The course begun again or over, or what he answered to a feature shown to him (module learn)."""
    return h.send(200, learn.act(body.get("do"), str(body.get("feature") or ""), body.get("on") is True))


def move(h, pid, q):
    """What can be moved to another computer, and where a file of it may go or lies (module moving)."""
    rows = []
    for p in projects():
        gone = not os.path.isdir(p["path"])
        loose, saved = (0, True) if gone else moving.unsaved(p)
        rows.append({"id": p["id"], "name": p["name"], "gone": gone, "busy": conversation.busy(p["id"]), "loose": loose, "saved": saved})
    return h.send(200, {"projects": rows, "places": moving.places(), "files": moving.files(), "windows": os.name == "nt"})


def move_do(h, pid, body):
    """One step of a move, on either computer; how far it is: /api/move/state."""
    do, pids, keys, loose = body.get("do"), [i for i in body.get("projects") or [] if project(i)], body.get("keys") is True, body.get("loose") is True
    try:
        if do in ("send", "file"):
            busy = [project(i)["name"] for i in pids if conversation.busy(i)]
            if not pids:
                return h.send(400, refusal("勾上要搬的项目。"))
            if busy:
                return h.send(400, refusal("{p} 的 AI 正在做事，等它做完，或先点停下，再搬。", p="、".join(busy)))
        if do == "receive":
            movelink.receive()
        elif do == "send":
            movelink.send(pids, keys, loose, str(body.get("code") or ""), str(body.get("address") or ""))
        elif do == "file":
            movelink.to_file(pids, keys, loose, str(body.get("folder") or ""))
        elif do == "open":
            movelink.from_file(str(body.get("path") or ""))
        elif do == "stop":
            movelink.stop()
        elif do == "drop":
            movelink.drop(str(body.get("file") or ""))
        else:
            return h.send(400, {"error": "unknown"})
    except moving.Failed as e:
        return h.send(400, refused(e.why))
    return h.send(200, movelink.state())


def says(about):
    """A page whose module says it all."""
    return lambda h, pid, q: h.send(200, about())


LOOK = {"/api/usage": usage,
        "/api/ais": ais_now,
        "/api/phone": phone_key,
        "/api/remote": remote_step,
        "/api/language/preview": language_would,
        "/api/words": page_words,
        "/api/accounts": says(lambda: {**ais_setup.accounts(), "claude_past": quota.goes_past()}), "/api/feedback": says(feedback.page), "/api/update": says(lambda: version(update.about())),
        "/api/notes": notes, "/api/uninstall": says(uninstall.about),
        "/api/move": move, "/api/move/state": says(movelink.state)}
DO = {"/api/probe": probe,
      "/api/apikey": apikey,
      "/api/cap": cap,
      "/api/claude-past": past_quota,
      "/api/projectkey": projectkey,
      "/api/account": account,
      "/api/phone": phone,
      "/api/remote": remote_do,
      "/api/language": language_set,
      "/api/learn": learn_do,
      "/api/feedback": feedback_do,
      "/api/update": update_do,
      "/api/notes": notes_do,
      "/api/uninstall": uninstall_do,
      "/api/move": move_do}
