"""Where flow is on this computer: its folder, what lies in it that more than one module uses, the port its board answers
on, and the note the board leaves there for the keeper (keeper.py). Module flow-home: a file only one module uses is
named in that module, not here. HOME is ~/.flow3, or FLOW3_HOME when set (test boards)."""
import functools
import os
import re
import secrets
import shlex
from pathlib import Path

import store

USUAL = Path.home() / ".flow3"
HOME = Path(os.environ.get("FLOW3_HOME", USUAL))
PLUGIN = HOME / "plugin"  # where install.py puts the plugin; commands flow writes for AIs run it from here
TOKEN = HOME / "token"
ASKED = HOME / "asked"
BEFORE = HOME / "before"  # his things (HIS) as they were before the version that is here now
OLD = HOME / "plugin.old"  # the program before this one. Every flow that is out there goes back to it when a new version does not start, and knows from this folder being there that the program was replaced: install.py always leaves it
# every folder of flow's own program directly in HOME; the rest of HOME is his (settings, keys, attachments). Whoever makes a
# new one adds it here, or taking flow off leaves it behind (uninstall.py)
PROGRAM = ("plugin", OLD.name, BEFORE.name, "before.now", "before.now.new", "python", "bin", ".claude-plugin")
HIS = {}


def _his(name, kept, said):
    HIS[HOME / name] = (kept, said)
    return HOME / name


# What is his in HOME, beside every *.json in it (his settings and keys), each with its place, whether it is kept aside, and
# what it is to him ("": nothing he knows by a name). The one list, and no folder of his has a place without being in it: a new
# one is a line here, and the module that fills it takes its place from here. Kept aside: a new version may rewrite it, so there
# is a copy from before an update, given back with a version taken back (keeper.py); the others no version changes. usage/ would
# be wrong to give back: the money he spent since would no longer be counted. The page that takes flow off shows the names in his
# language (uninstall.about; words.board_keys finds them here), and skill `move` reads the list.
_his(TOKEN.name, True, "")
CHATS = _his("chats", True, "看板上的对话记录")
WORDS = _his("words", True, "看板上别的语言的字")
TRANSLATIONS = _his("translations", True, "flow 规则和技能的译文")
ISSUES = _his("plugin-issues.md", True, "AI 记下的 flow 的毛病")
UPLOADS = _his("uploads", False, "聊天里发过的附件")
REMOVED = _his("removed", False, "在看板上删掉的文档留的备份")
FEEDBACK = _his("feedback", False, "写过的反馈")
USAGE = _his("usage", False, "用量记录")
KEYS = _his("keys", False, "给项目程序用的密钥")
HEALTH = _his("health", False, "")  # measured again when it is gone
WEB = _his("caddy", False, "看板自己的网址的设置（租来的服务器上才有）")
THEIRS = _his("*" + store.ORIGINALS, False, "改别的程序的设置之前留的备份")  # one folder for each such file (store._keep_theirs)
# A new file or folder of his that holds a key is also named in skill `move` (its keys), or it goes to a new computer unasked.
# the single files flow writes directly in HOME beside HIS: his settings and keys, what the store puts beside each, what flow's
# programs said, a sign-in window, his settings on their way back (keeper.step_back: a key may be in there), skill move's list; and what a Mac puts in any folder it shows
FILES = ("*.json", "*.json.last", "*.json.lock", "*.json.new", ".*.tmp", "*.log", "*.log.err", ASKED.name, "login.command", "move-list.md", ".DS_Store")
LOGIN, LOGINS = HOME / "login.json", HOME / "logins.json"  # the password of his web address and who is signed in there (login.py)
NOTES = ("update", "again", "remove", "remove all")  # what the board may ask of the keeper; what each does: keeper.py DO
PORT = int(os.environ.get("FLOW3_PORT", "8871"))


# flow as a plugin of Claude Code: its name there, and the file where Claude says which copy it reads (into-ais puts it in,
# flow-texts writes his language into that copy)
MARKET = "flow3"
IN_CLAUDE = "flow@" + MARKET
CLAUDE_HAS = Path.home() / ".claude" / "plugins" / "installed_plugins.json"


def ours():
    """Everything flow itself put directly in HOME that is there now. The rest is his own, put there by him: never flow's to delete."""
    made = {p for n in PROGRAM for p in HOME.glob(n)} | {p for at in HIS for p in HOME.glob(at.name)} | {HOME / (at.name + ".new") for at in HIS if (HOME / (at.name + ".new")).exists()}
    return sorted(made | {p for n in FILES for p in HOME.glob(n) if p.is_file() or p.is_symlink()})


def not_ours():
    """What lies in HOME and is not flow's: his own projects and files."""
    return sorted(set(HOME.iterdir()) - set(ours())) if HOME.is_dir() else []


def second():
    """This is a second flow on this computer (FLOW3_HOME: a test folder), beside the one he uses. There is one login item, one icon,
    one set of skills in each AI, and they are his flow's."""
    return HOME.resolve() != USUAL.resolve() and (USUAL / "plugin" / "install.py").exists()


def outside(left):
    """Marks a function that puts in, changes or takes away something this computer has only one of, outside flow's own folder:
    a second flow's call does nothing and answers left. The mark is on the function itself, so it holds whoever calls it."""
    def mark(fn):
        @functools.wraps(fn)
        def run(*a, **k):
            return left if second() else fn(*a, **k)
        return run
    return mark


def where():
    """What a flow in a folder of its own must be told again by whoever starts it (the system at sign-in, a line he types)."""
    return {k: os.environ[k] for k in ("FLOW3_HOME", "FLOW3_PORT") if os.environ.get(k)}


def quoted(s):
    """s as one PowerShell string. PowerShell ends a '…' string at a curly quote too, so a word like l’app must have it doubled
    (2026-12-24: else the whole uninstall line would not run, and nobody is told)."""
    return "'" + re.sub("(['\u2018\u2019\u201a\u201b])", r"\1\1", str(s)) + "'"


def line(does):
    """What he types in a terminal for this flow's own install.py to do something (url, remove, remove all). PowerShell gives a
    program `~` as it is written."""
    at = tilde(PLUGIN / "install.py")
    if os.name == "nt":
        start = "".join(f"$env:{k} = {quoted(v)}; " for k, v in where().items())
        return start + 'python3 "' + at.replace("~/", "$HOME/", 1).replace("/", "\\") + '" ' + does
    start = "".join(f"{k}={shlex.quote(v)} " for k, v in where().items())
    return start + "python3 " + ("~/" + shlex.quote(at[2:]) if at.startswith("~/") else shlex.quote(at)) + " " + does


def ask(what):
    """The board's note for the keeper, one of NOTES. The last one counts."""
    assert what in NOTES, what
    store.write(ASKED, what)


def asked():
    """The keeper takes the note: what it asks, once; "" when there is none."""
    try:
        what = ASKED.read_text(encoding="utf-8")
        ASKED.unlink()
    except OSError:
        return ""
    return what


CLAUDE_QUOTA = USAGE / "claude.json"  # what Claude's status line was last told (statusline.py writes it, tools/claude.py reads it)


def tilde(path):
    """A path as commands flow writes spell it: under his home folder as ~/… (the same text on every computer, so a
    command already written, e.g. Claude's status line, is still recognized)."""
    path, home = Path(path), Path.home()
    return "~/" + path.relative_to(home).as_posix() if path.is_relative_to(home) else path.as_posix()


def token():
    """What a page must show to be let in, made the first time it is asked for."""
    if not TOKEN.exists():
        store.write(TOKEN, secrets.token_urlsafe(24))
    return TOKEN.read_text().strip()


def chat_dir(pid):
    """Where the board keeps what belongs to a project's chats."""
    return CHATS / pid
