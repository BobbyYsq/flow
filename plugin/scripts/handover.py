"""A chat asks the board to hand its project over to a fresh chat, or to another developer, because the owner said so
(rules: Changing chats): never on the AI's own judgement. Write 进度 first: the new chat continues from the files, not from this chat.
The board carries it out once this chat's turn is over (or, if he has it open in his terminal, once he leaves it).
Only the board's own chat for the project can ask: the board ends the chat it runs, so a request from any other
chat (one he opened himself) would end the wrong one and leave two chats on one task.

  python3 handover.py request <project folder> <this chat's id, from the status card's "This chat:"> --he-said "<his words>"
      his words that agreed to it, as he wrote them: the board shows them in the new chat, so he sees why it changed.
      Whether they agree is the AI's to judge; without them nothing is requested.
  python3 handover.py request <project folder> <this chat's id> --he-said "<his words>" --to <ai id from ais.json> [model]
      he told you to switch the developer (another AI, or another model): the new chat is that AI with that model
      ("" or no model: its own default); the board saves his choice in the project's settings when it hands over.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ais  # noqa: E402
import ais_models  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "board"))
import projectlist  # noqa: E402
import tools  # noqa: E402
from home import roles  # noqa: E402
from sessions import session, session_update  # noqa: E402


def board_chat(pid):
    """The ids the board's own chat for this project goes by: the vendor's id of the chat (Claude's session, a Codex
    thread), and for an AI the board runs turn by turn the id its status card carries, board:<ai> (board/conversation.py
    puts that card before his words; only the board's chat gets it)."""
    ai = roles(pid)["developer"]
    return {x for x in (session(pid).get(ais.sid_key(ai)), tools.board_chat(ai)) if x}


ASKED = ("handover_wanted", "handover_to", "handover_said")  # what session.json holds of a request: the chat that asked, to whom, his words


def answered(pid):
    """The request is over: carried out, or its chat is no longer the board's."""
    session_update(pid, **dict.fromkeys(ASKED))


def request(folder, chat, said, to=None, model=""):
    if not said.strip():
        print("Nothing was requested: a chat is handed over only when he said so. Suggest it to him in one line and go on "
              "working; when he agrees, run this again with --he-said and his words. He can also press Handover himself.")
        return 2
    here = Path(folder).expanduser().resolve()
    p = projectlist.project_at(here)
    if not p:
        print(f"{here} is not on the board: there is no board chat to hand over. Tell him to open a new chat himself.")
        return 2
    if not chat or chat not in board_chat(p["id"]):
        print("This is not the board's chat for this project, so the board cannot hand it over. Write 进度, then tell "
              "him this chat can be closed (it is his: never close it yourself); the board's chat continues the task.")  # not shown to him
        return 2
    if to is not None:
        if to not in ais.entries():
            print(f"{to} is not one of flow's AIs; choose one of: {', '.join(ais.entries())}")
            return 2
        if model and not ais.MODEL_NAME.fullmatch(model):
            print("a model name has only letters, digits and . _ : / -")
            return 2
        why = ais_models.usable(to, model)
        if why:  # the same check as his choice in settings: an AI or model that cannot run here is never chosen
            print(f"{to}{' ' + model if model else ''} cannot be used here now: {why}. Tell him; nothing was requested.")
            return 2
    session_update(p["id"], **dict(zip(ASKED, (chat, {"ai": to, "model": model} if to is not None else None, said.strip()))))
    print("requested: the board hands over to a new chat when this turn is over (he sees it in the chat)"
          + (f", with {to}" + (f" ({model})" if model else "") + " as developer." if to is not None else "."))
    return 0


if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) >= 3 and a[0] == "request":
        said, rest = (a[4], a[5:]) if len(a) >= 5 and a[3] == "--he-said" else ("", a[3:])
        if not rest:
            sys.exit(request(a[1], a[2], said))
        if len(rest) in (2, 3) and rest[0] == "--to":
            sys.exit(request(a[1], a[2], said, rest[1], rest[2] if len(rest) == 3 else ""))
    print(__doc__)
    sys.exit(2)
