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
import language
import words
from msg import msg

MIRROR = "https://registry.npmmirror.com/"  # the same published packages, reachable in mainland China
GUIDE = flowhome.HOME / "guide.json"  # his answer to 「你写过程序吗」: how he is led to an AI
REFUSED = re.compile(r"401|403|authenticat|incorrect api key|unauthori[sz]ed|invalid.{0,12}key", re.I)  # a vendor does not know this key
READY = flowhome.HOME / "ready.json"  # the AIs that answered when he set them up, in that order (ais.with_defaults)
WINDOWS, MAC = os.name == "nt", sys.platform == "darwin"


def guide(pick=None):
    """How he is led to an AI: "steps" (he never made a program: one question, one step at a time), "all" (he has: the
    whole list), "" while he was not asked. pick: what he chose now."""
    if pick in ("steps", "all"):
        ais.jsave_private(GUIDE, {"guide": pick})
    return ais.jload(GUIDE, {}).get("guide", "")


def program(ai):
    return (ais.entries().get(ai) or {}).get("chat_new", [""])[0]


def find_programs():
    """Let this program find what the vendors' installers put in his own folders, without waiting for a new sign-in."""
    local = Path(os.environ.get("LOCALAPPDATA") or Path.home())
    own = [Path.home() / ".local" / "bin"] + ([local / "Programs/OpenAI/Codex/bin", local / "agy/bin", local / "Microsoft/WinGet/Links", Path.home() / ".grok" / "bin"] if WINDOWS else [])
    now = os.environ.get("PATH", "").split(os.pathsep)
    os.environ["PATH"] = os.pathsep.join(now + [str(d) for d in own if str(d) not in now])


def state(ai):
    """Where he is with this AI: "install", "login" or "ready" (asked of its own program now, nothing kept)."""
    e = ais.entries().get(ai) or {}
    if not shutil.which(program(ai)):
        return "install"
    if e.get("paid") or not e.get("login_check"):
        return "ready"
    return "ready" if ais_models.signed_in(e) else "login"


def accounts():
    """Everything 「AI 账号」 shows: the AIs he signs in to, the ones he pastes a key for (a monthly plan, or paid by use),
    where he is with each, and the names he may know them by (ask: one list, "pick" the one for who knows none)."""
    known, ready = ais.entries(), ais.jload(READY, [])
    saved = {e.get("vendor"): e for e in sorted(ais.paid(), key=lambda e: e["id"] == e.get("vendor"))}  # a vendor's own entry before one he named
    asked = {}
    threads = [threading.Thread(target=lambda k=k: asked.update({k: state(k)})) for k, e in known.items() if not e.get("paid")]
    for t in threads:
        t.start()
    for t in threads:
        t.join(40)
    chinese = language.language() == "中文"  # not shown to him
    logins = [{"id": k, "name": known[k]["name"], "state": asked.get(k, "login"), "ready": k in ready, "untried": bool(known[k].get("untested")), "buy": known[k].get("buy", ""),
               "ask": {"name": msg(known[k]["ask"]), "why": msg("要有它的账号，多数要付月费。它不对中国大陆提供服务。")} if known[k].get("ask") else None} for k in known if k in asked]
    keyed = [{"vendor": v, "name": p["name"], "ask": p.get("ask"), "plan": "plan" in p, "price": msg("用多少付多少"), **(p.get("plan") or p["start"]), "untried": not (p.get("plan") or p["start"]).get("tried"),
              "id": "api:" + saved[v]["id"] if v in saved else "", "ready": v in saved and "api:" + saved[v]["id"] in ready,
              "key_end": ais.shown(saved[v])["key_end"] if v in saved else ""} for v, p in ais.PRESETS.items() if "plan" in p or "start" in p]
    return {"guide": guide(), "logins": logins, "keyed": keyed, "near": "key" if chinese else "login",
            "pick": {"id": "deepseek", "why": msg("推荐 DeepSeek：不用按月买，充一点钱就能开始，在国内能直接用。")} if chinese
            else {"id": "claude", "why": msg("推荐 Claude：写程序很强，flow 用得最多的就是它。要付月费。")}}


def with_key(vendor, key):
    """He pasted a key for a vendor: save it and ask it one real question. What act says, and "ai", the entry. A key that
    did not work never takes the place of one he had; one the vendor refused is not kept at all."""
    eid = ais_keys.entry_id(vendor, "")
    had = next((e for e in ais.paid() if e["id"] == eid), None)
    e, why = ais_keys.from_page({"vendor": vendor, "key": key, "model": (had or {}).get("model") or ""})
    if why:
        return {"said": why, "state": "login", "line": "", "ai": ""}
    ai = "api:" + e["id"]
    out = {**act(ai, "try"), "ai": ai}
    if out["said"] and had:
        ais_keys.save_entry(had)
    elif out["said"] and REFUSED.search(ais_models.probes(ai).get("|", {}).get("why", "")):
        ais_keys.delete_entry(e["id"])
        out["ai"] = ""
    return out


def pressed(body):
    """What the page sent: how he wants to be led, a key pasted for a vendor, or a button of one AI."""
    if body.get("do") == "guide":
        return {"guide": guide(body.get("guide"))}
    if body.get("do") == "key":
        return with_key(str(body.get("vendor") or ""), str(body.get("key") or ""))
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
            r = subprocess.run(cmd, capture_output=True, text=True, errors="replace", timeout=900, stdin=subprocess.DEVNULL, env={**os.environ, "CODEX_NON_INTERACTIVE": "1"})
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


def try_it(ai):
    """One real short question. None when it answered (it is then ready for his projects), else why not, for him."""
    ais_models.forget(ai)
    r = ais_models.probe(ai, "")
    if r["s"] == "ok":
        rows = ais.jload(READY, None)
        if rows is None:  # the first one tried here; projects he already has keep the AI they run on (the first is the default)
            rows = [ais.with_defaults({})["developer"]] if flowhome.projects() else []
        if ai not in rows:
            ais.jsave_private(READY, rows + [ai])
        return None
    name = (ais.entries().get(ai) or {}).get("name", ai)
    if ai.startswith("api:") and re.search(r"\b402\b|insufficient.{0,12}(balance|fund)|balance.{0,20}(low|insufficient)|arrear|overdue|余额不足|欠费", r["why"], re.I):  # not shown to him
        return msg("密钥是对的，但 {name} 的账户里没有钱了。去充一点，再试一次。", name=name)
    if ai.startswith("api:") and REFUSED.search(r["why"]):
        return msg("{name} 不认这把密钥。看看是不是复制全了、是不是这一家的密钥。", name=name)
    return msg("{name} 现在很忙，过一会儿再试。", name=name) if r["s"] == "busy" else msg("{name} 没答上来：{why}", name=name, why=r["why"])
