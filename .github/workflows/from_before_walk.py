"""From an earlier flow to this one, and back when this one does not start; what he set in the earlier one is read by this one, and what was
going on there goes on (2026-12-27, his aunt was in the middle of a project): a task half built, a plan waiting for a yes, an open chat, a task accepted
(run by install.yml): from_before_walk.py pack | walk <the folder served> <the folder with this version's package>
[which one before; without it: the one everyone gets now, asked where flow is published]
A version from before the new numbers (plugin/versions/old.json) is named by its old one, as it calls itself on the computers that have it."""
import hashlib
import io
import json
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

import tell  # noqa: F401  # first: nothing below runs on a computer of his

OLD = json.loads((Path(__file__).resolve().parents[2] / "plugin" / "versions" / "old.json").read_text(encoding="utf-8"))  # its old number: its new one
PACK, WHOLE = Path(sys.argv[2]), Path(sys.argv[3])
if len(sys.argv) > 4:
    BEFORE = sys.argv[4]
else:
    with urllib.request.urlopen("https://raw.githubusercontent.com/BobbyYsq/flow/main/latest", timeout=60) as r:
        BEFORE = r.read().decode().split()[0]
KEEPS = not BEFORE.startswith("3.26.0-beta.")  # that one had no keeper yet
if sys.argv[1] == "pack":
    def published(v):
        """Its package, made again from its tag: taking the real one would count as someone's download."""
        with urllib.request.urlopen(f"https://github.com/BobbyYsq/flow/archive/refs/tags/v{v}.zip", timeout=120) as r:
            source, out = zipfile.ZipFile(io.BytesIO(r.read())), io.BytesIO()
        with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as made:
            for i in source.infolist():
                if not i.is_dir():
                    made.writestr("flow/" + i.filename.split("/", 1)[1], source.read(i))
        return out.getvalue()
    try:
        data = published(BEFORE)
    except urllib.error.HTTPError as e:
        if e.code != 404 or BEFORE not in OLD:
            raise
        out = io.BytesIO()  # named anew since: put back as it was when those computers got it
        with zipfile.ZipFile(io.BytesIO(published(OLD[BEFORE]))) as new, zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as was:
            for i in new.infolist():
                d = new.read(i)
                was.writestr(i, json.dumps({**json.loads(d), "version": BEFORE}).encode() if i.filename == "flow/plugin/.claude-plugin/plugin.json" else d)
        data = out.getvalue()
        print(f"{BEFORE}: published as {OLD[BEFORE]} now")
    (PACK / "flow.zip").write_bytes(data)
    (PACK / "latest").write_text(f"{BEFORE}\n{hashlib.sha256(data).hexdigest()}\n")
    sys.exit(0)
sys.argv[1] = sys.argv[2]
from update_walk import HOME, api, ok, press, publish, running  # noqa: E402

NAME = "before" + "".join(c for c in BEFORE if c.isalnum())  # its own for each version: taking flow away leaves his projects where they are
HIS = {"id": "before", "name": "before", "vendor": "deepseek", "format": "anthropic", "key": "key.one.before", "daily_tokens": 4321}


def flows(code):
    """Run in the flow that is installed now, with its own modules: what it says."""
    r = subprocess.run([sys.executable, "-c", code], cwd=HOME / "plugin" / "scripts", capture_output=True, text=True, encoding="utf-8")
    return r.stdout.strip() or r.stderr[-600:]


def his():
    """What he set, as the flow that is installed now reads it."""
    return flows("import ais,language\nif hasattr(ais,'paid_of'):\n import store;rows=ais.paid_of(store.load(ais.KEYS))\nelse:rows=ais.paid()  # 3.27 and before\n"
                 "print(sorted((e['id'],e['key'],e['daily_tokens']) for e in rows),language.language())"), [
        p["name"] for p in json.loads(tell.ask("/api/home"))["projects"]]


WORK = {"half": "in-progress\nstep: 1/3", "plan": "awaiting-approval\nstep: 0/2", "first": "done\nstep: 1/1"}


def folder():
    return Path(json.loads(tell.ask("/api/home"))["projects"][0]["path"]).expanduser()


def begun():
    """What is going on when the update comes: three tasks, and a chat that read the rules of then."""
    (folder() / "flow" / "tasks").mkdir(parents=True, exist_ok=True)
    (folder() / "flow" / "decisions.md").write_text("# decisions\n", encoding="utf-8")
    for tid, head in WORK.items():
        (folder() / "flow" / "tasks" / f"{tid}.md").write_text(f"# {tid}\nstate: {head}\nline: x\nneeds-him: -\nchat: open-chat\n\n## Design\n1. [do] a\n2. [do] b\n3. [done] c\n", encoding="utf-8")
    hook((HOME / "plugin" / "RULES.md").read_text(encoding="utf-8"))


def hook(read):
    """What the open chat is told after its AI read something."""
    r = subprocess.run([sys.executable, str(HOME / "plugin" / "scripts" / "card.py"), "step"], cwd=folder(), capture_output=True, text=True, encoding="utf-8",
                       input=json.dumps({"session_id": "open-chat", "tool_name": "Read", "tool_response": read}))
    return r.stdout + r.stderr


def since():
    """Every version published after the one before, by its new number, the newest first."""
    def order(v):
        return [int(x) for x in v.split(".")]
    here = [f.stem for f in (HOME / "plugin" / "versions").glob("*.md")]
    return sorted((v for v in here if order(v) > order(OLD.get(BEFORE, BEFORE))), key=order, reverse=True)


def work():
    """The tasks as the board shows them, and their files."""
    p = json.loads(tell.ask("/api/project?p=" + json.loads(tell.ask("/api/home"))["projects"][0]["id"]))
    return {t["id"]: (t["state"], t["done"]) for t in p["tasks"]}, {f.name: f.read_text(encoding="utf-8") for f in sorted((folder() / "flow" / "tasks").glob("*.md"))}, p


try:
    ok(f"the flow from before runs ({BEFORE})", api()["version"] == BEFORE and len(running("keeper.py")) == KEEPS, (api(), running("keeper.py")))
    if KEEPS:
        flows(f"import ais_keys,language;ais_keys.save_entry({HIS!r});language.set_language('English')")
        tell.ask("/api/add", {"name": NAME, "path": ""})
        begun()
        rules, guided = (HOME / "plugin" / "RULES.md").read_bytes(), (HOME / "plugin" / "scripts" / "learn.py").exists()  # what the one before had
        set_there, there = his(), work()
        ok("a task half built, a plan waiting, one accepted", there[0] == {"half": ("in-progress", 1), "plan": ("awaiting-approval", 0), "first": ("done", 1)}, there[0])
        ok("he set a key, a limit, a language and a project there", set_there == ("[('before', 'key.one.before', 4321)] English", [NAME]), set_there)
    shutil.copy(WHOLE / "flow.zip", PACK / "flow.zip")
    publish("99.1.0", broken=True, spoils=flows("import flowhome;print(hasattr(flowhome,'BEFORE'))") == "True")  # the one from before puts itself back: 3.27 and before did not keep his settings aside yet
    now = press()
    for _ in range(20):  # the board answers a moment before the keepers have changed over
        if len(keepers := running("keeper.py")) == KEEPS:
            break
        time.sleep(1)
    ok("this one does not start: the one from before is back, as it was", now["version"] == BEFORE and now["failed"] == "99.1.0" and len(keepers) == KEEPS, (now, keepers))
    shutil.copy(WHOLE / "flow.zip", PACK / "flow.zip")
    publish("99.1.1")
    now = press()
    keepers = running("keeper.py", "keeper.py update")  # not the one that put it in: it says it is done a moment before it has ended
    ok("updated from the one before, kept by a keeper", now["version"] == "99.1.1" and len(keepers) == 1 and len(running("server.py", "keeper.py")) == 1,
       (now, keepers, running("server.py")))
    ok("the home page answers", json.loads(tell.ask("/api/home"))["update"]["done"]["version"] == "99.1.1")
    if KEEPS:
        ok("this one reads all he set in the one before", his() == set_there, his())
        after, chat = work(), hook("x")
        ok("the tasks go on where they were, their files untouched", after[:2] == there[:2], after[:2])
        # one that had the course already: this was his first task in it, so its last step is shown
        ok("he accepted one before: " + ("the end of his course" if guided else "no course"), after[2]["learn"]["accepted"] == 1 and after[2]["learn"]["course"] == (0 if guided else None), after[2]["learn"])
        # where a real browser has the board open (Windows opens one), the page came up by itself there and is already noted as seen: then what it said is asked as before that
        seen = json.loads(flows("import json,update;s=update.state();print(json.dumps((s.get('seen') or {}).get('at')==s['done']['at']))"))
        news, new = json.loads(flows("import json,update,versionnotes;update.state(seen={});print(json.dumps([versionnotes.news(),versionnotes.about('English')['new']]))"))
        ok("he is told what is new, of every version since" + (" (a browser here showed it already)" if seen else ""), (seen or after[2]["news"] == "page") and news == "page" and new == since(), (after[2]["news"], news, new))
        names = json.loads(tell.ask("/api/update"))["names"]
        ok("it is called by the new numbers, a test version as one", names["version"] == {"kind": "beta", "shown": "99.1.1-beta"}, names)
        new_rules = (HOME / "plugin" / "RULES.md").read_bytes() != rules
        ok("the open chat " + ("is told to read the new rules before it goes on" if new_rules else "goes on, the rules are the same"), ("RULES.md" in chat) == new_rules and "half" in chat, chat)
finally:
    print((HOME / "update.log").read_text(encoding="utf-8") if (HOME / "update.log").exists() else "no update.log")
tell.done()
