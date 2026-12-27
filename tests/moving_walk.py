"""Moving to a new computer, between two pretended ones on this machine, each with a home of its own: what gets there, what
must not, and what is refused. No AI runs. python3 moving_walk.py"""
import hashlib, io, json, os, pathlib, shutil, subprocess, sys, tarfile, tempfile
ROOT = pathlib.Path(__file__).resolve().parents[1]
SECRETS = ("sk" "-FAKE-board-key-1234567890", "FAKE-dotenv-secret-0987", "ghp" "_FAKEinaddress55555", "FAKE-pem-body-7777")
if len(sys.argv) > 1:  # on one of the two: a few lines of Python with flow's modules at hand
    sys.path[:0] = [str(ROOT / "plugin/scripts"), str(ROOT / "plugin/board")]
    import home, flowhome, moving, movein, projectlist, store, tools, learn  # noqa: E401,F401
    exec(sys.stdin.read())
    sys.exit()
T = pathlib.Path(tempfile.mkdtemp(prefix="flow-move-")).resolve()
bad = []
def ok(what, good, more=""):
    print("ok  " if good else "BAD ", what, "" if good else str(more)[:600]); good or bad.append(what)
def on(who, code, **env):
    me = T / who; (me / ".flow3").mkdir(parents=True, exist_ok=True)
    r = subprocess.run([sys.executable, "-B", __file__, "x"], input=code, capture_output=True, text=True, encoding="utf-8", timeout=100,
                       env={**os.environ, "HOME": str(me), "USERPROFILE": str(me), "FLOW3_HOME": str(me / ".flow3"), "PYTHONUTF8": "1", "GIT_CONFIG_GLOBAL": str(me / "gitconfig"), **env})
    return r.stdout.strip() if r.returncode == 0 else "!! " + r.stdout + r.stderr
def put(p, text):
    p = pathlib.Path(p); p.parent.mkdir(parents=True, exist_ok=True); p.write_text(text, encoding="utf-8"); return p
def tree(d):
    return {p.relative_to(d).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(d.rglob("*")) if p.is_file() and not p.is_symlink()}
SEND = "m, i = moving.pack({pids}, {keys}); f = open({to!r}, 'wb'); moving.write(f, m, i); f.close(); print(json.dumps(m['projects'], ensure_ascii=False))"
TAKE = "a, m, x = movein.lay(open({at!r}, 'rb')); print(json.dumps(movein.place(a, m, x), ensure_ascii=False))"
WHY = "\ntry:\n    a, m, x = movein.lay(open({at!r}, 'rb')); print('IN', x)\nexcept moving.Failed as e: print('NO', e.why['key'][:12])\n"
try:
    old, new = T / "old", T / "new"
    shop = old / "Documents/我的 小店"; g = lambda *a: subprocess.run(["git", *a], cwd=shop, capture_output=True, text=True, env={**os.environ, "GIT_CONFIG_GLOBAL": str(old / "gitconfig")}).stdout.strip()
    put(old / "gitconfig", "[user]\nname=x\nemail=x@x\n"); put(shop / "index.html", "<h1>店</h1>"); put(shop / ".gitignore", "node_modules\n.env\n"); put(shop / "build/venv.txt", "x")
    put(shop / ".env.example", "KEY=\n"); g("init", "-q"); g("add", "-A"); g("commit", "-qm", "one"); g("remote", "add", "origin", f"https://bob:{SECRETS[2]}@example.com/a.git")
    put(shop / "index.html", "<h1>店 2</h1>"); put(shop / "未存档.txt", "new"); put(shop / ".env", "K=" + SECRETS[1]); put(shop / "certs/server.pem", SECRETS[3]); put(shop / "node_modules/a/i.js", "x"); put(shop / "sub/__pycache__/a.pyc", "x")
    (shop / "run.sh").write_text("#!/bin/sh\n"); (shop / "run.sh").chmod(0o755); (shop / "in").symlink_to("build/venv.txt"); (shop / "out").symlink_to("/etc/hosts"); (shop / "空").mkdir()
    put(old / "code/别的/a.txt", "not asked for")
    C, sid = old / ".claude/projects", "11111111-2222-3333-4444-555555555555"
    rec = [{"type": "user", "cwd": str(shop), "sessionId": sid, "timestamp": "2026-12-01T00:00:00Z", "message": {"role": "user", "content": f"看 {shop}/index.html"}}, {"type": "assistant", "cwd": str(shop / "build"), "message": {"model": "m", "content": []}}]
    import re
    slug = lambda p: re.sub(r"[^A-Za-z0-9]", "-", str(p)); line = lambda d: json.dumps(d, ensure_ascii=False, separators=(",", ":")) + "\n"
    put(C / slug(shop) / f"{sid}.jsonl", "".join(map(line, rec))); put(C / slug(shop) / sid / "tool-results/a.txt", "long"); put(C / slug(shop) / "memory/MEMORY.md", "记住")
    put(C / slug(old / "code/别的") / "99999999-2222-3333-4444-555555555555.jsonl", line({**rec[0], "cwd": str(old / "code/别的")}))
    cid = "01a2a54f-1bc3-7d32-81a8-d7d6f29f84ec"
    put(old / f".codex/sessions/2026/12/01/rollout-2026-12-01T00-00-00-{cid}.jsonl", line({"type": "session_meta", "timestamp": "2026-12-01T00:00:00Z", "payload": {"id": cid, "cwd": str(shop), "source": "cli"}}) + line({"type": "turn_context", "payload": {"cwd": str(shop), "model": "m", "sandbox_policy": {"type": "workspace-write"}}}))
    put(old / ".codex/session_index.jsonl", line({"id": cid, "thread_name": "旧名字"}) + line({"id": "0" * 36, "thread_name": "别的对话"})); put(old / ".codex/auth.json", "LOGIN"); put(old / ".claude/.credentials.json", "LOGIN")
    put(old / ".claude/CLAUDE.md", "他的规矩"); put(old / ".claude/skills/mine/SKILL.md", "技能"); put(old / ".agents/skills/flow-do/SKILL.md", "flow")
    F = old / ".flow3"
    put(F / "projects.json", json.dumps([{"id": "shop", "name": "小店", "path": str(shop), "language": "中文", "roles": {"dev": "claude", "check": "api:k1"}, "project_keys": ["k1"], "web_port": 5173}, {"id": "other", "name": "别的", "path": str(old / "code/别的")}]))
    put(F / "settings.json", json.dumps({"language": "中文"})); put(F / "learned.json", json.dumps({"course": None})); put(F / "update.json", json.dumps({"auto": False, "testers": True, "folder": "/x"})); put(F / "token", "TOKEN"); put(F / "logins.json", "{}")
    put(F / "apikeys.json", json.dumps({"entries": [{"id": "k1", "name": "k", "key": SECRETS[0], "format": "anthropic", "url": "https://e.com", "model": "m"}]})); put(F / "chats/shop/session.json", json.dumps({"claude_sid": sid})); put(F / "chats/shop/turn.json", "{}")
    put(F / "chats/shop/log.jsonl", line({"files": [str(F / "uploads/shop/a.png")], "text": "hi"})); put(F / "uploads/shop/a.png", "PNG"); put(F / "chats/other/log.jsonl", line({"text": "not asked for"}))
    before = tree(old)

    said = on("old", SEND.format(pids=["shop"], keys=False, to=str(T / "a.flowmove"))); ok("packed", said.startswith("["), said); p = json.loads(said)[0]
    ok("nothing on the old computer has changed", tree(old) == before, set(tree(old).items()) ^ set(before.items()))
    ok("named: what is put in again there, what holds a key and stays", sorted(p["again"]) == ["node_modules", "sub/__pycache__"] and sorted(p["left"]) == [".env", ".git/config", "certs/server.pem"], p)
    raw = (T / "a.flowmove").read_bytes()
    ok("without his yes no key is in it, nor a login, nor another project", not [s for s in (*SECRETS, "LOGIN", "TOKEN", "not asked for", "99999999-") if s.encode() in raw], [s for s in (*SECRETS, "LOGIN", "TOKEN", "not asked for", "99999999-") if s.encode() in raw])

    put(new / "code/我的 小店/mine.txt", "already here"); put(new / ".claude/CLAUDE.md", "这边的规矩"); put(new / ".flow3/settings.json", json.dumps({"language": "English"}))
    mine = tree(new); said = on("new", TAKE.format(at=str(T / "a.flowmove"))); ok("taken in", said.startswith("{"), said); d = json.loads(said); at = new / "code/我的 小店-2"
    ok("the same name is there already: beside it, nothing written over", at.is_dir() and all(tree(new).get(k) == v for k, v in mine.items() if k != ".flow3/settings.json"), d)
    want = {k: v for k, v in tree(shop).items() if not k.startswith(("node_modules", "sub/__pycache__", ".git/")) and k not in (".env", "certs/server.pem")}
    ok("every other file is there, the same", {k: v for k, v in tree(at).items() if not k.startswith(".git/")} == want, set(want) ^ set(tree(at)))
    ok("a program may still be run, a link inside points inside, an empty folder is there", os.access(at / "run.sh", os.X_OK) and os.readlink(at / "in") == "build/venv.txt" and (at / "空").is_dir())
    ok("a link out of the project is not made, and said", not (at / "out").is_symlink() and d["projects"][0]["missed"] == ["out"], d)
    h = lambda *a: subprocess.run(["git", *a], cwd=at, capture_output=True, text=True, env={**os.environ, "GIT_CONFIG_GLOBAL": str(old / "gitconfig")}).stdout
    ok("its history and what was not saved yet are there", h("log", "--format=%s").strip() == "one" and "index.html" in h("status", "--short") and h("fsck") == "" and h("remote", "get-url", "origin").strip() == "https://example.com/a.git", h("status", "--short"))
    r = new / ".claude/projects" / slug(at); lines = [json.loads(x) for x in (r / f"{sid}.jsonl").read_text(encoding="utf-8").splitlines()]
    ok("Claude's chat lies where Claude looks, in the new folder's name", [x["cwd"] for x in lines] == [str(at), str(at / "build")] and str(shop) in lines[0]["message"]["content"], lines)
    ok("and its memory and long answers", (r / "memory/MEMORY.md").read_text(encoding="utf-8") == "记住" and (r / sid / "tool-results/a.txt").exists())
    see = on("new", f"for n in ('claude', 'codex'): print([s['id'] for _, s in tools.ALL[n].mine({str(at)!r})], tools.ALL[n].names().get({cid!r}))")
    ok("the board finds both chats as this project's, the name too, and no other chat's name", sid in see and cid in see and "旧名字" in see and "别的对话" not in (new / ".codex/session_index.jsonl").read_text(encoding="utf-8"), see)
    plist = json.loads((new / ".flow3/projects.json").read_text(encoding="utf-8")); ok("on the board, a role on a key that stayed goes back to the default, its web port not handed on", len(plist) == 1 and plist[0]["path"] == str(at) and plist[0]["roles"] == {"dev": "claude"} and "web_port" not in plist[0], plist)
    ok("what he attached is found", json.loads((new / ".flow3/chats" / plist[0]["id"] / "log.jsonl").read_text(encoding="utf-8"))["files"] == [str(new / ".flow3/uploads" / plist[0]["id"] / "a.png")] and not (new / ".flow3/chats" / plist[0]["id"] / "turn.json").exists())
    s = lambda n: json.loads((new / ".flow3" / n).read_text(encoding="utf-8")); ok("no project was here: the old computer's settings count, how far he had learned too", s("settings.json")["language"] == "中文" and s("learned.json")["course"] is None and s("update.json") == {"auto": False, "testers": True}, s("update.json"))
    ok("his rules for the AI: this computer's stay, the old ones beside them, said", (new / ".claude/CLAUDE.md").read_text(encoding="utf-8") == "这边的规矩" and (new / ".claude/CLAUDE.old-computer.md").read_text(encoding="utf-8") == "他的规矩" and d["beside"], d)
    ok("his own skill came, flow's did not", (new / ".claude/skills/mine/SKILL.md").exists() and not (new / ".agents/skills/flow-do").exists()); ok("nothing is left lying about", not list((new / "code").glob(".flow-move-*")))

    on("old", SEND.format(pids=["shop"], keys=True, to=str(T / "k.flowmove"))); put(T / "keys/.flow3/apikeys.json", json.dumps({"entries": [{"id": "k2", "name": "k2", "key": "typed-here", "format": "openai", "url": "https://f.com", "model": "m"}]})); said = on("keys", TAKE.format(at=str(T / "k.flowmove"))); k = T / "keys"
    ok("with his yes the keys go too", said.startswith("{") and SECRETS[0] in (k / ".flow3/apikeys.json").read_text() and SECRETS[1] in (k / "code/我的 小店/.env").read_text() and json.loads((k / ".flow3/projects.json").read_text())[0]["roles"]["check"] == "api:k1", said)
    ok("a key typed on the new computer already is still there", "typed-here" in (k / ".flow3/apikeys.json").read_text())
    ok("but never a login", not [p for p in (k / ".codex/auth.json", k / ".claude/.credentials.json", k / ".flow3/token", k / ".flow3/logins.json") if p.exists()])
    ok("only he can read them", os.name == "nt" or (k / ".flow3/apikeys.json").stat().st_mode & 0o77 == 0, oct((k / ".flow3/apikeys.json").stat().st_mode))

    def refused(what, data, want="NO"):
        put(T / "x", ""); (T / "x").write_bytes(data); s = on("third", WHY.format(at=str(T / "x"))); there = [p for p in (T / "third").rglob("*") if p.is_file()]
        ok(what, s.startswith(want) and not there, (s, there)); shutil.rmtree(T / "third")
    refused("broken off in the middle: refused, nothing left", raw[:len(raw) // 2]); refused("the last piece missing: refused", raw[:-20000])
    at_ = raw.index("<h1>店 2".encode()); refused("one letter changed on the way: refused", raw[:at_] + b"X" + raw[at_ + 1:]); refused("something else altogether: refused", b"hello" * 5000)
    def made(*names, links={}, form=1):
        b = io.BytesIO(); t = tarfile.open(fileobj=b, mode="w|"); m = {"flow_move": form, "bytes": 1, "nt": False, "projects": [{"entry": {"id": "x"}, "path": "/x"}]}
        for n, data in (("manifest.json", json.dumps(m).encode()), *((n, b"evil") for n in names), ("sums.json", json.dumps({"sums": {}, "links": links}).encode())):
            i = tarfile.TarInfo(n); i.size = len(data); t.addfile(i, io.BytesIO(data))
        t.close(); return b.getvalue()
    refused("another flow's kind: refused", made(form=9))
    (T / "x").write_bytes(made("../evil", "p/0/../../../evil", str(T / "flow-evil"), "p/0/good", links={"p/0/l": "../../..", "p/0/m": "/etc", "h/n": "a"})); s = on("third", WHY.format(at=str(T / "x")))
    ok("a name or link that leaves its folder is never made", s.startswith("IN") and "good" not in s and all(x in s for x in ("../evil", "p/0/l", "p/0/m", "h/n")) and not list(T.rglob("evil")) and not (T / "flow-evil").exists(), s)
    win = "C:\\Users\\阿姨\\code\\shop"
    s = on("third", f"L = {line({'cwd': win + chr(92) + 'a', 'text': win + 'keeper'})!r}.encode(); print(movein._repath(L, [({win!r}, '/home0/x/code/shop')], True).decode())")
    ok("a Windows folder in a chat becomes this computer's, a longer name is let be", json.loads(s) == {"cwd": "/home0/x/code/shop/a" if os.name != "nt" else "/home0/x/code/shop\\a", "text": win + "keeper"}, s)
finally:
    shutil.rmtree(T, ignore_errors=True)
print("all ok" if not bad else f"{len(bad)} BAD"); sys.exit(bool(bad))
