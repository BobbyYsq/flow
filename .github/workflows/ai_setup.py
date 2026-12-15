"""「AI accounts」 on a new computer: flow's own install button puts Claude Code (from the vendor, and from the mirror used
where the vendor cannot be reached) and Codex where the board finds them; nobody is signed in (run by install.yml)."""
import os
import shutil
import sys
from pathlib import Path

PLUGIN = Path.home() / ".flow3" / "plugin"
sys.path[:0] = [str(PLUGIN / "scripts"), str(PLUGIN / "board")]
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
where = shutil.which("claude")
if where and Path(where).resolve().is_relative_to(Path.home()):
    os.rename(where, where + ".away")  # Windows does not delete a program while it runs
    ais_setup._from_mirror("@anthropic-ai/claude-code", "claude")
    ok("claude from the mirror runs", ais_setup.state("claude") == "login", shutil.which("claude"))
sys.exit(bool(bad))
