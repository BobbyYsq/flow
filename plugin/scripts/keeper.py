"""The keeper: the small program that starts with the computer, starts the board and keeps it running. Part of module
install. What replaces or takes away the board cannot be done by the board itself: the board leaves a note
(flowhome.ask) and the keeper does it. So the board never runs the install, and the install can change without it.

  python3 keeper.py           keep the board running; do what its notes ask
  python3 keeper.py update    put in a newer version, if there is one (the keeper starts this apart, since it is restarted on the way)
  python3 keeper.py again     the same, and this version once more when nothing is newer

A package that does not match its fingerprint is not used. His settings are saved first (HOME/before: those from
before the version that is here now, kept when that one works). The new version's own install.py puts it in; if its board does not answer afterwards, the version before is put
back with those settings, and this one is not tried again by itself.
"""
import hashlib
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import feedback  # noqa: E402
import flowhome  # noqa: E402
import update  # noqa: E402
from flowhome import HOME, PLUGIN  # noqa: E402

BOARD = PLUGIN / "board" / "server.py"
NOTES = {"update": (["scripts/keeper.py", "update"], HOME / "update.log"), "again": (["scripts/keeper.py", "again"], HOME / "update.log"),  # what the board may ask
         **{w: (["install.py", *w.split()], Path(tempfile.gettempdir()) / "flow-uninstall.log") for w in ("remove", "remove all")}}


def command():
    """What the system runs at sign-in. On Windows with the board's file named in it: there a program is found by its
    command line, and flow 3.26.0-beta.7 and older, put back over this one, look for that file."""
    return [str(PLUGIN / "scripts" / "keeper.py")] + ([str(BOARD)] if os.name == "nt" else [])


def stop(keeper=False):
    """End the board running now, found by its program file (the AIs it started run on); keeper: that one too."""
    if os.name == "nt":
        mine = "" if keeper else " -and $_.CommandLine -notlike '*keeper.py*'"
        cmd = ["powershell", "-NoProfile", "-Command", "Get-CimInstance Win32_Process -Filter \"Name like 'python%'\" | Where-Object { $_.CommandLine -like '*"
               + str(BOARD).replace("'", "''") + "*'" + mine + " } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }"]
    else:
        cmd = ["pkill", "-U", str(os.getuid()), "-f", "[Pp]ython[^ ]* " + re.escape(str(BOARD)) + "$"]
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, errors="replace")
        if r.returncode not in (0, 1):  # 1: none was running
            print(f"the board running before could not be ended: {r.stderr.strip()[-300:]}", flush=True)
    except OSError as e:
        print(f"the board running before could not be looked for: {e}", flush=True)


def apart(args, log):
    """Run one of flow's own programs apart from the keeper, so it lives on when the keeper is stopped."""
    with open(log, "a", encoding="utf-8") as out:
        subprocess.Popen([sys.executable, str(PLUGIN / args[0])] + args[1:], cwd=Path.home(), stdin=subprocess.DEVNULL, stdout=out, stderr=out,
                         **({"creationflags": subprocess.CREATE_NO_WINDOW} if os.name == "nt" else {"start_new_session": True}))


def keep():
    """While he is signed in: the board running, started again when it ended (slower and slower when it ends at once)."""
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))
    flowhome.asked()  # a note from before this start is not done any more
    stop()            # a board whose keeper was ended by force
    board, began, wait = None, 0.0, 1
    try:
        while True:
            if board is None or board.poll() is not None:
                if board is not None:
                    wait = 1 if time.time() - began > 60 else min(wait * 2, 30)
                    print(f"the board ended ({board.returncode}): started again in {wait} s", flush=True)
                    time.sleep(wait)
                board, began = subprocess.Popen([sys.executable, str(BOARD)], stdin=subprocess.DEVNULL), time.time()
            what = flowhome.asked()
            if what in NOTES:
                apart(*NOTES[what])
            time.sleep(1)
    finally:
        if board is not None and board.poll() is None:
            board.terminate()
            try:
                board.wait(8)
            except subprocess.TimeoutExpired:
                board.kill()


def answers():
    """Does the board answer now?"""
    try:
        urllib.request.urlopen(f"http://127.0.0.1:{flowhome.PORT}/icon-180.png", timeout=3).close()
    except urllib.error.HTTPError:
        pass  # it answers: only the token is missing
    except OSError:
        return False
    return True


def comes(pause):
    """Wait until the board answers; False: it did not. 40 tries, not a number of seconds: a board that is slow to start
    (40 seconds on a new Mac) takes a try's whole 3 seconds, one that is not there refuses at once."""
    for _ in range(40):
        time.sleep(pause)
        if answers():
            return True
    return False


def _install(folder):
    r = subprocess.run([sys.executable, str(folder / "install.py")], capture_output=True, text=True, encoding="utf-8", errors="replace", cwd=HOME)
    (HOME / "install.log").write_text(r.stdout + r.stderr, encoding="utf-8")
    return "" if r.returncode == 0 and comes(1) else (r.stdout + r.stderr)[-1200:] + "\nthe board did not answer"


def save(to):
    """His settings as they are now, into a folder that is whole or not there: his choices, his keys, the projects and
    what flow keeps of the chats. Not update.json: it says what happened to flow itself, also after a step back."""
    new = to.with_name(to.name + ".new")
    shutil.rmtree(new, ignore_errors=True)
    new.mkdir(mode=0o700)
    for p in [*(f for f in HOME.glob("*.json") if f != update.STATE), *(HOME / n for n in ("token", "plugin-issues.md", "chats", "words"))]:
        if p.is_dir():
            shutil.copytree(p, new / p.name)
        elif p.exists():
            shutil.copy2(p, new / p.name)
    if to.exists():
        shutil.rmtree(to)
    new.rename(to)


def step_back(program, settings, away):
    """An earlier version put in, with the settings saved then. The program here is moved away first: no board of it can
    start and write over them meanwhile."""
    if PLUGIN.exists():
        shutil.move(str(PLUGIN), str(away))
    stop()
    for p in settings.iterdir():
        here, new = HOME / p.name, HOME / (p.name + ".new")
        try:
            if p.is_dir():
                shutil.rmtree(new, ignore_errors=True)
                shutil.copytree(p, new)
                shutil.rmtree(here, ignore_errors=True)
            else:
                shutil.copy2(p, new)
            os.replace(new, here)
        except OSError as e:  # the program is put in all the same: without it there is no flow at all
            print(f"not given back: {here}: {e}", flush=True)
    return _install(program)


def put_in(again=False, pressed=False):
    """The version this computer should have (update.choose) put in, if it is not here; again: also this same version,
    over files changed here. A line saying what happened."""
    found = update.check(pressed)
    if not found or not (found["go"] or again and found["version"] == update.installed()):
        update.state(began=0)
        return "nothing newer" if found else "no place answers"
    version, url, mark = found["version"], found["url"], found["mark"]
    was, before, now = update.installed(), HOME / "before", HOME / "before.now"
    with_settings = found["settings"] and before.is_dir() and update.state().get("before") == was
    update.state(began=time.time())  # also when not asked by the board: one started on the way would begin a second one
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) if sys.version_info >= (3, 10) else tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        try:
            data = update.get(url, 200_000_000)
        except (OSError, ValueError) as e:
            update.state(began=0)
            return f"the package did not come: {e}"
        if hashlib.sha256(data).hexdigest() != mark:
            update.state(began=0)
            return "the package does not match its fingerprint: not used"
        try:
            save(now)
        except OSError as e:
            update.state(began=0)
            feedback.note("install", f"update {was} → {version} not begun, the settings could not be saved first: {e}")
            return f"not begun, the settings could not be saved first: {e}"
        (tmp / "flow.zip").write_bytes(data)
        zipfile.ZipFile(tmp / "flow.zip").extractall(tmp)
        new = tmp / "flow" / "plugin"
        shutil.rmtree(HOME / "plugin.old", ignore_errors=True)  # there again afterwards: the program was replaced
        why = step_back(new, before, tmp / "was") if with_settings else _install(new)
        if not why:
            if version != was and (with_settings or not found["back"]):  # what was replaced: kept, the last time only
                shutil.rmtree(before, ignore_errors=True)
                now.rename(before)
                update.state(before="" if found["back"] else version)
            shutil.rmtree(now, ignore_errors=True)
            update.state(began=0, failed="", back="", done={"version": version, "from": was, "at": time.time(), "back": found["back"], "settings": with_settings})
            return f"{'taken back' if found['back'] else 'updated'}: {was} → {version}" + (", with the settings from before" if with_settings else "")
        update.state(failed=version)
        wrong, end = why, "was not replaced"
        if not with_settings and (HOME / "plugin.old").exists():
            shutil.move(str(HOME / "plugin.old"), str(tmp / "was"))
        if (tmp / "was").exists():
            why = step_back(tmp / "was", now, tmp / "wrong")
            end = f"put back, and its board does not answer\n{why}" if why else "put back"
        shutil.rmtree(now, ignore_errors=True)
        said = f"{version} did not work: {was} {end}"
        feedback.note("install", f"update {was} → {said}\n{wrong}")
        update.state(began=0)
        return said


if __name__ == "__main__":
    if sys.argv[1:] in (["update"], ["again"]):
        print(time.strftime("%Y-%m-%d %H:%M:%S"), put_in(sys.argv[1] == "again"), flush=True)
    else:
        keep()
