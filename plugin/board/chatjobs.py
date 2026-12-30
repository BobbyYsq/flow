"""What the board does for a project's chat without his tapping anything (module chat-jobs): what waits for a chat's turn to end (watch), and his 「换并全部翻译」: which project's AI would translate
what, and at whose cost (language_preview: what he is shown before he says yes), sent to each project's chat (translate_all). Mechanical: the chat judged; this only waits and sends."""
import sys
import time

import ais  # noqa: E402
import language  # noqa: E402
import projectlist  # noqa: E402
import quota  # noqa: E402
import translations  # noqa: E402
import words  # noqa: E402
import handover  # noqa: E402
import conversation  # noqa: E402
import flowhome  # noqa: E402
import switching  # noqa: E402
from chatlog import log_append  # noqa: E402
from home import project, projects, roles  # noqa: E402
from msg import msg  # noqa: E402
from sessions import background_chat, chat_notes, note_chat, session, session_update, waiting  # noqa: E402


def reread(pid):
    """flow's skills were put in anew (an update, or in another language): a chat whose process began before that still works by the old ones,
    and is told once to read them again. False: not now (it waits for his yes to something, or its list cannot be read)."""
    _, tool, sid = background_chat(session(pid))
    if not tool or not tool.rereads or projectlist.kind(project(pid)) == "chat":  # a chat project's AI uses no skills
        return True
    put = max((f.stat().st_ctime for f in (flowhome.PLUGIN / "skills").glob("*/SKILL.md")), default=0)  # when they were put there, whatever date the files carry
    if chat_notes(pid).get(sid, {}).get("reread", 0) > put:
        return True
    with conversation.lock(pid):
        at, rows = time.time(), tool.running()
        if rows is None:
            return False
        row = tool.row(rows, sid)
        got = tool.into(project(pid)["path"], row["sid"], tool.rereads) if row and row["held"] and (row["started"] or 0) < put else ""  # no process: the next one reads the new ones
        if got == "no":
            return False
        note_chat(pid, sid, reread=at)
    if got == "in":
        log_append(pid, {"who": "note", **msg("flow 的技能更新了。这个对话做完手上这一轮，就用新的。")})
    return True


def watch():
    """What waits for a chat's turn to end, checked every 3 seconds: what he sent and could not go at once (handed over
    together as soon as it can, conversation.deliver); a handover he agreed to in the chat (asked for by it, scripts/handover.py), carried out once nothing holds
    that chat (its turn is over and he does not have it open in his terminal); and a translation the board sent, which
    is over when that turn is. Lines Claude would not take wait a minute before the next try (the reason is a line in
    the chat, chatlog.log_unsent). And flow's new skills, for a chat that still has the old ones (reread)."""
    wait, later = {}, {}
    while True:
        time.sleep(3)
        for pid in projectlist.ids():
            try:
                s = session(pid)
                if waiting(s) and wait.get(pid, 0) < time.time() and not conversation.waits(pid):
                    r = conversation.deliver(pid)
                    if r != "ok":
                        wait[pid] = time.time() + (60 if r == "unsent" else 15)
                    s = session(pid)
                if s.get("translating") and not conversation.busy(pid):
                    session_update(pid, translating=None)
                if s.get("handover_wanted") and not conversation.busy(pid) and not conversation.held(pid):
                    if s["handover_wanted"] in handover.board_chat(pid):
                        switching.handover(pid, said=s.get("handover_said", ""))
                    else:  # the chat that asked is no longer the board's (he switched or handed over meanwhile)
                        handover.answered(pid)
                if later.get(pid, 0) < time.time():  # last: whatever is wrong with it, what he said has gone
                    later[pid] = time.time() + 60
                    if reread(pid):
                        later[pid] = 0
            except Exception as e:  # one project's trouble never stops the others; it shows in the board's log
                print(f"chat jobs {pid}: {e!r}", file=sys.stderr)


def language_preview(lang, ids=None):
    """What switching to lang leaves untranslated or stale: board sentences, flow's own documents (the rules page, the
    principles explained), and per project its documents and its tasks and cards (counted, never judged: decision
    30), and which AI would translate them, paid per use or not, or going on past its line (he sees the cost before he says yes: decision 11).
    ids: only these projects (the ones he ticked: the page asks again when he changes them, so who writes the shared part is never a surprise), else all. Chat projects are left out: their AI uses no skills, and
    what they hold (his instructions, what was remembered) is his own words, never translated (his decision 38)."""
    n_words = 0 if lang == language.DEFAULT_LANGUAGE else len(words.missing_words(lang))
    out, known = [], ais.entries()
    dev = [p for p in projects() if projectlist.kind(p) != "chat"]
    n_flow = translations.plugin_pending(dev[0]["path"], lang) if dev else 0
    for p in dev:
        if ids is not None and p["id"] not in ids:
            continue
        n = translations.pending(p["path"], lang)
        ai = known.get(roles(p["id"])["developer"]) or {}
        out.append({"id": p["id"], "name": p.get("name") or p["id"], "ai": ai.get("name") or roles(p["id"])["developer"],
                    "paid": ais.metered(ai), "past": roles(p["id"])["developer"] == "claude" and quota.goes_past(), **n})
    # one project's chat also writes the board's words and flow's own documents (one copy on this computer: two chats
    # never write the same file): the first one that translates anyway, else the first project; the page lists it
    # with its AI and cost like the others
    by = next((x for x in out if x["docs"] or x["shown"]), out[0] if out else None) if n_words or n_flow else None
    for x in out:
        x["words"], x["flow"] = x is by and bool(n_words), n_flow if x is by else 0
    return {"language": lang, "words": n_words, "flow": n_flow, "projects": out}


def translate_all(lang, ids):
    """He chose 「换并全部翻译」: each project he ticked (ids; none named: none)
    with something untranslated (language_preview) gets skill language in its own chat (the one the preview named also writes the board's
    words, `board`, and flow's own documents, `flow`). Returns per project what happened: ok / busy / open / background."""
    results = {}
    for p in language_preview(lang, ids or [])["projects"]:
        if not (p["docs"] or p["shown"] or p["words"] or p["flow"]):
            continue
        r = conversation.say(p["id"], f"/language {lang}" + (" board" if p["words"] else "") + (" flow" if p["flow"] else ""), board=True)
        results[p["id"]] = r
        if r == "ok":
            session_update(p["id"], translating=lang)
    return results
