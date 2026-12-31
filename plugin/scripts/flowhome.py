"""Where flow is on this computer: its folder, what lies in it that more than one module uses, the port its board answers
on, and the note the board leaves there for the keeper (keeper.py). Module flow-home: a file only one module uses is
named in that module, not here. HOME is ~/.flow3, or FLOW3_HOME when set (test boards)."""
import functools
import os
import re
import secrets
import shlex
import shutil
import time
from pathlib import Path

import store

USUAL = Path.home() / ".flow3"
HOME = Path(os.environ.get("FLOW3_HOME") or USUAL)  # set to nothing: not set, never the folder it happens to run in
PLUGIN = HOME / "plugin"  # where install.py puts the plugin; commands flow writes for AIs run it from here
TOKEN = HOME / "token"
ASKED = HOME / "asked"
BEFORE = HOME / "before"  # his things (HIS) as they were before the version that is here now
NOW = HOME / "before.now"  # the same while an update is under way; lying there afterwards, it was broken off and these may be the only good copy (aside)
OLD = HOME / "plugin.old"  # the program before this one. Every flow that is out there goes back to it when a new version does not start, and knows from this folder being there that the program was replaced: install.py always leaves it
NEW = HOME / "plugin.new"  # the program about to take its place (install.py), there only while it is copied
# every folder of flow's own program directly in HOME (python, python.new: only Windows' install makes them); the rest of HOME is his (settings, keys, attachments). Whoever makes a
# new one adds it here, or taking flow off leaves it behind (uninstall.py)
PROGRAM = ("plugin", OLD.name, NEW.name, BEFORE.name, NOW.name, NOW.name + ".new", "browser", "browser.part", "browser.new-*", "screen", *(["python", "python.new"] if os.name == "nt" else []), ".claude-plugin")  # browser: module pdf-browser; screen: screen-walk
BIN = ("caddy", "caddy.new", "caddy.old", *(("python3", "python3.cmd") if os.name == "nt" else ()))  # what flow puts in HOME/bin (python3: only Windows' install); he may keep programs of his own there
HIS = {}


def _his(name, kept, said):
    HIS[HOME / name] = (kept, said)
    return HOME / name


# What is his in HOME, beside SINGLE (his settings and keys), each with its place, whether it is kept aside, and
# what it is to him ("": nothing he knows by a name). The one list, and no folder of his has a place without being in it: a new
# one is a line here, and the module that fills it takes its place from here. Kept aside: a new version may rewrite it, so there
# is a copy from before an update, given back with a version taken back (keeper.py); the others no version changes. usage/ would
# be wrong to give back: the money he spent since would no longer be counted. The page that takes flow off shows the names in his
# language (uninstall.about; words.board_keys finds them here), and skill `move` reads the list.
_his(TOKEN.name, False, "")  # never kept aside: made new when a phone is lost, the old one must not come back with an older version
CHATS = _his("chats", True, "看板上的对话记录")
WORDS = _his("words", True, "看板上别的语言的字")
TRANSLATIONS = _his("translations", True, "flow 规则和技能的译文")
ISSUES = _his("plugin-issues.md", True, "AI 记下的 flow 的毛病")
UPLOADS = _his("uploads", False, "聊天里发过的附件")
REMOVED = _his("removed", False, "在看板上删掉的文档留的备份")
FEEDBACK = _his("feedback", False, "写过的反馈")
USAGE = _his("usage", False, "用量记录")
PRACTICE = _his("practice", False, "")  # made anew each time he practises (board/practice.py)
KEYS = _his("keys", False, "给项目程序用的密钥")
VITALS = _his("vitals", True, "项目的监测数字")  # numbers of chats whose records are gone: they cannot be counted again
HEALTH = _his("health", False, "")  # measured again when it is gone
WEB = _his("caddy", False, "看板自己的网址的设置（租来的服务器上才有）")
NOT_BACK = _his("not-given-back-*", False, "没能放回去的设置的备份")  # what an update could not put back (keeper.py): the only good copy, keys too
PAST = "claude_past_quota"  # his switch in settings.json: go on with Claude past its line, which may cost money. Only his own hand turns it on: it goes to no other computer (movein.py) and does not come back with an older version (keeper.py)
OTHERS = ("settings.json", "hooks.json", ".claude.json")  # another program's file flow changes (store.change with theirs=): Claude Code's settings, Codex's hooks, Claude Code's own list. A new one is a name here
for _n in OTHERS:
    _his(store.originals(_n), False, "改别的程序的设置之前留的备份")
# Every *.json flow keeps directly in HOME, and when an update gives back the copy from before it: ALWAYS; UNDONE, only when the new
# version did not go in, minutes later: a key he deleted or a limit he lowered since must not come back with an older version;
# NEVER: what happened to flow itself, and the way in at his web address, whose other half (WEB, the door) is not kept either.
# One list, by name: a file he put there himself is his (not_ours), and a new one of flow's is a line here (tests/outcome_walk.py looks).
ALWAYS, UNDONE, NEVER = "always", "undone", "never"
SINGLE = {**dict.fromkeys(("settings.json", "projects.json", "ready.json", "models.json", "model-lists.json", "guide.json", "backup.json", "feedback.json", "steps.json", "skills-used.json", "learned.json"), ALWAYS),
          "apikeys.json": UNDONE, "backup-keys.json": UNDONE, "login.json": NEVER, "logins.json": NEVER, "update.json": NEVER, "phones.json": NEVER}
# the other single files flow writes there: what the store puts beside each, what flow's
# programs said, a sign-in window, his settings on their way back (keeper.step_back: a key may be in there), skill move's list; and what a Mac puts in any folder it shows
FILES = (*(n + end for n in SINGLE for end in ("", ".last", ".new", ".was")), *(n + ".lock" for n in (*SINGLE, *OTHERS)), ".*.tmp", "board.log", "update.log", "install.log", "install.log.err", ASKED.name, "login.command", "move-list.md", ".DS_Store")
# What of all this goes along when he moves to a new computer (moving.py packs by it, skill `move` reads it): GOES; PROJECT, only the part of the projects he moves, in it by
# their id or folder; KEY, only after his yes to keys; OWN, moving.py takes single things out of it; STAYS, it says something of this computer, is made again, or lets
# someone in. Everything in HIS and SINGLE is here (tests/outcome_walk.py looks), and what is not would stay.
GOES, PROJECT, KEY, OWN, STAYS = "goes", "project", "key", "own", "stays"
MOVES = {**dict.fromkeys(("settings.json", "guide.json", "feedback.json", "learned.json", WORDS.name, TRANSLATIONS.name, ISSUES.name, FEEDBACK.name), GOES),
         **dict.fromkeys((CHATS.name, UPLOADS.name, REMOVED.name, VITALS.name), PROJECT), **dict.fromkeys(("apikeys.json", "backup-keys.json", USAGE.name), KEY),  # usage: what the paid keys spent today, so a daily limit does not begin anew
         **dict.fromkeys(("projects.json", "update.json"), OWN),
         **dict.fromkeys(("ready.json", "models.json", "model-lists.json", "backup.json", "steps.json", "skills-used.json", "login.json", "logins.json", "phones.json", TOKEN.name, KEYS.name, HEALTH.name, PRACTICE.name, WEB.name, NOT_BACK.name, *map(store.originals, OTHERS)), STAYS)}
LOGIN, LOGINS = HOME / "login.json", HOME / "logins.json"  # the password of his web address and who is signed in there (login.py)
NOTES = ("update", "again", "remove", "remove all")  # what the board may ask of the keeper; what each does: keeper.py DO
PORT = int(os.environ.get("FLOW3_PORT") or "8871")


# flow as a plugin of Claude Code: its name there, and the file where Claude says which copy it reads (into-ais puts it in,
# flow-texts writes his language into that copy)
MARKET = "flow3"
IN_CLAUDE = "flow@" + MARKET
CLAUDE_HAS = Path.home() / ".claude" / "plugins" / "installed_plugins.json"


def program():
    """What is here of flow's own program. Of HOME/bin the folder itself only when nothing else is in it."""
    at = HOME / "bin"
    mine = [at / n for n in BIN if os.path.lexists(at / n)]
    whole = at.is_dir() and not at.is_symlink() and len(mine) == len(list(at.iterdir()))
    return [*(p for n in PROGRAM for p in HOME.glob(n)), *([at] if whole else mine)]


def ours():
    """Everything flow itself put into HOME that is there now. The rest is his own, put there by him: never flow's to delete."""
    made = {*program()} | {p for at in HIS for p in HOME.glob(at.name)} | {p for at in HIS for end in (".new", ".was") if (p := HOME / (at.name + end)).exists()}
    return sorted(made | {p for n in FILES for p in HOME.glob(n) if p.is_file() or p.is_symlink()})


def not_ours():
    """What lies in HOME and is not flow's: his own projects and files."""
    return sorted(set(HOME.iterdir()) - set(ours())) if HOME.is_dir() else []


def aside(folder):
    """Settings saved for an update that could not go back to their place: kept out of the way under a name of their own, which the
    page tells him (update.about) and no later update or uninstall takes for its own. Returns that name."""
    to = HOME / NOT_BACK.name.replace("*", time.strftime("%Y%m%d-%H%M%S"))
    store.patient(lambda: os.replace(folder, to), 10)
    return to.name


def second():
    """This is a second flow on this computer (FLOW3_HOME: a test folder), beside the one he uses. There is one login item, one icon,
    one set of skills in each AI, and they are his flow's."""
    return HOME.resolve() != USUAL.resolve() and (USUAL / "plugin" / "install.py").exists()


def system(program):
    """Where a program is that sets what the whole computer has only one of (Tailscale, what starts at sign-in); None: not here.
    With $HOME set to another folder than the account's (a test does), the links and settings in it are made up but these are
    still his, beside the flow he uses: then only a stand-in in that folder counts (2026-12-25: a test took his Tailscale address)."""
    found = shutil.which(program)
    try:
        import pwd
        his = Path(pwd.getpwuid(os.getuid()).pw_dir)
    except (ImportError, KeyError):  # Windows has no such list; an account without a line in it
        return found
    made_up = his.resolve() != Path.home().resolve() and (his / ".flow3" / "plugin" / "install.py").exists()
    return found if found and not (made_up and not Path(found).resolve().is_relative_to(Path.home().resolve())) else None


def openssl():
    """The system's own program for keys and certificates, None: there is none (Git for Windows brings one)."""
    git = shutil.which("git")
    roots = [Path(git).resolve().parents[i] for i in (1, 2)] if git and os.name == "nt" else []
    found = [shutil.which("openssl"), "/usr/bin/openssl", *(str(r / x / "openssl.exe") for r in roots for x in ("usr/bin", "mingw64/bin"))]
    return next((f for f in found if f and os.path.exists(f)), None)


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


def in_quotes(s):
    """s for a place between "…" in a line a shell runs: no name of a folder is ever run as a command."""
    return s if os.name == "nt" else re.sub(r'([\\"$`])', r"\\\1", str(s))


def line(does):
    """What he types in a terminal for this flow's own install.py to do something (url, remove, remove all). PowerShell gives a
    program `~` as it is written."""
    at = tilde(PLUGIN / "install.py")
    if os.name == "nt":
        start = "".join(f"$env:{k} = {quoted(v)}; " for k, v in where().items())
        return start + 'python3 "' + at.replace("~/", "$HOME/", 1).replace("/", "\\") + '" ' + does
    start = "".join(f"{k}={shlex.quote(v)} " for k, v in where().items())
    return start + "python3 " + ("~/" + shlex.quote(at[2:]) if at.startswith("~/") else shlex.quote(at)) + " " + does


def git_line(program, does):
    """One of flow's programs as git runs it by itself (a setting beginning with !): git's own shell, on Windows too."""
    at, start = tilde(PLUGIN / program).replace("\\", "/"), "".join(f"{k}={shlex.quote(v)} " for k, v in where().items())
    return f"!{start}python3 " + ("~/" + shlex.quote(at[2:]) if at.startswith("~/") else shlex.quote(at)) + " " + does


def ask(what):
    """The board's note for the keeper, one of NOTES. The last one counts."""
    assert what in NOTES, what
    store.write(ASKED, what)


def waiting():
    """The note the keeper has not taken yet, "" when there is none. One older than 15 minutes is no request any more: no
    keeper runs that would take it."""
    try:
        return ASKED.read_text(encoding="utf-8") if time.time() - ASKED.stat().st_mtime < 900 else ""
    except OSError:
        return ""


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
    """What a page must show to be let in, made the first time it is asked for. A file with nothing in it (a full disk) is none:
    never "", which everyone can show."""
    if not (TOKEN.exists() and TOKEN.read_text().strip()):
        store.write(TOKEN, secrets.token_urlsafe(24))
    return TOKEN.read_text().strip()


def chat_dir(pid):
    """Where the board keeps what belongs to a project's chats."""
    return CHATS / pid
