"""Install flow on this computer, or print the board's address.

  python3 install.py          copy this plugin to ~/.flow3/plugin, install it into Claude Code, put the rules page and
                              skills an AI reads in his language (where translated), link its
                              skills for Codex and Antigravity, start the board at login (macOS launchd,
                              Linux systemd user service, Windows Startup folder), and give Claude Code
                              flow's status line if he has none (it keeps Claude's quota for the board); gives git a
                              name to sign with if it has none, and puts a flow icon on the desktop
  python3 install.py open     open the board in his browser, started first if it is not running (what the icon does)
  python3 install.py public <web address>   on a rented Linux server: the board at https://<web address>/ behind a
                              password, which is printed once ("public off": closed again)
  python3 install.py url      print the board's addresses (with the access token)
  python3 install.py update   a newer version of flow, if there is one (the board does this by itself)
  python3 install.py remove   take flow off this computer, his settings kept for a later install ("remove all": those and
                              his keys too). Projects are never touched
"""
import contextlib
import os
import platform
import secrets
import shutil
import subprocess
import sys
import time
import webbrowser
from pathlib import Path

SRC = Path(__file__).resolve().parent
sys.path.insert(0, str(SRC / "scripts"))
import ais  # noqa: E402
import flowhome  # noqa: E402
import keeper  # noqa: E402
import shortcut  # noqa: E402
import remote  # noqa: E402
import store  # noqa: E402
import uninstall  # noqa: E402
import update  # noqa: E402
from flowhome import HOME, PORT, STARTUP  # noqa: E402
DEST = flowhome.PLUGIN
LABEL = "ai.flow3.board"
PLIST = Path.home() / "Library" / "LaunchAgents" / f"{LABEL}.plist"
UNIT = Path.home() / ".config" / "systemd" / "user" / "flow3-board.service"
SKILL_DIRS = {"codex": Path.home() / ".agents" / "skills", "antigravity": Path.home() / ".gemini" / "skills"}  # a folder the Antigravity CLI reads (antigravity.google/docs/skills)
MARKET = "flow3"
NOT_IN_CLAUDE = "claude plugin install failed: "  # tools/public/install.sh and install.ps1 look for this line and tell him


def sh(*cmd):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True)
    except OSError as e:  # the program is not on this system (launchctl on Linux, systemctl on a Mac)
        return 127, str(e)
    return r.returncode, (r.stdout + r.stderr).strip()


def copy_plugin():
    HOME.mkdir(parents=True, exist_ok=True)
    for d, _, names in os.walk(HOME):  # his chats and settings: readable by him only (older boards wrote them 644)
        os.chmod(d, 0o700)
        for n in names:
            p = os.path.join(d, n)
            if not os.path.islink(p):
                os.chmod(p, os.stat(p).st_mode & 0o700)
    if DEST.resolve() != SRC:
        if DEST.exists():  # the previous copy is kept, not deleted: one step back if this one is wrong
            old = HOME / "plugin.old"
            if old.exists():
                shutil.rmtree(old)
            DEST.rename(old)
        shutil.copytree(SRC, DEST, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        update.installed_from(SRC)
    (HOME / ".claude-plugin").mkdir(exist_ok=True)
    (HOME / ".claude-plugin" / "marketplace.json").write_text(
        '{"name": "%s", "owner": {"name": "flow"}, "plugins": [{"name": "flow", "source": "./plugin", '
        '"description": "flow on this computer"}]}\n' % MARKET)


def claude_install():
    if not shutil.which("claude"):
        return "claude not found: skipped"
    sh("claude", "plugin", "marketplace", "add", str(HOME))
    sh("claude", "plugin", "marketplace", "update", MARKET)
    code, out = sh("claude", "plugin", "install", f"flow@{MARKET}")
    if code != 0 and "already" not in out.lower():
        return NOT_IN_CLAUDE + out[-300:]
    code, out = sh("claude", "plugin", "update", f"flow@{MARKET}")
    if code != 0:
        return NOT_IN_CLAUDE + out[-300:]
    return "claude: flow@" + MARKET


def skill_links():
    """Each AI that reads skills from a folder of its own gets flow's skills there (Claude has them as a plugin).
    A link where the system allows one, else a copy (Windows without developer mode)."""
    said = []
    for ai, folder in SKILL_DIRS.items():
        folder.mkdir(parents=True, exist_ok=True)
        for old in folder.glob("flow-*"):
            if old.is_symlink():
                old.unlink()
            elif (old / ".flow-copy").exists():
                shutil.rmtree(old)  # a copy an earlier install made (it carries the mark): made again below
        for skill in sorted((DEST / "skills").iterdir()):
            if (skill / "SKILL.md").exists():
                try:
                    (folder / f"flow-{skill.name}").symlink_to(skill, target_is_directory=True)
                except OSError:
                    shutil.copytree(skill, folder / f"flow-{skill.name}")
                    (folder / f"flow-{skill.name}" / ".flow-copy").write_text("made by flow's install; replaced on update\n")
        said.append(f"{ai}: {len(list(folder.glob('flow-*')))} skills")
    return ", ".join(said)


def git_name():
    """Git signs every save and refuses to make one without a name and an address. Someone who never used git has
    neither: flow gives it this computer's name and an address that is nobody's. His own are never changed."""
    if not shutil.which("git"):
        return "git: not found"
    said = []
    for key, value in (("user.name", platform.node().split(".")[0] or "flow"), ("user.email", f"{secrets.token_hex(4)}@flow.local")):
        if sh("git", "config", "--global", key)[0] != 0:
            sh("git", "config", "--global", key, value)
            said.append(f"{key} = {value}")
    return "git: " + (", ".join(said) or "his own name kept")


def his_language():
    """flow's files an AI reads (the rules page, the chat rules, the skills) go into every installed copy in his
    language, from this computer's translations (translations.render); English where none is current yet."""
    import flowhome
    import translations
    moved = translations.adopt(translations.HOME / "translations") + sum(  # translations stamped the old way, into their record
        translations.adopt(Path(p["path"]) / "flow" / "translations") for p in flowhome.projects() if Path(p["path"]).is_dir())
    return f"his language: {translations.render()} of flow's files an AI reads" + (f" ({moved} translations' stamps moved into their record)" if moved else "")


def project_keys():
    """Each project's key file written again from his keys and switches (ais_keys), so switches made before this
    version, and a file a test overwrote, hold what the board says."""
    import ais_keys
    ais_keys.write_project_files()
    return f"project keys: {len(list(ais_keys.KEYS_DIR.glob('*.env')))} key files"


def _put(path, text):
    """One of the system's own files that start flow, written only when it says something else: a guard on the computer
    may refuse each write there, also one that changes nothing."""
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists() or path.read_bytes() != text.encode():
        path.write_bytes(text.encode())


def lasting_python():
    """The Python that things started later (at login, from the desktop icon) run on: this one, unless it is a virtual
    environment's (a throwaway copy, such as one an AI made in a temporary folder), then the system Python it was made
    from. 2026-12-21: the login item and the icon named a virtual environment an AI had made in a chat's temporary
    folder; the folder was cleared, the keeper could not start the update and the board stayed down (a blank page)."""
    if sys.prefix == sys.base_prefix:
        return sys.executable
    base, v = Path(sys.base_prefix), f"{sys.version_info.major}.{sys.version_info.minor}"
    found = next((c for c in ((base / "python.exe",) if os.name == "nt" else (base / "bin" / f"python{v}", base / "bin" / "python3")) if c.exists()), None)
    return str(found or sys.executable)  # no system Python beside it: this one, as before


def board_service():
    """The keeper (scripts/keeper.py: it starts the board and keeps it running) now and at every login, the way each
    system does it for one user's own program."""
    run = [lasting_python(), *keeper.command()]
    path = os.pathsep.join(dict.fromkeys(
        [str(Path(shutil.which(x)).parent) for x in (*ais.programs(), "git", "python3") if shutil.which(x)]
        + ([] if os.name == "nt" else ["/usr/local/bin", "/opt/homebrew/bin", "/usr/bin", "/bin", "/usr/sbin", "/sbin"])))
    if sys.platform == "darwin":
        words = "".join(f"<string>{x}</string>" for x in run)
        _put(PLIST, f"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
<key>Label</key><string>{LABEL}</string>
<key>ProgramArguments</key><array>{words}</array>
<key>EnvironmentVariables</key><dict><key>PATH</key><string>{path}</string><key>HOME</key><string>{Path.home()}</string></dict>
<key>RunAtLoad</key><true/><key>KeepAlive</key><true/>
<key>StandardOutPath</key><string>{HOME / 'board.log'}</string><key>StandardErrorPath</key><string>{HOME / 'board.log'}</string>
</dict></plist>
""")
        uid = os.getuid()
        sh("launchctl", "bootout", f"gui/{uid}/{LABEL}")
        for _ in range(10):  # bootout finishes asynchronously; bootstrap fails until it has
            code, out = sh("launchctl", "bootstrap", f"gui/{uid}", str(PLIST))
            if code == 0:
                return "board: started"
            time.sleep(1)
        return "board: " + out
    if os.name == "nt":
        exe, said = gui_python(), "opens at sign-in"
        try:
            _put(STARTUP, f'@echo off\r\nchcp 65001 >nul\r\nset "PATH={path};%PATH%"\r\nset PYTHONUTF8=1\r\nstart "" "{exe}" "{DEST / "install.py"}" start\r\n')
        except OSError as e:  # refused (a guard, a read-only file): flow runs all the same, and an older file there does as well
            said = f"{'an older file opens it' if STARTUP.exists() else 'does not open'} at sign-in: {e}"
        keeper.stop(keeper=True)
        os.environ.update(PATH=path + os.pathsep + os.environ.get("PATH", ""), PYTHONUTF8="1")
        start_on_windows()
        return f"board: started ({said})"
    words = " ".join(f'"{x}"' for x in run)
    _put(UNIT, f"""[Unit]
Description=flow board
StartLimitIntervalSec=0

[Service]
ExecStart={words}
Environment=PATH={path}
Restart=always
RestartSec=2
KillMode=process

[Install]
WantedBy=default.target
""")
    sh("loginctl", "enable-linger")  # a server: the board runs on when nobody is signed in there
    sh("systemctl", "--user", "daemon-reload")
    sh("systemctl", "--user", "enable", "flow3-board.service")
    code, out = sh("systemctl", "--user", "restart", "flow3-board.service")
    return "board: started (systemd user service)" if code == 0 else "board: " + out


def start_on_windows():
    """The keeper with a console nobody sees: the programs it runs share it. Without one (pythonw), Windows opens a black
    window for each of them, every second or two."""
    with open(HOME / "board.log", "a", encoding="utf-8") as log:
        subprocess.Popen([str(Path(lasting_python()).with_name("python.exe")), *keeper.command()], stdin=subprocess.DEVNULL,
                         stdout=log, stderr=log, creationflags=subprocess.CREATE_NO_WINDOW)
    return 0


CLAUDE_SETTINGS = Path.home() / ".claude" / "settings.json"
STATUSLINE = f"python3 {flowhome.tilde(flowhome.PLUGIN / 'scripts' / 'statusline.py')}"  # the same text as installs before, so his is recognized


def claude_statusline(install=True):
    """Claude gives its 5-hour and weekly quota only to the status line, so flow's status line keeps the numbers for
    the board's rings (his yes, 2026-12-11). Added only when he has no status line of his own; removed only if it is
    flow's. The rest of his Claude settings is kept as it is."""
    said = []

    def put(cfg):
        mine = (cfg.get("statusLine") or {}).get("command") == STATUSLINE
        if install and not cfg.get("statusLine"):
            said[:] = ["flow's added"]
            return {**cfg, "statusLine": {"type": "command", "command": STATUSLINE}}
        if not install and mine:
            said[:] = ["flow's removed"]
            return {k: v for k, v in cfg.items() if k != "statusLine"}
        said[:] = ["flow's" if mine else "his own, left alone (the board shows Claude's quota as unknown)"]
    try:
        store.change(CLAUDE_SETTINGS, put, {}, theirs=HOME, indent=2)
    except store.Broken:
        return "Claude settings unreadable: status line left alone (the board shows Claude's quota as unknown)"
    return "status line: " + said[0]


CODEX_HOOKS = Path.home() / ".codex" / "hooks.json"
CODEX_CARD = {event: f'python3 "{DEST / "scripts" / "card.py"}" {mode}' for event, mode in (("PostToolUse", "step"), ("PostCompact", "compacted"))}


def codex_hooks(install=True):
    """Codex gets what Claude gets from hooks/hooks.json after every tool call: his language and the step's skill (card.py
    step); and card.py hears of a compaction (Claude says it at SessionStart). They are in Codex's own hooks file. His own
    hooks there are kept; only flow's entries (known by their command) are added or removed. Codex runs a new hook only
    once he trusts it (/hooks in Codex): its own safety, never bypassed; an entry is written as earlier versions wrote it,
    so a trust he gave then still holds."""
    said = ["codex: flow's reminders " + ("already there" if install else "not there")]

    def put(cfg):
        hooks = new = cfg.get("hooks") or {}
        for event, command in CODEX_CARD.items():
            kept = [g for g in hooks.get(event, []) if not any(h.get("command") == command for h in g.get("hooks", []))]
            new = {**new, event: kept + ([{"matcher": ".*", "hooks": [{"type": "command", "command": command, "timeout": 5}]}] if install else [])}
        new = {k: v for k, v in new.items() if v or k not in CODEX_CARD}
        if new == hooks:
            return None
        said[:] = ["codex: flow's reminders " + ("added (Codex asks him once to trust them: /hooks)" if install else "removed")]
        return {**cfg, "hooks": new}
    if not CODEX_HOOKS.parent.is_dir():
        return "codex: not installed, no hooks"
    try:
        store.change(CODEX_HOOKS, put, {}, theirs=HOME, indent=2)
    except store.Broken:
        return "Codex hooks file unreadable: left alone (Codex runs without flow's reminders)"
    return said[0]


def board_https(install=True):
    """The board also at https://<this computer's Tailscale name>/: a phone's share panel (save to Files, to Photos) opens
    only for https pages. Tailscale's own serve hands the board on, with Tailscale's certificate, reachable only from his
    own devices as before (not Funnel: nothing is open to the internet); the board still asks for its token."""
    if not install:
        return "board https: " + ("removed" if remote.close_board(PORT) else "nothing to remove")
    remote.network(fresh=True)
    return "board https: " + (remote.address(PORT, make=True) or "not yet (the board's 「在手机上用」 sets it up)")


def desktop_icon():
    return shortcut.make([gui_python(), str(DEST / "install.py"), "open"], DEST / "board" / "icon-512.png")


def gui_python():
    """This Python without a black window, where the system has one (Windows)."""
    run = lasting_python()
    quiet = Path(run).with_name("pythonw.exe")
    return str(quiet if quiet.exists() else run)


def open_board():
    if not keeper.answers():
        board_service()
        if not keeper.comes(0.5):
            print(f"the board did not start; what it said: {HOME / 'board.log'}")
            return 1
    webbrowser.open(f"http://127.0.0.1:{PORT}/?token={flowhome.TOKEN.read_text().strip()}")
    return 0


def public(args):
    """The board at a web address of his own (modules remote, board-login). Closed again if https does not come up."""
    sys.path.insert(0, str(DEST / "board"))
    import login
    import publicdoor
    import words
    if not sys.platform.startswith("linux"):
        print(words.word("这一条是给租来的 Linux 服务器用的。家里的电脑，用看板设置里的「在手机上用」。"))
        return 1
    if args == ["off"]:
        publicdoor.close_door()
        login.forget()
        print(board_service())
        print(words.word("网址关掉了。"))
        return 0
    if len(args) != 1:
        return print(__doc__) or 2
    domain = args[0].lower().removeprefix("https://").strip("/")
    password = login.new_password(f"https://{domain}")
    print(board_service())  # the board opens its public entrance
    why = publicdoor.open_door(domain)
    if why:
        login.forget()
        print(board_service())
        print(words.word("没有打开。"), words.word(why["key"], **why["vars"]))
        return 1
    print("", words.word("打开：{url}", url=f"https://{domain}/"), words.word("密码：{password}", password=password), "",
          words.word("把密码记下来，它不会再显示。忘了就再运行一次这一行，会给一个新的。"), sep="\n")
    return 0


def url():
    token = flowhome.TOKEN.read_text().strip() if flowhome.TOKEN.exists() else "(start the board first)"
    if remote.address(PORT):
        print(remote.address(PORT) if remote.public() else f"{remote.address(PORT)}?token={token}")
    for a in remote.addresses():
        print(f"http://{a}:{PORT}/?token={token}")


def remove(everything=False):
    if remote.public():
        public(["off"])
    if sys.platform == "darwin":
        sh("launchctl", "bootout", f"gui/{os.getuid()}/{LABEL}")
        PLIST.unlink(missing_ok=True)
    elif os.name == "nt":
        keeper.stop(keeper=True)
        try:
            STARTUP.unlink(missing_ok=True)
        except OSError as e:  # the page named it before he said yes (uninstall.about); clean() names it again
            print(f"left behind, not allowed to delete it: {e}")
    else:
        sh("systemctl", "--user", "disable", "--now", "flow3-board.service")
        UNIT.unlink(missing_ok=True)
    sh("claude", "plugin", "uninstall", f"flow@{MARKET}")
    sh("claude", "plugin", "marketplace", "remove", MARKET)
    print(claude_statusline(install=False))
    print(codex_hooks(install=False))
    print(board_https(install=False))
    left = shortcut.remove()
    with contextlib.suppress(OSError):
        if f"flow@{MARKET}" in (Path.home() / ".claude" / "plugins" / "installed_plugins.json").read_text(encoding="utf-8"):
            left.append(f"Claude Code: claude plugin uninstall flow@{MARKET}")
    for folder in SKILL_DIRS.values():
        for old in folder.glob("flow-*"):
            try:
                if old.is_symlink():
                    old.unlink()
                elif (old / ".flow-copy").exists():
                    shutil.rmtree(old)
            except OSError:
                left.append(old)
    print(uninstall.clean(everything, left, shortcut.desktop()))
    print("projects kept")


def main(args):
    if args[:1] == ["url"]:
        return url() or 0
    if args[:1] == ["public"]:
        return public(args[1:])
    if args == ["start"]:  # what Windows runs at sign-in (board_service)
        return start_on_windows()
    if args[:1] == ["update"]:
        return print(keeper.put_in(pressed=True)) or 0
    if args[:1] == ["open"]:
        return open_board()
    if args[:1] == ["remove"]:
        return remove(args[1:] == ["all"]) or 0
    if args:  # anything else asks what it can do; only the bare command installs
        return print(__doc__) or (0 if args[0] in ("help", "-h", "--help") else 2)
    copy_plugin()
    for step in (claude_install, his_language, project_keys, claude_statusline, skill_links, codex_hooks, git_name, board_service, board_https, desktop_icon):
        print(step())
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
