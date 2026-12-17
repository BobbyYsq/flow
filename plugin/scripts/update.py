"""flow keeps itself up to date: once a day it asks where flow is published whether there is a newer version, and puts it
in when no AI is working. Module update.

The same two things the one-line install reads: `latest` (the version and its package's fingerprint) and the package.
A package that does not match its fingerprint is not used. The new version's own install.py puts it in; if its board
does not answer afterwards, the version before is put back and this one is not tried again by itself. Never to an older
version, and never over a flow put in from a folder of someone changing flow (that folder is newer than any release).

  python3 update.py       check now, and put in what is newer (what the board starts; apart from it, since it restarts it)
  python3 update.py again the same, and this version once more when nothing is newer
"""
import hashlib
import json
import os
import re
import shutil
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
from flowhome import HOME, PLUGIN  # noqa: E402

STATE, DAY = HOME / "update.json", 86400
GITHUB = "https://github.com/BobbyYsq/flow"
PLACES = {"github": ("https://raw.githubusercontent.com/BobbyYsq/flow/main/latest", GITHUB + "/releases/download/v{v}/flow.zip")}


def _state(**change):
    try:
        s = json.loads(STATE.read_text(encoding="utf-8"))
        s = s if isinstance(s, dict) else {}
    except (OSError, ValueError):
        s = {}
    if change:
        s.update(change)
        HOME.mkdir(parents=True, exist_ok=True)
        tmp = STATE.with_name(f".update.{os.getpid()}.tmp")
        tmp.write_text(json.dumps(s), encoding="utf-8")
        os.replace(tmp, STATE)
    return s


def order(version):
    """A version as something to compare: 3.24.0-beta.2 comes before 3.24.0. None: not a version."""
    m = re.fullmatch(r"(\d+)\.(\d+)\.(\d+)(?:-beta\.(\d+))?", version or "")
    return (int(m[1]), int(m[2]), int(m[3]), m[4] is None, int(m[4] or 0)) if m else None


def installed():
    try:
        return json.loads((PLUGIN / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))["version"]
    except (OSError, ValueError, KeyError):
        return ""


def installed_from(folder):
    """install.py says where it was put in from: a folder with Git in it is someone changing flow. A place named for the
    install (FLOW_SOURCE) is asked for updates too."""
    _state(folder=(Path(folder).parent / ".git").exists(), **({"source": os.environ["FLOW_SOURCE"]} if os.environ.get("FLOW_SOURCE") else {}))


def _get(url, size):
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "flow"}), timeout=60) as r:
        return r.read(size)


def check():
    """Ask what is published now: (version, where its package is, its fingerprint), or None when no place answers."""
    for place in (os.environ.get("FLOW_SOURCE") or _state().get("source") or "github").split():
        latest, package = PLACES.get(place) or (place + "/latest", place + "/flow.zip")
        try:
            version, mark = _get(latest, 1000).decode().split()[:2]
        except (OSError, ValueError):
            continue
        if order(version):
            _state(latest=version, checked=time.time())
            return version, package.format(v=version), mark
    return None


def newer(version):
    return bool(order(version) and order(installed()) and order(version) > order(installed()))


def about():
    """What his settings show."""
    s = _state()
    return {"version": installed(), "latest": s["latest"] if newer(s.get("latest")) else "", "checked": s.get("checked"),
            "auto": s.get("auto", True), "folder": bool(s.get("folder")), "done": s.get("done"), "failed": s.get("failed") or "",
            "busy": time.time() - (s.get("began") or 0) < 900, "page": GITHUB + "/releases"}


def _answers():
    sys.path.insert(0, str(PLUGIN / "board"))
    port = os.environ.get("FLOW3_PORT", "8871")
    for _ in range(40):
        time.sleep(1)
        try:
            urllib.request.urlopen(f"http://127.0.0.1:{port}/icon-180.png", timeout=3).close()
            return True
        except urllib.error.HTTPError:
            return True  # it answers: only the token is missing
        except OSError:
            pass
    return False


def _install(folder):
    r = subprocess.run([sys.executable, str(folder / "install.py")], capture_output=True, text=True, encoding="utf-8", errors="replace", cwd=HOME)
    (HOME / "install.log").write_text(r.stdout + r.stderr, encoding="utf-8")
    return "" if r.returncode == 0 and _answers() else (r.stdout + r.stderr)[-1200:] + "\nthe board did not answer"


def put_in(again=False):
    """The newest version put in, if it is newer than this one; again: also this same version, over files changed here.
    A line saying what happened."""
    found = check()
    if not found or not (newer(found[0]) or again and found[0] == installed()):
        _state(began=0)
        return "nothing newer" if found else "no place answers"
    version, url, mark = found
    was = installed()
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) if sys.version_info >= (3, 10) else tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        try:
            data = _get(url, 200_000_000)
        except (OSError, ValueError) as e:
            _state(began=0)
            return f"the package did not come: {e}"
        if hashlib.sha256(data).hexdigest() != mark:
            _state(began=0)
            return "the package does not match its fingerprint: not used"
        (tmp / "flow.zip").write_bytes(data)
        zipfile.ZipFile(tmp / "flow.zip").extractall(tmp)
        why = _install(tmp / "flow" / "plugin")
        if not why:
            _state(began=0, failed="", done={"version": version, "from": was, "at": time.time()})
            return f"updated: {was} → {version}"
        feedback.note("install", f"update {was} → {version} did not work, {was} put back\n{why}")
        if (HOME / "plugin.old").exists() and installed() != was:
            shutil.move(str(HOME / "plugin.old"), str(tmp / "plugin"))
            why = _install(tmp / "plugin")
        _state(began=0, failed=version)
        return f"{version} did not work: {was} put back" + (", and its board does not answer" if why else "")


def start(again=False):
    """Put it in apart from the board, which is restarted on the way."""
    if about()["busy"]:
        return
    _state(began=time.time())
    apart([str(Path(__file__).resolve())] + (["again"] if again else []), HOME / "update.log")


def apart(args, log):
    """Run one of flow's own programs apart from the board, so it lives on when the board is stopped."""
    exe = Path(sys.executable)
    exe = exe.with_name("python.exe") if exe.name.lower() == "pythonw.exe" else exe  # with no window of its own, its children get none either
    with open(log, "a", encoding="utf-8") as out:
        subprocess.Popen([str(exe)] + args, cwd=Path.home(), stdin=subprocess.DEVNULL, stdout=out, stderr=out,
                         **({"creationflags": subprocess.CREATE_NO_WINDOW} if os.name == "nt" else {"start_new_session": True}))


def watch(quiet):
    """While the board runs. quiet(): no AI is working in any project now."""
    while True:
        try:
            s = about()
            if not s["folder"] and s["auto"]:
                if time.time() - (s["checked"] or 0) > DAY:
                    check()
                    s = about()
                if s["latest"] and s["latest"] != s["failed"] and quiet():
                    start()
        except OSError:
            pass  # a full disk, no network: the next round
        time.sleep(600)


def act(do, on=None):
    """One thing he pressed in the settings: check now, put it in now, put it in again (health page:
    the ruler was changed here), the switch."""
    if do == "auto":
        _state(auto=on is True)
    elif do == "check":
        return {**about(), "answered": bool(check()), **about()}
    elif do in ("now", "again") and not about()["folder"]:
        start(do == "again")
    return about()


if __name__ == "__main__":
    print(time.strftime("%Y-%m-%d %H:%M:%S"), put_in(sys.argv[1:] == ["again"]), flush=True)
