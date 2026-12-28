"""After the one-line install, what someone new needs is there (run by install.yml on each system)."""
import json
import subprocess
import sys
import time
from pathlib import Path

import tell
from tell import HOME, ask, ok


def out(*cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", **kw)


try:
    time.sleep(2)
    ok("the board opens", b"<html" in ask("/").lower())
    home = json.loads(ask("/api/home"))
    ok("no projects yet", home.get("projects") == [], str(home)[:300])
    made = json.loads(ask("/api/add", {"name": "first", "path": ""}))
    ok("a first project", bool(made.get("id")), str(made)[:300])
    folder = Path.home() / "code" / "first"
    (folder / "你好.md").write_text("第一句\n", encoding="utf-8")
    out("git", "add", "-A", cwd=folder)
    c = out("git", "commit", "-m", "第一次存档", cwd=folder)
    ok("git saves without being set up by him", c.returncode == 0, c.stdout + c.stderr)
    page = json.loads(ask("/api/project?p=" + made.get("id", "first")))
    ok("its page opens", page.get("name") == "first" or "tasks" in page, str(page)[:300])
except Exception as e:  # noqa: BLE001  the rest is still worth knowing
    ok("the board", False, repr(e))
card = out(sys.executable, str(HOME / "plugin" / "scripts" / "card.py"), "start", input=json.dumps({"cwd": str(Path.home() / "code" / "first"), "session_id": "x"}))
ok("the status card is printed", card.returncode == 0 and "flow" in card.stdout, card.stdout[-300:] + card.stderr[-600:])
sys.path.insert(0, str(tell.SCRIPTS))
import shortcut  # noqa: E402
icon = shortcut.there()
ok("the icon", icon.exists(), str(icon))
start = out(sys.executable, str(HOME / "plugin" / "install.py"), "open")
ok("the icon's command opens the board", start.returncode == 0, start.stdout + start.stderr)
if tell.BAD and (HOME / "board.log").exists():
    print((HOME / "board.log").read_text(encoding="utf-8", errors="replace")[-3000:])
tell.done()
