"""His phones that want to be told (module notices): which they are, and waking one. A phone can only be reached through its
maker's server (Apple's for an iPhone, Google's for Chrome on Android), as for every app. What goes there says nothing: no title, no
text, no project; the phone wakes and asks this computer itself (board/sw.js). The waking is signed with a key made here
(VAPID, RFC 8292), so nobody else can wake it."""
import base64
import json
import os
import re
import subprocess
import tempfile
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path
from urllib.parse import urlparse

import flowhome
import store
from msg import msg

FILE = flowhome.HOME / "phones.json"
MAKERS = re.compile(r"([a-z0-9-]+\.)*push\.apple\.com|fcm\.googleapis\.com")  # only there: the address comes from outside
TEST = os.environ.get("FLOW_PUSH", "")  # a test's own server
WHO, KEEP, MOST = "https://github.com/BobbyYsq/flow", 4 * 3600, 20  # whom the maker may ask (never he); seconds it is kept for a phone that is off; phones


def _b64(raw):
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode()


def _openssl(args, given, key=None):
    program = flowhome.openssl()
    if not program:
        raise OSError("no openssl")
    with tempfile.TemporaryDirectory(prefix="flow-key-") as d:
        if key:
            at = Path(d) / "k.pem"
            at.write_text(key)
            args = [str(at) if a == "KEY" else a for a in args]
        r = subprocess.run([program, *args], input=given, capture_output=True, timeout=30)
    if r.returncode:
        raise OSError(r.stderr.decode(errors="replace")[-200:])
    return r.stdout


def _key():
    """This computer's own key, made the first time."""
    made = store.load(FILE, {}).get("key")
    if made:
        return made
    fresh = _openssl(["ecparam", "-name", "prime256v1", "-genkey", "-noout"], b"").decode()
    store.change(FILE, lambda d: {**d, "key": d.get("key") or fresh}, {})
    return store.load(FILE, {})["key"]


def public():
    """The half of it a phone is given when it signs up."""
    return _b64(_openssl(["ec", "-in", "KEY", "-pubout", "-outform", "DER"], b"", _key())[-65:])


def _signed(end):
    at = urlparse(end)
    said = ".".join(_b64(json.dumps(x, separators=(",", ":")).encode()) for x in ({"typ": "JWT", "alg": "ES256"}, {"aud": f"{at.scheme}://{at.netloc}", "exp": int(time.time()) + 12 * 3600, "sub": WHO}))
    der, i, out = _openssl(["dgst", "-sha256", "-sign", "KEY"], said.encode(), _key()), 2, b""
    for _ in "rs":  # two numbers, each with its length before it; what is asked for is 32 bytes of each
        n = der[i + 1]
        out += der[i + 2:i + 2 + n].lstrip(b"\0").rjust(32, b"\0")
        i += 2 + n
    return f"vapid t={said}.{_b64(out)}, k={public()}"


def refused():
    """The phones whose maker did not take the waking for signed by who they signed up with, till they sign up again: {address: what it said}."""
    return dict(store.load(FILE, {}).get("refused") or {})


def _note_refused(end, why):
    """why "": it was taken. Written only when that is news."""
    if refused().get(end, "") != why:
        store.change(FILE, lambda d: {**d, "refused": {k: v for k, v in {**(d.get("refused") or {}), end: why}.items() if v and k in (d.get("phones") or [])}}, {})


def ends():
    return list(store.load(FILE, {}).get("phones") or [])


def allowed(end):
    at = urlparse(end)
    return len(end) < 1000 and (at.scheme == "https" and not at.port and not at.username and bool(MAKERS.fullmatch(at.hostname or "")) or bool(TEST) and end.startswith(TEST))


def add(end):
    store.change(FILE, lambda d: {**d, "phones": [*[e for e in d.get("phones") or [] if e != end], end][-MOST:]}, {})


def remove(*gone):
    if set(gone) & set(ends()):
        store.change(FILE, lambda d: {**d, "phones": [e for e in d.get("phones") or [] if e not in gone], "refused": {k: v for k, v in (d.get("refused") or {}).items() if k not in gone}}, {})


def wake(end):
    """None when its maker took it, else a msg why not. A phone that is gone (404, 410) is taken off; one that is refused (400, 401, 403) is kept with
    that: only the phone itself can sign up anew, which its page does the next time it is open (board/notices.js)."""
    try:
        ask = urllib.request.Request(end, data=b"", method="POST", headers={"TTL": str(KEEP), "Urgency": "high", "Authorization": _signed(end)})
        urllib.request.urlopen(ask, timeout=20).close()
        _note_refused(end, "")
        return None
    except urllib.error.HTTPError as e:
        if e.code in (404, 410):
            remove(end)
            return msg("这台手机的登记过期了。把开关关掉，再打开一次。")
        why = f"HTTP {e.code}"
        if e.code in (400, 401, 403):
            _note_refused(end, why)
            return msg("手机那边不认这次叫醒（{why}）。把开关关掉，再打开一次。", why=why)
    except (OSError, ValueError, subprocess.SubprocessError) as e:
        why = str(e)[:160]
    print(f"a phone was not woken: {why}", flush=True)
    return msg("没能叫醒手机：{why}。看看电脑能不能上网，再试一次。", why=why)


def wake_all():
    for end in ends():
        threading.Thread(target=wake, args=(end,), daemon=True).start()
