"""Is there a newer flow: every 6 hours it asks where flow is published, and when no AI is working it asks for the newer one
to be put in (the keeper does that: keeper.py). Module update. It holds which version this is, what was found, and how the
last update went (~/.flow3/update.json).

It reads `latest` where flow is published:
  <version>                                 for everyone; the one-line install and flow up to 3.35.1 read these two
  <its package's fingerprint>
  next <version> <fingerprint> <percent>    only for this many of 100 computers as yet: each draws its own number
  test <version> <fingerprint>              only for computers whose owner is willing to try test versions (testers())
  official <version> [<version> ...]        the official ones there have been; any other published one is a test version
  back <version> [settings]                 taken back: who has it returns to the version for everyone (settings: and to
                                            the settings saved before it was put in)
The first two lines are always x.y.z and the fingerprint, nothing more: a flow that cannot read them never updates again and
says it is up to date. What else there is to say goes on a line of its own.

A version is x.y.z, and one x.y.z is one program. Whether it is a development, a test or an official one is not in it but
in how it got here (kind()): the same program goes from one to the next. A development one is put on one computer from a
package there (tools/release.py dev); published under the same number, the public one takes its place. Up to 2026-12-27 it
was part of the number (3.31.0-beta.10, 3.31.0-beta.11.dev.4): what is still called so, on a computer or in what an older
flow wrote down, now_called() names anew.
Never to an older version but when the one here is named in a `back` line, and never over a flow put in from a folder of
someone changing flow (that folder is newer than any release).
"""
import contextlib
import hashlib
import http.client
import os
import re
import secrets
import time
import urllib.error
import urllib.request
from pathlib import Path

import flowhome
import store
from flowhome import HOME, PLUGIN

STATE, EVERY = HOME / "update.json", 6 * 3600
GITHUB = "https://github.com/BobbyYsq/flow"
# Where flow is put online. The two one-line installs know the same places by the same names, since they run before any of flow
# is here: a new one goes into tools/public/install.sh (download) and install.ps1 (the loop over $places) too,
# and where the address is told: README, web/, from_before_walk.py. release.py publishes to GITHUB alone. Without FLOW_SOURCE all are asked, in this order.
PLACES = {"github": ("https://raw.githubusercontent.com/BobbyYsq/flow/main/latest", GITHUB + "/releases/download/v{v}/")}
# One package under three names, so that GitHub's count of downloads says who took it: "install" someone new (install.sh, install.ps1), "ours"
# a computer flow is made on, "update" everyone else, and whoever has a flow from before 3.66, which knows only this one.
NAMES = {"update": "flow.zip", "install": "flow-install.zip", "ours": "flow-ours.zip"}


NOTES = ("update", "again")  # those of the board's notes (flowhome.NOTES) that ask for a version to be put in


def state(**change):
    if change:
        return store.change(STATE, lambda s: {**s, **change}, {}, lost_ok=True)
    return store.load(STATE, {}, lost_ok=True)


def order(version):
    """A version as something to compare: 3.24.0-beta.2 comes before 3.24.0-beta.3.dev.1, that before 3.24.0-beta.3,
    that before 3.24.0 (all from before 2026-12-27: now it is x.y.z alone). None: not a version."""
    m = re.fullmatch(r"(\d+)\.(\d+)\.(\d+)(?:-beta\.(\d+)(?:\.dev\.(\d+))?)?", version or "")
    return (int(m[1]), int(m[2]), int(m[3]), m[4] is None, int(m[4] or 0), m[5] is None, int(m[5] or 0)) if m else None


def now_called(version):
    """What a version from before 2026-12-27 is called now (plugin/versions/old.json); one that was never published: the
    published one before it. Any other: itself."""
    if "-" not in (version or "") or not order(version):
        return version
    names = store.load(PLUGIN / "versions" / "old.json", {}, lost_ok=True)
    before = [v for v in names if order(v) <= order(version)]
    return names[max(before, key=order)] if before else version


def kind(version, public=False):
    """"dev", "beta" or "official"; one nothing is known of: beta. public: as published, also where the one here of the same
    number is a development one."""
    s = state()
    if not public and version and version == s.get("dev_version"):
        return "dev"
    return "official" if version in s.get("official", []) else "beta"


def named(version, public=False):
    """What kind it is, and the number as he reads it: 3.53.0-dev, 3.53.0-beta, 3.53.0. The one place it is put together."""
    k = kind(version, public)
    return {"kind": k, "shown": version if not version or "-" in version or k == "official" else f"{version}-{k}"}


def installed():
    return store.load(PLUGIN / ".claude-plugin" / "plugin.json", {}, lost_ok=True).get("version", "")


def installed_from(folder):
    """install.py says where it was put in from: a folder with Git in it is someone changing flow. A place named for the
    install (FLOW_SOURCE) is asked for updates too. Where a development version comes from (FLOW_DEV) is another name: it is
    only for that one install and to put that same one in again (check), never asked for updates, whatever ends up here."""
    state(folder=(Path(folder).parent / ".git").exists(), **{k: os.environ[e] for k, e in (("source", "FLOW_SOURCE"), ("dev", "FLOW_DEV")) if os.environ.get(e)})


def get(url, size):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "flow"}), timeout=60) as r:
            return r.read(size)
    except http.client.HTTPException as e:  # an answer that is none (a hotel's Wi-Fi, a proxy): like no answer
        raise OSError(f"no answer that can be read: {e!r}") from e


def read(text):
    """What `latest` says: (the version for everyone, its fingerprint), the next one or None, {taken back: with settings?},
    the test version or None, the official ones.
    A line this version does not know is passed over."""
    words = text.split()
    first, nxt, back, test, official = (words[0], words[1]), None, {}, None, []
    if not order(first[0]):
        raise ValueError("not a version")
    for w in (line.split() for line in text.splitlines()[2:]):
        if w[:1] == ["next"] and len(w) == 4 and order(w[1]) and w[3].isdigit():
            nxt = (w[1], w[2], int(w[3]))
        elif w[:1] == ["test"] and len(w) == 3 and order(w[1]):
            test = (w[1], w[2])
        elif w[:1] == ["back"] and len(w) in (2, 3):
            back[w[1]] = w[2:] == ["settings"]
        elif w[:1] == ["official"]:
            official = [v for v in w[1:] if order(v)]
    return first, None if nxt and nxt[0] in back else nxt, back, None if test and test[0] in back else test, official


def testers():
    """Whether this computer gets test versions: his switch. Settled the first time it is asked and known which versions are
    official (choose): on where a test version is what runs here, off otherwise; from then on only he changes it."""
    s = state()
    if "testers" in s:
        return s["testers"]
    on = kind(installed()) != "official"
    return state(testers=on)["testers"] if "official" in s else on


def drawn(version):
    """This computer's number for this version, 0 to 99: another one for each version, so nobody is always the first."""
    mine = state().get("draw") or state(draw=secrets.token_hex(8))["draw"]
    return int(hashlib.sha256(f"{mine} {version}".encode()).hexdigest(), 16) % 100


def choose(text, pressed=False):
    """Which version this computer should have: {version, mark, go: put it in, back: the one here was taken back,
    settings: with the settings from before it}. pressed: he asked himself, so he may have the next one early."""
    first, nxt, back, test, official = read(text)
    if state().get("official") != official:
        state(official=official)
    here, ahead = installed(), lambda v: test and testers() and order(test[0]) > order(v)
    if here in back:
        first = test if ahead(first[0]) else first
        return {"version": first[0], "mark": first[1], "go": first[0] != here, "back": True, "settings": back[here]}
    if nxt and (here == nxt[0] or newer(nxt[0]) and (pressed or state().get("early") == nxt[0] or drawn(nxt[0]) < nxt[2])):
        if pressed:
            state(early=nxt[0])  # shown to him: what is put in is what he was shown
        first = nxt
    if ahead(first[0]):
        first = test
    return {"version": first[0], "mark": first[1], "go": newer(first[0]), "back": False, "settings": False}


def check(pressed=False, again=False):
    """Ask what is published now: what choose() says and where its package is (urls: the first that is there), or None when no place answers.
    again: the one here is wanted once more, and a development one is only where it came from (dev: it is from there)."""
    dev = os.environ.get("FLOW_DEV") or (state().get("dev") if again and kind(installed()) == "dev" else "") or ""
    for place in (dev or os.environ.get("FLOW_SOURCE") or state().get("source") or " ".join(PLACES)).split():
        latest, folder = PLACES.get(place) or (place + "/latest", place + "/")
        try:
            found = choose(get(latest, 4000).decode(), pressed)
        except (OSError, ValueError, IndexError):
            continue
        state(latest="" if dev else found["version"], back=installed() if found["back"] and found["go"] else "", with_settings=found["settings"], checked=time.time())
        return {**found, "urls": [folder.format(v=found["version"]) + NAMES[n] for n in (["ours"] if place in PLACES and state().get("dev") else []) + ["update"]], "dev": bool(dev)}
    return None


def package(urls):
    """The package from the first of these that has it: a version from before 3.66 lies there under one name only."""
    for url in urls[:-1]:
        try:
            return get(url, 200_000_000)
        except urllib.error.HTTPError as e:
            if e.code != 404:
                raise
    return get(urls[-1], 200_000_000)


def newer(version):
    """Than the one here; the public one of the same number is, too, where a development one is here."""
    here = installed()
    return bool(order(version) and order(here) and (order(version) > order(here) or version == here and kind(here) == "dev"))


def about():
    """What his settings show."""
    s, here = state(), installed()
    back = bool(here and s.get("back") == here)  # the one here was taken back: latest is then the one to return to
    latest, failed, done = s["latest"] if back or newer(s.get("latest")) else "", s.get("failed") or "", s.get("done")
    names = {"version": named(here), "latest": named(latest, public=True), "failed": named(failed), "done": named((done or {}).get("version") or "")}
    return {"version": here, "latest": latest, "names": names, "back": back, "settings": back and bool(s.get("with_settings")) and settings_kept(here), "checked": s.get("checked"),
            "auto": s.get("auto", True), "testers": testers(), "hours": EVERY // 3600, "folder": bool(s.get("folder")), "done": done, "failed": failed, "held": flowhome.tilde(flowhome.OLD) if s.get("held") and os.path.lexists(flowhome.OLD) else "",
            "kept": [flowhome.tilde(p) for p in sorted(flowhome.HOME.glob(flowhome.NOT_BACK.name))],
            "busy": flowhome.waiting() in NOTES or time.time() - (s.get("began") or 0) < 900}


def settings_kept(here):
    """His settings from before version `here` was put in are still beside it (keeper.py, before): only then can they be
    given back when that version is taken back. The one answer, for what the page says and for what the keeper does."""
    return flowhome.BEFORE.is_dir() and state().get("before") == here


def start(again=False):
    """Ask the keeper to put it in: the board is replaced on the way. Never over a flow put in from a folder of code."""
    if not (about()["busy"] or about()["folder"] or flowhome.waiting()):  # nor over what he asked for just before: taking flow off
        flowhome.ask("again" if again else "update")


def taken():
    """The keeper is about to take the note: from here on a version is going in (began), so there is no moment between in which
    it looks as if nobody were at it. That someone asked is written nowhere but in the note: with it dropped, nothing is
    going in (2026-12-25: written here too when asked, it stayed after the note was gone, and nothing could begin for 15 minutes)."""
    if flowhome.waiting() in NOTES:
        state(began=time.time())


@contextlib.contextmanager
def going_in():
    """Around putting a version in (keeper.py), whoever asked: the page shows it is busy and start() begins no second one. It
    holds nobody back itself: `install.py update` typed in a terminal goes ahead (another way in, and taking flow off, asks about()["busy"] first).
    However it ends, that is over. A computer switched off in the middle: over after 15 minutes (about)."""
    state(began=time.time())
    try:
        yield
    finally:
        state(began=0)


def watch(quiet):
    """While the board runs. quiet(): no AI is working in any project now."""
    while True:
        try:
            s = about()
            if not s["folder"] and s["auto"]:
                if time.time() - (s["checked"] or 0) > EVERY:
                    check()
                    s = about()
                if s["latest"] and s["latest"] != s["failed"] and quiet():
                    start()
        except OSError:
            pass  # a full disk, no network: the next round
        time.sleep(600)


def act(do, on=None):
    """One thing he pressed in the settings: check now, put it in now, put it in again (health page:
    the ruler was changed here), the two switches (update by itself; test versions)."""
    if do == "auto":
        state(auto=on is True)
    elif do == "testers":
        state(testers=on is True, **({} if about()["back"] else {"latest": "", "checked": 0}))  # what was found was for the switch as it stood: not asked yet for the new one, so also asked again soon
        return {"answered": bool(check()), **about()}
    elif do == "check":
        return {"answered": bool(check(pressed=True)), **about()}
    elif do in ("now", "again") and not about()["folder"]:
        start(do == "again")
    return about()

