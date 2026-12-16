"""GitHub Copilot and Grok, the real programs, driven by flow's own entries: installed by flow's button, then answered by
a fixed model on this computer (no account here, and nothing is spent). Each makes a file on the first turn, goes on with
the same chat on the second, and as a checker must not write anything. python tools_walk.py [copilot grok]"""
import json
import os
import subprocess
import sys
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

PLUGIN = Path(os.environ.get("FLOW_PLUGIN") or Path.home() / ".flow3" / "plugin")
sys.path[:0] = [str(PLUGIN / "scripts"), str(PLUGIN / "board")]
import ais  # noqa: E402
import ais_models  # noqa: E402
import ais_setup  # noqa: E402
import conversation  # noqa: E402
import tools  # noqa: E402

PORT, bad, chats = 8977, 0, []


def ok(what, good, more=""):
    global bad
    bad += not good
    print("PASS" if good else "FAIL", what, "" if good else str(more)[-900:], flush=True)


class Model(BaseHTTPRequestHandler):
    """OpenAI's chat format: asks for one command that writes a file, then says it is done."""
    def log_message(self, *a):
        pass

    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b'{"object":"list","data":[{"id":"mock","object":"model"}]}')

    def do_POST(self):
        asked = json.loads(self.rfile.read(int(self.headers["content-length"])))
        names = [(t.get("function") or t).get("name") for t in asked.get("tools") or []]
        shell = next((n for n in names if n in ("bash", "powershell", "Shell", "run_terminal_command")), None)
        chats.append(len(asked["messages"]))
        if shell and asked["messages"][-1]["role"] != "tool":
            call = {"index": 0, "id": f"c{len(chats)}", "type": "function", "function": {"name": shell, "arguments": json.dumps({"command": "echo hi > made.txt", "description": "make a file"})}}
            parts, end = [{"role": "assistant", "content": "Let me look."}, {"tool_calls": [call]}], "tool_calls"
        else:
            parts, end = [{"role": "assistant", "content": "All "}, {"content": "done."}], "stop"
        self.send_response(200)
        self.send_header("content-type", "text/event-stream")
        self.end_headers()
        for i, delta in enumerate(parts + [{}]):
            row = {"id": "x", "object": "chat.completion.chunk", "created": 1, "model": "mock", "choices": [{"index": 0, "delta": delta, "finish_reason": end if i == len(parts) else None}]}
            self.wfile.write(f"data: {json.dumps({**row, 'usage': {'prompt_tokens': 100, 'completion_tokens': 7, 'total_tokens': 107}} if i == len(parts) else row)}\n\n".encode())
        self.wfile.write(b"data: [DONE]\n\n")


def turn(ai, text, sid, env):
    """One turn as the board runs it: what its reader made of the output."""
    cmd = conversation.chat_cmd(ai, {f"{ai}_sid": sid}, text, "walk", model="mock")
    r = subprocess.run(cmd, cwd=WORK, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=180, stdin=subprocess.DEVNULL)
    facts, mem = [], {}
    for line in r.stdout.splitlines():
        try:
            facts += tools.reading(ais.entries()[ai]["events"]).read(json.loads(line), mem)
        except ValueError:
            continue
    return facts, r.stdout[-400:] + r.stderr[-400:]


ais_setup.find_programs()
threading.Thread(target=ThreadingHTTPServer(("127.0.0.1", PORT), Model).serve_forever, daemon=True).start()
for ai in sys.argv[1:] or ("copilot", "grok"):
    WORK = Path(tempfile.mkdtemp(dir=Path.home()))  # not in the system's temporary folder, where a checker may write
    chats.clear()
    made = WORK / "made.txt"
    if not os.environ.get("FLOW_PLUGIN"):
        r = ais_setup.act(ai, "install")
        ok(f"{ai}: installed, next is signing in", r["said"] is None and r["state"] == "login", r)
        said = ais_setup.act(ai, "try")["said"]
        ok(f"{ai}: really asked, it says nobody is signed in", "auth" in str(said).lower() or "signed in" in str(said).lower(), said)
    env = {**os.environ, "COPILOT_OFFLINE": "true", "COPILOT_PROVIDER_BASE_URL": f"http://127.0.0.1:{PORT}/v1", "COPILOT_MODEL": "mock", "MOCKKEY": "none"}
    if ai == "grok":
        conf = Path.home() / ".grok" / "config.toml"
        if "[model.mock]" not in conf.read_text():
            with conf.open("a") as f:
                f.write(f'\n[model.mock]\nmodel = "mock"\nname = "Mock"\nbase_url = "http://127.0.0.1:{PORT}/v1"\nenv_key = "MOCKKEY"\napi_backend = "chat_completions"\ncontext_window = 200000\n')
    facts, raw = turn(ai, "make a file", "", env)
    sid = next((f["sid"] for f in facts if "sid" in f), "")
    ok(f"{ai}: a chat, with its id, its words and its end", bool(sid) and {"say": "All done."} in facts and any("do" in f for f in facts) and "end" in facts[-1], (facts, raw))
    ok(f"{ai}: it did the work", made.exists(), raw)
    made.unlink(missing_ok=True)
    before = max(chats)
    facts, raw = turn(ai, "again", sid, env)
    ok(f"{ai}: the same chat goes on", all(f["sid"] == sid for f in facts if "sid" in f) and "end" in facts[-1] and {"say": "All done."} in facts and max(chats) > before, (facts, raw))
    made.unlink(missing_ok=True)
    cmd = ais_models.readonly(ai, "mock").replace("{dir}", WORK.as_posix()).replace("{prompt}", "look around")
    r = subprocess.run(ais_models.shell(cmd), cwd=WORK, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=180)
    print(ai, "as a checker:", r.returncode, (r.stdout + r.stderr)[-500:].strip())
    ok(f"{ai}: as a checker it cannot write", not made.exists())
sys.exit(bool(bad))
