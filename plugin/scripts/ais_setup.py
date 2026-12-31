"""Getting an AI ready on this computer (part of module ais-setup): install its program, open its own sign-in, and see
that it really answers. What to run for each AI is in ais.json (install, login); his passwords and logins stay between
him and the vendor's own program: nothing here reads or keeps them."""
import base64
import hashlib
import io
import json
import os
import platform
import re
import shlex
import shutil
import subprocess
import sys
import tarfile
import threading
import urllib.request
from pathlib import Path

import ais
import ais_keys
import ais_models
import flowhome
import intoais
import projectlist
import language
import store
import tools
import translations
import words
from msg import msg

MIRROR = "https://registry.npmmirror.com/"  # the same published packages, reachable in mainland China
GUIDE = flowhome.HOME / "guide.json"  # his answer to 「你写过程序吗」: how he is led to an AI
UNPAID = re.compile(ais_models.status(402) + r"|insufficient.{0,12}(balance|fund)|balance.{0,20}(low|insufficient)|arrear|overdue|余额不足|欠费", re.I)  # not shown to him
REFUSED = re.compile(ais_models.status(401, 403) + r"|authenticat|incorrect api key|unauthori[sz]ed|invalid.{0,12}key", re.I)
READY = ais.READY
WINDOWS, MAC = os.name == "nt", sys.platform == "darwin"


def guide(pick=None):
    """How he is led to an AI: "steps" (he never made a program: one question, one step at a time), "all" (he has: the
    whole list), "" while he was not asked. pick: what he chose now."""
    if pick in ("steps", "all"):
        store.save(GUIDE, {"guide": pick})
    return store.load(GUIDE, {}, lost_ok=True).get("guide", "")


def program(ai):
    return (ais.entries().get(ai) or {}).get("chat_new", [""])[0]


def find_programs():
    """Let this program find what the vendors' installers put in his own folders, without waiting for a new sign-in."""
    local = Path(os.environ.get("LOCALAPPDATA") or Path.home())
    own = [Path.home() / ".local" / "bin"] + ([Path(d.replace("{local}", str(local)).replace("{home}", str(Path.home()))) for e in ais.entries().values() for d in e.get("windows_bin", [])] if WINDOWS else [])
    now = os.environ.get("PATH", "").split(os.pathsep)
    os.environ["PATH"] = os.pathsep.join(now + [str(d) for d in own if str(d) not in now])


def _stands(ai):
    """Where he is with this AI (state), and whether it is surely signed out, not only unknown (out)."""
    if not shutil.which(program(ai)):
        return "install", False
    signed = ais_models.signed_in_here(ai)
    return "in" if signed else "login", signed is False


def state(ai):
    """Where he is with this AI: "install", "login" or "in", signed in (asked of its own program now, nothing kept)."""
    return _stands(ai)[0]


def accounts():
    """Everything 「AI 账号」 shows: the AIs he signs in to, the ones he pastes a key for (a monthly plan, or paid by use),
    where he is with each (state), whether it ever answered him a real question here (worked: ready.json) and still can (answered: not when it is surely signed out, out), and the names he may know them by (ask: one list, "pick" the one for who knows none)."""
    known, answered = ais.entries(), store.load(READY, [])
    saved = {e.get("vendor"): e for e in sorted(ais.paid(), key=lambda e: e["id"] == e.get("vendor"))}  # a vendor's own entry before one he named
    asked = {}
    threads = [threading.Thread(target=lambda k=k: asked.update({k: _stands(k)})) for k, e in known.items() if not e.get("paid")]
    for t in threads:
        t.start()
    for t in threads:
        t.join(40)
    chinese = language.language() == "中文"  # not shown to him
    logins = [{"id": k, "name": known[k]["name"], "state": asked[k][0], "answered": k in answered and not asked[k][1], "out": asked[k][1], "worked": k in answered, "untried": bool(known[k].get("untested")), "buy": known[k].get("buy", ""), "account": known[k].get("account", ""), "in_china": bool(known[k].get("in_china")),
               "ask": {"name": msg(known[k]["known_as"]), "why": msg("要有它的账号，多数要付月费。") if known[k].get("in_china") else msg("要有它的账号，多数要付月费。它不对中国大陆提供服务。")} if known[k].get("known_as") else None} for k in known if k in asked]
    keyed = [{"vendor": v, "name": p["name"], "ask": p.get("ask"), "plan": "plan" in p, "price": msg("用多少付多少"), **(p.get("plan") or p["start"]), "untried": not (p.get("plan") or p["start"]).get("tried"),
              "id": "api:" + saved[v]["id"] if v in saved else "", "answered": v in saved and "api:" + saved[v]["id"] in answered,
              "key_end": "", "monthly": True, "daily_tokens": None, **({k: ais.shown(saved[v])[k] for k in ("key_end", "monthly", "daily_tokens")} if v in saved else {}), "unsure": ais.unsure(v)} for v, p in ais.PRESETS.items() if "plan" in p or "start" in p]
    return {"guide": guide(), "logins": logins, "keyed": keyed, "left_out": ais.LEFT_OUT, "near": "key" if chinese else "login",
            "pick": {"id": "deepseek", "why": msg("推荐 DeepSeek：不用按月买，充一点钱就能开始，在国内能直接用。")} if chinese
            else {"id": "claude", "why": msg("推荐 Claude：写程序很强，flow 用得最多的就是它。要付月费。")}}


def _had(body):
    """The entry he already has that this save is about, or None."""
    eid = ais_keys.entry_id(str(body.get("vendor") or "other"), str(body.get("name") or "").strip())
    return next((e for e in ais.paid() if e["id"] == eid), None)


def save_key(body):
    """What he filled in under 「加一个 API 密钥」, saved: (the entry, None), or (None, why not, for him). Another key where
    he already has one is tried first (with_key): many vendors show a key only once, so the old one could not be got back."""
    had, key = _had(body), str(body.get("key") or "").strip()
    if not (had and had.get("key") and key and key != had["key"]):
        return ais_keys.from_page(body)
    out = with_key(body)
    if out["said"]:
        return None, msg("新贴的这把没试通，所以还在用原来那把。{why}", why=words.word(out["said"]["key"], **out["said"]["vars"]))
    return _had(body), None


def with_key(body):
    """He pasted a key for a vendor (body as ais_keys.read_page takes it): ask it one real question, then save it. What act
    says, and "ai", the entry ("" when it was not saved). Nothing is written before the answer is there: a key that did not
    work never takes the place of one he had, and one the vendor does not know is not kept at all."""
    had = _had(body)
    e, why = ais_keys.read_page({**body, "model": body.get("model") or (had or {}).get("model") or ""})
    new = None if why else ais_keys.merged(ais.paid(), e)
    if not new:
        why = why or ais_keys.NO_KEY
        return {"said": why, "state": "login", "line": "", "ai": ""}
    ai = "api:" + e["id"]
    with ais.trying(new):
        said = install(ai) if state(ai) == "install" else None
        r = {} if said else _ask(ai)
        said = said or _said(ai, r)
        out = {"said": said, "line": "", "state": state(ai), "ai": ai}
    if said and (had or _why_not(r) == "key"):
        ais_models.forget(ai)  # what was found is about a key that is not kept
        return {**out, "ai": ai if had else ""}
    if not ais_keys.save_entry(e, tried=True, had=bool(had)):  # he deleted it meanwhile
        return {**out, "said": msg("这条 API 密钥已经不在了"), "ai": ""}
    if not said:
        _answers(ai)  # only now: nothing names a key that is not saved, and nothing below can keep it from being saved
    return out


def _why_not(r):
    """What a vendor's refusal of one question (a probe) is about: "money" (it knows the key, the account is empty), "key" (it
    does not know the key), or "" (anything else: busy, no answer)."""
    why = r.get("why", "")
    return "money" if UNPAID.search(why) else "key" if r.get("s") == "bad" and REFUSED.search(why) else ""


def pressed(body):
    """What the page sent: how he wants to be led, a key pasted for a vendor, or a button of one AI."""
    if body.get("do") == "guide":
        return {"guide": guide(body.get("guide"))}
    if body.get("do") == "key":
        return with_key({"vendor": str(body.get("vendor") or ""), "key": str(body.get("key") or "")})
    return act(str(body.get("ai") or ""), str(body.get("do") or ""))


def act(ai, do):
    """What he pressed: {"said": a sentence for him, or None when it worked, "state", "line": a line to run himself}."""
    if ai not in ais.entries():
        return {"said": msg("没有这个 AI。"), "state": "install", "line": ""}
    out = {"said": None, "line": ""}
    if do == "install":
        out["said"] = install(ai)
    elif do == "login":
        out["line"] = login(ai)
    elif do == "try":
        out["said"] = (install(ai) if state(ai) == "install" else None) or try_it(ai)
    elif do == "logout":
        out["said"] = logout(ai)
    return {**out, "state": state(ai)}


def install(ai):
    """Install its program: from the vendor's own installer, and where there is a mirror in China, from that too: first
    for one he pastes a key for (mostly vendors in China), else when the vendor's site does not answer. None when it is there, else the
    sentence to show him."""
    e = ais.entries().get(ai) or {}
    if not shutil.which(program(ai)):
        how = next((v["install"] for v in ais.entries().values() if v.get("install") and v["runs_with"] == e.get("runs_with")), {})
        line = how.get("windows" if WINDOWS else "unix", "")
        cmd = ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", line] if WINDOWS else ["bash", "-o", "pipefail", "-c", line]
        def vendor():
            r = subprocess.run(cmd, capture_output=True, text=True, errors="replace", timeout=900, stdin=subprocess.DEVNULL, env={**tools.base.without_keys(os.environ), "CODEX_NON_INTERACTIVE": "1"})
            return (r.stderr or r.stdout).strip()
        ways = [vendor] + ([lambda: _from_mirror(how["mirror"], program(ai))] if how.get("mirror") else [])
        said = ""
        for way in reversed(ways) if e.get("paid") else ways:
            try:
                said = way() or said
            except (OSError, ValueError, KeyError, StopIteration, tarfile.TarError, subprocess.TimeoutExpired) as err:
                said = str(err)
            find_programs()
            if shutil.which(program(ai)):
                break
        if not shutil.which(program(ai)):
            return msg("{name} 没装上：{why}", name=e.get("name", ai), why=said[-300:])
    ais_models.forget(ai)
    return None


def _from_mirror(package, name):
    """One program file out of the vendor's published package for this kind of computer, its fingerprint checked."""
    arch = "arm64" if platform.machine().lower() in ("arm64", "aarch64") else "x64"
    with urllib.request.urlopen(f"{MIRROR}{package}-{'win32' if WINDOWS else sys.platform}-{arch}/latest", timeout=60) as r:
        dist = json.loads(r.read())["dist"]
    with urllib.request.urlopen(dist["tarball"], timeout=600) as r:
        data = r.read()
    if dist["integrity"] != "sha512-" + base64.b64encode(hashlib.sha512(data).digest()).decode():
        raise ValueError("the downloaded package does not match its fingerprint")
    at = Path.home() / ".local" / "bin" / (name + (".exe" if WINDOWS else ""))
    at.parent.mkdir(parents=True, exist_ok=True)
    with tarfile.open(fileobj=io.BytesIO(data)) as t:
        member = next(m for m in t.getmembers() if m.isfile() and Path(m.name).name in (name, name + ".exe"))
        at.with_name(at.name + ".new").write_bytes(t.extractfile(member).read())
    at.with_name(at.name + ".new").chmod(0o755)
    os.replace(at.with_name(at.name + ".new"), at)


def login(ai):
    """Open the vendor's own sign-in in a terminal window on this computer. "": the window is open; else the line he runs
    in a terminal himself (a server, or no window possible here)."""
    entry = ais.entries().get(ai) or {}
    line = entry.get("login", "")
    tip = words.word("浏览器会打开登录页，登录完回到看板。这个窗口可以关掉。")
    if WINDOWS:
        subprocess.Popen(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-NoExit", "-Command", f"Write-Host '{tip}'; {line}"], creationflags=subprocess.CREATE_NEW_CONSOLE)
        return ""
    if not MAC and (not (os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY")) or not shutil.which("x-terminal-emulator")):
        return entry.get("login_away", line)  # its own way to sign in with the browser of another device, where it has one
    f = flowhome.HOME / "login.command"
    f.write_text(f"#!/bin/bash\nexport PATH={shlex.quote(os.environ['PATH'])}\nclear\necho {shlex.quote(tip)}\n{line}\n", encoding="utf-8")
    f.chmod(0o700)
    subprocess.Popen(["open", "-a", "Terminal", str(f)] if MAC else ["x-terminal-emulator", "-e", str(f)], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return ""


def logout(ai):
    """Sign him out of this AI on this computer with its own command. None when its program itself says now that nobody is
    signed in, else the sentence for him: "signed out" is never said on the command's word alone. It leaves the list of AIs that are ready."""
    e = ais.entries()[ai]
    if e.get("paid") or not e.get("logout") or not shutil.which(program(ai)):
        return msg("没有这个 AI。")
    try:
        r = subprocess.run([shutil.which(program(ai)), *e["logout"][1:]], capture_output=True, text=True, errors="replace", timeout=60, stdin=subprocess.DEVNULL, env=tools.of(e).own_env())
        said, went = (r.stderr or r.stdout).strip()[-300:], r.returncode == 0
    except (OSError, subprocess.SubprocessError) as err:
        said, went = str(err), False
    ais_models.forget(ai)
    still = ais_models.signed_in(e)
    if still is False and not went and not e["login_check"].get("no"):
        still = None  # its check cannot tell "nobody" from "no answer", and the command failed
    if still or still is None:
        return msg("{name} 没退出来：{why}", name=e["name"], why=said) if still else msg("问不出 {name} 退出了没有。过一会儿再看一次。", name=e["name"])
    projectlist.keep(ais.with_defaults)  # the projects he has stay with the AIs they run on: another one may cost him money
    ais.answered(ai, False)
    return None


def try_it(ai):
    """One real short question. None when it answered (it is then ready for his projects), else why not, for him."""
    said = _said(ai, _ask(ai))
    if not said:
        _answers(ai)
    return said


def _ask(ai):
    ais_models.forget(ai)
    return ais_models.probe(ai, "")


def _answers(ai):
    """This AI answered him: it is ready for his projects."""
    projectlist.keep(ais.with_defaults)  # the projects he has stay with the AIs they run on: another one may cost him money
    # the first one tried here
    first = [] if READY.exists() or not projectlist.projects() else [ais.with_defaults({})["developer"]]
    ais.answered(ai, True, first)
    print(*intoais.put_in(), translations.render(), sep="\n", flush=True)  # it may be new here: flow goes into it, in his language


def _said(ai, r):
    """What the answer to that question (a probe) is for him: None when it answered."""
    if r["s"] == "ok":
        return None
    name = (ais.entries().get(ai) or {}).get("name", ai)
    about = _why_not(r) if ai.startswith("api:") else ""
    if about == "money":
        return msg("密钥是对的，但 {name} 的账户里没有钱了。去充一点，再试一次。", name=name)
    if about == "key":
        return msg("{name} 不认这把密钥。看看是不是复制全了、是不是这一家的密钥。", name=name)
    return msg("{name} 现在很忙，过一会儿再试。", name=name) if r["s"] == "busy" else msg("{name} 没答上来：{why}", name=name, why=r["why"])
