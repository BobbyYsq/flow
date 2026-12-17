"""「AI accounts」 on a new computer: flow's own install button puts Claude Code (from the vendor, and from the mirror used
where the vendor cannot be reached) and Codex where the board finds them; nobody is signed in (run by install.yml)."""
import os
import shutil
import subprocess
import sys
from pathlib import Path

PLUGIN = Path.home() / ".flow3" / "plugin"
sys.path[:0] = [str(PLUGIN / "scripts"), str(PLUGIN / "board")]
import ais_keys  # noqa: E402
import ais_setup  # noqa: E402

bad = 0


def ok(what, good, more=""):
    global bad
    bad += not good
    print("PASS" if good else "FAIL", what, "" if good else str(more)[:600], flush=True)


ais_setup.find_programs()
for ai in ("claude", "codex", "antigravity"):
    r = ais_setup.act(ai, "install")
    ok(f"{ai}: installed, next is signing in", r["said"] is None and r["state"] == "login", r)
# 「try」 goes all the way to the AI and back: nobody is signed in and the key is made up, so each must say so itself
said = ais_setup.act("claude", "try")["said"]
ok("claude was really asked: it says nobody is signed in", "log" in str(said).lower() and "in" in str(said), said)
ais_keys.save_entry({"id": "glm-plan", "vendor": "glm-plan", "format": "anthropic", "name": "", "url": "https://open.bigmodel.cn/api/anthropic", "model": "", "key": "not-a-key"})
said = ais_setup.act("api:glm-plan", "try")["said"]
ok("a coding plan was really asked: it refuses the made-up key", "不认" in str(said), said)
ais_keys.delete_entry("glm-plan")
if os.name == "nt":  # the board has a console, and nobody sees it: what it runs opens no window of its own
    import ctypes
    pid = int(subprocess.run(["powershell", "-NoProfile", "-Command", "(Get-CimInstance Win32_Process -Filter \"Name like 'python%'\" | Where-Object { $_.CommandLine -like '*server.py*' -and $_.CommandLine -notlike '*keeper.py*' }).ProcessId"],
                             capture_output=True, text=True).stdout.split()[0])
    k = ctypes.WinDLL("kernel32", use_last_error=True)
    k.FreeConsole()
    has = k.AttachConsole(pid)
    seen = bool(has) and ctypes.windll.user32.IsWindowVisible(k.GetConsoleWindow())
    k.FreeConsole()
    k.AttachConsole(-1)
    ok("the board's console is there and hidden", bool(has) and not seen, (has, seen, ctypes.get_last_error()))
where = shutil.which("claude")
if where and Path(where).resolve().is_relative_to(Path.home()):
    os.rename(where, where + ".away")  # Windows does not delete a program while it runs
    ais_setup._from_mirror("@anthropic-ai/claude-code", "claude")
    ok("claude from the mirror runs", ais_setup.state("claude") == "login", shutil.which("claude"))
sys.exit(bool(bad))
