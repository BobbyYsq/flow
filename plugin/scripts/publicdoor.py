"""The board at a web address of his own, for flow on a rented server (module remote; Linux only). Caddy, a web server that
gets and renews the https certificate by itself, stands in front: https://<address>/ → the board's public entrance on
this computer, where the sign-in page is (module board-login). A product's page is at https://<address>:<10000 + its
port>/, and Caddy asks the board first whether this browser is signed in.

The door opens only with a password set and https working, and closes again if https does not come up. Caddy is flow's
own copy, run as his own service; a web server already here is left alone."""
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

import words
from flowhome import HOME
from msg import msg

ENTRANCE = 8872  # on this computer only: the board answers here as the public door (login.entrance)
CADDY, RULES, PRODUCTS = HOME / "bin" / "caddy", HOME / "caddy" / "Caddyfile", HOME / "caddy" / "products"
UNIT = Path.home() / ".config" / "systemd" / "user" / "flow3-door.service"
VERSION = "2.11.9"
SUMS = {"amd64": "5b8cb7faf8726a2028ad96a66e54e6e81e8f361bc6175e5d22bbd997cc5177fb",
        "arm64": "5e377cff994fc9362a6fcf695c53f226cfca3a3ef85bd3a3687cf252d6310165"}


def run(*cmd, timeout=120):
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, stdin=subprocess.DEVNULL)
    return r.returncode == 0, (r.stdout + r.stderr).strip()


def name():
    """The web address's name (flow.example.com) while the door is set up, "" otherwise."""
    try:
        return RULES.read_text(encoding="utf-8").split(" {", 1)[0].strip().splitlines()[-1]
    except (OSError, IndexError):
        return ""


def products():
    try:
        return [int(p) for p in PRODUCTS.read_text().split()]
    except (OSError, ValueError):
        return []


def outside(port):
    """The port a product is at from outside: not its own, which the product holds itself."""
    return port + 10000 if port + 10000 <= 65535 else port - 10000


def _write(domain, ports):
    board = f"127.0.0.1:{ENTRANCE}"
    text = f"""# written by flow (publicdoor.py); changes here are overwritten
{domain} {{
	reverse_proxy {board}
}}
""" + "".join(f"""
{domain}:{outside(p)} {{
	forward_auth {board} {{
		uri /allowed
	}}
	reverse_proxy 127.0.0.1:{p} {{
		header_up Cookie "__Host-flow=[^;]*(; )?" ""
	}}
}}
""" for p in ports)
    RULES.parent.mkdir(parents=True, exist_ok=True)
    RULES.write_text(text, encoding="utf-8")
    PRODUCTS.write_text(" ".join(map(str, ports)))


def set_products(ports):
    """(True, "") or (False, why): the products his browser can open at the web address from now on."""
    old, ports = products(), sorted(set(ports))
    _write(name(), ports)
    good, said = run(str(CADDY), "reload", "--config", str(RULES), "--adapter", "caddyfile")
    if not good:
        _write(name(), old)
    return good, "" if good else said[-300:]


def _get_caddy():
    arch = {"x86_64": "amd64", "aarch64": "arm64", "arm64": "arm64"}.get(platform.machine())
    if not arch:
        raise RuntimeError(f"no Caddy for this kind of computer: {platform.machine()}")
    if CADDY.exists() and run(str(CADDY), "version")[1].startswith("v" + VERSION):
        return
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
    os.replace(CADDY.with_name("caddy.new"), CADDY)


def _taken(port):
    with socket.socket() as s:
        s.settimeout(2)
        return s.connect_ex(("127.0.0.1", port)) == 0


def open_door(domain):
    """Set it up and wait until https answers: None when it does, else the sentence to show him (nothing is left open then)."""
    if not re.fullmatch(r"(?=.{1,253}$)([a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?\.)*[a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?", domain):
        return msg("「{name}」不是一个网址。", name=domain)
    try:
        socket.getaddrinfo(domain, 443)
    except OSError:
        return msg("{name} 还没有指到任何电脑：去你买这个网址的公司那里，加一条 A 记录，填这台服务器的 IP 地址，等几分钟，再运行一次。", name=domain)
    if not name() and (_taken(443) or _taken(80)):
        return msg("这台电脑的 80 或 443 端口已经有别的网页程序在用，flow 没有动它。")
    _get_caddy()
    if os.getuid() != 0 and not run("sudo", "-n", "true")[0]:
        print(words.word("要输一次这台电脑的密码：flow 的网页程序要用 80 和 443 端口。"), flush=True)
    if os.getuid() != 0 and subprocess.run(["sudo", "setcap", "cap_net_bind_service=+ep", str(CADDY)]).returncode:
        return msg("没有拿到使用 80 和 443 端口的许可。")
    _write(domain, products())
    UNIT.parent.mkdir(parents=True, exist_ok=True)
    UNIT.write_text(f"[Unit]\nDescription=flow's web address\nStartLimitIntervalSec=0\n\n[Service]\nExecStart=\"{CADDY}\" run --config \"{RULES}\" --adapter caddyfile\nRestart=always\nRestartSec=2\n\n"
                    "[Install]\nWantedBy=default.target\n", encoding="utf-8")
    run("systemctl", "--user", "daemon-reload")
    run("systemctl", "--user", "enable", "flow3-door.service")
    good, said = run("systemctl", "--user", "restart", "flow3-door.service")
    if good:
        for _ in range(45):  # the first certificate takes up to a minute
            try:
                with urllib.request.urlopen(f"https://{domain}/login", timeout=10) as r:
                    if r.status == 200:
                        return None
            except (OSError, ValueError) as e:
                said = str(getattr(e, "reason", e))
            time.sleep(2)
    log = run("journalctl", "--user", "-u", "flow3-door.service", "-n", "40", "--no-pager")[1]
    problem = re.findall(r'"(?:error|detail)":"([^"]+)"', log)
    close_door()
    return msg("网址的 https 没有通：{why}。看两处：{name} 是不是指到这台服务器的 IP 地址；云服务商网页上的防火墙有没有放行 80 和 443 端口。改好再运行一次。",
               why=(problem[-1] if problem else said)[:300], name=domain)


def close_door():
    run("systemctl", "--user", "disable", "--now", "flow3-door.service")
    UNIT.unlink(missing_ok=True)
    shutil.rmtree(RULES.parent, ignore_errors=True)
