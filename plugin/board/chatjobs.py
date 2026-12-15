"""What the board does for a project's chat without his tapping anything (module board-conversation, with
conversation.py): what waits for a chat's turn to end (watch), and his 「换并全部翻译」 sent to each project's chat
(translate_all). Mechanical: the chat judged; this only waits and sends."""
import sys
import time

import handover  # noqa: E402  (server.py put plugin/scripts on the path)
import conversation  # noqa: E402
from home import projects, session, session_update  # noqa: E402


def watch():
    """What waits for a chat's turn to end, checked every 3 seconds: what he sent while it answered (handed over
    together, conversation.deliver); a handover a chat asked for (scripts/handover.py), carried out once nothing holds
    that chat (its turn is over and he does not have it open in his terminal); and a translation the board sent, which
    is over when that turn is. Lines Claude would not take wait a minute before the next try (the reason is a line in
    the chat each time)."""
    wait = {}
    while True:
        time.sleep(3)
        for p in projects():
            try:
                s = session(p["id"])
                if s.get("queue") and wait.get(p["id"], 0) < time.time() and not conversation.busy(p["id"]) and not conversation.held(p["id"]):
                    if conversation.deliver(p["id"]) == "unsent":
                        wait[p["id"]] = time.time() + 60
                    s = session(p["id"])
                if s.get("translating") and not conversation.busy(p["id"]):
                    session_update(p["id"], translating=None)
                if s.get("handover_wanted") and not conversation.busy(p["id"]) and not conversation.held(p["id"]):
                    if s["handover_wanted"] in handover.board_chat(p["id"]):
                        conversation.handover(p["id"])
                    else:  # the chat that asked is no longer the board's (he switched or handed over meanwhile)
                        session_update(p["id"], handover_wanted=None, handover_to=None)
            except Exception as e:  # one project's trouble never stops the others; it shows in the board's log
                print(f"handover {p['id']}: {e!r}", file=sys.stderr)


def translate_all(lang, preview):
    """He chose 「换并全部翻译」: each project in preview (board-data's language_preview, for the projects he ticked)
    with something untranslated gets skill language in its own chat (the one the preview named also writes the board's
    words, `board`, and flow's own documents, `flow`). Returns per project what happened: ok / busy / open / background."""
    results = {}
    for p in preview["projects"]:
        if not (p["docs"] or p["shown"] or p["words"] or p["flow"]):
            continue
        r = conversation.say(p["id"], f"/language {lang}" + (" board" if p["words"] else "") + (" flow" if p["flow"] else ""), board=True)
        results[p["id"]] = r
        if r == "ok":
            session_update(p["id"], translating=lang)
    return results
