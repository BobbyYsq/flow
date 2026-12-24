"""What every walk here shares: saying how each thing went (ok), asking the board as its page does (ask), and how the
walk ends (done: exit 1 when one thing failed); what a walk cannot try on this computer it says (skip). flow's folder and port
stand here once more on purpose: they are what people are told. Every other place comes from flow's own modules (SCRIPTS).

The walks run one after the other on one computer, in the order install.yml gives (once for Mac and Linux, once for
Windows: a new walk goes into both), and lean on what came before: after_install.py makes the project "first", which
server_door.py and uninstall_walk.py look for; uninstall_walk.py takes flow away, so whatever comes after it installs again."""
import json
import os
import sys
import urllib.request
from pathlib import Path

if os.environ.get("GITHUB_ACTIONS") != "true":  # they install, overwrite and take away the flow and the keys of whoever runs them
    sys.exit("these walks run only on GitHub's own throwaway computers (install.yml); here: tests/README.md")

HOME = Path.home() / ".flow3"
SCRIPTS = HOME / "plugin" / "scripts"
BAD = []


def ok(what, good, more=""):
    if not good:
        BAD.append(what)
    print("PASS" if good else "FAIL", what, "" if good else str(more)[-900:], flush=True)


def skip(what, why):
    print("SKIP", what, "-", why, flush=True)


def ask(path, data=None, timeout=60):
    """The board's answer, as bytes."""
    req = urllib.request.Request("http://127.0.0.1:8871" + path, data=json.dumps(data).encode() if data else None,
                                 headers={"Cookie": "flow3=" + (HOME / "token").read_text().strip(), "X-Flow-Board": "1", "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def done():
    sys.exit(bool(BAD))
