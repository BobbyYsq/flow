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
  python3 install.py update   a newer version of flow, if there is one (the board does this by itself once a day)
  python3 install.py remove   take flow off this computer, his settings kept for a later install ("remove all": those and
                              his keys too). Projects are never touched
"""
import json
import os
import platform
import secrets
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
import webbrowser
from pathlib import Path

SRC = Path(__file__).resolve().parent
sys.path.insert(0, str(SRC / "scripts"))
import flowhome  # noqa: E402
import shortcut  # noqa: E402
import remote  # noqa: E402
import uninstall  # noqa: E402
import update  # noqa: E402
from flowhome import HOME  # noqa: E402
DEST = flowhome.PLUGIN
LABEL = "ai.flow3.board"
PLIST = Path.home() / "Library" / "LaunchAgents" / f"{LABEL}.plist"
UNIT = Path.home() / ".config" / "systemd" / "user" / "flow3-board.service"
STARTUP = Path(os.environ.get("APPDATA", Path.home())) / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Startup" / "flow3-board.cmd"
SKILL_DIRS = {"codex": Path.home() / ".agents" / "skills", "antigravity": Path.home() / ".gemini" / "skills"}  # a folder the Antigravity CLI reads (antigravity.google/docs/skills)
MARKET = "flow3"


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
        return "claude plugin install failed: " + out[-300:]
    sh("claude", "plugin", "update", f"flow@{MARKET}")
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


def board_service():
    """Start the board now and at every login, the way each system does it for one user's own program."""
    server = DEST / "board" / "server.py"
    path = os.pathsep.join(dict.fromkeys(
        [str(Path(shutil.which(x)).parent) for x in ("claude", "codex", "agy", "copilot", "grok", "git", "python3") if shutil.which(x)]
        + ([] if os.name == "nt" else ["/usr/local/bin", "/opt/homebrew/bin", "/usr/bin", "/bin", "/usr/sbin", "/sbin"])))
    if sys.platform == "darwin":
        PLIST.parent.mkdir(parents=True, exist_ok=True)
        PLIST.write_text(f"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
<key>Label</key><string>{LABEL}</string>
<key>ProgramArguments</key><array><string>{sys.executable}</string><string>{server}</string></array>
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
        STARTUP.parent.mkdir(parents=True, exist_ok=True)
        exe = gui_python()
        STARTUP.write_text(f'@echo off\r\nchcp 65001 >nul\r\nset "PATH={path};%PATH%"\r\nset PYTHONUTF8=1\r\nstart "" "{exe}" "{DEST / "install.py"}" start\r\n', encoding="utf-8", newline="")
        stop_windows_board()
        subprocess.Popen(["cmd", "/c", str(STARTUP)], creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        return "board: started (Startup folder)"
    UNIT.parent.mkdir(parents=True, exist_ok=True)
    UNIT.write_text(f"""[Unit]
Description=flow board
StartLimitIntervalSec=0

[Service]
ExecStart="{sys.executable}" "{server}"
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


def start_windows_board():
    """The board with a console nobody sees: the programs it runs share it. Without one (pythonw), Windows opens a black
    window for each of them, every second or two."""
    with open(HOME / "board.log", "a", encoding="utf-8") as log:
        subprocess.Popen([str(Path(sys.executable).with_name("python.exe")), str(DEST / "board" / "server.py")], stdin=subprocess.DEVNULL,
                         stdout=log, stderr=log, creationflags=subprocess.CREATE_NO_WINDOW)
    return 0


def stop_windows_board():
    """Windows has no service to restart: the board running now is found by its program file and ended (the AIs it
    started run on, as everywhere)."""
    sh("powershell", "-NoProfile", "-Command",
       "Get-CimInstance Win32_Process -Filter \"Name like 'python%'\" | Where-Object { $_.CommandLine -like '*"
       + str(DEST / "board" / "server.py").replace("'", "''") + "*' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }")


CLAUDE_SETTINGS = Path.home() / ".claude" / "settings.json"
STATUSLINE = f"python3 {flowhome.tilde(flowhome.PLUGIN / 'scripts' / 'statusline.py')}"  # the same text as installs before, so his is recognized


def claude_statusline(install=True):
    """Claude gives its 5-hour and weekly quota only to the status line, so flow's status line keeps the numbers for
    the board's rings (his yes, 2026-12-11). Added only when he has no status line of his own; removed only if it is
    flow's. The rest of his Claude settings is kept as it is."""
    try:
        cfg = json.loads(CLAUDE_SETTINGS.read_text()) if CLAUDE_SETTINGS.exists() else {}
    except ValueError:
        return "Claude settings unreadable: status line left alone (the board shows Claude's quota as unknown)"
    mine = (cfg.get("statusLine") or {}).get("command") == STATUSLINE
    if install and not cfg.get("statusLine"):
        cfg["statusLine"] = {"type": "command", "command": STATUSLINE}
    elif not install and mine:
        del cfg["statusLine"]
    else:
        return "status line: " + ("flow's" if mine else "his own, left alone (the board shows Claude's quota as unknown)")
    CLAUDE_SETTINGS.parent.mkdir(parents=True, exist_ok=True)
    tmp = CLAUDE_SETTINGS.with_name("settings.json.flow-tmp")
    tmp.write_text(json.dumps(cfg, ensure_ascii=False, indent=2) + "\n")
    os.replace(tmp, CLAUDE_SETTINGS)
    return "status line: flow's " + ("added" if install else "removed")


CODEX_HOOKS = Path.home() / ".codex" / "hooks.json"
CODEX_STEP = f'python3 "{DEST / "scripts" / "card.py"}" step'  # what flow up to 3.20 added there


def codex_hooks(install=True):
    """flow adds nothing to Codex's hooks: what every AI must keep reaches it through what every AI gets (the status
    card, the rules page, the skills). Earlier versions added a line after every tool call (card.py step); it is taken
    out here, on install and on uninstall alike. His own hooks there are kept."""
    try:
        cfg = json.loads(CODEX_HOOKS.read_text()) if CODEX_HOOKS.exists() else {}
    except ValueError:
        return "Codex hooks file unreadable: left alone"
    hooks = cfg.get("hooks") or {}
    groups = hooks.get("PostToolUse", [])
    kept = [g for g in groups if not any(h.get("command") == CODEX_STEP for h in g.get("hooks", []))]
    if kept == groups:
        return "codex: no flow hook"
    hooks = {**hooks, "PostToolUse": kept}
    if not kept:
        del hooks["PostToolUse"]
    tmp = CODEX_HOOKS.with_name("hooks.json.flow-tmp")
    tmp.write_text(json.dumps({**cfg, "hooks": hooks}, ensure_ascii=False, indent=2) + "\n")
    os.replace(tmp, CODEX_HOOKS)
    return "codex: flow's old hook removed"


def board_https(install=True):
    """The board also at https://<this computer's Tailscale name>/: a phone's share panel (save to Files, to Photos) opens
    only for https pages. Tailscale's own serve hands the board on, with Tailscale's certificate, reachable only from his
    own devices as before (not Funnel: nothing is open to the internet); the board still asks for its token."""
    sys.path.insert(0, str(DEST / "board"))
    from server import PORT  # noqa: E402
    if not install:
        return "board https: " + ("removed" if remote.close_board(PORT) else "nothing to remove")
    remote.network(fresh=True)
    return "board https: " + (remote.address(PORT, make=True) or "not yet (the board's 「在手机上用」 sets it up)")


def desktop_icon():
    return shortcut.make([gui_python(), str(DEST / "install.py"), "open"], DEST / "board" / "icon-512.png")


def gui_python():
    """This Python without a black window, where the system has one (Windows)."""
    quiet = Path(sys.executable).with_name("pythonw.exe")
    return str(quiet if quiet.exists() else sys.executable)


def answers():
    """The port the board answers on now, or None."""
    sys.path.insert(0, str(DEST / "board"))
    from server import PORT  # noqa: E402
    try:
        urllib.request.urlopen(f"http://127.0.0.1:{PORT}/icon-180.png", timeout=3).close()
    except urllib.error.HTTPError:
        pass  # it answers: only the token is missing
    except OSError:
        return None
    return PORT


def open_board():
    port = answers()
    if not port:
        board_service()
        for _ in range(40):
            time.sleep(0.5)
            port = answers()
            if port:
                break
        else:
            print(f"the board did not start; what it said: {HOME / 'board.log'}")
            return 1
    webbrowser.open(f"http://127.0.0.1:{port}/?token={flowhome.TOKEN.read_text().strip()}")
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
    sys.path.insert(0, str(DEST / "board"))
    from server import PORT  # noqa: E402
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
        stop_windows_board()
        STARTUP.unlink(missing_ok=True)
    else:
        sh("systemctl", "--user", "disable", "--now", "flow3-board.service")
        UNIT.unlink(missing_ok=True)
    sh("claude", "plugin", "uninstall", f"flow@{MARKET}")
    sh("claude", "plugin", "marketplace", "remove", MARKET)
    print(claude_statusline(install=False))
    print(codex_hooks(install=False))
    print(board_https(install=False))
    shortcut.remove()
    for folder in SKILL_DIRS.values():
        for old in folder.glob("flow-*"):
            if old.is_symlink():
                old.unlink()
            elif (old / ".flow-copy").exists():
                shutil.rmtree(old)
    print(uninstall.clean(everything))
    print("removed (projects kept)")


def main(args):
    if args[:1] == ["url"]:
        return url() or 0
    if args[:1] == ["public"]:
        return public(args[1:])
    if args == ["start"]:  # what Windows runs at sign-in (board_service)
        return start_windows_board()
    if args[:1] == ["update"]:
        return print(update.put_in()) or 0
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
