"""The keeper: the small program that starts with the computer, starts the board and keeps it running. Part of module
install. What replaces or takes away the board cannot be done by the board itself: the board leaves a note
(flowhome.ask) and the keeper does it. So the board never runs the install, and the install can change without it.

  python3 keeper.py           keep the board running; do what its notes ask
  python3 keeper.py update    put in a newer version, if there is one (the keeper starts this apart, since it is restarted on the way)
  python3 keeper.py again     the same, and this version once more when nothing is newer

A package that does not match its fingerprint is not used; nothing begins while the program before the one here cannot be deleted. His settings are saved first (HOME/before: those from
before the version that is here now, kept when that one works). The new version's own install.py puts it in; if its board does not answer afterwards, the version before is put
back with those settings, and this one is not tried again by itself.
"""
import hashlib
import os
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
import boardrun  # noqa: E402
import feedback  # noqa: E402
import flowhome  # noqa: E402
import printer  # noqa: E402
import store  # noqa: E402
import update  # noqa: E402
from flowhome import HOME, PLUGIN  # noqa: E402

DO = {"update": (["scripts/keeper.py", "update"], HOME / "update.log"), "again": (["scripts/keeper.py", "again"], HOME / "update.log"),  # what the board may ask
         **{w: (["install.py", *w.split()], Path(tempfile.gettempdir()) / "flow-uninstall.log") for w in ("remove", "remove all")}}


def apart(args, log):
    """Run one of flow's own programs apart from the keeper, so it lives on when the keeper is stopped."""
    with open(log, "a", encoding="utf-8") as out:
        subprocess.Popen([sys.executable, str(PLUGIN / args[0])] + args[1:], cwd=Path.home(), stdin=subprocess.DEVNULL, stdout=out, stderr=out,
                         **({"creationflags": subprocess.CREATE_NO_WINDOW} if os.name == "nt" else {"start_new_session": True}))


def keep():
    """While he is signed in: the board running, started again when it ended (slower and slower when it ends at once)."""
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))
    flowhome.asked()  # a note from before this start is not done any more
    boardrun.stop()            # a board whose keeper was ended by force
    board, began, wait, look = None, 0.0, 1, time.time() + 60  # look: when to see whether PDFs can be made here; not while the board is starting
    try:
        while True:
            if board is None or board.poll() is not None:
                if board is not None:
                    wait = 1 if time.time() - began > 60 else min(wait * 2, 30)
                    print(f"the board ended ({board.returncode}): started again in {wait} s", flush=True)
                    time.sleep(wait)
                board, began = subprocess.Popen([sys.executable, str(boardrun.BOARD)], stdin=subprocess.DEVNULL), time.time()
            update.taken()
            what = flowhome.asked()
            if what in DO:
                apart(*DO[what])
            if time.time() > look:
                look = time.time() + 6 * 3600
                if not printer.browser():  # a computer that got this version by an update, or where it did not come at the install
                    apart(["scripts/printer.py"], HOME / "update.log")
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


def _tell(program, what):
    """One of install.py's own steps, done by this program. "" when done, else what it said."""
    r = subprocess.run([sys.executable, str(program / "install.py"), what], capture_output=True, text=True, encoding="utf-8", errors="replace", cwd=HOME)
    return (r.stdout + r.stderr)[-300:] or "failed" if r.returncode else ""


def _back_to(folder, away):
    """An earlier version put in; away: where the program that was here is now. It takes what it has in the other AIs out
    first, and puts it in again when it is still the one here afterwards."""
    stays = _tell(away, "give-way")
    if stays:  # one of before 3.30 does not know how, a broken one cannot: the earlier version goes in all the same
        print(f"what it has in the other AIs stays: {stays}", flush=True)
    why = _install(folder)
    if why and away == PLUGIN and not flowhome.OLD.exists():  # it was not replaced (OLD: the program was)
        lost = _tell(PLUGIN, "stay")
        why += f"\nflow's skills and reminders could not be put back into the other AIs: {lost}" if lost else "\nflow's skills and reminders are back in the other AIs"
    return why


def _kept():
    """What is kept aside before a new version, and all that is ever given back from there: an older flow kept more."""
    return [*(HOME / n for n, back in flowhome.SINGLE.items() if back != flowhome.NEVER), *(p for p, (kept, _) in flowhome.HIS.items() if kept)]


def _rename(folder, to):
    """A folder of flow's under another name, also when Windows refuses it for a moment."""
    store.patient(lambda: os.replace(folder, to), 10)


def _move(folder, to):
    """The same to a place that may be on another disk."""
    try:
        _rename(folder, to)
    except OSError:
        shutil.move(str(folder), str(to))


def save(to):
    """His settings as they are now, into a folder that is whole or not there: his choices, his keys, the projects and
    what else flowhome.HIS says to keep; not what is NEVER given back."""
    new = to.with_name(to.name + ".new")
    shutil.rmtree(new, ignore_errors=True)
    new.mkdir(mode=0o700)
    for p in _kept():
        if p.is_dir():
            shutil.copytree(p, new / p.name)
        elif p.exists():
            shutil.copy2(p, new / p.name)
    if to.exists():
        shutil.rmtree(to)
    _rename(new, to)


def _give_back(p):
    """One saved thing in the place of what is there now, which stays until the saved one is whole beside it."""
    here, new, was = (HOME / (p.name + end) for end in ("", ".new", ".was"))
    for old in (new, was):
        shutil.rmtree(old, ignore_errors=True)
    (shutil.copytree if p.is_dir() else shutil.copy2)(p, new)
    if here.is_dir():
        _rename(here, was)
    try:
        _rename(new, here)
    except OSError:
        if was.exists():
            _rename(was, here)
        raise
    shutil.rmtree(was, ignore_errors=True)


def _paying():
    s = store.load(HOME / "settings.json", {}, lost_ok=True)
    return isinstance(s, dict) and s.get(flowhome.PAST) is True


def step_back(program, settings, away, older=False):
    """An earlier version put in, with the settings saved then: ("" or why it does not run, where the saved ones are kept when not
    all could be given back, else ""). older: saved before a version he has used since, so what is only for UNDONE holds as it is
    now. The program here is moved away first: no board of it can start and write over them meanwhile."""
    if PLUGIN.exists():
        _move(PLUGIN, away)
    boardrun.stop()
    paying = _paying()
    back, kept = {p.name for p in _kept() if not (older and flowhome.SINGLE.get(p.name) == flowhome.UNDONE)}, ""
    for p in (p for p in settings.iterdir() if p.name in back):
        try:
            _give_back(p)
        except (OSError, shutil.Error) as e:  # the program is put in all the same: without it there is no flow at all
            print(f"not given back: {p.name}: {e}", flush=True)
            kept = True
    if _paying() and not paying:  # off now: what he had once switched on does not come back with an older version
        store.change(HOME / "settings.json", lambda s: {**s, flowhome.PAST: False}, {}, lost_ok=True)
    if kept:  # the only good copy
        kept = flowhome.aside(settings)
    return _back_to(program, away), kept


def put_in(again=False, pressed=False):
    with update.going_in():
        return _put_in(again, pressed)


def _put_in(again, pressed):
    """The version this computer should have (update.choose) put in, if it is not here; again: also this same version,
    over files changed here. A line saying what happened."""
    found = update.check(pressed, again)
    if not found or not (found["go"] or again and found["version"] == update.installed()):
        return "nothing newer" if found else "no place answers"
    version, urls, mark = found["version"], found["urls"], found["mark"]
    was, before, now = update.installed(), flowhome.BEFORE, flowhome.NOW
    with_settings = found["settings"] and update.settings_kept(was)
    shutil.rmtree(flowhome.OLD, ignore_errors=True)  # there again afterwards: the program was replaced. So it must be gone before anything begins
    kept = os.path.lexists(flowhome.OLD)
    update.state(held=kept)
    if kept:
        feedback.note("install", f"update {was} → {version} not begun, the program before could not be deleted")
        return f"not begun, it could not be deleted: {flowhome.OLD}"
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) if sys.version_info >= (3, 10) else tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        try:
            data = update.package(urls)
        except (OSError, ValueError) as e:
            return f"the package did not come: {e}"
        if hashlib.sha256(data).hexdigest() != mark:
            return "the package does not match its fingerprint: not used"
        if now.exists():  # an update was broken off (the power went): these are from before it, and what is here now may be what it left
            flowhome.aside(now)
        try:
            save(now)
        except OSError as e:
            feedback.note("install", f"update {was} → {version} not begun, the settings could not be saved first: {e}")
            return f"not begun, the settings could not be saved first: {e}"
        (tmp / "flow.zip").write_bytes(data)
        zipfile.ZipFile(tmp / "flow.zip").extractall(tmp)
        new = tmp / "flow" / "plugin"
        kept = ""
        if with_settings:
            why, kept = step_back(new, before, tmp / "was", older=True)
        else:
            why = _back_to(new, PLUGIN) if found["back"] else _install(new)
        if not why:
            if version != was and (with_settings or not found["back"]):  # what was replaced: kept, the last time only
                shutil.rmtree(before, ignore_errors=True)
                _rename(now, before)
                update.state(before="" if found["back"] else version)
            shutil.rmtree(now, ignore_errors=True)
            update.state(failed="", back="", dev_version=version if found["dev"] else "", done={"version": version, "from": was, "at": time.time(), "back": found["back"], "settings": with_settings})
            return f"{'taken back' if found['back'] else 'updated'}: {was} → {version}" + (", with the settings from before" if with_settings else "") + (f"; not all of them, they are in {kept}" if kept else "")
        update.state(failed=version)
        wrong, end = why, "was not replaced"
        if not with_settings and (flowhome.OLD).exists():
            _move(flowhome.OLD, tmp / "was")
        if (tmp / "was").exists():
            why, kept = step_back(tmp / "was", now, tmp / "wrong")
            end = f"put back, and its board does not answer\n{why}" if why else "put back"
        shutil.rmtree(now, ignore_errors=True)
        said = f"{version} did not work: {was} {end}" + (f"; not all his settings were given back, they are in {kept}" if kept else "")
        feedback.note("install", f"update {was} → {said}\n{wrong}")
        return said


if __name__ == "__main__":
    if sys.argv[1:] in (["update"], ["again"]):
        print(time.strftime("%Y-%m-%d %H:%M:%S"), put_in(sys.argv[1] == "again"), flush=True)
    else:
        keep()
