"""What each published version of flow brought, for him to read (module version-notes): the page that opens by itself once after
an update, and the history of every version. One source: plugin/versions/<version>.md, which release.py publishes on GitHub too:

  # <version> · <day>
  <!-- try: phone, backup -->        features (board/guide.js) he can try from here; may be left out
  ## English
  ## 中文

A development version has the number it goes out with, so its notes may not be written yet."""
import re

import update
from flowhome import PLUGIN

FOLDER = PLUGIN / "versions"


def read(text, lang="中文"):
    """{"version", "day", "try": [features], "text"} of a notes file; his language is Chinese: that part, any other: the English one."""
    head = re.match(r"# (\S+) · (\d{4}-\d\d-\d\d)\n", text)
    parts = dict(re.findall(r"^## (English|中文)\n(.*?)(?=^## (?:English|中文)\n|\Z)", text, re.M | re.S))
    more = re.search(r"^<!-- try: (.*?) -->$", text, re.M)
    return {"version": head[1], "day": head[2], "try": [x.strip() for x in more[1].split(",")] if more else [],
            "text": parts["中文" if lang == "中文" else "English"].strip()}


def every(lang):
    """All of them, the newest first."""
    out = [read(f.read_text(encoding="utf-8"), lang) for f in FOLDER.glob("*.md")]
    return sorted(out, key=lambda n: update.order(n["version"]), reverse=True)


def news():
    """After an update he was not told of yet: "page" (it opens by itself), "line" (he does not want that, or the version was
    taken back: a line on the home page); "" when there is nothing to tell. The record of an update is written by the keeper
    of the version before it, and one up to 3.35.1 says nothing of "back": it could not take a version back."""
    s = update.state()
    done, seen = s.get("done"), s.get("seen") or {}
    if not done or seen.get("at") == done["at"]:
        return ""
    if not done.get("back") and (update.now_called(seen.get("version")) == done["version"]  # what he read as a development version, now published
                                     or not (FOLDER / f"{done['version']}.md").is_file()):  # a development one, its notes not written yet
        return ""
    return "line" if done.get("back") or s.get("tell") is False else "page"


def about(lang):
    """What the page needs: every version, and which came since he was last told."""
    s, here = update.state(), update.installed()
    done, seen = s.get("done") or {}, (s.get("seen") or {}).get("version")  # both may be from before the new numbers
    after = max((v for v in map(update.now_called, (seen, done.get("from"))) if update.order(v)), key=update.order, default="") if not done.get("back") else here
    notes = [{**n, **update.named(n["version"])} for n in every(lang)]
    new = [n["version"] for n in notes if after and update.order(after) < update.order(n["version"]) <= update.order(here)]
    return {"notes": notes, "new": new or [here], "here": here, "tell": s.get("tell") is not False}


def act(do, on=None):
    """seen: he was told of this update. tell: does the page open by itself after one. What is still to tell comes back."""
    if do == "seen":
        done = update.state().get("done") or {}
        update.state(seen={"at": done.get("at"), "version": update.installed()})
    elif do == "tell":
        update.state(tell=on is True)
    return {"news": news()}
