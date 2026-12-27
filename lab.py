import json, os, re, subprocess, sys, time
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
import conpty
print("CAN", conpty.CAN, sys.version)
def look(s, most, quiet=0.4):
    seen = b""; end = time.time() + most
    while time.time() < end:
        d = s.read(quiet)
        if d is None: break
        if not d: return seen, False
        seen += d
    return seen, True
plain = lambda b: re.sub(r"\x1b(\[[0-9;?<>=]*[A-Za-z]|\][^\x07\x1b]*(\x07|\x1b\\))", "", b.decode("utf-8", "replace"))
text = "第一行，要三页都改\n第二行 hello 😀\n" + "长" * 700
def keys(t):
    yield b"\x13"
    for i, l in enumerate(t.split("\n")):
        f = b"\n" if i else b""
        for n in range(0, len(l) or 1, 300):
            p = l[n:n+300].encode(); yield f + (b"\x1b[200~" + p + b"\x1b[201~" if p else b""); f = b""
# 1 the stand-in
s = conpty.Screen([sys.executable, "stub.py"], os.getcwd(), dict(os.environ), 50, 160)
seen, up = look(s, 6, 1.5); print("stub screen:", repr(plain(seen))[:200], up)
for x in keys(text): s.write(x); time.sleep(.03)
s.write(b"\r"); time.sleep(1.5); t = time.time(); s.close(); print("closed in", round(time.time() - t, 2))
got = Path("got.txt").read_text(encoding="utf-8") if Path("got.txt").exists() else "NOTHING"
back = re.sub(r"\x1b\[20[01]~|\x13|\r$", "", got); print("same text:", back == text, "| begins", ascii(got[:60]), "| len", len(back), len(text))
# 2 the real Claude: a chat in the background, no account, then attach
exe = str(Path.home() / ".local/bin/claude.exe"); d = Path.home() / "code" / "我的 项目"; d.mkdir(parents=True, exist_ok=True)
J = Path.home() / ".claude.json"; J.write_text(json.dumps({"hasCompletedOnboarding": True, "projects": {d.as_posix(): {"hasTrustDialogAccepted": True}}}), encoding="utf-8")
r = subprocess.run([exe, "--bg", "reply ok"], cwd=d, capture_output=True, text=True, encoding="utf-8", timeout=60, stdin=subprocess.DEVNULL)
short = re.search(r"claude attach (\w+)", r.stdout); print(r.stdout[:200], r.stderr[:300]); time.sleep(6)
print("agents", subprocess.run([exe, "agents", "--json"], capture_output=True, text=True, encoding="utf-8", timeout=60, stdin=subprocess.DEVNULL).stdout[:900])
if short:
    s = conpty.Screen([exe, "attach", short[1]], str(d), {**os.environ, "TERM": "xterm-256color"}, 50, 160)
    seen, up = look(s, 15, 3); print("attach up", up, "| ready mark:", "❯".encode() in seen, "\n", plain(seen)[-1500:])
    if up:
        for x in keys("第一行，中文\n第二行 hello"): s.write(x); time.sleep(.05)
        seen, up = look(s, 3, .8); print("--- typed\n", plain(seen)[-900:])
        s.write(b"\r"); seen, up = look(s, 10, 3); print("--- after Enter\n", plain(seen)[-900:])
    t = time.time(); s.close(); print("closed in", round(time.time() - t, 2)); time.sleep(2)
    for f in (Path.home() / ".claude/projects").rglob("*.jsonl"):
        for l in f.read_text(encoding="utf-8").splitlines():
            e = json.loads(l)
            if e.get("type") in ("user", "assistant", "queue-operation"): print(f.name[:8], e["type"], e.get("promptSource"), ascii(json.dumps(e.get("message", {}).get("content", e.get("content")), ensure_ascii=False))[:400])
    print("agents after", subprocess.run([exe, "agents", "--json"], capture_output=True, text=True, encoding="utf-8", timeout=60, stdin=subprocess.DEVNULL).stdout[:600])
