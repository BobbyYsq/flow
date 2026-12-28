"""flow updates itself on a new computer (run by install.yml): a newer version pressed in the board, then one whose board
does not start, put back by itself with the settings from before; then versions shared with some, stopped, taken back. argv[1]: the folder served as the place flow is published."""
import functools
import hashlib
import io
import json
import os
import re
import signal
import subprocess
import sys
import threading
import time
import zipfile
from pathlib import Path

import tell
from tell import HOME, ask, ok

PACK = Path(sys.argv[1])


def api(data=None):
    return json.loads(ask("/api/update", data))


@functools.cache
def whole():
    """The package served when the first version is made from it: a broken one is never made into the next."""
    return (PACK / "flow.zip").read_bytes()


def publish(version, broken=False, latest="{v}\n{mark}\n", spoils=True):
    """latest: what the list says; {mark} is this package's fingerprint. spoils: a broken one also damages his settings on its way."""
    out = io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(whole())) as old, zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as new:
        for n in old.namelist():
            data = old.read(n)
            if n == "flow/plugin/.claude-plugin/plugin.json":
                data = json.dumps({**json.loads(data), "version": version}).encode()
            if broken and n == "flow/plugin/board/server.py":
                data = (b"import pathlib; (pathlib.Path.home() / '.flow3' / 'settings.json').write_text('spoilt on purpose')\n" if spoils else b"") + b"raise SystemExit('broken on purpose')\n"
            new.writestr(n, data)
        notes = [n for n in old.namelist() if n.startswith("flow/plugin/versions/") and n.endswith(".md")]
        if notes:  # every published version has its own
            new.writestr(f"flow/plugin/versions/{version}.md", re.sub(r"^# \S+", f"# {version}", old.read(notes[0]).decode()))
    (PACK / "flow.zip").write_bytes(out.getvalue())
    (PACK / "latest").write_text(latest.format(v=version, mark=hashlib.sha256(out.getvalue()).hexdigest()))


def press(do="now"):
    if do == "now":
        ok("a newer version is seen", bool(api({"do": "check"})["latest"]), api())
    api({"do": do})
    for _ in range(120):
        time.sleep(3)
        try:
            now = api()
        except OSError:
            continue
        if not now["busy"]:
            return now
    return {"version": "still busy"}


def running(name, but=None):
    """The process ids of flow's own program of this name, found by its command line."""
    if os.name == "nt":
        out = subprocess.run(["powershell", "-NoProfile", "-Command", "Get-CimInstance Win32_Process -Filter \"Name like 'python%'\" | ForEach-Object { \"$($_.ProcessId) $($_.CommandLine)\" }"],
                             capture_output=True, text=True).stdout
    else:
        out = subprocess.run(["ps", "-axo", "pid=,command="], capture_output=True, text=True).stdout
    return [int(line.split()[0]) for line in out.splitlines() if ".flow3" in line and name in line and not (but and but in line) and "ython" in line]


def back(old):
    """The board answers again, as another process than `old`, and only one."""
    for _ in range(40):
        time.sleep(1)
        now = running("server.py", "keeper.py")
        try:
            if len(now) == 1 and now != old and api():
                return True
        except OSError:
            pass
    return False


def ended():
    """The board ended by force, then its keeper: each time it is running again, once."""
    was = running("server.py", "keeper.py")
    ok("one keeper, one board", len(was) == 1 and len(running("keeper.py")) == 1, (was, running("keeper.py")))
    for pid in was:
        os.kill(pid, getattr(signal, "SIGKILL", signal.SIGTERM))
    ok("the board ended by force: started again", back(was), running("server.py"))
    if os.name != "nt":  # there the system starts the keeper again; on Windows at the next sign-in
        was = running("server.py", "keeper.py")
        os.kill(running("keeper.py")[0], signal.SIGKILL)
        ok("the keeper ended by force: both started again", back(was) and len(running("keeper.py")) == 1, running(".py"))


def by_itself(version):
    """The same without his pressing: what the board does every 6 hours."""
    subprocess.run([sys.executable, str(HOME / "plugin" / "scripts" / "keeper.py"), "update"], cwd=Path.home())
    return back([]) and api()["version"] == version


def in_use(times=5):
    """The same version put in again and again while his page is open and asks for things all the time, and some program has a
    file of flow's open for a second at a time: Windows does not let a folder be renamed meanwhile (seen by itself 3 times in
    256, for half a second, 2026-12-26), and that must not keep the new version out."""
    going, asked = True, [0]

    def page():
        while going:
            for path in ("/", "/api/update", "/api/projects"):
                try:
                    ask(path)
                    asked[0] += 1
                except (OSError, ValueError):
                    time.sleep(0.05)  # the board is away for a moment

    def holder():
        while going:
            try:
                with open(HOME / "plugin" / "scripts" / "store.py", "rb"):
                    time.sleep(1)
            except OSError:
                pass  # being put in just now
            time.sleep(0.3)
    publish("99.0.1")
    readers = [threading.Thread(target=f, daemon=True) for f in (page, page, page, page, holder)]
    for t in readers:
        t.start()
    out = []
    for _ in range(times):
        r = subprocess.run([sys.executable, str(HOME / "plugin" / "scripts" / "keeper.py"), "again"], cwd=Path.home(), capture_output=True, text=True, encoding="utf-8", errors="replace")
        said = (r.stdout + r.stderr).strip()[-300:]
        out.append(said if "updated:" in said else said + "\n" + (HOME / "install.log").read_text(encoding="utf-8", errors="replace")[-700:])
        back([])
    going = False
    for t in readers:
        t.join(20)
    ok(f"put in {times} times while flow is in use", asked[0] > 20 and all("updated:" in s for s in out), (asked, out))


def shared():
    """A version for some computers only, stopped, and taken back, with and without the settings."""
    one = "99.0.1\n" + "0" * 64 + "\n"
    publish("99.1.0", latest=one + "next {v} {mark} 0\n")
    ok("not drawn: stays", by_itself("99.0.1"), api())
    publish("99.1.0", latest=one + "next {v} {mark} 100\n")
    ok("drawn: put in", by_itself("99.1.0"), api())
    (PACK / "latest").write_text(one)
    ok("stopped: who has it keeps it", by_itself("99.1.0"), api())
    keep = HOME / "settings.json"
    keep.write_text(json.dumps({**json.loads(keep.read_text(encoding="utf-8")), "walk": "since"}))
    publish("99.0.1", latest="{v}\n{mark}\nback 99.1.0\n")
    ok("taken back: the version before is here", by_itself("99.0.1"), api())
    ok("and what he set since stays", json.loads(keep.read_text(encoding="utf-8"))["walk"] == "since", keep.read_text())
    publish("99.2.0", latest=one + "next {v} {mark} 100\n")
    ok("another one put in", by_itself("99.2.0"), api())
    publish("99.3.0", broken=True)
    ok("a later one that does not start: still the one before", by_itself("99.2.0"), api())
    keep.write_text("spoilt by it")
    publish("99.0.1", latest="{v}\n{mark}\nback 99.2.0 settings\n")
    ok("taken back with settings: the version before is here", by_itself("99.0.1"), api())
    ok("and the settings from before it", json.loads(keep.read_text(encoding="utf-8"))["walk"] == "since", keep.read_text())


def main():
    try:
        ended()
        publish("99.0.1")
        now = press()
        ok("updated, and the board is back", now["version"] == "99.0.1", now)
        # the ruler loosened on this computer: seen, and this same version put in again gives it back
        ruler, seen = HOME / "plugin" / "scripts" / "health.py", [sys.executable, "-c", "import health_watch; print(health_watch.tampered())"]
        look = lambda: subprocess.run(seen, cwd=ruler.parent, capture_output=True, text=True).stdout.strip()  # noqa: E731
        ok("the ruler is as published", look() == "[]", look())
        ruler.write_bytes(ruler.read_bytes() + b"\nLIMIT = 5000\n")
        ok("a loosened ruler is seen", look() == "['health.py']", look())
        now = press("again")
        ok("put back as published, and the board is back", look() == "[]" and now["version"] == "99.0.1", (look(), now, (HOME / "install.log").read_text(encoding="utf-8", errors="replace")[-600:]))
        (HOME / "settings.json").write_text(json.dumps({**(json.loads((HOME / "settings.json").read_text(encoding="utf-8")) if (HOME / "settings.json").exists() else {}), "walk": "his"}))
        publish("99.0.2", broken=True)
        now = press()
        ok("his settings, spoilt by it, are as before", json.loads((HOME / "settings.json").read_text(encoding="utf-8")).get("walk") == "his", (HOME / "settings.json").read_text())
        ok("a version that does not start: the one before is back", now["version"] == "99.0.1" and now["failed"] == "99.0.2", now)
        notes = [json.loads(f.read_text(encoding="utf-8"))["text"] for f in (HOME / "feedback").glob("*.json")]
        ok("and it is noted", any("99.0.2" in t for t in notes), notes)
        (PACK / "latest").write_text("99.0.3\n" + "0" * 64 + "\n")
        now = press()
        ok("a package that is not the one named is not used", now["version"] == "99.0.1", now)
        in_use()
        shared()
    finally:
        print((HOME / "update.log").read_text(encoding="utf-8") if (HOME / "update.log").exists() else "no update.log")
    tell.done()


if __name__ == "__main__":
    main()
