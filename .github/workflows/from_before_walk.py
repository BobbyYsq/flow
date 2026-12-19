"""From the flow people had before the keeper (3.26.0-beta.7) to this one, and back when this one does not start (run by
install.yml): from_before_walk.py pack | walk <the folder served> <the folder with this version's package>
[which one before]"""
import hashlib
import shutil
import sys
import urllib.request
from pathlib import Path

PACK, WHOLE = Path(sys.argv[2]), Path(sys.argv[3])
BEFORE = sys.argv[4] if len(sys.argv) > 4 else "3.26.0-beta.7"
if sys.argv[1] == "pack":
    with urllib.request.urlopen(f"https://github.com/BobbyYsq/flow/releases/download/v{BEFORE}/flow.zip", timeout=120) as r:
        data = r.read()
    (PACK / "flow.zip").write_bytes(data)
    (PACK / "latest").write_text(f"{BEFORE}\n{hashlib.sha256(data).hexdigest()}\n")
    sys.exit(0)
sys.argv[1] = sys.argv[2]
from update_walk import HOME, api, ok, press, publish, running  # noqa: E402

try:
    ok("the flow from before runs, without a keeper", api()["version"] == BEFORE and not running("keeper.py"), (api(), running("keeper.py")))
    shutil.copy(WHOLE / "flow.zip", PACK / "flow.zip")
    publish("99.1.0", broken=True)
    now = press()
    ok("this one does not start: the one from before is back, its keeper gone", now["version"] == BEFORE and now["failed"] == "99.1.0" and not running("keeper.py"),
       (now, running("keeper.py")))
    shutil.copy(WHOLE / "flow.zip", PACK / "flow.zip")
    publish("99.1.1")
    now = press()
    ok("updated from the one before, kept by a keeper", now["version"] == "99.1.1" and len(running("keeper.py")) == 1 and len(running("server.py", "keeper.py")) == 1,
       (now, running("keeper.py"), running("server.py")))
finally:
    print((HOME / "update.log").read_text(encoding="utf-8") if (HOME / "update.log").exists() else "no update.log")
import update_walk  # noqa: E402
sys.exit(bool(update_walk.bad))
