"""Does flow's note "he trusts this folder" get lost while Claude writes the same file? A GitHub computer only."""
import contextlib, json, os, shutil, subprocess, sys, tempfile, threading, time
from pathlib import Path
assert os.environ.get("GITHUB_ACTIONS"), "only on GitHub's computers"
sys.path.insert(0, "plugin/scripts")
import tools, store
J, L = Path.home() / ".claude.json", Path.home() / ".claude.json.lock"
C = shutil.which("claude")
def sh(*a, cwd=None, t=60):
    r = subprocess.run([C, *a], cwd=cwd, capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=t)
    return r.returncode, (r.stdout + r.stderr).strip()
new = lambda: Path(tempfile.mkdtemp(dir=Path.home())).resolve()
has = lambda f: json.loads(J.read_text()).get("projects", {}).get(f.as_posix(), {}).get("hasTrustDialogAccepted") is True
print(sh("--version")); print("first", sh("--bg", "reply ok", cwd=new())[1][:200]); print("file there", J.exists())
# 1 what the lock looks like
seen, stop = {}, threading.Event()
def look():
    while not stop.is_set():
        with contextlib.suppress(OSError):
            s = L.stat(); k = (s.st_ino,); a = seen.setdefault(k, [L.is_dir(), time.time(), 0, set()]); a[2] = time.time(); a[3].add(s.st_mtime_ns)
        time.sleep(0.0005)
threading.Thread(target=look, daemon=True).start()
f = new()
for i in range(5): sh("mcp", "add", f"s{i}", "--", "echo", cwd=f)
stop.set(); print("locks seen", [(d, round((b - a) * 1000), len(m)) for d, a, b, m in seen.values()])
# 2 does Claude wait for a lock that is held, and what does it do in the end
for age in (0, 60):
    L.mkdir(); os.utime(L, (time.time() - age,) * 2); t = time.time(); r = sh("mcp", "add", f"held{age}", "--", "echo", cwd=f)
    print(f"held, {age} s old: took {time.time()-t:.1f} s", r[0], r[1][:200], "| lock still there", L.exists(), "| written", f"held{age}" in J.read_text())
    with contextlib.suppress(OSError): L.rmdir()
# 3 as the walk and he do it: refused, noted, started at once
def rounds(name, note, n, busy):
    end, lost, refused, wrote = threading.Event(), 0, 0, [0]
    def writer(k):
        g = new()
        while not end.is_set(): sh("mcp", "add", f"w{k}{time.time_ns()}", "--", "echo", cwd=g); wrote[0] += 1
    ts = [threading.Thread(target=writer, args=(k,)) for k in range(busy)]; [t.start() for t in ts]
    bad = []
    for _ in range(n):
        g = new()
        if not busy: sh("--bg", "reply ok", cwd=g)
        note(g)
        if busy: time.sleep(0.6); lost += not has(g)
        else:
            r = sh("--bg", "reply ok", cwd=g); refused += "not trusted" in r[1]; lost += not has(g)
            if "not trusted" in r[1]: bad.append(r[1][:200])
    end.set(); [t.join() for t in ts]
    print(f"{name}: busy={busy} rounds={n} lost={lost} refused={refused} claude wrote {wrote[0]} times", bad[:2], flush=True)
def queued(g):
    t = time.time()
    while True:
        try: L.mkdir(); break
        except FileExistsError:
            with contextlib.suppress(OSError):
                if time.time() - L.stat().st_mtime > 10: L.rmdir()
            if time.time() - t > 15: raise
            time.sleep(0.005)
    try: tools.claude.trust(g)
    finally: L.rmdir()
for name, note in (("as flow does it now", tools.claude.trust), ("in Claude's queue", queued)):
    rounds(name, note, 25, 0); rounds(name, note, 150, 3)
for a in json.loads(sh("agents", "--json")[1] or "[]"): print({k: a.get(k) for k in ("state", "status")}); break
