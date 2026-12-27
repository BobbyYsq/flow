"""Two pretended computers on this machine find each other, pair and send a project over; and what must not happen. No AI
runs. python3 link_walk.py [first of 6 ports]"""
import hashlib, json, os, pathlib, shutil, socket, ssl, subprocess, sys, tempfile, threading, time
ROOT = pathlib.Path(__file__).resolve().parents[1]
if sys.argv[1:] == ["x"]:  # one of the two: each line is a piece of Python; what it leaves in r is answered
    sys.path[:0] = [str(ROOT / "plugin/scripts"), str(ROOT / "plugin/board")]
    import movelink, moving, projectlist  # noqa: F401
    space = {"movelink": movelink, "moving": moving, "projectlist": projectlist}
    for line in sys.stdin:
        space["r"] = None
        try:
            exec(json.loads(line), space)
        except moving.Failed as e:
            space["r"] = {"refused": e.why["key"]}
        print(json.dumps(space["r"], ensure_ascii=False), flush=True)
    sys.exit()
PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8990
T = pathlib.Path(tempfile.mkdtemp(prefix="flow-link-")).resolve(); bad = []
def ok(what, good, more=""):
    print("ok  " if good else "BAD ", what, "" if good else str(more)[:600], flush=True); good or bad.append(what)
class One:
    def __init__(self, name, ports):
        self.me = T / name; (self.me / ".flow3").mkdir(parents=True, exist_ok=True)
        self.p = subprocess.Popen([sys.executable, "-B", __file__, "x"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, encoding="utf-8",
                                  env={**os.environ, "HOME": str(self.me), "USERPROFILE": str(self.me), "FLOW3_HOME": str(self.me / ".flow3"), "PYTHONUTF8": "1", "FLOW_MOVE_PORTS": ports})
    def __call__(self, code):
        self.p.stdin.write(json.dumps(code) + "\n"); self.p.stdin.flush(); return json.loads(self.p.stdout.readline())
    def state(self): return self("r = movelink.state()")
    def until(self, *phases, most=60):
        end = time.time() + most
        while (s := self.state())["phase"] not in phases and time.time() < end: time.sleep(0.05)
        return s
    def code(self):
        self("movelink.receive()"); end = time.time() + 20
        while len((s := self.state()).get("code", "")) != 9 and time.time() < end: time.sleep(0.05)
        return s["code"]
    def files(self): return [p for p in self.me.rglob("*") if p.is_file() and ".flow3" not in p.parts]
def proxy(port, to, seen, change=None):
    """Passes bytes on between the two, keeping them in seen."""
    d = socket.create_server(("127.0.0.1", port))
    def go():
        a, _ = d.accept(); d.close(); b = socket.create_connection(("127.0.0.1", to))
        def one(x, y):
            try:
                while data := x.recv(65536): seen.append(data); y.sendall(data)
            except OSError: pass
            finally:
                for z in (x, y):
                    try: z.shutdown(socket.SHUT_RDWR)
                    except OSError: pass
        [threading.Thread(target=one, args=xy, daemon=True).start() for xy in ((a, b), (b, a))]
    threading.Thread(target=go, daemon=True).start()
WRONG = "配对码对不上"
a, b, c, d, e, f = (PORT + i for i in range(6))
try:
    old, new = One("old", f"{a}:{b}"), One("new", f"{b}:{a}")
    shop = old.me / "code/shop"; shop.mkdir(parents=True); (shop / "a.txt").write_text("PLAIN-WORDS-OF-HIS"); (shop / "big.bin").write_bytes(os.urandom(300 << 20))
    (old.me / ".flow3/projects.json").write_text(json.dumps([{"id": "shop", "name": "shop", "path": str(shop)}]))
    go = lambda code, at="": old(f"movelink.send(['shop'], False, {code!r}, {at!r})")
    code = new.code(); ok("the new one shows a code of eight", len(code) == 9 and code[4] == "-", code)
    ok("too short a code is refused at once", (go("ABC") or {}).get("refused", "").startswith("配对码是 8 位"))
    other = "".join("A" if x != "A" else "B" for x in code.replace("-", ""))
    go(other); s = old.until("failed", "done"); ok("a wrong code: said so, nothing went", s["phase"] == "failed" and s["why"]["key"].startswith(WRONG) and not new.files(), s)
    ok("the new one still waits, with the same code", new.state().get("code") == code)
    for _ in range(4): go(other); old.until("failed", "done")
    now = new.state().get("code"); ok("five wrong ones: another code", now and now != code, now)
    go(code); s = old.until("failed", "done"); ok("the code from before is worth nothing", s["phase"] == "failed" and not new.files(), s)
    t = time.time(); go(now.lower().replace("-", " ")); s, n = old.until("failed", "done"), new.until("failed", "done")
    ok(f"the right one, typed small and with a space: 300 MB over in {time.time() - t:.1f} s", s["phase"] == n["phase"] == "done" and (new.me / "code/shop/a.txt").read_text() == "PLAIN-WORDS-OF-HIS" and hashlib.sha256((new.me / "code/shop/big.bin").read_bytes()).digest() == hashlib.sha256((shop / "big.bin").read_bytes()).digest(), (s, n))
    ok("both said how far it was", s["done"] == s["total"] == n["done"] > 300 << 20, (s, n)); ok("on the new one's board", new("r = [p['path'] for p in projectlist.projects()]") == [str(new.me / "code/shop")])

    (shop / "big.bin").unlink(); seen = []; now = new.code(); proxy(c, b, seen); dead = One("alone", f"{d}:{e}")  # `dead` calls where nobody is: only the typed address is left
    (dead.me / ".flow3/projects.json").write_text((old.me / ".flow3/projects.json").read_text())
    dead(f"movelink.send(['shop'], False, {now!r}, '127.0.0.1:{c}')"); s, n = dead.until("failed", "done"), new.until("failed", "done"); raw = b"".join(seen)
    ok("found by the address he typed", s["phase"] == n["phase"] == "done" and (new.me / "code/shop-2/a.txt").exists(), (s, n))
    ok("on the way nothing can be read", len(raw) > 2000 and not [w for w in (b"PLAIN-WORDS", b"manifest", b"shop", b"proof") if w in raw])

    # one who pretends to be the new computer
    key, cert = T / "k.pem", T / "c.pem"; subprocess.run(["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-keyout", key, "-out", cert, "-days", "2", "-subj", "/CN=flow"], capture_output=True, check=True)
    tls = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER); tls.load_cert_chain(cert, key)
    def line(s):
        out = b""
        while not out.endswith(b"\n") and (x := s.recv(1)): out += x
        return out
    def false_new(port, got, real=None):
        door = socket.create_server(("127.0.0.1", port))
        def go_():
            s = tls.wrap_socket(door.accept()[0], server_side=True); door.close()
            if real:  # in between: what the true one says is passed on, and what the old one says to it
                plain = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT); plain.check_hostname = False; plain.verify_mode = ssl.CERT_NONE; r = plain.wrap_socket(socket.create_connection(("127.0.0.1", real)))
                s.sendall(line(r)); x = line(s); got.append(x); r.sendall(x); s.sendall(line(r))
            else:
                s.sendall(json.dumps({"id": "z", "salt": "00" * 16, "n": "11" * 16}).encode() + b"\n"); got.append(line(s)); s.sendall(json.dumps({"proof": json.loads(got[0])["proof"]}).encode() + b"\n")
            s.settimeout(3)
            try:
                while data := s.recv(65536): got.append(data)
            except OSError: pass
        threading.Thread(target=go_, daemon=True).start()
    for what, real in (("one who only pretends to be the new computer", None), ("one who sits in between, with the right code on both sides", b)):
        now, had, got = new.code(), len(new.files()), []; false_new(f, got, real and new('r = movelink.NOW.port'))  # Windows: another port while the last door closes
        dead(f"movelink.send(['shop'], False, {now!r}, '127.0.0.1:{f}')"); s = dead.until("failed", "done"); time.sleep(0.3)
        ok(f"{what}: gets nothing of his", s["phase"] == "failed" and s["why"]["key"].startswith(WRONG) and len(got) == 1 and len(new.files()) == had, (s, got)); new("movelink.stop()"); new.until("")

    (shop / "big.bin").write_bytes(os.urandom(1 << 20) * 1500); had = len(new.files()); now = new.code(); go(now)
    while old.state()["done"] < 50 << 20: time.sleep(0.01)
    ok("a second move while one is on its way is refused", (old("movelink.send(['shop'], False, 'AAAAAAAA')") or {}).get("refused", "").startswith("正在搬")); old.p.kill()
    s = new.until("failed", "done"); left = [p for p in new.files()]; ok("the old one goes off in the middle: said, and nothing half done is left", s["phase"] == "failed" and len(left) == had, (s, len(left), had))
    old = One("old", f"{a}:{b}"); now = new.code(); go(now)
    while old.state()["done"] < 50 << 20: time.sleep(0.01)
    old("movelink.stop()"); s, n = old.until("", "failed", "done"), new.until("failed", "done"); ok("he stops it: the same", s["phase"] == "" and n["phase"] == "failed" and len(new.files()) == had, (s, n))
    now = new.code(); go(now); s, n = old.until("failed", "done"), new.until("failed", "done"); ok("and it can be done again", s["phase"] == n["phase"] == "done", (s, n))

    (shop / "big.bin").unlink(); put = T / "stick"; put.mkdir(); old(f"movelink.to_file(['shop'], False, {str(put)!r})"); s = old.until("failed", "done"); file = list(put.iterdir())
    ok("as a file: whole, only he can read it", s["phase"] == "done" and len(file) == 1 and file[0].suffix == ".flowmove" and (os.name == "nt" or file[0].stat().st_mode & 0o77 == 0), (s, file))
    third = One("third", f"{c}:{d}"); third(f"movelink.from_file({str(file[0])!r})"); s = third.until("failed", "done"); ok("and taken in from it", s["phase"] == "done" and (third.me / "code/shop/a.txt").exists(), s)
    old(f"movelink.to_file(['shop'], False, {str(T / 'nowhere')!r})"); s = old.until("failed", "done"); ok("no such folder: said", s["phase"] == "failed" and s["why"]["key"].startswith("找不到"), s)
finally:
    [x.p.kill() for x in list(locals().values()) if isinstance(x, One)]; shutil.rmtree(T, ignore_errors=True)
print("all ok" if not bad else f"{len(bad)} BAD"); sys.exit(bool(bad))
