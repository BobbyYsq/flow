"""Opening flow when he signs in to this computer (module signin): the one file each system reads for that (macOS launchd,
Linux systemd user service, Windows Startup folder), which starts the keeper (keeper.py), and which Python it names. Put
there and taken away here, and only here is it known where that file is."""
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

import ais
import boardrun
import flowhome
from flowhome import HOME

LABEL = "ai.flow3.board"
PLIST = Path.home() / "Library" / "LaunchAgents" / f"{LABEL}.plist"
UNIT = Path.home() / ".config" / "systemd" / "user" / "flow3-board.service"
STARTUP = Path(os.environ.get("APPDATA", Path.home())) / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Startup" / "flow3-board.cmd"


def sh(*cmd):
    try:
        r = subprocess.run([flowhome.system(cmd[0]) or f"no {cmd[0]}", *cmd[1:]], capture_output=True, text=True)
    except OSError as e:  # the program is not on this system (launchctl on Linux, systemctl on a Mac)
        return 127, str(e)
    return r.returncode, (r.stdout + r.stderr).strip()


def _write(path, text):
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


def gui_python():
    """This Python without a black window, where the system has one (Windows)."""
    run = lasting_python()
    quiet = Path(run).with_name("pythonw.exe")
    return str(quiet if quiet.exists() else run)


@flowhome.outside("board: not opened at sign-in (the flow in ~/.flow3 is)")
def put():
    """The keeper (scripts/keeper.py: it starts the board and keeps it running) now and at every login, the way each
    system does it for one user's own program."""
    run = [lasting_python(), *boardrun.command()]
    path = os.pathsep.join(dict.fromkeys(
        [str(Path(shutil.which(x)).parent) for x in (*ais.programs(), "git", "python3") if shutil.which(x)]
        + ([] if os.name == "nt" else ["/usr/local/bin", "/opt/homebrew/bin", "/usr/bin", "/bin", "/usr/sbin", "/sbin"])))
    if sys.platform == "darwin":
        words = "".join(f"<string>{x}</string>" for x in run)
        _write(PLIST, f"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
<key>Label</key><string>{LABEL}</string>
<key>ProgramArguments</key><array>{words}</array>
<key>EnvironmentVariables</key><dict><key>PATH</key><string>{path}</string><key>HOME</key><string>{Path.home()}</string>{"".join(f"<key>{k}</key><string>{v}</string>" for k, v in flowhome.where().items())}</dict>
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
            sets = "".join(f'set "{k}={v}"\r\n' for k, v in flowhome.where().items())
            _write(STARTUP, f'@echo off\r\nchcp 65001 >nul\r\nset "PATH={path};%PATH%"\r\nset PYTHONUTF8=1\r\n{sets}start "" "{exe}" "{flowhome.PLUGIN / "install.py"}" start\r\n')
        except OSError as e:  # refused (a guard, a read-only file): flow runs all the same, and an older file there does as well
            said = f"{'an older file opens it' if STARTUP.exists() else 'does not open'} at sign-in: {e}"
        boardrun.stop(keeper=True)
        os.environ.update(PATH=path + os.pathsep + os.environ.get("PATH", ""), PYTHONUTF8="1")
        start()
        return f"board: started ({said})"
    words = " ".join(f'"{x}"' for x in run)
    _write(UNIT, f"""[Unit]
Description=flow board
StartLimitIntervalSec=0

[Service]
ExecStart={words}
Environment=PATH={path}
{"".join(f'Environment="{k}={v}"' + chr(10) for k, v in flowhome.where().items())}Restart=always
RestartSec=2
KillMode=process

[Install]
WantedBy=default.target
""")
    sh("loginctl", "enable-linger")  # a server: the board runs on when nobody is signed in there (stays on when flow goes: other programs of his may count on it)
    sh("systemctl", "--user", "daemon-reload")
    sh("systemctl", "--user", "enable", "flow3-board.service")
    code, out = sh("systemctl", "--user", "restart", "flow3-board.service")
    return "board: started (systemd user service)" if code == 0 else "board: " + out


def start():
    """The keeper, now and on its own, not by the system. On Windows with a console nobody sees: the programs it runs share it;
    without one (pythonw), Windows opens a black window for each of them, every second or two."""
    exe = Path(lasting_python())
    with open(HOME / "board.log", "a", encoding="utf-8") as log:
        subprocess.Popen([str(exe.with_name("python.exe") if os.name == "nt" else exe), *boardrun.command()], stdin=subprocess.DEVNULL, stdout=log, stderr=log,
                         **({"creationflags": subprocess.CREATE_NO_WINDOW} if os.name == "nt" else {"start_new_session": True}))
    return 0


def open_now():
    """The board running now: a second flow's only until it is ended, the one he uses at every sign-in too."""
    return start() if flowhome.second() else put()


def take():
    """No longer opened at sign-in, and what runs now ended. What this computer did not let flow delete is not said here: the
    page named it before he said yes (stuck), and the last step names it again (uninstall.clean)."""
    if flowhome.second():
        return boardrun.stop(keeper=True)  # it was only started (open_now)
    if sys.platform == "darwin":
        sh("launchctl", "bootout", f"gui/{os.getuid()}/{LABEL}")
        PLIST.unlink(missing_ok=True)
    elif os.name == "nt":
        boardrun.stop(keeper=True)
        try:
            STARTUP.unlink(missing_ok=True)
        except OSError as e:
            print(f"left behind, not allowed to delete it: {e}")
    else:
        sh("systemctl", "--user", "disable", "--now", "flow3-board.service")
        UNIT.unlink(missing_ok=True)


def works():
    """Whether flow opens at sign-in: False only on a Windows that did not let flow make the file."""
    return os.name != "nt" or STARTUP.exists()


@flowhome.outside("")
def stuck():
    """Windows: the file that opens flow at sign-in, when this computer does not let flow delete it; else ""."""
    try:
        if os.name == "nt" and STARTUP.exists():
            STARTUP.open("r+b").close()
    except OSError:
        return str(STARTUP)
    return ""
