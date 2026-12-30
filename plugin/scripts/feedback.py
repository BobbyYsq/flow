"""What goes wrong with flow, sent to the people who make it, if he said yes. Module feedback.

Five sources: the install stopped (install), the board failed (board-error), an AI met a fault of flow (plugin-issue) or
saw him stuck (wall), both one line in ~/.flow3/plugin-issues.md, and what he wrote himself (owner). Only about flow:
never a project's files or chats; his folders, names, addresses and keys are taken out of a note before it is kept.

A note is one file in ~/.flow3/feedback/ until it has arrived and after: he sees every one, before and after. Nothing
is sent until he said yes; what he writes and sends himself always goes. Others wait some minutes, so he can take one
back. No network: it stays and is tried again, less and less often; its id is made from what it says, so the same
trouble is one note however often it happens or is sent. The receiving end is module feedback-site.
"""
import contextlib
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

import ais
import codehost
import flowhome
import projectlist
import store
from msg import msg
from flowhome import HOME

SITES = os.environ.get("FLOW_FEEDBACK", "https://feedback.bobbyysq.com").split()  # where notes are received, the first that answers
MAIL = "flow.feedback@outlook.com"  # the makers' mailbox: he can write there himself, from his own mail program
NOTES, SETTINGS, ISSUES = flowhome.FEEDBACK, HOME / "feedback.json", flowhome.ISSUES
# what a key surely looks like: looked for before flow is put online (tools/release.py), and blacked out in every note. No key of his
# depends on being in here: the ones he saved are taken out by themselves (clean), any other by LONG. With OUT it goes into
# install.sh and install.ps1. So only what sed -E, .NET and Python all read: no \b \w \d, no ( ) that is counted on, no # and no quotes.
LOOKS = (r"sk-[A-Za-z0-9_-]{16,}|gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|gsk_[A-Za-z0-9]{20,}|hf_[A-Za-z0-9]{20,}|r8_[A-Za-z0-9]{20,}|pplx-[A-Za-z0-9_-]{20,}|nvapi-[A-Za-z0-9_-]{20,}|AKIA[0-9A-Z]{16}|AIza[A-Za-z0-9_-]{30,}|-----BEGIN [A-Z ]*PRIVATE KEY"
         r"|tskey-[A-Za-z0-9_-]+|glpat-[A-Za-z0-9_-]{16,}|xai-[A-Za-z0-9_]{20,}|[0-9a-f]{32}[.][A-Za-z0-9_]{8,}|eyJ[A-Za-z0-9_-]{10,}[.][A-Za-z0-9_-]{8,}[A-Za-z0-9_.-]*|AQ[.][A-Za-z0-9_-]{16,}")
# any other string made by chance, as a key is: letters and digits with no word in it, or a number in five parts. Only for notes: in what
# goes online there are many that are no key (fingerprints)
LONG = (r"[A-Za-z0-9_.-]{0,99}[A-Za-z0-9]{8,99}[0-9][A-Za-z0-9]{8,99}[A-Za-z0-9_.+/=-]{0,255}", "[0-9A-Fa-f]{8}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{12}")
KEYS = rf"(?<![A-Za-z0-9_])(?:{LOOKS})"
# What is taken out of every note, in this order: (what it looks like, what stands there instead). The one list: clean() uses it
# here, and release.py writes it into install.sh (for sed -E) and install.ps1 (.NET), which tell of a failed install before any of
# flow is there. So only what all three read, as for LOOKS, and with these, which are not the same in all three:
# «start» «end» no letter or digit beside it · in a [ ]: «space» «letter» «stop» (Chinese punctuation a path ends at)
OUT = ((f"«start»({LOOKS}|[0-9a-f]{{32}}«end»)", "[key]"),  # 32 letters and digits: Gitee's; other things are too, so it is not looked for in what goes online
       (r"~([/\\])[.](flow3|claude|codex|local)«end»", r"@\1\2@"),  # flow's own folder and the AIs' stay: put aside, and back two lines on
       (r"(~|/Users/[^/«space»]+|/home/[^/«space»]+|/Volumes|/mnt|«start»[A-Za-z]:)([/\\][^«space»/\\\"'«stop»]+)+", "[path]"),
       (r"@([/\\])(flow3|claude|codex|local)@", r"~\1.\2"),
       (r"[«letter».+-]+@[«letter»-]+[.][«letter».-]+", "[mail]"),
       (r"(https?://[^«space»/?#]+)[^«space»)\"']*", r"\1"),
       (r"«start»[0-9]{1,3}([.][0-9]{1,3}){3}«end»", "[address]"),
       *((f"«start»{x}", "[key]") for x in reversed(LONG)))
HERE = {"start": "(?<![A-Za-z0-9_])", "end": "(?![A-Za-z0-9_])", "space": r"\s", "letter": r"\w", "stop": "\u3002\uff0c\uff1a\uff1b"}  # Python and .NET
SED = {"start": "", "end": "", "space": "[:space:]", "letter": "[:alnum:]_", "stop": ""}  # it takes out a little more


def out(marks):
    """OUT for one of the three: [(pattern, what stands there instead)]"""
    return [(re.sub("«(\\w+)»", lambda m: marks[m[1]], rule), said) for rule, said in OUT]


# where a note comes from: name (the page shows it); version: the same fault met again after an update is a new note; line:
# read from a line of plugin-issues.md that stays there, so its note stays too, also after it was sent (cleared away, the
# line would be read as new and sent again). The receiving end takes only these: a new one goes into site/worker.js
# (SOURCES) and is put online there first, or it is refused for good.
SOURCES = {"install": {"name": msg("安装出错"), "version": True}, "board-error": {"name": msg("看板出错"), "version": True},
           "plugin-issue": {"name": msg("AI 发现 flow 的毛病"), "line": True}, "wall": {"name": msg("AI 觉得你卡住了"), "line": True}, "owner": {"name": msg("你写的")}}
FIXED = re.compile(r"(?:\d{4}-\d\d-\d\d[ ：:]*)?(?:\[已修\]|\[fixed\]|（已修|已修)", re.I)  # not shown to him: how a line of plugin-issues.md says it is repaired, as RULES.md (files table) tells the AIs: [fixed] at its start
GONE = {"name": msg("以前的一种反馈")}  # what a note kept from a version with other kinds is shown as: the page and the sending never stop on it
SIZE, HOLD, KEEP = 2000, 600, 60  # letters a note; seconds he can take one back; how many arrived ones stay to be seen


def settings():
    """on: True, False, or None while he has not been asked; who: what he wants to be called, may be empty; install:
    this computer's number, made here and telling nothing about him."""
    s = store.load(SETTINGS, {}, lost_ok=True)
    if not s.get("install"):
        s = store.change(SETTINGS, lambda s: {"install": secrets.token_hex(12), **s}, {}, lost_ok=True)
    return {"on": s.get("on"), "who": s.get("who") or "", "install": s["install"]}


def clean(text):
    """The text without what is his: his projects' folders, his home folder, his name and this computer's, what OUT lists, and first every key he
    saved, whatever it looks like."""
    text = str(text)[:SIZE * 5]
    for held in (ais.saved_keys, codehost.saved_keys):
        try:
            for key in held():
                text = text.replace(key, "[key]")
        except store.Broken:  # what looks like a key is then still taken out by OUT
            pass
    try:
        his = projectlist.projects()
    except store.Broken:  # his folders are then still taken out by OUT
        his = []
    for p in sorted((str(p.get("path") or "") for p in his), key=len, reverse=True):
        if len(p) > 3:
            text = text.replace(p, "[project]").replace(flowhome.tilde(p), "[project]")
    text = text.replace(str(Path.home()), "~")
    for rule, said in out(HERE):
        text = re.sub(rule, said, text)
    try:
        me = getpass.getuser()
    except (OSError, KeyError, ImportError):
        me = ""
    for name in (me, platform.node().split(".")[0]):
        if len(name) > 2 and name not in ("root", "flow", "user"):
            text = re.sub(rf"(?<![\w-]){re.escape(name)}(?![\w-])", "[name]", text)
    return text


def version():
    return store.load(Path(__file__).resolve().parent.parent / ".claude-plugin" / "plugin.json", {}, lost_ok=True).get("version", "?")


def note(source, text, hold=HOLD):
    """Keep one note; the same words are one note. Its id, or None when there is nothing to say. Known again by its words
    as they came (of), not only as cleaned: what clean() takes out changes (a new kind of key, a project more on the
    board), and then a note already sent or taken back must not look new."""
    came, text = str(text), clean(text).strip()[:SIZE]
    if not text:
        return None
    again = version() if SOURCES[source].get("version") else ""
    mark = lambda words: hashlib.sha256("\n".join([settings()["install"], again, source, words]).encode()).hexdigest()[:32]  # noqa: E731
    nid, of = mark(text), mark(came)
    f = NOTES / f"{nid}.json"
    if f.exists():
        kept = store.load(f, {}, lost_ok=True)
        if kept.get("id") and not kept.get("of"):  # from before notes were marked so
            store.save(f, {**kept, "of": of})
        return nid
    known = next((n["id"] for n in notes() if n.get("of") == of), None)
    if known:
        return known
    store.save(f, {"id": nid, "of": of, "source": source, "text": text, "version": version(), "system": platform.platform(terse=True) + " " + platform.machine(),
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
        if line and not line.startswith(("#", "|", "<!--")) and not FIXED.match(line):  # not shown to him: matches what an AI wrote
            note("wall" if "[碰墙]" in line or "[wall]" in line.lower() else "plugin-issue", line)  # not shown to him: matches what an AI wrote


def notes():
    """Every note kept here, the newest first."""
    return sorted((n for f in NOTES.glob("*.json") if (n := store.load(f, {}, lost_ok=True)).get("id")), key=lambda n: -n["at"])


def drop(nid):
    """He takes one back: it stays as a mark, without its words, so the same line is not gathered again."""
    n = next((n for n in notes() if n["id"] == nid and n["state"] == "waiting"), None)
    if n:
        store.save(NOTES / f"{nid}.json", {**n, "text": "", "state": "dropped"})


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
    now: also those whose next try is later. How many arrived. A note may be from an older flow: what it lacks is left out."""
    s = settings()
    go = [n for n in notes() if n["state"] == "waiting" and (n["source"] == "owner" or s["on"]) and (now or n.get("after", 0) <= time.time())]
    site = _open_site() if go else None
    arrived = 0
    for n in reversed(go):
        code = 0
        if site:
            body = {k: n[k] for k in ("id", "source", "text", "version", "system") if k in n}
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
            tries = n.get("tries", 0)
            n.update(tries=tries + 1, after=time.time() + min(6 * 3600, 600 * 2 ** tries))
        if (NOTES / f"{n['id']}.json").exists():
            store.save(NOTES / f"{n['id']}.json", n)
    for old in [n for n in notes() if n["state"] == "sent" and not SOURCES.get(n["source"], GONE).get("line")][KEEP:]:
        store.remove(NOTES / f"{old['id']}.json")
    return arrived


def watch():
    """While the board runs: gather and send every few minutes. A round that fails is told like any error of flow, never the last."""
    while True:
        for part in (gather, send):
            try:
                part()
            except OSError:
                pass  # a full disk, a file being moved: the next round
            except Exception:
                with contextlib.suppress(Exception):
                    error()
        time.sleep(300)


def page():
    """What his 「反馈」 page shows."""
    gather()
    s = settings()
    return {"on": s["on"], "who": s["who"], "open": bool(SITES), "mail": MAIL, "about": f"flow {version()} · {platform.platform(terse=True)} {platform.machine()}",
            "notes": [{**{k: n.get(k) for k in ("id", "source", "text", "at", "state", "tries", "sent")}, "from": SOURCES.get(n["source"], GONE)["name"]} for n in notes() if n["state"] != "dropped"][:KEEP]}


def act(body):
    """One thing he pressed: say yes or no (on), what to be called (who), send his own words (write), take one back
    (drop), try the waiting ones now (again). An error the page itself met comes the same way (page-error)."""
    do = str(body.get("do") or "")
    settings()  # this computer's number is there
    said = {**({"who": str(body["who"] or "").strip()[:60]} if "who" in body else {}), **({"on": body.get("on") is True} if do == "on" else {})}
    if said:
        store.change(SETTINGS, lambda s: {**s, **said}, {}, lost_ok=True)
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
