"""What each AI can do now, asked of the AI itself (mechanical): is it installed and logged in, which models it offers
his account, the model and effort a run uses when he chose none, a short probe of a model, and the board's table of
features. Module ai-models."""
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
import urllib.parse
import urllib.request
from pathlib import Path

import ais  # scripts folder, beside it
import store
import tools

LISTS = ais.HOME / "model-lists.json"  # each AI's model list as last asked: every program (the status card too) reads the same


# What each AI can do on the board (the settings page's 「功能对照表」), counted from its entry: mechanical, decision 30.
# yes: built and run here; part: built but never run here (a subscription AI marked untested in ais.json, a paid entry
# with no passed probe); no: the vendor offers none; todo: not built yet.
FEATURES = ("chat", "keep", "quota", "model", "effort", "list", "open", "interject")  # a new one gets its name for him in canTable (plugin/board/roles.js)


def why_not(entry):
    """Why a feature is no or todo for this AI, where its entry says (interject_why: a sentence for him, translated by
    the page): {feature: sentence}."""
    return {"interject": entry["interject_why"]} if entry.get("interject_why") and not entry.get("stream_input") else {}


def can(ai, entry):
    """Each of FEATURES for one AI: yes | part | no | todo."""
    paid = bool(entry.get("paid"))
    out = {"chat": "yes", "keep": "yes" if entry.get("chat_resume") else "todo",
           "quota": "yes" if paid or entry and tools.of(entry).usage() else "no",
           "model": "yes" if entry.get("model_arg") else "no",
           "effort": "yes" if entry.get("efforts") and entry.get("effort_arg") else "no",
           "list": "yes" if entry and tools.of(entry).records else "todo",
           "open": "yes" if entry.get("resume_cmd") else "todo",
           "interject": "yes" if entry.get("stream_input") else "no" if entry.get("background") and not tools.of(entry).joining else entry.get("interject", "todo")}  # ais.json says "no" where measured impossible
    if entry.get("untested") or paid and not any(p.get("s") == "ok" for p in probes(ai).values()):
        out = {k: "part" if v == "yes" else v for k, v in out.items()}
    return out


def forget(ai):
    """Drop what was read about this AI (can it run, its models, its probes' results): read with its entry, they are
    stale once it changes."""
    with _CACHE_LOCK:
        for k in [k for k in _CACHE if len(k) > 1 and k[1] == ai]:
            del _CACHE[k]
    for f in (PROBES, LISTS):  # its probes' results and its kept model list
        store.change(f, lambda kept: {k: v for k, v in kept.items() if k != ai} if ai in kept else None, {}, lost_ok=True)


def _own_settings(entry, model=""):
    """What the AI's own settings file says it uses when told nothing ({model, effort}), as ais.json's own_settings
    names it: the file (.toml or .json), the key of its model, of its effort, and of an effort kept per model
    (effort_per_model, a dotted path with {model}: Claude's modelSettings.<model>.effortLevel). model: the one that will
    run, for an effort kept per model. {} when there is none or it cannot be read."""
    spec = entry.get("own_settings") or {}
    try:
        text = Path(os.path.expanduser(spec["file"])).read_text()
        if spec["file"].endswith(".toml"):
            import tomllib
            conf = tomllib.loads(text)
        else:
            conf = json.loads(text)
    except (KeyError, OSError, ValueError, ImportError):
        return {}

    def at(path):
        v = conf
        for k in path.split("."):
            v = v.get(k) if isinstance(v, dict) else None
        return str(v) if isinstance(v, str) else ""
    m = at(spec["model"]) if spec.get("model") else ""
    runs = model or m or entry.get("default_model", "")
    per = at(spec["effort_per_model"].replace("{model}", runs)) if spec.get("effort_per_model") and runs else ""
    return {"model": m, "effort": per or (at(spec["effort"]) if spec.get("effort") else "")}


def defaults(ai, model="", listed=True):
    """(model, effort) a run of this AI uses when he chose none: the one place defaults are defined, so what the board
    shows is what runs (commands carry these). model: the one he chose, if any (its effort default then). The model:
    a paid entry's saved model, else its vendor's in PRESETS; a subscription AI's own settings file, else ais.json's
    default_model; else the first its list offers (listed=False: not asked, for callers that must not run commands,
    like the status card every turn). The effort: the AI's own settings file, else the entry's default_effort, else
    the model's own (Codex's catalog: def); "" when none is known or the AI takes no effort. listed=False: the list as
    last kept (model_list ask=False), so no command runs and the answer is the board's."""
    entry = ais.entries().get(ai) or {}
    own = {} if entry.get("paid") else _own_settings(entry, model)
    if entry.get("paid"):
        e = next((x for x in ais.paid() if x["id"] == entry["paid"]), {})
        m = model or ais.model_of(e)
    else:
        m = model or own.get("model") or entry.get("default_model") or ""
    rows = model_list(ai, ask=listed) if not m or not (own.get("effort") or entry.get("default_effort")) else []
    m = m or next((x["id"] for x in rows), "")
    ef = own.get("effort") or entry.get("default_effort") or next((x.get("def", "") for x in rows if x["id"] == m), "")
    return m, (ef if entry.get("effort_arg") and ef in (entry.get("efforts") or [ef]) else "")


def pick(ai, model="", effort="", listed=True):
    """The model and effort a run uses: the ones he chose, each "" filled from defaults."""
    dm, de = defaults(ai, model, listed)
    return model or dm, effort or de


def _run(entry, cmd, timeout=20, lines=()):
    """Run one of this AI's own commands (lines: what it is given on its input): (exit status, its output, its warnings and notes), or (None, "", why) when it
    cannot run. Kept apart: an answer to parse is only in the output (Codex writes warnings beside its model list),
    while some say what we look for among the notes (Codex's "Logged in")."""
    if not shutil.which(cmd[0]):
        return None, "", "not installed"
    try:
        given = "".join(x.replace("{tmp}", json.dumps(tempfile.gettempdir())[1:-1]) + "\n" for x in lines)
        r = subprocess.run(cmd, capture_output=True, encoding="utf-8", errors="replace", timeout=timeout, input=given, env=tools.of(entry).own_env())  # as his chats run: "signed in" must not be said because of a paid key
        return r.returncode, r.stdout or "", r.stderr or ""
    except (OSError, subprocess.SubprocessError) as e:
        return None, "", str(e)[:160]


def signed_in(entry):
    """Is he signed in to this AI, as its own command says now: True, False, or None: it could not be asked, or it said
    neither (no network, its service down), for an entry that knows how "not signed in" reads (login_check's no)."""
    check = entry["login_check"]
    code, said, notes = _run(entry, check["cmd"], 30, check.get("input", ()))
    if code is None:
        return None
    if check.get("no") and check["no"] in said + notes:
        return False
    return (check["ok"] in said + notes if check.get("ok") else code == 0) or (None if check.get("no") else False)


_CACHE, _CACHE_LOCK = {}, threading.Lock()


def _cached(key, seconds, make):
    with _CACHE_LOCK:
        hit = _CACHE.get(key)
        if hit and time.time() - hit[0] < seconds:
            return hit[1]
    value = make()
    with _CACHE_LOCK:
        _CACHE[key] = (time.time(), value)
    return value


VERSION = re.compile(r"\d+(?:\.\d+)+")


def can_talk(entry, signed):
    """Whether its chats run, signed being signed_in's answer: also when that could not be asked, or on a login made from a
    remote session (tool.afar). The one rule, for what he can choose and for sending his words."""
    return signed is not False or tools.of(entry).afar()


def available(ai):
    """Can this AI be used on this computer now: {installed, logged_in (True/False/None = cannot tell), version, latest,
    why; afar: not signed in here, but its chats run on a login made from a remote session; ready: he can choose it and
    talk to it (the one answer to that: the board and usable read it)}. Only its own commands are asked (mechanical); read again after a minute."""
    def make():
        entry = ais.entries().get(ai) or {}
        cmd = entry.get("chat_new") or [""]
        out = {"installed": bool(shutil.which(cmd[0])), "logged_in": None, "ready": False, "version": "", "latest": "", "why": ""}
        if entry.get("paid"):
            out["logged_in"] = bool(next((e for e in ais.paid() if e["id"] == entry["paid"]), {}).get("key"))
            out["ready"] = out["installed"] and out["logged_in"]
            return out
        if not out["installed"]:
            out["why"] = "not installed"
            return out
        if entry.get("version_cmd"):
            _, said, _ = _run(entry, entry["version_cmd"])
            m = VERSION.search(said)
            out["version"] = m.group(0) if m else ""
        if entry.get("latest_cmd"):
            code, said, _ = _run(entry, entry["latest_cmd"], 15)
            m = VERSION.search(said) if code == 0 else None
            out["latest"] = m.group(0) if m else ""
        if entry.get("login_check"):
            out["logged_in"] = signed_in(entry)
            if out["logged_in"] is False:
                out["why"] = "not logged in"
                out["afar"] = can_talk(entry, False)
        out["ready"] = can_talk(entry, out["logged_in"])
        return out
    return _cached(("available", ai), 60, make)


def signed_in_here(ai):
    """Whether 「AI 账号」 can leave out the sign-in button: only when the program surely says he is signed in on this
    computer. Stricter than available's ready on purpose: "cannot tell", or a login that only its chats have, is
    enough to choose it, but there he is offered to sign in: both are None; False is surely signed out, nothing of it
    works. Asked now, never the kept answer: he may just have."""
    e = ais.entries().get(ai) or {}
    if e.get("paid") or not e.get("login_check"):
        return True
    signed = signed_in(e)
    return signed if signed or not can_talk(e, signed) else None


def older(have, latest):
    """Is version have older than latest (both like 0.170.0)."""
    try:
        return bool(have and latest) and tuple(map(int, have.split("."))) < tuple(map(int, latest.split(".")))
    except ValueError:
        return False


def model_list(ai, ask=True):
    """The models this AI offers his account now, each {id, efforts}: from its own models_cmd when it has one (only
    what that command lists), else the entry's models; a paid entry: only what its vendor's models address lists for his
    key (asking costs nothing), its own saved model first when listed; nothing when the vendor does not answer. Read again
    after ten minutes. The list lives only in model-lists.json, so every program
    reads the same one and computes the same defaults; a failed ask of its models_cmd keeps the last list and says so
    (failed: unlisted), asked again after a minute; ask=False: that list however old, no AI's command run (the
    status card every turn)."""
    kept = store.load(LISTS, {}, lost_ok=True).get(ai) or {}
    if not ask or kept and time.time() - kept.get("at", 0) < (60 if kept.get("failed") else 600):
        return kept.get("rows") or []
    def make():
        entry = ais.entries().get(ai) or {}
        if entry.get("paid"):
            e = next((x for x in ais.paid() if x["id"] == entry["paid"]), {})
            ids = api_models(e) or list(ais.PRESETS.get(e.get("vendor") or "", {}).get("models", []))
            ids.sort(key=lambda i: i != e.get("model"))
            return [{"id": i, "efforts": entry.get("efforts", [])} for i in ids]
        levels = entry.get("efforts", [])
        mc = entry.get("models_cmd")
        if mc:
            code, said, _ = _run(entry, mc["cmd"], 30, mc.get("input", ()))
            return tools.of(entry).models(said, levels) if code == 0 else None
        return [{"id": m, "efforts": levels} for m in entry.get("models", [])]

    def make_kept():
        rows = make()
        now = {"at": time.time(), "rows": rows or [], "failed": False} if rows is not None else {"at": time.time(), "rows": kept.get("rows") or [], "failed": True}
        store.change(LISTS, lambda all: {**all, ai: now}, {}, lost_ok=True)
        return now["rows"]
    return make_kept()


def unlisted(ai):
    """The last ask for its models failed: what model_list gives is an older list, or none."""
    return bool((store.load(LISTS, {}, lost_ok=True).get(ai) or {}).get("failed"))


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None  # urllib then raises the redirect as an error: the key is never sent on


def api_models(e):
    """The model ids a paid entry's vendor lists for his key: GET its models address (the entry's own models_url, else
    its vendor's in PRESETS); [] when there is none or the vendor does not answer. The key goes only to that address,
    and only when it is on the same site as the entry's own address; a redirect elsewhere is not followed (it would
    carry the key along)."""
    url = e.get("models_url") or ais.PRESETS.get(e.get("vendor") or "", {}).get("models_url") or ""
    key = str(e.get("key") or "")
    own = urllib.parse.urlparse(ais.address(e)).hostname
    if not url.startswith("https://") or not key or urllib.parse.urlparse(url).hostname != own:
        return []  # the key is only ever sent to the site it was saved for (a gateway's key never goes to the vendor)
    auth = ais.AUTH.get(e.get("models_auth") or ais.PRESETS.get(e.get("vendor") or "", {}).get("models_auth") or "bearer", ais.AUTH["bearer"])
    req = urllib.request.Request(url, headers={**auth(key), "User-Agent": "flow"})
    try:
        with urllib.request.build_opener(_NoRedirect).open(req, timeout=15) as r:
            said = json.loads(r.read().decode("utf-8", "replace"))
    except (OSError, ValueError):
        return []
    rows = (said.get("data") or said.get("models") or []) if isinstance(said, dict) else []  # OpenAI-style data[].id; Google models[].name
    ids = [(x.get("id") or str(x.get("name") or "").removeprefix("models/")) for x in rows if isinstance(x, dict)]
    return [i for i in ids if isinstance(i, str) and ais.MODEL_NAME.fullmatch(i)]


def efforts_of(ai, model):
    """The efforts this AI takes for this model: the model's own list when its models_cmd gives one, else the entry's."""
    m = next((x for x in model_list(ai) if x["id"] == model), None)
    return m["efforts"] if m else ais.entries().get(ai, {}).get("efforts", [])


def takes(ai, model, effort):
    """His choice as this AI can run it: (model, effort), each "" when the AI takes none (a paid entry of one model) or
    not this one (an effort the AI he had before knew). Every way of choosing goes through here."""
    model = model if ais.entries()[ai].get("model_arg") else ""
    return model, effort if effort in efforts_of(ai, model) else ""


def usable(ai, model=""):
    """"" when this AI (and model, if one) can be chosen now, else why not: not installed, not logged in, model not
    offered (its own list does not have it)."""
    a = available(ai)
    if not a["ready"]:
        return a["why"] or ("not logged in" if a["installed"] else "not installed")
    listed = model_list(ai)
    if model and listed and model not in [m["id"] for m in listed]:
        return "model not offered"
    return ""


PROBES = ais.HOME / "models.json"


def status(*codes):
    """A pattern for these answers of a website, each as a number by itself: never digits inside a request's number or id."""
    return rf"(?<![\w.-])(?:{'|'.join(map(str, codes))})(?![\w-]|[.]\d)"


# a probe that failed for a reason that passes (busy, overloaded, rate or quota limits): the model itself is fine, so
# the board shows 「服务繁忙」 and not 「不可用」. Not the same question as turns.explain's (should he switch to another
# AI: only quota and balance), so the two lists differ: Overloaded is busy, never "out of quota" (lessons).
BUSY = re.compile(r"rate.?limit|overload|quota|usage limit|too many|try again|" + status(429, 529, 503), re.I)


def shell(line):
    """A command line of ais.json as arguments. They are written for the shell the AIs use: on Windows that is the bash
    that comes with Git (cmd knows neither ~ nor /dev/null), never the bash of Windows itself (another system, WSL)."""
    if os.name != "nt":
        return ["/bin/sh", "-c", line]
    git = Path(shutil.which("git") or "git").resolve()
    return [next((str(b) for d in git.parents if (b := d / "bin" / "bash.exe").is_file()), "bash"), "-c", line]


def ask(line, cwd, env, timeout):
    """Run a read-only command line (readonly) and wait for its answer. Given up (too long, or this program is told to end):
    everything it started ends with it, and a paid run counts what it used first (apirun); then TimeoutExpired goes on."""
    p = subprocess.Popen(shell(line), cwd=cwd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, encoding="utf-8", errors="replace", env=env, start_new_session=True)
    if threading.current_thread() is threading.main_thread() and signal.getsignal(signal.SIGTERM) == signal.SIG_DFL:
        signal.signal(signal.SIGTERM, lambda *_: sys.exit(143))
    try:
        out, err = p.communicate(timeout=timeout)
    except BaseException:
        tools.base.end_group(p.pid)
        raise
    return subprocess.CompletedProcess(line, p.returncode, out, err)


def probe(ai, model, effort=""):
    """Say one short line to this AI with this model and effort, read-only, in an empty folder: {s: ok | busy | bad,
    why, ms, at}, kept in ~/.flow3/models.json so the board shows it next time. A subscription AI: its quota (one short
    line; the read-only command of one with a line, Codex and Claude, passes its quota gate first); a paid entry: a little money, through
    apirun, which refuses past his daily limit."""
    with tempfile.TemporaryDirectory() as d:
        cmd = readonly(ai, model, effort).replace("{dir}", d).replace("{prompt}", "Reply with OK.")
        t0 = time.time()
        try:
            r = ask(cmd, d, {**check_env(ai, once=True), **ais.trying_env()}, 120)
            code, said = r.returncode, r.stdout.strip() or r.stderr or ""  # its answer first: beside it go the program's own notes
        except subprocess.TimeoutExpired:
            code, said = None, "no answer in 120 s"
        except OSError as e:
            code, said = None, str(e)
    said = ais.redact(said)
    s = "ok" if code == 0 else "busy" if BUSY.search(said) else "bad"
    lines = [x for x in said.strip().splitlines() if x.strip()]
    out = {"s": s, "why": "" if s == "ok" else (lines[-1] if lines else "")[:160], "ms": int((time.time() - t0) * 1000), "at": time.time()}
    store.change(PROBES, lambda kept: {**kept, ai: {**kept.get(ai, {}), _probed(model, effort): out}}, {}, lost_ok=True)
    return out


def _probed(model="", effort=""):
    """The name one probe is kept under; the page builds the same for its rows (plugin/board/roles.js, probeOf)."""
    return f"{model}|{effort}"


def last_probe(ai, model="", effort=""):
    """What the last probe of this AI with these said ({} when there was none)."""
    return probes(ai).get(_probed(model, effort), {})


def probes(ai):
    """What the last probe of each of this AI's models said: {"<model>|<effort>": {s, why, ms, at}}."""
    return store.load(PROBES, {}, lost_ok=True).get(ai, {})


def check_env(ai, once=False):
    """The environment every run of readonly's command gets, whoever starts it: what an AI may see (ais.ai_env: no paid
    key, so a subscription check never turns into one paid by use). once: a trial question, a refusal said soon."""
    return {**ais.ai_env(ai), **(tools.of(ais.entries()[ai]).once if once else {})}


def without_keys(ai, by=""):
    """What a subscription AI's check begins with when it is typed into a terminal: the paid keys that terminal has are left
    out there too, as check_env does for what flow starts. by: the AI that will type it: one on a paid key has that key's
    address and models around it. "" where there are none, or for a paid entry (apirun does it)."""
    if ai.startswith("api:"):
        return ""
    around = set(os.environ) | (tools.of(ais.entries().get(by) or {}).paid_names() if by.startswith("api:") and by in ais.entries() else set())
    names = sorted(k for k in around - set(ais.ai_env(ai, dict.fromkeys(around, ""))) if re.fullmatch(r"[A-Za-z_]\w*", k))
    return f"unset {' '.join(names)}; " if names else ""


def readonly(ai, model, effort="", listed=True):
    """The entry's read-only check command with the checker's model and effort filled in, defaults included (pick;
    the AI fills {prompt} and {dir}). A program that runs it itself uses shell and check_env with it."""
    entry = ais.entries().get(ai, {})
    model, effort = pick(ai, model, effort, listed)
    return (entry.get("readonly", "").replace("{model}", "".join(" " + w for w in ais.model_words(entry, model)))
            .replace("{effort}", "".join(" " + w for w in ais.effort_words(entry, effort))))
