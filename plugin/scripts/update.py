"""Is there a newer flow: once a day it asks where flow is published, and when no AI is working it asks for the newer one
to be put in (the keeper does that: keeper.py). Module update. It holds which version this is, what was found, and how the
last update went (~/.flow3/update.json).

It reads `latest` (the version and its package's fingerprint), as the one-line install does. Never to an older version,
and never over a flow put in from a folder of someone changing flow (that folder is newer than any release).
"""
import json
import os
import re
import time
import urllib.request
from pathlib import Path

import flowhome
from flowhome import HOME, PLUGIN

STATE, DAY = HOME / "update.json", 86400
GITHUB = "https://github.com/BobbyYsq/flow"
PLACES = {"github": ("https://raw.githubusercontent.com/BobbyYsq/flow/main/latest", GITHUB + "/releases/download/v{v}/flow.zip")}


def state(**change):
    try:
        s = json.loads(STATE.read_text(encoding="utf-8"))
        s = s if isinstance(s, dict) else {}
    except (OSError, ValueError):
        s = {}
    if change:
        s.update(change)
        HOME.mkdir(parents=True, exist_ok=True)
        tmp = STATE.with_name(f".update.{os.getpid()}.tmp")
        tmp.write_text(json.dumps(s), encoding="utf-8")
        os.replace(tmp, STATE)
    return s


def order(version):
    """A version as something to compare: 3.24.0-beta.2 comes before 3.24.0. None: not a version."""
    m = re.fullmatch(r"(\d+)\.(\d+)\.(\d+)(?:-beta\.(\d+))?", version or "")
    return (int(m[1]), int(m[2]), int(m[3]), m[4] is None, int(m[4] or 0)) if m else None


def installed():
    try:
        return json.loads((PLUGIN / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))["version"]
    except (OSError, ValueError, KeyError):
        return ""


def installed_from(folder):
    """install.py says where it was put in from: a folder with Git in it is someone changing flow. A place named for the
    install (FLOW_SOURCE) is asked for updates too."""
    state(folder=(Path(folder).parent / ".git").exists(), **({"source": os.environ["FLOW_SOURCE"]} if os.environ.get("FLOW_SOURCE") else {}))


def get(url, size):
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "flow"}), timeout=60) as r:
        return r.read(size)


def check():
    """Ask what is published now: (version, where its package is, its fingerprint), or None when no place answers."""
    for place in (os.environ.get("FLOW_SOURCE") or state().get("source") or "github").split():
        latest, package = PLACES.get(place) or (place + "/latest", place + "/flow.zip")
        try:
            version, mark = get(latest, 1000).decode().split()[:2]
        except (OSError, ValueError):
            continue
        if order(version):
            state(latest=version, checked=time.time())
            return version, package.format(v=version), mark
    return None


def newer(version):
    return bool(order(version) and order(installed()) and order(version) > order(installed()))


def about():
    """What his settings show."""
    s = state()
    return {"version": installed(), "latest": s["latest"] if newer(s.get("latest")) else "", "checked": s.get("checked"),
            "auto": s.get("auto", True), "folder": bool(s.get("folder")), "startup": os.name != "nt" or flowhome.STARTUP.exists(), "done": s.get("done"), "failed": s.get("failed") or "",
            "busy": time.time() - (s.get("began") or 0) < 900, "page": GITHUB + "/releases"}


def start(again=False):
    """Ask the keeper to put it in: the board is replaced on the way."""
    if about()["busy"]:
        return
    state(began=time.time())
    flowhome.ask("again" if again else "update")


def watch(quiet):
    """While the board runs. quiet(): no AI is working in any project now."""
    while True:
        try:
            s = about()
            if not s["folder"] and s["auto"]:
                if time.time() - (s["checked"] or 0) > DAY:
                    check()
                    s = about()
                if s["latest"] and s["latest"] != s["failed"] and quiet():
                    start()
        except OSError:
            pass  # a full disk, no network: the next round
        time.sleep(600)


def act(do, on=None):
    """One thing he pressed in the settings: check now, put it in now, put it in again (health page:
    the ruler was changed here), the switch."""
    if do == "auto":
        state(auto=on is True)
    elif do == "check":
        return {**about(), "answered": bool(check()), **about()}
    elif do in ("now", "again") and not about()["folder"]:
        start(do == "again")
    return about()

