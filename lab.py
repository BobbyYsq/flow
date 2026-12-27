import json,os,shutil,subprocess,sys,time
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
sys.path[:0]=[str(Path("plugin/scripts").resolve()),str(Path("plugin/board").resolve())]
os.environ["PATH"]=str(Path.home()/".local/bin")+os.pathsep+os.environ["PATH"]
def ok(what,good,more=""): print("PASS" if good else "FAIL",what,"" if good else str(more)[-1500:],flush=True)
# a first chat in a new project: Claude opens no chat in the background in a folder he has not said yes to (no account needed to see it)
import ais  # noqa: E402
import tools  # noqa: E402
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
subprocess.run([shutil.which("claude"), "daemon", "stop", "--any"], capture_output=True, timeout=60)  # or it holds the program that is moved below
