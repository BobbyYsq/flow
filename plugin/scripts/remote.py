"""The board on his phone, wherever he is (module remote): the one place that knows how this computer is reached from
outside it. Everything else of flow asks here for an address and never names the tool behind it.

There are two doors. On a rented server where he set one up, a web address of his own with a sign-in page (publicdoor.py);
it is then the only one used. Everywhere else Tailscale, in his own account: a private network of his own devices. Its own `serve` hands a local web page
on to those devices with a certificate (never Funnel: nothing is opened to the internet). status() says which step he is
at; the steps it can do for him are install(), login(), allow_https(), and handing the board on (status with make). Signing in, allowing the VPN on
the phone and agreeing to https are his alone: no program may click those. Tailscale he already has is used as it is,
none of its settings changed."""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

import flowhome
import publicdoor
from msg import msg

_SEEN = {"t": 0, "v": None}
_WAITING = {}  # commands of Tailscale that wait for his click on a web page: what → (process, its output file)
FILES = "https://pkgs.tailscale.com/stable/"
MAKER = "Tailscale Inc."  # who must have signed what is installed


def program():
    """Tailscale's own command, wherever this system puts it, or None without Tailscale."""
    for exe in ("tailscale", "/Applications/Tailscale.app/Contents/MacOS/Tailscale",
                os.path.join(os.environ.get("ProgramFiles", r"C:\Program Files"), "Tailscale", "tailscale.exe")):
        found = flowhome.system(exe)
        if found:
            return found
    return None


def _as_command():
    """The Mac app is one program for its window and its command; started by no terminal it takes itself for the window."""
    return {**os.environ, "TAILSCALE_BE_CLI": "1"}


def tailscale(*args):
    """Run Tailscale's command; (exit code, output), or None without Tailscale."""
    exe = program()
    if not exe:
        return None
    try:
        r = subprocess.run([exe, *args], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=20,
                           stdin=subprocess.DEVNULL, env=_as_command())
    except (OSError, subprocess.SubprocessError):
        return None
    return r.returncode, (r.stdout + r.stderr).strip()


def network(fresh=False):
    """What Tailscale says about itself and his devices, {} without it. Asked at most once a minute (the board reads it
    with every project page)."""
    if fresh or _SEEN["v"] is None or time.time() - _SEEN["t"] > 60:
        r = tailscale("status", "--json")
        try:
            _SEEN["v"] = json.loads(r[1][r[1].index("{"):]) if r else {}
        except ValueError:
            _SEEN["v"] = {}
        _SEEN["t"] = time.time()
    return _SEEN["v"]


def web(port):
    """Where his phone opens a product on this port that was handed on, "" while nothing can hand it on."""
    if public():
        return f"https://{publicdoor.name()}:{publicdoor.outside(port)}/"
    return f"https://{https_name()}:{port}/" if https_name() else ""


def https_name(fresh=False):
    """This computer's https name in his network (mac.….ts.net), once he agreed to https there; "" without."""
    return (network(fresh).get("CertDomains") or [""])[0]


def public():
    """Whether the board is at a public web address with a sign-in page (so no token goes into an address)."""
    return bool(publicdoor.name())


def addresses():
    """Where the board listens: this computer, and its address in his network. On Windows only this computer: listening
    on another address makes the firewall ask for an administrator, and serve() reaches the board without it."""
    ips = [] if os.name == "nt" or public() else [a for a in network(fresh=True).get("TailscaleIPs") or [] if "." in a]
    return ["127.0.0.1"] + ips[:1]


@flowhome.outside((False, msg("这是测试用的第二份 flow。网址只归你正在用的那一份。")))
def serve(port, on=True, target=None):
    """Hand http://127.0.0.1:<target or port> on at https://<name>:<port>/ (on), or stop it: (True, address or "") or
    (False, why: a msg, the door's own words in it only where it said something). port 443 means the address without a number."""
    if public():
        done, why = publicdoor.set_products([p for p in publicdoor.products() if p != port] + ([port] if on else []))
        return (True, web(port) if on else "") if done else (False, _refused("Caddy", why))
    at = _handed_on()
    if at is None:  # nor stop what may be another page of his
        return False, _refused("Tailscale", "")
    if not on:
        if at.get(port) != (target or port):
            return True, ""  # not ours, or not there: nothing to stop
        r = tailscale("serve", f"--https={port}", "off")
        return (True, "") if r and r[0] == 0 else (False, _refused("Tailscale", r and r[1]))
    if at.get(port, target or port) != (target or port):
        return False, msg("{p} 这个位置已经被你别的网页占着，flow 不会顶掉它。给产品换一个端口，或者先在电脑终端里关掉那一个。", p=port)
    done, why = _hand_on(port, target or port)
    if done == "done":
        return True, f"https://{https_name()}/" if port == 443 else f"https://{https_name()}:{port}/"
    return False, msg("这台电脑还没有手机能打开的网址：先在看板设置 →「在手机上用」里连好手机，再回来打开。") if done == "unnamed" else _refused("Tailscale", why)


@flowhome.outside(("unnamed", ""))
def _hand_on(port, target):
    """Ask Tailscale to hand it on: ("done", ""), ("unnamed", "": this computer has no https name yet), ("silent", "": it
    said nothing, waiting for him to agree on its page) or ("refused", its own words)."""
    if not https_name(fresh=True):
        return "unnamed", ""
    r = tailscale("serve", "--bg", f"--https={port}", f"http://127.0.0.1:{target}")
    return ("done", "") if r and r[0] == 0 else ("refused", r[1]) if r and r[1] else ("silent", "")


def _refused(door, words):
    """The door did not do it: said in his language, its own words after it."""
    return msg("{door} 没有答应，它说的原话是：{w}", door=door, w=words[-300:]) if words else msg("{door} 没有回应：看看它是不是开着，再试一次。", door=door)


def _handed_on():
    """What his network hands on now: {https port: the local port behind its first page}. None: it did not say, which is
    not the same as nothing (a place then taken for free could be another page of his)."""
    r = tailscale("serve", "status", "--json")
    try:
        web = json.loads(r[1]).get("Web") or {} if r and r[0] == 0 else None
    except ValueError:
        return None
    out = {} if web is not None else None
    for place, page in (web or {}).items():
        behind = str(((page.get("Handlers") or {}).get("/") or {}).get("Proxy", ""))
        out[int(place.rsplit(":", 1)[1])] = int(behind.rsplit(":", 1)[1]) if behind.rsplit(":", 1)[-1].isdigit() else 0
    return out


BOARD_AT = (443, 8443)  # where the board is handed on: the first of these nothing else of his is at


def boards(web, port):
    """Is this https port the board's: the first of its places always (the address without a number), the other while it is there."""
    return web == BOARD_AT[0] or web in BOARD_AT and (_handed_on() or {}).get(web) == port


def _place(port):
    """The https port the board is handed on at, or could be: (port, is it there already, None) or (None, False, why not).
    The address without a number when that is free; what something else of his is served at is never taken over."""
    now = _handed_on()
    if now is None:
        return None, False, _refused("Tailscale", "")
    at = next((p for p, behind in now.items() if behind == port), None)
    if at is not None:
        return at, True, None
    at = next((p for p in BOARD_AT if p not in now), None)  # not the board's own port: it answers there itself, without https
    return at, False, None if at else msg("这台电脑给手机用的两个位置（443 和 8443）都被你别的网页占着，flow 不会顶掉它们。在电脑终端里运行 tailscale serve status 看是哪两个，关掉一个，这一页就会往下走。")


def _open(port, make):
    """(the board's address for his phone, None), or ("", why there is none; None where he has yet to agree to https)."""
    if public():
        return f"https://{publicdoor.name()}/", None
    name = https_name()
    if not name:
        return "", None
    at, there, why = _place(port)
    if why or not there and not make:
        return "", why
    if not there:
        done, why = _hand_on(at, port)
        if done != "done":
            return "", _refused("Tailscale", why) if done == "refused" else None
    return f"https://{name}/" if at == 443 else f"https://{name}:{at}/", None


def address(port, make=False):
    """The board's address for his phone ("" while there is none). make: hand it on if it is not yet."""
    return _open(port, make)[0]


def close_board(port):
    """The board no longer handed on: True if it was."""
    if public():
        return publicdoor.close_door()
    return any([serve(p, on=False, target=port)[0] for p, behind in (_handed_on() or {}).items() if behind == port])


def status(port, make=False):
    """The step he is at. make: also hand the board on when that is all that is left to do (the page he opened for it). "install" (no Tailscale here), "login" (not signed in), "stopped" (switched
    off), "silent" (it does not answer: not opened, or hung), "https" (he has not agreed to https yet), "refused" (agreed, but
    it could not be handed on: said), "phone" (ready, no phone in his network yet), "ready".
    link: the page he has to open for this step; phones: how many of his phones are in the network; command: on Linux the
    line he runs in a terminal for this step himself (it needs the administrator), "" where a button does it. "public": the
    board is at a web address of its own, nothing to do."""
    if public():
        return {"step": "public", "link": "", "phones": 0, "command": ""}
    net = network(fresh=True)
    out = {"link": "", "phones": 0, "command": ""}
    linux = sys.platform.startswith("linux")
    if not program():
        return {**out, "step": "install", "command": LINUX_INSTALL if linux else ""}
    state = net.get("BackendState")
    if not state:
        return {**out, "step": "silent", "command": LINUX_START if linux else ""}
    if state == "Stopped":
        return {**out, "step": "stopped", "command": LINUX_UP if linux else ""}
    if state not in ("Running", "Starting"):
        return {**out, "step": "login", "link": net.get("AuthURL") or _link("login"), "command": LINUX_UP if linux else ""}
    out["phones"] = sum((p.get("OS") or "").lower() in ("ios", "android") for p in (net.get("Peer") or {}).values())
    at, why = _open(port, make)
    if why:
        return {**out, "step": "refused", "said": why}
    if not at:
        return {**out, "step": "https", "link": _link("https")}
    return {**out, "step": "ready" if out["phones"] else "phone"}


def try_it(url):
    """Open his product's page the way his phone will, from the address his phone uses: None when it opens, else what is
    wrong (msg). The first time, Tailscale fetches the certificate meanwhile, which takes a while."""
    try:
        with urllib.request.urlopen(url, timeout=60) as r:
            if public() and publicdoor.SIGN_IN in r.url:  # the board's sign-in page stands before it, as it should
                port = next((p for p in publicdoor.products() if url == web(p)), 0)
                urllib.request.urlopen(f"http://127.0.0.1:{port}/", timeout=20).close()
        return None
    except urllib.error.HTTPError as e:
        if e.code in (502, 503, 504):
            return msg("地址通了，但这个端口上现在没有网页：产品还没开起来，或者端口填错了。")
        if e.code in (400, 403, 421):
            return msg("地址通了，但产品自己不让进（{n}）：多半是它只认这台电脑自己，不认手机用的网址。", n=e.code)
        return None if e.code in (401, 404) else msg("地址通了，但产品回答出错（{n}）。", n=e.code)  # 401, 404: it answers; its first page is elsewhere or asks to sign in
    except (OSError, ValueError) as e:
        return msg("从手机用的地址打不开：{w}", w=str(getattr(e, "reason", e))[:200])


# ---- the steps flow does for him

def _wait_for_him(what, *args):
    """Start a command of Tailscale that prints a web address and waits until he has clicked there."""
    old = _WAITING.get(what)
    if old and old[0].poll() is None:
        return
    said = Path(tempfile.mkstemp(prefix="flow-tailscale-")[1])
    with open(said, "wb") as f:
        _WAITING[what] = (subprocess.Popen([program(), *args], stdout=f, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                                           env=_as_command()), said)


def _link(what):
    p = _WAITING.get(what)
    found = re.search(r"https://login\.tailscale\.com/\S+", p[1].read_text(encoding="utf-8", errors="replace")) if p else None
    return found.group(0) if found else ""


@flowhome.outside(False)
def login():
    """Ask Tailscale for its sign-in page (status() then carries the address), or switch it on again."""
    if not program():
        return False
    _wait_for_him("login", "up" if network(fresh=True).get("BackendState") == "Stopped" else "login")
    return True


@flowhome.outside(False)
def allow_https(port):
    """Ask Tailscale to hand the board on; where he never agreed to https, it prints the page to agree on and waits."""
    if not program():
        return False
    at = _place(port)[0]
    if at:
        _wait_for_him("https", "serve", "--bg", f"--https={at}", f"http://127.0.0.1:{port}")
    return bool(at)


@flowhome.outside(None)
def wake():
    """Open Tailscale's own program, where it is one with a window."""
    if sys.platform == "darwin":
        subprocess.run(["open", "-a", "Tailscale"], capture_output=True)
    elif os.name == "nt":
        gui = Path(program() or "").with_name("tailscale-ipn.exe")
        if gui.exists():
            subprocess.Popen([str(gui)])


LINUX_UP = "sudo tailscale up --operator=$USER"  # from then on the board may ask Tailscale without the administrator
LINUX_START = "sudo systemctl enable --now tailscaled"
LINUX_INSTALL = f"curl -fsSL https://tailscale.com/install.sh | sh && {LINUX_UP}"


@flowhome.outside(msg("这是测试用的第二份 flow。网址只归你正在用的那一份。"))
def install():
    """Tailscale's own package from Tailscale's own site, its signature checked, then the system's own question for his
    password. None when it is in, else the sentence to show him. On Linux he runs LINUX_INSTALL in a terminal himself."""
    name = "Tailscale-latest-macos.pkg" if sys.platform == "darwin" else f"tailscale-setup-latest-{'arm64' if 'ARM64' in os.environ.get('PROCESSOR_IDENTIFIER', '').upper() or os.environ.get('PROCESSOR_ARCHITECTURE') == 'ARM64' else 'amd64'}.msi"
    with tempfile.TemporaryDirectory() as tmp:
        f = Path(tmp) / name
        try:
            with urllib.request.urlopen(FILES + name, timeout=60) as r, open(f, "wb") as out:
                shutil.copyfileobj(r, out)
        except OSError:
            return msg("Tailscale 下载不下来。检查一下网络，再点一次。")
        if not (_signed_mac if sys.platform == "darwin" else _signed_windows)(f):
            return msg("下载到的 Tailscale 安装包签名不对，没有安装。")
        if sys.platform == "darwin":
            why = msg("flow 要安装 Tailscale，这样你的手机就能连到这台电脑。")["text"]
            q = lambda s: '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'  # noqa: E731
            cmd = [flowhome.system("osascript") or "false", "-e", f"do shell script {q(f'installer -pkg {chr(39)}{f}{chr(39)} -target /')} with prompt {q(why)} with administrator privileges"]
        else:
            cmd = ["powershell", "-NoProfile", "-Command",
                   f"exit (Start-Process msiexec -ArgumentList '/i','\"{f}\"','/quiet','/norestart' -Verb RunAs -Wait -PassThru).ExitCode"]
        done = subprocess.run(cmd, capture_output=True, text=True).returncode == 0
    if not done or not program():
        return msg("Tailscale 没装上：可能是点了取消。再点一次就行。")
    if sys.platform == "darwin":
        wake()  # the app asks him to allow its network part
    network(fresh=True)
    return None


def _signed_mac(f):
    r = subprocess.run(["pkgutil", "--check-signature", str(f)], capture_output=True, text=True)
    return r.returncode == 0 and f"Developer ID Installer: {MAKER}" in r.stdout


def _signed_windows(f):
    r = subprocess.run(["powershell", "-NoProfile", "-Command", f"$s = Get-AuthenticodeSignature '{f}'; $s.Status; $s.SignerCertificate.Subject"],
                       capture_output=True, text=True)
    return r.stdout.strip().startswith("Valid") and MAKER in r.stdout


# ---- a sleeping computer cannot be reached

def stay_awake():
    """Keep this computer from falling asleep by itself while it is plugged in, as long as the board runs (a closed
    laptop lid still sleeps). Called once, by the board, when his phone can reach it. On Windows the board's own thread
    has to ask, so this returns only where the system has a program for it."""
    if sys.platform == "darwin":
        return subprocess.Popen(["caffeinate", "-s", "-w", str(os.getpid())])
    if os.name == "nt":
        import ctypes

        class Power(ctypes.Structure):
            _fields_ = [("plugged", ctypes.c_byte), ("rest", ctypes.c_byte * 11)]
        while True:
            p = Power()
            ctypes.windll.kernel32.GetSystemPowerStatus(ctypes.byref(p))
            ctypes.windll.kernel32.SetThreadExecutionState(0x80000000 | (0x1 if p.plugged == 1 else 0))  # continuous, system required
            time.sleep(60)
    if shutil.which("systemd-inhibit"):
        return subprocess.Popen(["systemd-inhibit", "--what=idle:sleep", "--who=flow", "--why=the board is open to his phone",
                                 "tail", f"--pid={os.getpid()}", "-f", "/dev/null"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return None
