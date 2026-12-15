"""Signing in to the board through a public web address (module board-login): one password, sessions on the devices that
gave it, a limit on guesses, and the entrance that asks for them (entrance). Used only for what comes in by that door; on
this computer and in his private network the board's token stays the key.

Kept in HOME, readable by him only: login.json (the address and the password, only as a salted scrypt hash) and
logins.json (one line per device, its secret only as a hash, so this file does not let anyone in)."""
import hashlib
import hmac
import html
import json
import os
import re
import secrets
import threading
import time
from urllib.parse import parse_qs, quote, urlparse

import flowhome  # (server.py put plugin/scripts on the path)
import words

PASSWORD, SESSIONS = flowhome.HOME / "login.json", flowhome.HOME / "logins.json"
COOKIE = "__Host-flow"  # this prefix: browsers take it only over https, for this exact address
DAYS = 90               # a device not used this long signs in again
WRONG = {}              # sender → times of wrong guesses; "" → everyone's
EACH, ALL = (5, 900), (60, 3600)  # guesses, within seconds: one sender, everyone together
LOCK = threading.Lock()


def _read(f):
    try:
        return json.loads(f.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _write(f, d):
    tmp = f.with_name(f.name + ".tmp")
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as out:
        json.dump(d, out)
    os.replace(tmp, f)


def _hash(password, salt):
    return hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), n=2 ** 15, r=8, p=1, maxmem=2 ** 26).hex()


def new_password(address):
    """A fresh password for this web address, told once (who installs reads it); every device signs in again."""
    password = "-".join("".join(secrets.choice("abcdefghjkmnpqrstuvwxyz23456789") for _ in range(4)) for _ in range(4))
    salt = secrets.token_hex(16)
    _write(PASSWORD, {"address": address, "salt": salt, "hash": _hash(password, salt)})
    _write(SESSIONS, {})
    return password


def address():
    """The public web address (https://…) the door is open for, "" while it is closed."""
    return _read(PASSWORD).get("address", "")


def forget():
    PASSWORD.unlink(missing_ok=True)
    SESSIONS.unlink(missing_ok=True)


def _recent(who, span):
    WRONG[who] = [t for t in WRONG.get(who, []) if time.time() - t < span]
    return WRONG[who]


def sign_in(password, sender, device):
    """(a new session's secret, "") or (None, "wrong" | "wait")."""
    with LOCK:  # one guess at a time: they cannot be tried side by side
        if len(_recent(sender, EACH[1])) >= EACH[0] or len(_recent("", ALL[1])) >= ALL[0]:
            return None, "wait"
        p = _read(PASSWORD)
        if not p.get("hash") or not hmac.compare_digest(_hash(password.strip()[:200], p["salt"]), p["hash"]):
            for who in (sender, ""):
                WRONG.setdefault(who, []).append(time.time())
            if len(WRONG) > 5000:  # addresses seen once and never again
                for who in [w for w in WRONG if w and not _recent(w, EACH[1])]:
                    del WRONG[who]
            return None, "wrong"
        secret = secrets.token_urlsafe(32)
        _write(SESSIONS, {**_live(), _key(secret): {"t": time.time(), "device": device[:200]}})
        return secret, ""


def _key(secret):
    return hashlib.sha256(secret.encode()).hexdigest()


def _live():
    return {k: s for k, s in _read(SESSIONS).items() if time.time() - s.get("t", 0) < DAYS * 86400}


def signed_in(secret):
    if not secret:
        return False
    with LOCK:
        live = _live()
        s = live.get(_key(secret))
        if s and time.time() - s["t"] > 3600:  # its use noted once an hour, not at every request
            s["t"] = time.time()
            _write(SESSIONS, live)
        return bool(s)


def devices():
    return len(_live())


def sign_out_all():
    with LOCK:
        _write(SESSIONS, {})


def entrance(Handler):
    """The board's own request handler (server.Handler) behind this sign-in."""
    class PublicHandler(Handler):
        """The same board for what comes in at the public web address (module remote, publicdoor: Caddy hands it on to this
        entrance): a session from the sign-in page instead of the token, which is refused here, and every change must come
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
            return self.send(302, "", extra={"Location": f"{address()}/login"})

        def back(self, want):
            """Where he wanted to go before signing in: only this address or one of its products' ports."""
            return want if re.fullmatch(re.escape(address()) + r"(:\d+)?(/.*)?", want) else address() + "/"

        def do_GET(self):
            url = urlparse(self.path)
            if url.path == "/allowed":  # Caddy asks before it shows a product's page
                if self.authed():
                    return self.send(200, "")
                want = f"https://{self.headers.get('X-Forwarded-Host') or ''}{self.headers.get('X-Forwarded-Uri') or '/'}"
                return self.send(302, "", extra={"Location": f"{address()}/login?next={quote(self.back(want), safe='')}"})
            if url.path == "/login":
                return self.sign_in_page(parse_qs(url.query).get("next", [""])[0])
            return super().do_GET()

        def do_POST(self):
            if self.headers.get("Origin") != address():
                return self.send(403, {"error": "not from the board's page"})
            if urlparse(self.path).path != "/login":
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
            said = {"wrong": words.word("密码不对。"), "wait": words.word("试错太多次了，过 15 分钟再试。")}.get(why, "")
            ask, go = html.escape(words.word("看板的密码")), html.escape(words.word("登录"))
            page = f"""<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>flow</title>
    <link rel="icon" href="/favicon.png"><link rel="apple-touch-icon" href="/icon-180.png"><meta name="color-scheme" content="light dark">
    <style>body{{font:17px -apple-system,system-ui,sans-serif;display:grid;place-items:center;min-height:90vh;margin:0}}form{{width:min(320px,86vw);text-align:center}}
    input,button{{font:inherit;box-sizing:border-box;width:100%;padding:12px 14px;border-radius:12px;border:1px solid #8886;margin-top:12px}}button{{background:#007aff;color:#fff;border:0;font-weight:600}}p{{color:#ff3b30;min-height:1.4em;margin:12px 0 0}}</style>
    <form method="post" action="/login"><img src="/icon-180.png" width="72" height="72" alt="flow" style="border-radius:16px">
    <input type="text" name="username" value="flow" autocomplete="username" hidden><input type="password" name="password" autocomplete="current-password" placeholder="{ask}" aria-label="{ask}" required autofocus>
    <input type="hidden" name="next" value="{html.escape(want)}"><button>{go}</button><p role="alert">{html.escape(said)}</p></form>"""
            return self.send(429 if why == "wait" else 403 if why else 200, page, "text/html; charset=utf-8")
    return PublicHandler
