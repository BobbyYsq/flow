"""flow's board: a front end only.

It shows the project's flow files and passes his words to the project's AI chat (Claude Code or Codex, his choice),
streaming the reply back. Here is only the door (module board-server): who may come in, how an answer and a file are sent,
the page's own files, and the start of the background loops other modules own. What each address of the page answers is in
answers_project.py, answers_chat.py and answers_flow.py, each with its own table (LOOK, DO, TAKE); only the page itself, its
files and /api/version are answered here. The sign-in page of the public door (login.py) stands in front of this Handler
and replaces some of its steps: the ones marked "login.py replaces this".

Home: ~/.flow3 (FLOW3_HOME): projects.json, settings.json, token, chats/<project>/.
Access: a token given once as ?token= and kept in a cookie; listens on localhost and his Tailscale address.
"""
import gzip
import html
import json
import mimetypes
import os
import re
import socket
import sys
import threading
import time
import traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import quote, unquote, parse_qs, urlparse

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import answers_chat  # noqa: E402
import answers_flow  # noqa: E402
import answers_project  # noqa: E402
import ais_setup  # noqa: E402
import chatjobs  # noqa: E402
import chatproj  # noqa: E402
import documents  # noqa: E402
import feedback  # noqa: E402
import flowhome  # noqa: E402
import login  # noqa: E402
import notices  # noqa: E402
import practice  # noqa: E402
import publicdoor  # noqa: E402
import remote  # noqa: E402
import store  # noqa: E402
import turns  # noqa: E402
import update  # noqa: E402
import vitals  # noqa: E402
import words  # noqa: E402
from boarddata import BOARD, at_work, version  # noqa: E402
from flowhome import PORT  # noqa: E402
from flowhome import token  # noqa: E402
from uploads import UPLOAD_MAX, cleaner, shown_name  # noqa: E402
from msg import refusal  # noqa: E402



def _together(*parts):
    """The addresses of every answers module in one table; the same one twice would silently hide the first: the board does not start."""
    twice = [a for i, one in enumerate(parts) for a in one if any(a in other for other in parts[:i])]
    if twice:
        raise ValueError(f"two answers for the same address: {', '.join(twice)}")
    return {a: does for one in parts for a, does in one.items()}


LOOK = _together(answers_project.LOOK, answers_chat.LOOK, answers_flow.LOOK)  # what the page reads: address → who answers
DO = _together(answers_project.DO, answers_chat.DO, answers_flow.DO, {"/api/practice": practice.start})  # what he does there
TAKE = _together(answers_project.TAKE, answers_chat.TAKE)  # where he sends a file (raw bytes): address → (who answers, what he is told when it is too big)
STATIC = {"/manifest.webmanifest": ("manifest.webmanifest", "application/manifest+json"),
          "/icon-180.png": ("icon-180.png", "image/png"), "/logo.svg": ("logo.svg", "image/svg+xml"), "/wordmark.svg": ("wordmark.svg", "image/svg+xml"), "/favicon.png": ("favicon.png", "image/png"), "/icon-512.png": ("icon-512.png", "image/png"),
          "/sw.js": ("sw.js", "text/javascript"),  # at the top, so it speaks for every page (notices)
          "/elk.js": ("vendor/elk.bundled.js", "text/javascript"),
          "/idiomorph.js": ("vendor/idiomorph.min.js", "text/javascript"),
          # what the viewer draws files with, loaded only when such a file is opened (viewer.js)
          "/pdf.js": ("vendor/pdf.min.mjs", "text/javascript"), "/pdf.worker.js": ("vendor/pdf.worker.min.mjs", "text/javascript"),
          "/xlsx.js": ("vendor/xlsx.full.min.js", "text/javascript"), "/jszip.js": ("vendor/jszip.min.js", "text/javascript"),
          "/qrcode.js": ("vendor/qrcode.mjs", "text/javascript"),
          "/docx.js": ("vendor/docx-preview.min.js", "text/javascript")}


PAGE_FILE = re.compile(r"^/board/([a-z]+\.(?:js|css))$")


def page_version():
    """When the page last changed, any of its files: an open page reloads itself when this moves (a change to one of
    its scripts alone must reach a phone left open too)."""
    return str(max(f.stat().st_mtime for f in BOARD.iterdir() if f.suffix in (".html", ".js", ".css")))


def libs():
    """Which vendor/ files these are: in every address the page asks them by (core.js lib), so a browser that keeps them
    for a year asks anew once one of them was replaced."""
    return str(int(max(f.stat().st_mtime for f in (BOARD / "vendor").iterdir())))


def own_version(f):
    """Which one of a page file this is: in the address the page asks it by, so a browser keeps it for a year and asks anew only for the ones that changed."""
    s = f.stat()
    return f"{s.st_mtime_ns:x}-{s.st_size:x}"


def the_page():
    """index.html with every program and style of the board asked for by its version. The programs through the page's import map, so
    `import "./core.js"` in any of them, and a browser too old for such a map, still mean the one same file."""
    page = chatproj.on_page((BOARD / "index.html").read_bytes().replace(b"{libs}", libs().encode()))
    programs = {f"/board/{f.name}": f"/board/{f.name}?v={own_version(f)}" for f in sorted(BOARD.glob("*.js")) if PAGE_FILE.match(f"/board/{f.name}")}
    page = re.sub(rb' type="module" src="(/board/[a-z]+\.js)"></script>', rb' type="module">import "\1"</script>', page)  # an address in a script tag does not go through the map
    page = page.replace(b"<script", b'<script type="importmap">' + json.dumps({"imports": programs}).encode() + b"</script>\n<script", 1)  # before any program
    return re.sub(rb'(href|src)="/board/([a-z]+\.(?:css|js))"', lambda m: b'%s="/board/%s?v=%s"' % (m[1], m[2], own_version(BOARD / m[2].decode()).encode()), page)


NAME = re.compile(r"^[\w.\-]{1,64}$")
SHOWN = {*documents.PICTURES.values(), "application/pdf", "text/plain", "text/markdown"}  # files opened in the page (svg: a logo, shown as a picture; see send_file)
PACKED = re.compile(r"text/|application/(json|manifest\+json)|image/svg")  # what packing makes much smaller: words, not pictures
BODY_MAX = 1_000_000  # bytes of one thing he does (his longest text, answers_chat.TEXT_MAX letters, is up to three bytes a letter)


class Handler(BaseHTTPRequestHandler):
    server_version = "flow-board"

    def log_message(self, *args):
        pass

    def handle_one_request(self):
        try:
            super().handle_one_request()
        except store.Broken as e:  # nothing was changed: he is told which file, instead of an empty board
            self.send(500, refusal("flow 存东西的一个文件坏了，读不出来：{file}。flow 没有改动它。把它修好，或者挪走它，flow 会重新建一个空的。", file=flowhome.tilde(e.path)))

    def authed(self):
        """"ok", "new" (the token came in the address: a cookie is set) or "". login.py replaces this."""
        q = parse_qs(urlparse(self.path).query)
        tok = token()
        if q.get("token", [""])[0] == tok:
            return "new"
        cookie = self.headers.get("Cookie") or ""
        return "ok" if f"flow3={tok}" in cookie else ""

    def not_in(self, url):
        """What someone who may not come in is sent. login.py replaces this."""
        said = words.word("请用带口令的地址打开看板（在电脑终端里运行 {cmd} 可以看到）。", cmd="\0")  # \0: where the command goes
        return self.send(401, "<meta name=viewport content='width=device-width'><p style='font:17px -apple-system;padding:2em'>"
                              + html.escape(said).replace("\0", "<code>" + html.escape(flowhome.line("url")) + "</code>"),
                         "text/html; charset=utf-8")

    def send(self, code, body, ctype="application/json; charset=utf-8", extra=None):
        """Every answer goes out here. login.py replaces this (it adds its own headers and calls this one)."""
        if isinstance(body, (dict, list)):
            body = json.dumps(body, ensure_ascii=False)
        data = body.encode("utf-8") if isinstance(body, str) else body
        packed = len(data) > 1400 and PACKED.match(ctype) and "gzip" in (self.headers.get("Accept-Encoding") or "")  # less than one parcel of the network gains nothing
        if packed:
            data = gzip.compress(data, 5)
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        if packed:
            self.send_header("Content-Encoding", "gzip")
            self.send_header("Vary", "Accept-Encoding")
        self.send_header("Content-Length", str(len(data)))
        extra = dict(extra or {})
        self.send_header("Cache-Control", extra.pop("Cache-Control", "no-store"))
        for k, v in extra.items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(data)

    def send_file(self, f, name=None, data=None):
        """One of his files for the page (a path, or its name and bytes): shown when the page can show it safely, else
        downloaded."""
        if not f and data is None:
            return self.send(404, {"error": "gone"})
        name, data = (name, data) if data is not None else (f.name, f.read_bytes())
        ctype = documents.PICTURES.get(Path(name).suffix.lower()) or mimetypes.guess_type(name)[0] or ""  # a picture as filekinds.js names it
        if ctype not in SHOWN:  # anything that could run in the page (html) is downloaded, never opened here
            return self.send(200, data, "application/octet-stream", {
                "Content-Disposition": "attachment; filename*=UTF-8''" + quote(shown_name(name)), "X-Content-Type-Options": "nosniff"})
        # an svg can carry a script: the page shows it as a picture (<img>, where scripts never run), and this header
        # keeps one opened on its own from running anything either
        guard = {"Content-Security-Policy": "default-src 'none'; style-src 'unsafe-inline'; img-src data:; sandbox"} if ctype == "image/svg+xml" else {}
        return self.send(200, data, ctype, {"Cache-Control": "private, max-age=86400", "X-Content-Type-Options": "nosniff", **guard})

    def do_GET(self):  # login.py stands around this and do_POST
        self.url = url = urlparse(self.path)
        own = PAGE_FILE.match(url.path)  # the page's own code and styles (plugin/board/*.js, *.css): public, as the plugin is
        if own and (BOARD / own[1]).is_file():
            f = BOARD / own[1]
            now, data = own_version(f), f.read_bytes()
            kept = url.query == f"v={now}" and own_version(f) == now  # asked by another version, or replaced this very moment: never kept under a wrong name
            return self.send(200, data, "text/css" if own[1].endswith(".css") else "text/javascript", {"Cache-Control": "max-age=31536000, immutable"} if kept else None)
        if url.path in STATIC:
            name, ctype = STATIC[url.path]
            cache = {"Cache-Control": "max-age=31536000, immutable"} if name.startswith("vendor/") else None
            return self.send(200, (BOARD / name).read_bytes(), ctype, cache)
        auth = self.authed()
        if not auth:
            return self.not_in(url)
        # a device is remembered for a year from the last time it opened the page, so one in use never scans again. Only one that
        # brought the token itself: who comes in by the public door (login.py) is "ok" too, and is never handed it
        knows = auth == "new" or f"flow3={token()}" in (self.headers.get("Cookie") or "")
        extra = {"Set-Cookie": f"flow3={token()}; Path=/; Max-Age=31536000; SameSite=Lax; HttpOnly"} if knows else None
        q = parse_qs(url.query)
        pid = q.get("p", [""])[0]
        # one page per project: /p/<project> is the same page; the page reads the project from its address
        if url.path == "/" or (url.path.startswith("/p/") and (NAME.match(unquote(url.path[3:])) or practice.mine(unquote(url.path[3:])))):
            return self.send(200, the_page(), "text/html; charset=utf-8", extra)
        if url.path == "/api/version":
            # page: the board page itself; an open page whose flow was updated reloads, so it never runs old code
            asks, since = (lambda k: q.get(k, [""])[0][:64]), q.get("since", [""])[0]
            told = notices.beat(asks("me"), asks("at"), asks("front") == "1", int(asks("idle")) if re.fullmatch(r"\d{1,9}", asks("idle")) else 0, int(since) if re.fullmatch(r"-?\d{1,18}", since) else None)
            return self.send(200, {"v": version(pid or None), "page": page_version(), "told": told})
        look = practice.mine(pid) and practice.LOOK.get(url.path) or LOOK.get(url.path)
        return look(self, pid, q) if look else self.send(404, {"error": "not found"})

    def do_POST(self):
        if self.authed() != "ok" or self.headers.get("X-Flow-Board") != "1":
            return self.send(401, {"error": "not allowed"})
        self.url = url = urlparse(self.path)
        try:
            n = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            return self.send(400, {"error": "bad body"})
        if url.path in TAKE:
            return self.take_file(url, n, *TAKE[url.path])
        try:
            body = json.loads(self.rfile.read(min(n, BODY_MAX)) or b"{}")
        except ValueError:
            return self.send(400, {"error": "bad body"})
        pid = str(body.get("p", ""))
        if practice.mine(pid):
            return practice.do(self, url.path, body)
        do = DO.get(url.path)
        return do(self, pid, body) if do else self.send(404, {"error": "not found"})

    def take_file(self, url, n, take, too_big):
        """A file he sends, n bytes: its project and its name are in the address."""
        q = parse_qs(url.query)
        pid, name = q.get("p", [""])[0], q.get("name", ["file"])[0]
        if practice.mine(pid):
            self.close_connection = True  # the body is not read
            return self.send(400, refusal("这是练习，这一下只看不做。"))
        if n > UPLOAD_MAX:
            self.close_connection = True  # the body is not read
            return self.send(413, too_big(name))
        return take(self, pid, name, self.rfile.read(n))


class Door(ThreadingHTTPServer):
    request_queue_size = 128  # a page asks for dozens of files at once; Python lets 5 wait and the system turns the rest away


class OwnDoor(Door):
    """At a file in flow's own folder that only he can open (publicdoor.ENTRANCE)."""
    address_family = getattr(socket, "AF_UNIX", None)  # Windows has none, and no public door

    def server_bind(self):
        at = Path(self.server_address)
        at.parent.mkdir(parents=True, exist_ok=True)
        at.unlink(missing_ok=True)  # left by the board before this one
        self.socket.bind(str(at))
        at.chmod(0o600)
        self.server_name, self.server_port = "flow", 0


def entrance():
    try:
        s = OwnDoor(str(publicdoor.ENTRANCE), login.entrance(Handler))
    except OSError as e:  # the address then leads nowhere: shut, not open
        return print(f"the public door cannot be served: {e}", file=sys.stderr, flush=True)
    s.handle_error = lambda *_: (traceback.print_exc(), feedback.error())
    threading.Thread(target=s.serve_forever, daemon=True).start()


def listen(addr, port=PORT, handler=Handler):
    """One more address the board answers on."""
    try:
        s = Door((addr, port), handler)
        s.handle_error = lambda *_: (traceback.print_exc(), feedback.error())
    except OSError as e:
        print(f"cannot listen on {addr}:{port}: {e}", file=sys.stderr, flush=True)
        return False
    threading.Thread(target=s.serve_forever, daemon=True).start()
    print(f"board on http://{addr}:{port}/", flush=True)
    return True


def lasting(run, *args):
    """One of the board's watchers, on a thread of its own. What it did not foresee is told like any error of flow, and it goes on: one
    that ended would be missed by nobody, while the pages still say that it looks."""
    def go():
        while True:
            try:
                return run(*args)
            except Exception:
                traceback.print_exc()
                feedback.error()
                time.sleep(60)
    threading.Thread(target=go, daemon=True).start()


def serve():
    login.check(Handler)
    token()
    ais_setup.find_programs()
    turns.resume_all()
    lasting(cleaner)  # attachments past their days (module board-uploads)
    lasting(feedback.watch)
    lasting(update.watch, answers_flow.at_rest)
    lasting(chatjobs.watch)  # what waits for a chat's turn (module chat-jobs)
    lasting(notices.watch, version, at_work)
    lasting(vitals.watch)  # the projects' numbers (module vitals)
    on, awake = set(), False
    if not listen("127.0.0.1"):
        return 1
    if login.address() and not flowhome.second():  # nobody gets in there before a password is made
        entrance()
    try:
        while True:  # his network may come later than the board (he sets up his phone, the computer just started)
            on |= {a for a in remote.addresses()[1:] if a not in on and listen(a)}
            if not awake and remote.address(PORT):
                awake = True
                lasting(remote.stay_awake)
            time.sleep(60)
    except KeyboardInterrupt:
        return 0


if __name__ == "__main__":
    os.umask(0o077)  # everything the board writes (his chats, AI output, settings) is readable by him only
    sys.exit(serve())
