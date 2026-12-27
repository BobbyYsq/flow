"""Which spelling of a folder does Claude Code on Windows find his trust under? No account here: it stops at the login after the trust."""
import json, os, subprocess, sys, tempfile
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
exe = Path.home() / ".local/bin/claude.exe"
J = Path.home() / ".claude.json"
print("version", subprocess.run([exe, "--version"], capture_output=True, text=True).stdout.strip(), "| .claude.json there:", J.exists())
def go(name, folder, data):
    J.unlink(missing_ok=True)
    if data is not None:
        J.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    try:
        r = subprocess.run([exe, "--bg", "reply ok"], cwd=folder, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60, stdin=subprocess.DEVNULL)
        said = (r.stdout + r.stderr).strip()
    except subprocess.TimeoutExpired as e:
        said = "TIMEOUT " + str(e.stdout)
    print(f"== {name}: exit {getattr(r, 'returncode', '?')}\n   {said[:500]}")
    if J.exists():
        print("   keys now:", list((json.loads(J.read_text(encoding="utf-8")).get("projects") or {})))
for n in ("plain", "我的 项目"):
    d = Path.home() / "code" / n
    d.mkdir(parents=True, exist_ok=True)
    f = d.resolve()
    yes = {"hasTrustDialogAccepted": True}
    base = {"hasCompletedOnboarding": True}
    go(n + " no record", f, dict(base))
    go(n + " backslash (flow today)", f, {**base, "projects": {str(f): yes}})
    go(n + " slash", f, {**base, "projects": {f.as_posix(): yes}})
go("no .claude.json at all", f, None)
subprocess.run([exe, "agents", "--json"], timeout=60)
