"""From an earlier flow to this one, and back when this one does not start; what he set in the earlier one is read by this one
(run by install.yml): from_before_walk.py pack | walk <the folder served> <the folder with this version's package>
[which one before; without it: the one everyone gets now, asked where flow is published]"""
import hashlib
import json
import shutil
import subprocess
import sys
import urllib.request
from pathlib import Path

PACK, WHOLE = Path(sys.argv[2]), Path(sys.argv[3])
if len(sys.argv) > 4:
    BEFORE = sys.argv[4]
else:
    with urllib.request.urlopen("https://raw.githubusercontent.com/BobbyYsq/flow/main/latest", timeout=60) as r:
        BEFORE = r.read().decode().split()[0]
KEEPS = not BEFORE.startswith("3.26.0-beta.")  # that one had no keeper yet
if sys.argv[1] == "pack":
    with urllib.request.urlopen(f"https://github.com/BobbyYsq/flow/releases/download/v{BEFORE}/flow.zip", timeout=120) as r:
        data = r.read()
    (PACK / "flow.zip").write_bytes(data)
    (PACK / "latest").write_text(f"{BEFORE}\n{hashlib.sha256(data).hexdigest()}\n")
    sys.exit(0)
sys.argv[1] = sys.argv[2]
import tell  # noqa: E402
from update_walk import HOME, api, ok, press, publish, running  # noqa: E402

HIS = {"id": "before", "name": "before", "vendor": "deepseek", "format": "anthropic", "key": "key.one.before", "daily_tokens": 4321}


def flows(code):
    """Run in the flow that is installed now, with its own modules: what it says."""
    r = subprocess.run([sys.executable, "-c", code], cwd=HOME / "plugin" / "scripts", capture_output=True, text=True, encoding="utf-8")
    return r.stdout.strip() or r.stderr[-600:]


def his():
    """What he set, as the flow that is installed now reads it."""
    return flows("import ais,language,store;print(sorted((e['id'],e['key'],e['daily_tokens']) for e in ais.paid_of(store.load(ais.KEYS))),language.language())"), [
        p["name"] for p in json.loads(tell.ask("/api/home"))["projects"]]


try:
    ok(f"the flow from before runs ({BEFORE})", api()["version"] == BEFORE and len(running("keeper.py")) == KEEPS, (api(), running("keeper.py")))
    if KEEPS:
        flows(f"import ais_keys,language;ais_keys.save_entry({HIS!r});language.set_language('English')")
        tell.ask("/api/add", {"name": "before", "path": ""})
        set_there = his()
        ok("he set a key, a limit, a language and a project there", set_there == ("[('before', 'key.one.before', 4321)] English", ["before"]), set_there)
    shutil.copy(WHOLE / "flow.zip", PACK / "flow.zip")
    publish("99.1.0", broken=True)
    now = press()
    ok("this one does not start: the one from before is back, as it was", now["version"] == BEFORE and now["failed"] == "99.1.0" and len(running("keeper.py")) == KEEPS,
       (now, running("keeper.py")))
    shutil.copy(WHOLE / "flow.zip", PACK / "flow.zip")
    publish("99.1.1")
    now = press()
    ok("updated from the one before, kept by a keeper", now["version"] == "99.1.1" and len(running("keeper.py")) == 1 and len(running("server.py", "keeper.py")) == 1,
       (now, running("keeper.py"), running("server.py")))
    if KEEPS:
        ok("this one reads all he set in the one before", his() == set_there, his())
finally:
    print((HOME / "update.log").read_text(encoding="utf-8") if (HOME / "update.log").exists() else "no update.log")
tell.done()
