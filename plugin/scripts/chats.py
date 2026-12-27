"""A project's chats, for the AI to manage on his words (no buttons: he says it, you run this). The list is the board's
(board/chatlist.py: every AI's chats in the project, from each program's own records); what this changes is only the
board's notes on a chat (chats/<project>/chat-notes.json): his name for it, hidden or not; `open` alone is run by his
computer when he comes in from afar (a line in his ~/.zshrc names this file: keep its path). No record is ever deleted:
a hidden chat is only left out of the board's list, and `show` brings it back.

  python3 chats.py list <project folder> [--hidden]    the chats grouped by AI as the board shows them, newest used first
                                                       (--hidden: the hidden ones)
  python3 chats.py rename <project folder> <chat> <name...>   his name for it ("" or no name: back to its own)
  python3 chats.py hide <project folder> <chat>         out of the board's list (the board's chat now cannot be hidden)
  python3 chats.py show <project folder> <chat>         back in the list
  python3 chats.py open                                 opens, in this terminal, the chat he last talked in, whichever its
                                                       project and AI (for a computer he comes into from his phone)
<chat>: its id as `list` prints it, or its first 8 characters.
"""
import os
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "board"))
import ais  # noqa: E402
import chatlist  # noqa: E402
import projectlist  # noqa: E402
import tools  # noqa: E402
import words  # noqa: E402
from msg import msg  # noqa: E402


def project_id(folder):
    p = projectlist.project_at(folder)
    return p["id"] if p else None


def show_list(pid, hidden):
    """Grouped by AI as the board shows them (one group per entry: subscription or which key; the board's chat now
    first), newest used first in each."""
    rows = chatlist.chats(pid, hidden, limit=200)
    if not rows:
        print("no hidden chats." if hidden else "no chats in this project's folder yet.")
    groups = {}
    for c in sorted(rows, key=lambda c: not c["board"]):
        groups.setdefault(c["ai"], []).append(c)
    for ai, cs in groups.items():
        e = ais.entries().get(ai)
        print(f'== {(e or {}).get("name", ai)}{"" if not e else " (paid key)" if e.get("paid") else " (subscription)"}'
              f'{"" if e else " (that key was deleted)"}')
        for c in cs:
            when = time.strftime("%m-%d %H:%M", time.localtime(c["last"])) if c["last"] else ""
            mark = " [the board's chat now]" if c["board"] else " [the board's when he switches back]" if c["parked"] else ""
            print(f'{c["id"]}  {when}  {c["model"] or "?"}  「{c["name"]}」{mark}')  # not shown to him: for the AI
            print(f'    terminal: {c["attach"]}' if c["attach"] else "    terminal: -")
    return 0


def find(pid, chat):
    """One chat by its id or its first 8 characters (hidden ones too); None, with why printed, if not one."""
    rows = chatlist.chats(pid, False, limit=None) + chatlist.chats(pid, True, limit=None)
    hits = [c for c in rows if c["id"] == chat or len(chat) >= 8 and c["id"].startswith(chat)]
    if len(hits) != 1:
        print(f"{chat}: {'no chat of this project has that id' if not hits else 'more than one chat starts so: give the whole id'}."
              " Run `list` (or `list --hidden`) and use an id it prints.")
        return None
    return hits[0]


WHY = {"long": "a name has at most 200 characters", "board": "it is the chat the board talks to now, which stays listed", "gone": "it is no longer there"}


def refused(c, r):
    """chatlist did not do it, whatever its reason: never said as done."""
    print(f'{c["id"][:8]}: nothing changed, {WHY.get(r, r)}.')
    return 2


def open_latest():
    """The chat he last talked in, in this terminal; when it cannot be opened, he is told why."""
    c = chatlist.latest()
    if c and not Path(c["folder"]).is_dir():
        print(words.word("找不到它的文件夹：搬走了、改了名，或外接盘没插上"), c["folder"])
        return 2
    if not c or not c["attach"]:
        entry = c and ais.entries().get(c["ai"])  # None: no chat yet, or its key was taken away
        no = entry and tools.of(entry).no_open or msg("还没有能在这里打开的对话。先在看板上说一句，再进来。")
        print(words.word(no["key"]))
        return 2
    os.chdir(c["folder"])  # leaving a running Claude chat lands in the list of the folder it was opened from
    if os.name == "nt":
        return subprocess.call(c["attach"], shell=True)
    os.execvp("sh", ["sh", "-c", c["attach"]])  # in this program's place: the keys he presses reach the chat alone


def main(a):
    if a == ["open"]:
        return open_latest()
    if len(a) < 2 or a[0] not in ("list", "rename", "hide", "show"):
        print(__doc__)
        return 2
    pid = project_id(a[1])
    if not pid:
        print(f"{a[1]} is not on the board: its chats are not listed there.")
        return 2
    if a[0] == "list":
        return show_list(pid, "--hidden" in a[2:])
    if len(a) < 3:
        print(__doc__)
        return 2
    c = find(pid, a[2])
    if not c:
        return 2
    if a[0] == "rename":  # the rule is the board's (chatlist.rename), the same for a chat project's 「…」
        name = " ".join(a[3:]).strip()
        r = chatlist.rename(pid, c["id"], name)
        if r != "ok":
            return refused(c, r)
        print(f'{c["id"][:8]}: ' + (f"named 「{name}」." if name else "its own name again."))  # not shown to him: for the AI
    elif a[0] == "hide":
        r = chatlist.hide(pid, c["id"])
        if r != "ok":
            return refused(c, r)
        print(f'{c["id"][:8]}: hidden from the board\'s list (its record is kept; `show` brings it back).')
    else:
        r = chatlist.hide(pid, c["id"], False)
        if r != "ok":
            return refused(c, r)
        print(f'{c["id"][:8]}: back in the board\'s list.')
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
