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
import ais_models
import flowhome
import words
from msg import msg

MIRROR = "https://registry.npmmirror.com/"  # the same published packages, reachable in mainland China
READY = flowhome.HOME / "ready.json"  # the AIs that answered when he set them up, in that order (ais.with_defaults)
WINDOWS, MAC = os.name == "nt", sys.platform == "darwin"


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
    """Everything 「AI 账号」 shows: the AIs he signs in to, the monthly plans he pastes a key for, where he is with each."""
    known, ready, saved = ais.entries(), ais.jload(READY, []), {e.get("vendor"): e for e in ais.paid() if ais.is_plan(e)}
    asked = {}
    threads = [threading.Thread(target=lambda k=k: asked.update({k: state(k)})) for k, e in known.items() if not e.get("paid")]
    for t in threads:
        t.start()
    for t in threads:
        t.join(40)
    return {"logins": [{"id": k, "name": known[k]["name"], "state": asked.get(k, "login"), "ready": k in ready, "untried": bool(known[k].get("untested")), "buy": known[k].get("buy", "")} for k in known if k in asked],
            "plans": [{"vendor": v, "name": p["name"], **p["plan"], "untried": not p["plan"].get("tried"), "id": "api:" + saved[v]["id"] if v in saved else "", "ready": v in saved and "api:" + saved[v]["id"] in ready,
                       "key_end": ais.shown(saved[v])["key_end"] if v in saved else ""} for v, p in ais.PRESETS.items() if "plan" in p]}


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
    for a Chinese plan (he is there), else when the vendor's site does not answer. None when it is there, else the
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
        for way in reversed(ways) if ais.is_plan(e) else ways:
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
        rows = ais.jload(READY, [])
        if ai not in rows:
            ais.jsave_private(READY, rows + [ai])
        return None
    name = (ais.entries().get(ai) or {}).get("name", ai)
    if ai.startswith("api:") and re.search(r"401|403|authenticat|incorrect api key|unauthori[sz]ed|invalid.{0,12}key", r["why"], re.I):
        return msg("{name} 不认这把密钥。看看是不是复制全了、是不是这个套餐的密钥。", name=name)
    return msg("{name} 现在很忙，过一会儿再试。", name=name) if r["s"] == "busy" else msg("{name} 没答上来：{why}", name=name, why=r["why"])
