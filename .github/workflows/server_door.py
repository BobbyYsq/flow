"""flow on a server: the board and a product's page at a web address behind a password (run by install.yml on Linux).
The address is https://localhost with a certificate from Caddy's own authority; everything else is the real thing."""
import os
import re
import subprocess
import sys
import time
import threading
import urllib.error
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import tell
from tell import HOME, ok

os.environ["SSL_CERT_FILE"] = str(Path.home() / ".local/share/caddy/pki/authorities/local/root.crt")
AT, SEEN = "https://localhost", {}


class Stay(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a):
        return None


def ask(url, data=None, cookie="", origin=None, json=False):
    """(status, where it sends him, its cookie, the text)"""
    import ssl
    h = {"Cookie": cookie, "User-Agent": "test"}
    if origin:
        h["Origin"] = origin
    if json:
        h.update({"X-Flow-Board": "1", "Content-Type": "application/json"})
    opener = urllib.request.build_opener(Stay, urllib.request.HTTPSHandler(context=ssl.create_default_context()))
    try:
        r = opener.open(urllib.request.Request(url, data=data, headers=h), timeout=20)
    except urllib.error.HTTPError as e:
        r = e
    return r.status, r.headers.get("Location") or "", r.headers.get("Set-Cookie") or "", r.read().decode(errors="replace")


def answers_again():
    """The sign-in page is there at his address, within 20 seconds: a board just started again takes a moment. How long is printed."""
    began = time.time()
    while time.time() - began < 20:
        try:
            if ask(AT + "/")[:2] == (302, AT + "/login"):
                print(f"answers again after {time.time() - began:.1f}s", flush=True)
                return True
        except OSError:
            pass
        time.sleep(0.2)
    return False


def sign_in(password, next_="", origin=AT):
    return ask(AT + "/login", urllib.parse.urlencode({"password": password, "next": next_}).encode(), origin=origin)


class Product(BaseHTTPRequestHandler):
    def do_GET(self):
        SEEN["cookie"] = self.headers.get("Cookie")
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"my product")

    def log_message(self, *a):
        pass


install = [sys.executable, str(HOME / "plugin" / "install.py")]
r = subprocess.run([*install, "public", "flow-test.invalid"], capture_output=True, text=True, encoding="utf-8")
ok("an address that points nowhere is refused, nothing stays open", r.returncode == 1 and ("A 记录" in r.stdout or "A record" in r.stdout) and not (HOME / "login.json").exists(), r.stdout + r.stderr)
r = subprocess.run([*install, "public", "localhost"], capture_output=True, text=True, encoding="utf-8")
m = re.search(r"(?:密码：|Password: )(\S+)", r.stdout)
ok("the door opens and gives a password", r.returncode == 0 and bool(m), r.stdout + r.stderr)
if not m:  # what the web program itself said
    print(subprocess.run(["journalctl", "--user", "-u", "flow3-door.service", "-n", "60", "--no-pager"], capture_output=True, text=True).stdout)
    # and who holds its ports, listening or not (on some of these computers 443 was taken, by nobody that answered)
    print(subprocess.run("sudo ss -tanpe '( sport = :443 or sport = :80 )'; sysctl net.ipv4.ip_local_port_range net.ipv4.ip_unprivileged_port_start; ps -eo pid,ppid,lstart,args | grep -v ' \\[' | tail -60", shell=True, capture_output=True, text=True).stdout, flush=True)
    sys.exit(1)
password, token = m[1], (HOME / "token").read_text().strip()
subprocess.run(["sudo", "sh", "-c", "echo 127.0.0.1 door.flow-test.invalid >> /etc/hosts"], check=True)  # it points here, and no certificate can be had for it
was = [(HOME / f).read_bytes() for f in ("login.json", "caddy/Caddyfile")]
r = subprocess.run([*install, "public", "door.flow-test.invalid"], capture_output=True, text=True, encoding="utf-8")
ok("another address that does not come up leaves this one and its password", r.returncode == 1 and was == [(HOME / f).read_bytes() for f in ("login.json", "caddy/Caddyfile")] and answers_again(), r.stdout + r.stderr)
(HOME / "caddy" / "Caddyfile").write_text("# address: localhost\nlocalhost {\n\treverse_proxy 127.0.0.1:8872\n}\n# as an older flow wrote it\n")
r = subprocess.run([*install], capture_output=True, text=True, encoding="utf-8")
ok("an update writes the door's rules anew and it still answers", "as an older flow" not in (HOME / "caddy" / "Caddyfile").read_text() and answers_again(), r.stdout + r.stderr)
ok("the password is kept only as a hash", password not in (HOME / "login.json").read_text())
ok("without signing in: the sign-in page", ask(AT + "/")[:2] == (302, AT + "/login"), ask(AT + "/"))
ok("the token does not open this door", ask(f"{AT}/?token={token}", cookie=f"flow3={token}")[0] == 302)
ok("no data without signing in", ask(AT + "/api/home")[0] == 401)
ok("a wrong password", sign_in("nope")[0] == 403)
ok("from another site: refused", sign_in(password, origin="https://evil.example")[0] == 403)
s = sign_in(password)
ok("signed in", s[0] == 303 and s[1] == AT + "/" and "Secure" in s[2] and "HttpOnly" in s[2], s)
me = s[2].split(";")[0]
ok("the board opens", ask(AT + "/api/home", cookie=me)[0] == 200)
ok("a change from another site is refused", ask(AT + "/api/settings", b"{}", me, "https://evil.example", True)[0] == 403)
ok("a change from the board's page goes through", ask(AT + "/api/remote", b'{"do":"address"}', me, AT, True)[0] == 200)
ok("not sent on to a strange site after signing in", sign_in(password, "https://localhost.evil.example/")[1] == AT + "/")
p = HTTPServer(("127.0.0.1", 8940), Product)
threading.Thread(target=p.serve_forever, daemon=True).start()
w = ask(AT + "/api/web", b'{"p":"first","port":8940}', me, AT, True)
ok("a product is opened at the address", '"https://localhost:18940/"' in w[3] and '"said": null' in w[3], w)
q = ask("https://localhost:18940/x?y=1")
ok("its page asks to sign in first", q[0] == 302 and q[1] == AT + "/login?next=" + urllib.parse.quote("https://localhost:18940/x?y=1", safe=""), q)
q = ask("https://localhost:18940/x", cookie="a=1; " + me + "; b=2")
ok("signed in: the product", q[0] == 200 and q[3] == "my product", q)
ok("the product never sees the board's cookie", SEEN.get("cookie") and "__Host-flow" not in SEEN["cookie"] and "a=1" in SEEN["cookie"] and "b=2" in SEEN["cookie"], SEEN)
ok("all devices signed out", ask(AT + "/api/remote", b'{"do":"signout"}', me, AT, True)[0] == 200 and ask(AT + "/api/home", cookie=me)[0] == 401)
codes = [sign_in("wrong")[0] for _ in range(6)]
ok("too many wrong tries have to wait, the right one too", codes[-1] == 429 and sign_in(password)[0] == 429, codes)
on = subprocess.run("ss -ltnH", shell=True, capture_output=True, text=True, encoding="utf-8").stdout
ok("the board itself listens on this computer only", not re.search(r"(0\.0\.0\.0|\*|\[::\]):88[67]\d", on), on)
r = subprocess.run([*install, "public", "off"], capture_output=True, text=True, encoding="utf-8")
try:
    ask(AT + "/")
    ok("closed again", False)
except OSError:
    ok("closed again", True)
tell.done()
