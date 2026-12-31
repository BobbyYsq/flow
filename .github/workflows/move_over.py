"""A project goes from one computer to another with the flow just installed: two homes on this one, the real pairing and the
encryption this system has (run by install.yml on each system)."""
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import tell
from tell import ok

SIDE = """import json, sys, time
sys.path[:0] = [{scripts!r}, {board!r}]
import movelink
{do}
end, last = time.time() + 90, ""
while time.time() < end:
    s = movelink.state()
    if s.get("code") != last and len(s.get("code") or "") == 9:
        last = s["code"]
        print(last, flush=True)
    if s["phase"] in ("done", "failed"):
        break
    time.sleep(0.2)
print(json.dumps([s["phase"], s["why"], s["result"]]), flush=True)
"""


def side(home, ports, do):
    (home / ".flow3").mkdir(parents=True, exist_ok=True)
    return subprocess.Popen([sys.executable, "-B", "-c", SIDE.format(scripts=str(tell.SCRIPTS), board=str(tell.SCRIPTS.parent / "board"), do=do)], stdout=subprocess.PIPE, text=True, encoding="utf-8",
                            env={**os.environ, "HOME": str(home), "USERPROFILE": str(home), "FLOW3_HOME": str(home / ".flow3"), "PYTHONUTF8": "1", "FLOW_MOVE_PORTS": ports})


T = Path(tempfile.mkdtemp(prefix="flow-over-")).resolve()
shop, new = T / "old" / "Documents" / "我的 小店", None
shop.mkdir(parents=True)
(shop / "页面.html").write_text("店", encoding="utf-8")
(shop / "big").write_bytes(os.urandom(20 << 20))
for words in (["init", "-q"], ["add", "-A"], ["-c", "user.name=x", "-c", "user.email=x@example.invalid", "-c", "commit.gpgsign=false", "commit", "-qm", "x"]):
    subprocess.run(["git", "-c", "core.autocrlf=false", *words], cwd=shop, check=True)
(shop / "没存过.txt").write_text("made-up", encoding="utf-8")
(T / "old" / ".flow3").mkdir()
(T / "old" / ".flow3" / "projects.json").write_text(json.dumps([{"id": "shop", "name": "shop", "path": str(shop)}]), encoding="utf-8")
try:
    new = side(T / "new", "8981:8980", "movelink.receive()")
    code = new.stdout.readline().strip()
    ok("the new computer shows a code", len(code) == 9, code)
    began = time.time()
    old = side(T / "old", "8980:8981", f"movelink.send(['shop'], False, False, {code!r}, '')")
    said = [p.communicate(timeout=100)[0] for p in (old, new)]
    there = T / "new" / "code" / "我的 小店"
    ok("the project is over, whole", (there / "页面.html").is_file() and (there / "big").read_bytes() == (shop / "big").read_bytes(), said)
    ok("what was never saved to Git stayed, and he is told its name", there.is_dir() and not (there / "没存过.txt").exists() and "没存过.txt" in str(json.loads(said[0].splitlines()[-1])[2]["projects"][0]["left"]), said)
    print(f"  {time.time() - began:.1f} s", flush=True)
except Exception as e:  # noqa: BLE001
    ok("moving over", False, repr(e))
finally:
    if new:
        new.kill()
tell.done()
