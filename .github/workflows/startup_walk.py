"""Windows that does not let flow write what opens it at sign-in (run by install.yml, outside flow's own Python, on the
flow from before, 3.26.0-beta.1): an update goes through all the same, the board says it, and flow comes off whole.
startup_walk.py <the folder served> <the folder with this version's package>"""
import getpass
import shutil
import subprocess
import sys
import time
from pathlib import Path

import update_walk
from update_walk import HOME, PACK, api, ok, press, publish, running
from uninstall_walk import board, stopped, until

FILE = Path.home() / "AppData/Roaming/Microsoft/Windows/Start Menu/Programs/Startup/flow3-board.cmd"


def one():
    return len(running("keeper.py")) == 1 and len(running("server.py", "keeper.py")) == 1


ok("the flow from before runs", api()["version"] == "3.26.0-beta.1", api())
old = b"rem an older file\r\n" + FILE.read_bytes()
FILE.write_bytes(old)
subprocess.run(["attrib", "+R", str(FILE)], check=True)
shutil.copy(Path(sys.argv[2]) / "flow.zip", PACK / "flow.zip")
publish("99.1.1")
now = press()
ok("the file may not be written: updated all the same", now["version"] == "99.1.1" and not now["failed"] and one(), (now, (HOME / "install.log").read_text(encoding="utf-8")[-900:]))
ok("the older file is as it was, and still opens flow", FILE.read_bytes() == old and now["startup"], now)

subprocess.run(["attrib", "-R", str(FILE)], check=True)
FILE.unlink()
subprocess.run(["icacls", str(FILE.parent), "/deny", getpass.getuser() + ":(WD)"], check=True)
now = press("again")
ok("no file may be made there: put in all the same, and the board says it", one() and not FILE.exists() and now["startup"] is False, (now, (HOME / "install.log").read_text(encoding="utf-8")[-900:]))
subprocess.run(["icacls", str(FILE.parent), "/remove:d", getpass.getuser()], check=True)
now = press("again")
ok("allowed again: the file is there", one() and FILE.exists() and now["startup"] is True, now)
for pid in running("keeper.py") + running("server.py", "keeper.py"):
    subprocess.run(["taskkill", "/F", "/PID", str(pid)], capture_output=True)
until("the board is ended", stopped)
subprocess.run(["cmd", "/c", str(FILE)])
until("what runs at sign-in opens the board", lambda: not stopped())

subprocess.run(["attrib", "+R", str(FILE)], check=True)
ok("before he says yes, the page names the file it may not delete", board("/api/uninstall")["stuck"].endswith(FILE.name), board("/api/uninstall"))
board("/api/uninstall", {"all": True})
until("the board is stopped", stopped)
until("flow's folder is gone", lambda: not HOME.exists())
ok("only that file is left", FILE.exists())
subprocess.run(["attrib", "-R", str(FILE)], check=True)
FILE.unlink()
time.sleep(1)
import uninstall_walk  # noqa: E402
sys.exit(bool(update_walk.bad or uninstall_walk.bad))
