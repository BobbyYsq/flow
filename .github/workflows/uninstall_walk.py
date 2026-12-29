"""Taking flow off a computer the way its button does (run by install.yml on each system, outside flow's own Python, which
goes too): python uninstall_walk.py keep | all"""
import json
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

import tell
from tell import HOME, ask, ok



def board(path, data=None):
    return json.loads(ask(path, data))


def until(what, check, seconds=60, every=1):
    end = time.time() + seconds
    while time.time() < end and not check():
        time.sleep(every)
    ok(what, check(), str(sorted(p.name for p in HOME.glob("*"))) if HOME.exists() else "")


def stopped():
    try:
        urllib.request.urlopen("http://127.0.0.1:8871/icon-180.png", timeout=3).close()
    except urllib.error.HTTPError:
        return False
    except OSError:
        return True
    return False


def pressed(everything):
    """Pressed as he would: while a version is going in it says to wait, so again after that, a minute at most. Any other no
    is a failure. (update_walk.py published 99.x here, so a flow put in again looks for that one at once.)"""
    for _ in range(60):
        said = board("/api/uninstall", {"all": everything})
        if said.get("started") or "换新版本" not in str(said):
            break
        print("not yet:", str(said)[:120], flush=True)
        time.sleep(1)
    return said.get("started"), str(said)


def main():
    EVERYTHING = sys.argv[1] == "all"
    project = Path.home() / "code" / "first" / "你好.md"
    sys.path.insert(0, str(tell.SCRIPTS))  # read before they are taken away
    import flowhome
    import intoais
    import shortcut
    import signin
    icon, skills = shortcut.there(), intoais.SKILL_DIRS.values()
    if sys.platform == "win32":
        odd = "l\u2019app \u2018a\u2019 'b' \u201ac\u201b"  # as a French or English sentence may have it
        r = subprocess.run(["powershell", "-NoProfile", "-Command", "[Console]::OutputEncoding = [Text.Encoding]::UTF8; [Console]::Write(" + flowhome.quoted(odd) + ")"], capture_output=True)
        ok("words with curly quotes reach PowerShell whole", r.stdout.decode("utf-8", "replace").lstrip("\ufeff") == odd, repr((r.stdout, r.stderr[-200:])))
    say = board("/api/uninstall")
    ok("it says what stays", any("first" in p for p in say["projects"]) and "Git" in say["programs"], str(say))
    ok("it starts", *pressed(EVERYTHING))
    until("the board is stopped", stopped)
    if EVERYTHING:
        until("flow's folder is gone", lambda: not HOME.exists())
    else:
        until("the program is gone", lambda: not any((HOME / n).exists() for n in ("plugin", "plugin.old", "python", "bin")), every=0.05)
        new = HOME / "python" / "new.txt"  # flow installed again at once: what is new is not deleted with the old (2026-12-24)
        new.parent.mkdir()
        new.write_text("new")
        time.sleep(3)
        ok("installed again at once, the new one stays", new.exists())
        shutil.rmtree(new.parent, ignore_errors=True)
        ok("his settings are kept", (HOME / "projects.json").exists() and (HOME / "token").exists())
    ok("the icon is gone", not icon.exists() and not icon.is_symlink())
    ok("his project is still there", project.exists())
    left = [p for d in skills for p in d.glob("flow-*")]
    ok("no skills left for the AIs", not left, str(left[:3]))
    if sys.platform == "win32":
        path = subprocess.run(["powershell", "-NoProfile", "-Command", "[Environment]::GetEnvironmentVariable('Path', 'User')"], capture_output=True, text=True).stdout
        ok("flow is out of his PATH", ".flow3" not in path, path)
        ok("it does not start at sign-in", not signin.STARTUP.exists())
    tell.done()


if __name__ == "__main__":
    main()
