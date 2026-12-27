"""The board at a web address of his own, for flow on a rented server (module remote; Linux only). Caddy, a web server that
gets and renews the https certificate by itself, stands in front: https://<address>/ → the board's public entrance on
this computer, where the sign-in page is (module board-login). A product's page is at https://<address>:<10000 + its
port>/, and Caddy asks the board first whether this browser is signed in.

Any change of the door (opened, another address, another product, a new version of flow) holds only once Caddy took it and
https answers; else everything is put back as it was, word for word (_change). Nobody gets in without a password, made once
the door is open (board/webaddress.py). Caddy is flow's own copy, run as his own service; a web server already here is left alone."""
import hashlib
import os
import platform
import re
import shutil
import socket
import subprocess
import tarfile
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

import projectlist
import store
import words
import flowhome
from flowhome import HOME
from msg import msg

COOKIE = "__Host-flow"  # what the sign-in page (board/login.py) gives his browser; taken off here before a product sees the request. This prefix: browsers take it only over https, for this exact address
ALLOWED, SIGN_IN = "/allowed", "/login"  # what the board answers at this door: may this browser see a product; the sign-in page
SECOND = msg("这是测试用的第二份 flow。网址只归你正在用的那一份。")  # what a second flow is told: the one address belongs to the flow he uses
# where the board answers as the public door (login.entrance): a socket file in flow's own folder, not a port. A port can be taken by
# any program before the board has it, and Caddy would then show that one to everyone and take its yes for the board's
ENTRANCE = flowhome.WEB / "entrance"
CADDY, RULES, PRODUCTS = HOME / "bin" / "caddy", flowhome.WEB / "Caddyfile", flowhome.WEB / "products"
UNIT = Path.home() / ".config" / "systemd" / "user" / "flow3-door.service"
VERSION = "2.11.9"
SUMS = {"amd64": "5b8cb7faf8726a2028ad96a66e54e6e81e8f361bc6175e5d22bbd997cc5177fb",
        "arm64": "5e377cff994fc9362a6fcf695c53f226cfca3a3ef85bd3a3687cf252d6310165"}


def run(*cmd, timeout=120):
    if cmd[0] in ("sudo", "systemctl") and not flowhome.system(cmd[0]):
        return False, f"no {cmd[0]} here"
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, stdin=subprocess.DEVNULL)
    return r.returncode == 0, (r.stdout + r.stderr).strip()


def name():
    """The web address's name (flow.example.com) while the door is set up, "" otherwise."""
    try:
        said = RULES.read_text(encoding="utf-8")
    except OSError:
        return ""
    m = re.search(r"^# address: (\S+)$", said, re.M) or re.search(r"^([^\s#]\S*) \{", said, re.M)  # the second: a file from before 3.30
    return m[1] if m else ""


def products():
    """The products the door hands on now (what was last written for Caddy). Which ones he wants open is each project's
    web_port; open_door starts from those."""
    try:
        return [int(p) for p in PRODUCTS.read_text().split()]
    except (OSError, ValueError):
        return []


def outside(port):
    """The port a product is at from outside: not its own, which the product holds itself."""
    return port + 10000 if port + 10000 <= 65535 else port - 10000


def _write(domain, ports):
    board = f'"unix/{ENTRANCE}"'
    text = f"""# written by flow (publicdoor.py); changes here are overwritten
# address: {domain}
{domain} {{
	reverse_proxy {board}
}}
""" + "".join(f"""
{domain}:{outside(p)} {{
	forward_auth {board} {{
		uri {ALLOWED}
	}}
	reverse_proxy 127.0.0.1:{p} {{
		header_up Cookie "{COOKIE}=[^;]*(; )?" ""
	}}
}}
""" for p in ports)
    store.write(RULES, text)
    store.write(PRODUCTS, " ".join(map(str, ports)))


def _change(domain, ports, take):
    """The door written for this address and these products, then take(): (did it work, what was said). If it did not, or was
    broken off, the files are again for the address and products they were for, written as this version writes them (an older
    flow's would lead past this board); the caller has the running Caddy read them again where it needs to."""
    had, unit = (name(), products()), UNIT.read_bytes() if UNIT.exists() else None
    good = False
    try:
        _write(domain, sorted(set(ports)))
        good, said = take()
        return good, said
    finally:
        if not good:
            if had[0]:
                _write(*had)
            else:
                for f in (RULES, PRODUCTS):
                    f.unlink(missing_ok=True)
            UNIT.unlink(missing_ok=True) if unit is None else UNIT.write_bytes(unit)


def _reload():
    return run(str(CADDY), "reload", "--config", str(RULES), "--adapter", "caddyfile")


@flowhome.outside((False, SECOND["text"]))
def set_products(ports):
    """(True, "") or (False, why): the products his browser can open at the web address from now on."""
    good, said = _change(name(), ports, _reload)
    return good, "" if good else said[-300:]


@flowhome.outside(None)
def renew():
    """The door as this version makes it: its Caddy, its start, its rules. Run when flow is updated, with nobody there to give a
    password: where the system asks for one, the Caddy that is here stays."""
    new, why = _ready(ask=False)
    if why:
        print("web address: its web server stays the one it had: " + why["text"])
    if not new and (not UNIT.exists() or UNIT.read_text(encoding="utf-8") != _unit()):
        new = CADDY
    domain = name()
    good, said = _change(domain, products(), lambda: _start(new, domain) if new else said if (said := _reload())[0] else _restart())  # not running: it starts with the new ones
    if not good:
        if new:
            _restart()
        print("web address: its web server did not take the new rules, it goes on with the ones it had: " + said[-300:])


def _ready(ask):
    """This version's Caddy, allowed to use 80 and 443: (its file, None), beside the one in use until _start puts it there;
    (None, None) when that is the one in use; (None, why not, for him). ask: he is there and can give the password."""
    if CADDY.exists() and run(str(CADDY), "version")[1].startswith("v" + VERSION):
        return (CADDY, None) if ask else (None, None)
    try:
        new = _download()
    except (OSError, RuntimeError, KeyError, tarfile.TarError) as e:
        return None, msg("网页程序（Caddy）没下载下来：{why}。检查一下网络，再运行一次。", why=str(e)[:200])
    return (new, None) if _allow(new, ask) else (None, msg("没有拿到使用 80 和 443 端口的许可。"))


def _allow(program, ask):
    if os.getuid() == 0:
        return True
    if ask and not run("sudo", "-n", "true")[0]:
        print(words.word("要输一次这台电脑的密码：flow 的网页程序要用 80 和 443 端口。"), flush=True)
    sudo = flowhome.system("sudo")
    return bool(sudo) and subprocess.run([sudo, *([] if ask else ["-n"]), "setcap", "cap_net_bind_service=+ep", str(program)]).returncode == 0


def _restart():
    run("systemctl", "--user", "daemon-reload")
    return run("systemctl", "--user", "restart", "flow3-door.service")


def _unit():
    return (f"[Unit]\nDescription=flow's web address\nStartLimitIntervalSec=0\n\n[Service]\nExecStart=\"{CADDY}\" run --config \"{RULES}\" --adapter caddyfile\nRestart=always\nRestartSec=2\n\n"
            "[Install]\nWantedBy=default.target\n")


@flowhome.outside((False, SECOND["text"]))
def _start(program, domain):
    """This Caddy, its start with the computer and the rules just written, all taken into use: (does https answer, what was said)."""
    good, said = run(str(program), "validate", "--config", str(RULES), "--adapter", "caddyfile")
    if not good:
        return False, said
    old = CADDY.with_name("caddy.old")
    if program != CADDY:
        if CADDY.exists():
            os.replace(CADDY, old)  # moved, not copied: it keeps its leave to use the ports
        os.replace(program, CADDY)
    good = False
    try:
        good, said = _opens(domain)
        return good, said
    finally:
        if program != CADDY and old.exists():
            old.unlink() if good else os.replace(old, CADDY)


def _opens(domain):
    UNIT.parent.mkdir(parents=True, exist_ok=True)
    UNIT.write_text(_unit(), encoding="utf-8")
    run("systemctl", "--user", "daemon-reload")
    run("systemctl", "--user", "enable", "flow3-door.service")
    good, said = _restart()
    for _ in range(45 if good else 0):  # the first certificate takes up to a minute
        try:
            with urllib.request.urlopen(f"https://{domain}{SIGN_IN}", timeout=10) as r:
                if r.status == 200:
                    return True, ""
        except (OSError, ValueError) as e:
            said = str(getattr(e, "reason", e))
        time.sleep(2)
    problem = re.findall(r'"(?:error|detail)":"([^"]+)"', run("journalctl", "--user", "-u", "flow3-door.service", "-n", "40", "--no-pager")[1])
    return False, problem[-1] if problem else said


def _download():
    """This version's Caddy, its fingerprint checked, beside the one in use: its file."""
    arch = {"x86_64": "amd64", "aarch64": "arm64", "arm64": "arm64"}.get(platform.machine())
    if not arch:
        raise RuntimeError(f"no Caddy for this kind of computer: {platform.machine()}")
    with tempfile.TemporaryDirectory() as tmp:
        f = Path(tmp) / "caddy.tar.gz"
        with urllib.request.urlopen(f"https://github.com/caddyserver/caddy/releases/download/v{VERSION}/caddy_{VERSION}_linux_{arch}.tar.gz", timeout=120) as r, open(f, "wb") as out:
            shutil.copyfileobj(r, out)
        if hashlib.sha256(f.read_bytes()).hexdigest() != SUMS[arch]:
            raise RuntimeError("the downloaded Caddy does not match its fingerprint")
        with tarfile.open(f) as t, t.extractfile("caddy") as src:
            CADDY.parent.mkdir(parents=True, exist_ok=True)
            with open(CADDY.with_name("caddy.new"), "wb") as out:
                shutil.copyfileobj(src, out)
    CADDY.with_name("caddy.new").chmod(0o755)
    return CADDY.with_name("caddy.new")


def _taken(port):
    with socket.socket() as s:
        s.settimeout(2)
        return s.connect_ex(("127.0.0.1", port)) == 0


@flowhome.outside(SECOND)
def open_door(domain, board):
    """Set it up, or anew, and wait until https answers: None when it does, else the sentence to show him, and the door is what
    it was before (none, or the one he had). board(): the board started again, so that it opens or shuts its public entrance."""
    if not re.fullmatch(r"(?=.{1,253}$)([a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?\.)*[a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?", domain):
        return msg("「{name}」不是一个网址。", name=domain)
    try:
        socket.getaddrinfo(domain, 443)
    except OSError:
        return msg("{name} 还没有指到任何电脑：去你买这个网址的公司那里，加一条 A 记录，填这台服务器的 IP 地址，等几分钟，再运行一次。", name=domain)
    if not name() and (_taken(443) or _taken(80)):
        return msg("这台电脑的 80 或 443 端口已经有别的网页程序在用，flow 没有动它。")
    program, why = _ready(ask=True)
    if why:
        return why
    if program == CADDY and not _allow(CADDY, ask=True):
        return msg("没有拿到使用 80 和 443 端口的许可。")
    good = False
    try:
        good, said = _change(domain, {p["web_port"] for p in projectlist.projects() if p.get("web_port")},  # the products his projects say are open: the board shows their addresses
                             lambda: board() or _start(program, domain))
    finally:
        if not good:
            _restart() if name() else close_door()
            board()
    return None if good else msg("网址的 https 没有通：{why}。看两处：{name} 是不是指到这台服务器的 IP 地址；云服务商网页上的防火墙有没有放行 80 和 443 端口。改好再运行一次。", why=said[:300], name=domain)


@flowhome.outside(False)
def close_door():
    """True: closed."""
    run("systemctl", "--user", "disable", "--now", "flow3-door.service")
    UNIT.unlink(missing_ok=True)
    shutil.rmtree(RULES.parent, ignore_errors=True)
    return True
