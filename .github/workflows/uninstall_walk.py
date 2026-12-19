"""Taking flow off a computer the way its button does (run by install.yml on each system, outside flow's own Python, which
goes too): python uninstall_walk.py keep | all"""
import json
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

HOME = Path.home() / ".flow3"
bad = 0


def ok(what, good, more=""):
    global bad
    bad += not good
    print("PASS" if good else "FAIL", what, "" if good else more, flush=True)


def board(path, data=None):
    req = urllib.request.Request("http://127.0.0.1:8871" + path, data=json.dumps(data).encode() if data else None,
                                 headers={"Cookie": "flow3=" + (HOME / "token").read_text().strip(), "X-Flow-Board": "1", "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read())


def until(what, check, seconds=60):
    end = time.time() + seconds
    while time.time() < end and not check():
        time.sleep(1)
    ok(what, check(), str(sorted(p.name for p in HOME.glob("*"))) if HOME.exists() else "")


def stopped():
    try:
        urllib.request.urlopen("http://127.0.0.1:8871/icon-180.png", timeout=3).close()
    except urllib.error.HTTPError:
        return False
    except OSError:
        return True
    return False


def main():
    EVERYTHING = sys.argv[1] == "all"
    project = Path.home() / "code" / "first" / "你好.md"
    say = board("/api/uninstall")
    ok("it says what stays", any("first" in p for p in say["projects"]) and "Git" in say["programs"], str(say))
    ok("it starts", board("/api/uninstall", {"all": EVERYTHING}).get("started"))
    until("the board is stopped", stopped)
    if EVERYTHING:
        until("flow's folder is gone", lambda: not HOME.exists())
    else:
        until("the program is gone", lambda: not any((HOME / n).exists() for n in ("plugin", "plugin.old", "python", "bin")))
        ok("his settings are kept", (HOME / "projects.json").exists() and (HOME / "token").exists())
    icons = {"darwin": Path.home() / "Desktop" / "flow.app", "win32": Path.home() / "Desktop" / "flow.lnk"}
    icon = icons.get(sys.platform, Path.home() / ".local/share/applications/flow.desktop")
    ok("the icon is gone", not icon.exists() and not icon.is_symlink())
    ok("his project is still there", project.exists())
    left = [p for d in (".agents/skills", ".gemini/skills") for p in (Path.home() / d).glob("flow-*")]
    ok("no skills left for the AIs", not left, str(left[:3]))
    if sys.platform == "win32":
        path = subprocess.run(["powershell", "-NoProfile", "-Command", "[Environment]::GetEnvironmentVariable('Path', 'User')"], capture_output=True, text=True).stdout
        ok("flow is out of his PATH", ".flow3" not in path, path)
        start = Path.home() / "AppData/Roaming/Microsoft/Windows/Start Menu/Programs/Startup/flow3-board.cmd"
        ok("it does not start at sign-in", not start.exists())
    sys.exit(bool(bad))


if __name__ == "__main__":
    main()
