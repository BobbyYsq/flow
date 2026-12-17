"""flow updates itself on a new computer (run by install.yml): a newer version pressed in the board, then one whose board
does not start, put back by itself. argv[1]: the folder served as the place flow is published."""
import hashlib
import io
import json
import subprocess
import sys
import time
import urllib.request
import zipfile
from pathlib import Path

HOME, PACK = Path.home() / ".flow3", Path(sys.argv[1])
bad = 0


def ok(what, good, more=""):
    global bad
    bad += not good
    print("PASS" if good else "FAIL", what, "" if good else str(more)[:900], flush=True)


def api(data=None):
    req = urllib.request.Request("http://127.0.0.1:8871/api/update", data=json.dumps(data).encode() if data else None,
                                 headers={"Cookie": "flow3=" + (HOME / "token").read_text().strip(), "X-Flow-Board": "1", "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read())


def publish(version, broken=False):
    out = io.BytesIO()
    with zipfile.ZipFile(PACK / "flow.zip") as old, zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as new:
        for n in old.namelist():
            data = old.read(n)
            if n == "flow/plugin/.claude-plugin/plugin.json":
                data = json.dumps({**json.loads(data), "version": version}).encode()
            if broken and n == "flow/plugin/board/server.py":
                data = b"PORT = 8871\nif __name__ == '__main__':\n    raise SystemExit('broken on purpose')\n"
            new.writestr(n, data)
    (PACK / "flow.zip").write_bytes(out.getvalue())
    (PACK / "latest").write_text(f"{version}\n{hashlib.sha256(out.getvalue()).hexdigest()}\n")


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


try:
    publish("99.0.1")
    now = press()
    ok("updated, and the board is back", now["version"] == "99.0.1", now)
    # the ruler loosened on this computer: seen, and this same version put in again gives it back
    ruler, seen = HOME / "plugin" / "scripts" / "health.py", [sys.executable, "-c", "import health_watch; print(health_watch.tampered())"]
    look = lambda: subprocess.run(seen, cwd=ruler.parent, capture_output=True, text=True).stdout.strip()  # noqa: E731
    ok("the ruler is as published", look() == "[]", look())
    ruler.write_bytes(ruler.read_bytes().replace(b"LIMIT = 500 ", b"LIMIT = 5000 "))
    ok("a loosened ruler is seen", look() == "['health.py']", look())
    now = press("again")
    ok("put back as published, and the board is back", look() == "[]" and now["version"] == "99.0.1", (look(), now))
    publish("99.0.2", broken=True)
    now = press()
    ok("a version that does not start: the one before is back", now["version"] == "99.0.1" and now["failed"] == "99.0.2", now)
    notes = [json.loads(f.read_text(encoding="utf-8"))["text"] for f in (HOME / "feedback").glob("*.json")]
    ok("and it is noted", any("99.0.2" in t for t in notes), notes)
    (PACK / "latest").write_text("99.0.3\n" + "0" * 64 + "\n")
    now = press()
    ok("a package that is not the one named is not used", now["version"] == "99.0.1", now)
finally:
    print((HOME / "update.log").read_text(encoding="utf-8") if (HOME / "update.log").exists() else "no update.log")
sys.exit(bool(bad))
