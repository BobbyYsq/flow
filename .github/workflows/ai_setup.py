"""「AI accounts」 on a new computer: flow's own install button puts Claude Code (from the vendor, and from the mirror used
where the vendor cannot be reached) and Codex where the board finds them; nobody is signed in (run by install.yml)."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import tell
from tell import ok

PLUGIN = Path.home() / ".flow3" / "plugin"
sys.path[:0] = [str(PLUGIN / "scripts"), str(PLUGIN / "board")]
import ais_keys  # noqa: E402
import ais_setup  # noqa: E402

ais_setup.find_programs()
for ai in ("claude", "codex", "antigravity"):
    r = ais_setup.act(ai, "install")
    ok(f"{ai}: installed, next is signing in", r["said"] is None and r["state"] == "login", r)
# 「try」 goes all the way to the AI and back: nobody is signed in and the key is made up, so each must say so itself
said = ais_setup.act("claude", "try")["said"]
ok("claude was really asked: it says nobody is signed in", "log" in str(said).lower() and "in" in str(said), said)
# signing out: a made-up sign-in, then flow's button; the program itself must say both times where he is. Codex keeps a made-up key as a
# login (Claude: after its chats, below)
subprocess.run([shutil.which("codex"), "login", "--with-api-key"], input="sk-made-up", capture_output=True, text=True, timeout=60)
asked = lambda: ais_setup.ais_models.signed_in(ais_setup.ais.entries()["codex"])  # noqa: E731  (False: surely nobody; a key reads as neither)
before, r = asked(), ais_setup.act("codex", "logout")
ok("codex: a login was there, then none", before is not False and asked() is False and r["said"] is None and r["state"] == "login" and "codex" not in ais_setup.ais.ready(), (before, r))
r = ais_setup.act("antigravity", "logout")
ok("antigravity: signing out when nobody is in does no harm", r["state"] == "login", r)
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
# a first chat in a new project: Claude opens no chat in the background in a folder he has not said yes to (no account needed to see it)
import ais  # noqa: E402
import tools  # noqa: E402
# his yes for a new folder, written while Claude writes the same file: it must still be there afterwards
lost = 0
for _ in range(15):
    folder = Path(tempfile.mkdtemp(dir=Path.home())).resolve()
    subprocess.run([shutil.which("claude"), "--bg", "reply ok"], cwd=folder, capture_output=True, timeout=90, stdin=subprocess.DEVNULL)
    tools.claude.trust(folder)
    time.sleep(1)
    lost += not json.loads((Path.home() / ".claude.json").read_text(encoding="utf-8")).get("projects", {}).get(folder.as_posix(), {}).get("hasTrustDialogAccepted")
ok("fifteen new folders in a row: Claude keeps his yes for each", not lost, f"lost {lost}")
claude, WORDS = tools.of(ais.entries()["claude"]), "第一行，三页都要改\n第二行 hello 😀\n" + "长" * 700
for name in ("plain", "我的 项目"):
    folder = Path.home() / "code" / f"trust {name}"
    folder.mkdir(parents=True)
    bg = lambda: subprocess.run([shutil.which("claude"), "--bg", "reply ok"], cwd=folder, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=90, stdin=subprocess.DEVNULL)  # noqa: E731
    r = bg()
    ok(f"claude refuses a folder without his yes: {name}", r.returncode and "not trusted" in r.stdout + r.stderr, (r.returncode, r.stdout, r.stderr))
    tools.claude.trust(folder)
    r = bg()
    ok(f"with flow's yes it begins: {name}", r.returncode == 0 and "backgrounded" in r.stdout, (r.returncode, r.stdout, r.stderr))
    # words into that chat the way the board gives them to a Claude at work: typed on a screen of its own (typed.py; Windows: conpty.py). With
    # no account Claude answers "not logged in", but his words must be in its record, marked as typed by him, whole and once
    row = None
    for _ in range(40):
        row = next((a for a in claude.running() or [] if a["short"] and a["short"] in r.stdout), None)
        if row and claude.record(row["sid"]) and "ogged in" in claude.record(row["sid"]).read_text(encoding="utf-8"):
            break
        time.sleep(0.5)
    said = claude.into(folder, row["sid"], WORDS) if row else "no chat"
    time.sleep(2)
    rows = [json.loads(x) for x in claude.record(row["sid"]).read_text(encoding="utf-8").splitlines()] if row and claude.record(row["sid"]) else []
    his = [x["message"]["content"] for x in rows if x.get("type") == "user" and x.get("promptSource") == "typed"]
    ok(f"words typed into it arrive whole, once, as his: {name}", said == "in" and his.count(WORDS) == 1 and len(his) == 2, (said, row, [ascii(x)[:200] for x in his]))
    after = claude.row(claude.running() or [], row["short"]) if row else None
    ok(f"the chat runs on when that screen is closed: {name}", bool(after and after["held"]), after)
    subprocess.run([shutil.which("claude"), "stop", r.stdout.split()[2] if len(r.stdout.split()) > 2 else "-"], capture_output=True, timeout=60)
# signing out of Claude ends the program behind its chats too (it keeps the login it began with; it would also hold the program that is moved below)
import conversation  # noqa: E402
daemon = lambda: subprocess.run([shutil.which("claude"), "daemon", "status"], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60).stdout  # noqa: E731
was, left = daemon(), conversation.let_go("claude", True)
time.sleep(2)
ok("signing out ends what runs behind claude's chats", left == {"projects": [], "others": 0, "unread": False} and "not running" in daemon(), (left, was, daemon()))
if sys.platform != "darwin":  # there its login is in the keychain
    kept = Path.home() / ".claude" / ".credentials.json"
    kept.write_text(json.dumps({"claudeAiOauth": {"accessToken": "made-up", "refreshToken": "made-up", "expiresAt": int(time.time() * 1000) + 3600_000, "scopes": ["user:inference", "user:profile"], "subscriptionType": "max"}}))
    before, r = ais_setup.state("claude"), ais_setup.act("claude", "logout")
    ok("claude: signed in, then out, its login gone", before == "in" and r["said"] is None and r["state"] == "login" and "made-up" not in (kept.read_text() if kept.exists() else ""), (before, r))
where = shutil.which("claude")
if where and Path(where).resolve().is_relative_to(Path.home()):
    os.rename(where, where + ".away")  # Windows does not delete a program while it runs
    ais_setup._from_mirror("@anthropic-ai/claude-code", "claude")
    ok("claude from the mirror runs", ais_setup.state("claude") == "login", shutil.which("claude"))
else:
    tell.skip("claude from the mirror", f"the one here is not flow's to move: {where}")
tell.done()
