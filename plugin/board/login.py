"""Signing in to the board through a public web address (module board-login): one password, sessions on the devices that
gave it, a limit on guesses, and the entrance that asks for them (entrance). Used only for what comes in by that door; on
this computer and in his private network the board's token stays the key.

Kept in HOME, readable by him only: login.json (the password, only as a salted scrypt hash) and logins.json (one line per
device, its secret only as a hash, so this file does not let anyone in). Which address the door is at is the door's own to
say (publicdoor.name)."""
import hashlib
import hmac
import html
import re
import secrets
import threading
import time
from urllib.parse import parse_qs, quote, urlparse

import publicdoor  # (server.py put plugin/scripts on the path)
from flowhome import LOGIN as PASSWORD, LOGINS as SESSIONS
from publicdoor import ALLOWED, COOKIE, SIGN_IN
import store
import words

DAYS = 90               # a device not used this long signs in again
WRONG = {}              # sender → times of wrong guesses; "" → everyone's
EACH, ALL = (5, 900), (60, 3600)  # guesses, within seconds: one sender, everyone together. The page says EACH's wait; when ALL is what holds him it can be longer (known, flow/overview.md)
LOCK = threading.Lock()  # one guess at a time. The list of devices has the file's own lock (store.change): webaddress.py, another program, empties it


def _hash(password, salt):
    return hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), n=2 ** 15, r=8, p=1, maxmem=2 ** 26).hex()


def new_password():
    """A fresh password, told once (who installs reads it); every device signs in again."""
    password = "-".join("".join(secrets.choice("abcdefghjkmnpqrstuvwxyz23456789") for _ in range(4)) for _ in range(4))
    salt = secrets.token_hex(16)
    store.save(PASSWORD, {"address": address(), "salt": salt, "hash": _hash(password, salt)})  # address: read only by a version before 3.30, should one be put back
    sign_out_all()
    return password


def address():
    """The public web address (https://…) the door is at, "" while there is none. Without a password, or with a damaged file of
    it, nobody gets in."""
    return f"https://{publicdoor.name()}" if publicdoor.name() else ""


def forget():
    store.remove(PASSWORD)
    store.remove(SESSIONS)


def _recent(who, span):
    WRONG[who] = [t for t in WRONG.get(who, []) if time.time() - t < span]
    return WRONG[who]


def sign_in(password, sender, device):
    """(a new session's secret, "") or (None, "wrong" | "wait")."""
    with LOCK:  # one guess at a time: they cannot be tried side by side
        if len(_recent(sender, EACH[1])) >= EACH[0] or len(_recent("", ALL[1])) >= ALL[0]:
            return None, "wait"
        p = store.load(PASSWORD, {}, lost_ok=True)
        if not p.get("hash") or not hmac.compare_digest(_hash(password.strip()[:200], p["salt"]), p["hash"]):
            for who in (sender, ""):
                WRONG.setdefault(who, []).append(time.time())
            if len(WRONG) > 5000:  # addresses seen once and never again
                for who in [w for w in WRONG if w and not _recent(w, EACH[1])]:
                    del WRONG[who]
            return None, "wrong"
        secret = secrets.token_urlsafe(32)
        def let_in(_):  # unless the password was changed while this one was looked at
            same = store.load(PASSWORD, {}, lost_ok=True).get("hash") == p["hash"]
            return {**_live(), _key(secret): {"t": time.time(), "device": device[:200]}} if same else None
        return (secret, "") if _key(secret) in store.change(SESSIONS, let_in, {}, lost_ok=True) else (None, "wrong")


def _key(secret):
    return hashlib.sha256(secret.encode()).hexdigest()


def _live():
    return {k: s for k, s in store.load(SESSIONS, {}, lost_ok=True).items() if time.time() - s.get("t", 0) < DAYS * 86400}


def signed_in(secret):
    if not secret:
        return False
    me = _key(secret)
    s = _live().get(me)
    if s and time.time() - s["t"] > 3600:  # its use noted once an hour, not at every request
        s = store.change(SESSIONS, lambda _: {**live, me: {**live[me], "t": time.time()}} if me in (live := _live()) else None, {}, lost_ok=True).get(me)
    return bool(s)


def devices():
    return len(_live())


def sign_out_all():
    store.change(SESSIONS, lambda _: {}, {}, lost_ok=True)


def check(Handler):
    """entrance replaces steps of the board's handler by name: a renamed one is found when any board starts (server.serve),
    not only where there is a public web address."""
    lost = [step for step in ("authed", "not_in", "send", "do_GET", "do_POST") if not callable(getattr(Handler, step, None))]
    if lost:  # a renamed step would no longer be replaced below, and the door would ask for the token
        raise TypeError(f"server.Handler has no {', '.join(lost)}: login.entrance replaces it by name")


def entrance(Handler):
    """The board's own request handler (server.Handler) behind this sign-in."""
    class PublicHandler(Handler):
        """The same board for what comes in at the public web address (module remote, publicdoor: Caddy hands it on to this
        entrance). It replaces steps of server.Handler by name: authed, not_in and send, with do_GET and do_POST around
        them (each is marked there). A session from the sign-in page instead of the token, which is refused here, and every change must come
        from the board's own page (Origin)."""

        def secret(self):
            m = re.search(rf"(?:^|; ?){COOKIE}=([\w-]+)", self.headers.get("Cookie") or "")
            return m[1] if m else ""

        def authed(self):
            return "ok" if signed_in(self.secret()) else ""

        def send(self, code, body, ctype="application/json; charset=utf-8", extra=None):
            return super().send(code, body, ctype, {"Strict-Transport-Security": "max-age=31536000", "X-Frame-Options": "SAMEORIGIN",
                                                    "X-Content-Type-Options": "nosniff", "Referrer-Policy": "same-origin", **(extra or {})})

        def not_in(self, url):
            if url.path.startswith("/api/"):
                return self.send(401, {"error": "not allowed"})
            return self.send(302, "", extra={"Location": f"{address()}{SIGN_IN}"})

        def back(self, want):
            """Where he wanted to go before signing in: only this address or one of its products' ports."""
            return want if re.fullmatch(re.escape(address()) + r"(:\d+)?(/.*)?", want) else address() + "/"

        def do_GET(self):
            url = urlparse(self.path)
            if url.path == ALLOWED:  # Caddy asks before it shows a product's page
                if self.authed():
                    return self.send(200, "")
                want = f"https://{self.headers.get('X-Forwarded-Host') or ''}{self.headers.get('X-Forwarded-Uri') or '/'}"
                return self.send(302, "", extra={"Location": f"{address()}{SIGN_IN}?next={quote(self.back(want), safe='')}"})
            if url.path == SIGN_IN:
                return self.sign_in_page(parse_qs(url.query).get("next", [""])[0])
            return super().do_GET()

        def do_POST(self):
            if self.headers.get("Origin") != address():
                return self.send(403, {"error": "not from the board's page"})
            if urlparse(self.path).path != SIGN_IN:
                return super().do_POST()
            n = self.headers.get("Content-Length") or ""
            if not n.isdigit() or int(n) > 4000:
                return self.send(400, {"error": "bad body"})
            form = parse_qs(self.rfile.read(int(n)).decode("utf-8", errors="replace"))
            sender = (self.headers.get("X-Forwarded-For") or "").rsplit(",", 1)[-1].strip()  # the last one is what Caddy itself saw
            secret, why = sign_in(form.get("password", [""])[0], sender or "?", self.headers.get("User-Agent") or "")
            want = form.get("next", [""])[0]
            if not secret:
                return self.sign_in_page(want, why)
            return self.send(303, "", extra={"Location": self.back(want),
                                             "Set-Cookie": f"{COOKIE}={secret}; Path=/; Max-Age={DAYS * 86400}; Secure; HttpOnly; SameSite=Lax"})

        def sign_in_page(self, want, why=""):
            said = {"wrong": words.word("密码不对。"), "wait": words.word("试错太多次了，过 {n} 分钟再试。", n=EACH[1] // 60)}.get(why, "")
            ask, go = html.escape(words.word("看板的密码")), html.escape(words.word("登录"))
            page = f"""<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>flow</title>
    <link rel="icon" href="/favicon.png"><link rel="apple-touch-icon" href="/icon-180.png"><meta name="color-scheme" content="light dark">
    <style>body{{font:17px -apple-system,system-ui,sans-serif;display:grid;place-items:center;min-height:90vh;margin:0}}form{{width:min(320px,86vw);text-align:center}}
    input,button{{font:inherit;box-sizing:border-box;width:100%;padding:12px 14px;border-radius:12px;border:1px solid #8886;margin-top:12px}}button{{background:#007aff;color:#fff;border:0;font-weight:600}}p{{color:#ff3b30;min-height:1.4em;margin:12px 0 0}}</style>
    <form method="post" action="{SIGN_IN}"><img src="/icon-180.png" width="72" height="72" alt="flow" style="border-radius:16px">
    <input type="text" name="username" value="flow" autocomplete="username" hidden><input type="password" name="password" autocomplete="current-password" placeholder="{ask}" aria-label="{ask}" required autofocus>
    <input type="hidden" name="next" value="{html.escape(want)}"><button>{go}</button><p role="alert">{html.escape(said)}</p></form>"""
            return self.send(429 if why == "wait" else 403 if why else 200, page, "text/html; charset=utf-8")
    return PublicHandler
