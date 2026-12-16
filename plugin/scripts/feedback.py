"""What goes wrong with flow, sent to the people who make it, if he said yes. Module feedback.

Five sources: the install stopped (install), the board failed (board-error), an AI met a fault of flow (plugin-issue) or
saw him stuck (wall), both one line in ~/.flow3/plugin-issues.md, and what he wrote himself (owner). Only about flow:
never a project's files or chats; his folders, names, addresses and keys are taken out of a note before it is kept.

A note is one file in ~/.flow3/feedback/ until it has arrived and after: he sees every one, before and after. Nothing
is sent until he said yes; what he writes and sends himself always goes. Others wait some minutes, so he can take one
back. No network: it stays and is tried again, less and less often; its id is made from what it says, so the same
trouble is one note however often it happens or is sent. The receiving end is module feedback-site.
"""
import getpass
import hashlib
import json
import os
import platform
import re
import secrets
import sys
import time
import traceback
import urllib.error
import urllib.request
from pathlib import Path

import flowhome
from flowhome import HOME

SITES = os.environ.get("FLOW_FEEDBACK", "https://feedback.bobbyysq.com").split()  # where notes are received, the first that answers
MAIL = "flow.feedback@outlook.com"  # the makers' mailbox: he can write there himself, from his own mail program
NOTES, SETTINGS, ISSUES = HOME / "feedback", HOME / "feedback.json", HOME / "plugin-issues.md"
KEYS = r"\bsk-[A-Za-z0-9_-]{16,}|\bgh[pousr]_[A-Za-z0-9]{20,}|github_pat_\w{20,}|AKIA[0-9A-Z]{16}|AIza[\w-]{30,}|-----BEGIN [A-Z ]*PRIVATE KEY|tskey-\w+|\b[0-9a-f]{32}\.\w{8,}"
# a folder or file of his, outside flow's own; it ends at a space, a quote or Chinese punctuation
PLACE = r"(?:~|/Users/[^/\s]+|/home/[^/\s]+|/Volumes|/mnt|\b[A-Za-z]:)(?![/\\]\.(?:flow3|claude|codex|local)\b)(?:[/\\][^\s/\\\"'\u3002\uff0c\uff1a\uff1b]+)+"
SIZE, HOLD, KEEP = 2000, 600, 60  # letters a note; seconds he can take one back; how many arrived ones stay to be seen


def _read(path, default):
    try:
        v = json.loads(Path(path).read_text(encoding="utf-8"))
        return v if isinstance(v, type(default)) else default
    except (OSError, ValueError):
        return default


def _write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.{os.getpid()}.{secrets.token_hex(3)}")
    tmp.write_text(json.dumps(value, ensure_ascii=False), encoding="utf-8")
    os.chmod(tmp, 0o600)
    os.replace(tmp, path)


def settings():
    """on: True, False, or None while he has not been asked; who: what he wants to be called, may be empty; install:
    this computer's number, made here and telling nothing about him."""
    s = _read(SETTINGS, {})
    if not s.get("install"):
        s["install"] = secrets.token_hex(12)
        _write(SETTINGS, s)
    return {"on": s.get("on"), "who": s.get("who") or "", "install": s["install"]}


def clean(text):
    """The text without what is his: keys, his projects' folders and names of the folders above them, mail addresses,
    addresses on the net with what they carry, his name on this computer."""
    text = re.sub(KEYS, "[key]", str(text))
    for p in sorted((str(p.get("path") or "") for p in flowhome.projects()), key=len, reverse=True):
        if len(p) > 3:
            text = text.replace(p, "[project]").replace(flowhome.tilde(p), "[project]")
    text = re.sub(PLACE, "[path]", text.replace(str(Path.home()), "~"))
    text = re.sub(r"[\w.+-]+@[\w-]+\.[\w.-]+", "[mail]", text)
    text = re.sub(r"(https?://[^\s/?#]+)[^\s)\"']*", r"\1", text)
    text = re.sub(r"\b\d{1,3}(?:\.\d{1,3}){3}\b", "[address]", text)
    try:
        me = getpass.getuser()
    except (OSError, KeyError, ImportError):
        me = ""
    return re.sub(rf"(?<![\w-]){re.escape(me)}(?![\w-])", "[name]", text) if len(me) > 2 and me not in ("root", "flow", "user") else text


def version():
    return _read(Path(__file__).resolve().parent.parent / ".claude-plugin" / "plugin.json", {}).get("version", "?")


def note(source, text, hold=HOLD):
    """Keep one note; the same words are one note. Its id, or None when there is nothing to say."""
    text = clean(text).strip()[:SIZE]
    if not text:
        return None
    again = version() if source in ("board-error", "install") else ""  # a fault met again after an update is news; a line read again is not
    nid = hashlib.sha256("\n".join([settings()["install"], again, source, text]).encode()).hexdigest()[:32]
    f = NOTES / f"{nid}.json"
    if not f.exists():
        _write(f, {"id": nid, "source": source, "text": text, "version": version(), "system": platform.platform(terse=True) + " " + platform.machine(),
                   "at": time.time(), "after": time.time() + hold, "tries": 0, "state": "waiting"})
    return nid


def error(source="board-error"):
    """The error being handled now, as a note: where in flow it happened, not what it was working on."""
    kind, e, tb = sys.exc_info()
    if e is None or isinstance(e, (ConnectionError, TimeoutError, KeyboardInterrupt)):
        return None  # he closed the page or the network went: no fault
    here = str(Path(__file__).resolve().parent.parent)
    at = [f"{f.filename.removeprefix(here)}:{f.lineno} {f.name}" for f in traceback.extract_tb(tb) if f.filename.startswith(here)]
    return note(source, "\n".join([f"{kind.__name__}: {str(e)[:300]}", *at[-8:]]))


def gather():
    """The lines AIs wrote into plugin-issues.md that are not a note yet (a line marked fixed is not news)."""
    try:
        lines = ISSUES.read_text(encoding="utf-8").splitlines()
    except (OSError, ValueError):
        return
    for line in lines:
        line = line.strip().lstrip("-*").strip()
        if line and not line.startswith(("#", "|", "<!--")) and not re.search(r"已修|\bfixed\b", line, re.I):  # not shown to him: matches what an AI wrote
            note("wall" if "[碰墙]" in line or "[wall]" in line.lower() else "plugin-issue", line)  # not shown to him: matches what an AI wrote


def notes():
    """Every note kept here, the newest first."""
    return sorted((n for f in NOTES.glob("*.json") if (n := _read(f, {})).get("id")), key=lambda n: -n["at"])


def drop(nid):
    """He takes one back: it stays as a mark, without its words, so the same line is not gathered again."""
    n = next((n for n in notes() if n["id"] == nid and n["state"] == "waiting"), None)
    if n:
        _write(NOTES / f"{nid}.json", {**n, "text": "", "state": "dropped"})


def _open_site():
    """The first address that answers now, or None."""
    for site in SITES:
        try:
            with urllib.request.urlopen(urllib.request.Request(site, headers={"User-Agent": "flow"}), timeout=10) as r:
                if r.read(10).strip() == b"ok":
                    return site.rstrip("/")
        except (OSError, ValueError):
            continue
    return None


def send(now=False):
    """Send what may go: after his yes everything past its waiting time, before it only what he wrote himself.
    now: also those whose next try is later. How many arrived."""
    s = settings()
    go = [n for n in notes() if n["state"] == "waiting" and (n["source"] == "owner" or s["on"]) and (now or n["after"] <= time.time())]
    site = _open_site() if go else None
    arrived = 0
    for n in reversed(go):
        code = 0
        if site:
            body = {k: n[k] for k in ("id", "source", "text", "version", "system")}
            body.update(install=s["install"], who=s["who"], at=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(n["at"])))
            try:
                with urllib.request.urlopen(urllib.request.Request(site + "/report", json.dumps(body).encode(), {"Content-Type": "application/json", "User-Agent": "flow"}), timeout=20) as r:
                    code = r.status
            except urllib.error.HTTPError as e:
                code = e.code
            except (OSError, ValueError):
                pass
        if code == 200:
            n.update(state="sent", sent=time.time())
            arrived += 1
        elif code in (400, 413):
            n.update(state="refused")  # the same again would be refused again
        else:
            n.update(tries=n["tries"] + 1, after=time.time() + min(6 * 3600, 600 * 2 ** n["tries"]))
        if (NOTES / f"{n['id']}.json").exists():
            _write(NOTES / f"{n['id']}.json", n)
    for old in [n for n in notes() if n["state"] == "sent" and n["source"] in ("board-error", "owner", "install")][KEEP:]:
        (NOTES / f"{old['id']}.json").unlink(missing_ok=True)
    return arrived


def watch():
    """While the board runs: gather and send every few minutes."""
    while True:
        try:
            gather()
            send()
        except OSError:
            pass  # a full disk, a file being moved: the next round
        time.sleep(300)


def page():
    """What his 「反馈」 page shows."""
    gather()
    s = settings()
    return {"on": s["on"], "who": s["who"], "open": bool(SITES), "mail": MAIL, "about": f"flow {version()} · {platform.platform(terse=True)} {platform.machine()}",
            "notes": [{k: n.get(k) for k in ("id", "source", "text", "at", "state", "tries", "sent")} for n in notes() if n["state"] != "dropped"][:KEEP]}


def act(body):
    """One thing he pressed: say yes or no (on), what to be called (who), send his own words (write), take one back
    (drop), try the waiting ones now (again). An error the page itself met comes the same way (page-error)."""
    do = str(body.get("do") or "")
    s = {**_read(SETTINGS, {}), "install": settings()["install"]}
    if "who" in body:
        s["who"] = str(body["who"] or "").strip()[:60]
    if do == "on":
        s["on"] = body.get("on") is True
    _write(SETTINGS, s)
    if do == "drop":
        drop(str(body.get("id") or ""))
    elif do == "page-error":
        note("board-error", "page: " + str(body.get("text") or ""))
    elif do == "write":
        note("owner", str(body.get("text") or ""), hold=0)
        send()
    elif do == "again":
        send(now=True)
    return page()
