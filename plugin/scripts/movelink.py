"""How his projects get across to a new computer (module moving): the two find each other on the same Wi-Fi, prove to each
other that he typed the code of the one into the other, and the stream (moving.py, movein.py) goes over that one
connection. Or it goes through a file. One move at a time; the page asks state() how far it is.

The code is random, shown on the new computer only, good for TIME seconds and TRIES wrong ones. The new computer is always the
one with the certificate (made for this one time), whoever connected to whom: a Windows firewall that lets nothing in
lets the other way through. The certificate alone says nothing, so each side shows that it knows the code by a number made
from the code, this very certificate and both sides' random numbers: one who sits in between has another certificate, and what he
hears is of no use to him. Nothing of his is sent before the new computer has shown it."""
import base64
import contextlib
import hashlib
import hmac
import ipaddress
import json
import os
import re
import secrets
import socket
import ssl
import subprocess
import threading
import time
from pathlib import Path

import flowhome
import movein
import movewire
import moving
from moving import Failed
from msg import msg

HERE, _, THERE = os.environ.get("FLOW_MOVE_PORTS", "8872").partition(":")  # tests: two on one computer, "mine:the other's"
HERE, THERE, ALONE = int(HERE), int(THERE or HERE), bool(THERE)
TIME, TRIES, LOOK = 600, 5, 45
HELLO = b"flow-move-1 "
LOCK = threading.RLock()
NOW = None  # the move on its way, or the one that ended last


class Stopped(Exception):
    """He stopped it."""


class Move:
    """One move as the page sees it, and the means to stop it."""

    def __init__(self, role):
        self.role, self.phase, self.why, self.result = role, "looking", None, None  # role: new, old, file (being written), open (a file being read)
        self.done = self.total = 0
        self.code, self.until, self.wrong, self.taken = "", 0, 0, False
        self.id, self.port, self.asked, self.over = secrets.token_hex(6), HERE, time.time(), threading.Event()

    def renew(self):
        raw = base64.b32encode(secrets.token_bytes(5)).decode()
        self.code, self.until, self.wrong = raw, time.time() + TIME, 0

    def tick(self, n):
        if self.over.is_set():
            raise Stopped
        self.done += n

    def begun(self, manifest):
        self.done, self.total, self.phase = 0, int(manifest["bytes"]), "moving"


def state():
    m = NOW
    if not m:
        return {"phase": ""}
    m.asked = time.time()
    out = {"role": m.role, "phase": m.phase, "done": m.done, "total": m.total, "why": m.why, "result": m.result}
    if m.role == "new" and m.phase == "looking":
        out.update(code=f"{m.code[:4]}-{m.code[4:]}", left=max(0, int(m.until - time.time())), at=[a + ("" if m.port == 8872 else f":{m.port}") for a in _mine()[:3]])
    return out


def busy():
    """A move is on its way or waited for: flow does not restart itself now."""
    return bool(NOW and NOW.phase in ("looking", "moving", "checking"))


def _start(role, run):
    """A new move, run(move) in the background; whatever ends it is said in its state."""
    global NOW
    with LOCK:
        if NOW and NOW.phase in ("moving", "checking"):
            raise Failed(msg("正在搬，等它搬完。"))
        stop()
        m = NOW = Move(role)

    def whole():
        try:
            run(m)
        except Stopped:
            m.phase = ""
        except Failed as e:
            m.why, m.phase = e.why, "failed"
        except Exception as e:  # said to him, whatever it was: a move must never just stand still
            m.why, m.phase = msg("搬的时候出错了：{why}。什么都没有丢，请再来一次。", why=f"{type(e).__name__}: {str(e)[:200]}"), "failed"
        finally:
            m.over.set()
    threading.Thread(target=whole, daemon=True).start()
    return m


def stop():
    if NOW and NOW.phase != "checking":  # being put in its place: a few seconds, not to be cut in two
        NOW.over.set()
        if NOW.phase == "looking":
            NOW.phase = ""


# ---------- the two find each other ----------

def _mine():
    """This computer's addresses on its own networks, the one it goes out by first: not Tailscale's, not one without a network."""
    found = []
    with contextlib.suppress(OSError), socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.connect(("192.0.2.1", 9))  # nothing is sent: the system only picks the way
        found.append(s.getsockname()[0])
    with contextlib.suppress(OSError):
        found += [a[4][0] for a in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET)]
    found += [a for a, _ in _nets()]
    return [a for a in dict.fromkeys(found) if _near(a)]


def _near(a):
    a = ipaddress.ip_address(a)  # Tailscale's are not "private" to Python
    return a.is_private and not (a.is_loopback or a.is_link_local)


def _nets():
    """[(address, how many bits its network has)], as this system says it; Windows: no word of the bits."""
    if os.name == "nt":
        return []
    for cmd in (["ip", "-4", "-o", "addr"], ["/sbin/ifconfig"], ["ifconfig"]):
        try:
            said = subprocess.run(cmd, capture_output=True, text=True, timeout=5).stdout
        except (OSError, subprocess.TimeoutExpired):
            continue
        return [(a, int(b)) for a, b in re.findall(r"inet ([\d.]+)/(\d+)", said)] or [(a, bin(int(b, 16)).count("1")) for a, b in re.findall(r"inet ([\d.]+) netmask (0x[0-9a-f]{8})", said)]
    return []


def _everyone():
    """Where to call: all at once, for each network of his; and each of the 254 next to him, for a Wi-Fi that swallows calls to all."""
    if ALONE:
        return ["127.0.0.1"], []
    bits, mine = dict(_nets()), _mine()
    nets = [ipaddress.ip_network(f"{a}/{bits.get(a, 24)}", strict=False) for a in mine]
    each = [str(h) for a in mine[:3] for h in ipaddress.ip_network(f"{a}/24", strict=False).hosts() if str(h) != a]
    return ["255.255.255.255", *(str(n.broadcast_address) for n in nets)], each


def _call(m, found):
    """Say every second that this one is here, and tell found(address, port, id) of each one of the other kind that answers."""
    say = HELLO + json.dumps({"r": m.role, "id": m.id, "p": m.port}).encode()
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        if os.name != "nt":
            s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        with contextlib.suppress(OSError):  # taken: it still calls, and hears what is answered to it
            s.bind(("", HERE))
        s.settimeout(0.25)
        next_, turn, (all_, each) = 0, 0, _everyone()

        def send(at, port=THERE):
            with contextlib.suppress(OSError):
                s.sendto(say, (at, port))
        while not m.over.is_set() and not m.taken:
            if time.time() >= next_:
                next_, turn = time.time() + 1, turn + 1
                for at in all_:
                    send(at)
                if turn % 4 == 2:
                    for at in each:
                        send(at)
                if turn % 10 == 0:
                    all_, each = _everyone()  # the Wi-Fi may have changed
            try:
                data, (at, port) = s.recvfrom(500)
                d = json.loads(data[len(HELLO):]) if data.startswith(HELLO) else {}
                who, role, p = str(d["id"])[:40], d["r"], int(d["p"])
            except (OSError, ValueError, KeyError, TypeError):  # nothing came, or something else's
                continue
            if role in ("new", "old") and role != m.role and 0 < p < 65536:
                send(at, port)
                found(at, p, who)


def _listen(m, took):
    """The door others connect to: its port in m.port; took(socket) for each."""
    door = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    if os.name != "nt":
        door.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    try:
        door.bind(("127.0.0.1" if ALONE else "", HERE))
    except OSError:
        door.bind(("127.0.0.1" if ALONE else "", 0))
    m.port = door.getsockname()[1]
    door.listen(8)
    door.settimeout(0.5)

    def wait():
        with door:
            while not m.over.is_set() and not m.taken:
                try:
                    s, _ = door.accept()
                except OSError:
                    continue
                took(s)
    threading.Thread(target=wait, daemon=True).start()


# ---------- the new computer ----------

def receive():
    """Wait for the old one. The code is in state()."""
    def run(m):
        movein.swept()
        tls, cert = movewire.identity()
        met, busy, here = set(), threading.BoundedSemaphore(8), []
        m.renew()

        def meet(sock):
            if not busy.acquire(blocking=False):
                return sock.close()

            def go():
                try:
                    with sock:
                        s = _greeted(m, tls, cert, sock)
                        if s:
                            here.append(s)
                            done.wait()
                except (OSError, ValueError, KeyError, TypeError):
                    pass
                finally:
                    busy.release()
            threading.Thread(target=go, daemon=True).start()

        def found(at, port, who):
            if who in met or len(met) > 500:
                return
            met.add(who)

            def go():
                try:
                    meet(socket.create_connection((at, port), 4))
                except OSError:
                    met.discard(who)
            threading.Thread(target=go, daemon=True).start()
        done = threading.Event()
        try:
            _listen(m, meet)
            threading.Thread(target=_call, args=(m, found), daemon=True).start()
            while not here:
                if m.over.wait(0.2) or time.time() - m.asked > 180:  # nobody looks at the page any more
                    raise Stopped
                if time.time() > m.until:
                    m.renew()
            _take(m, here[0])
        finally:
            done.set()
    _start("new", run)


def _greeted(m, tls, cert, sock):
    """The connection, once the other has shown that it knows the code; None: it did not."""
    sock.settimeout(15)
    s = tls.wrap_socket(sock, server_side=True)
    salt, a, code = secrets.token_bytes(16), secrets.token_bytes(16), m.code
    movewire.say(s, id=m.id, salt=salt.hex(), n=a.hex())
    d = movewire.hear(s)
    proof = movewire.proof(code, ("old", "new"), cert, salt, a, bytes.fromhex(d["n"]))
    with LOCK:
        if m.taken or m.over.is_set() or m.code != code:
            return None
        good = hmac.compare_digest(proof["old"], str(d["proof"]))
        if good:
            m.taken = True
        else:
            m.wrong += 1
            if m.wrong >= TRIES:
                m.renew()
    movewire.say(s, **({"proof": proof["new"]} if good else {"no": True}))
    return s if good else None


def _take(m, s):
    s.settimeout(120)
    m.phase = "moving"
    try:
        aside, manifest, missed = movein.lay(movewire.In(s), m.tick, m.begun)
        m.phase = "checking"
        m.result = movein.place(aside, manifest, missed)
    except Failed as e:
        with contextlib.suppress(OSError):
            movewire.say(s, failed=True)
        raise e
    except OSError as e:
        raise Failed(msg("传的时候断了，或者内容坏了。什么都没有动，请再来一次。")) from e
    with contextlib.suppress(OSError):
        movewire.say(s, got=True)
    m.phase = "done"


# ---------- the old computer ----------

def send(pids, keys, loose, code, address=""):
    """Look for the new computer (at this address when he typed one), and send it these projects."""
    code = movewire.plain(code)
    if len(code) != 8:
        raise Failed(msg("配对码是 8 位，照新电脑屏幕上的填。"))
    at, _, port = address.strip().partition(":")
    if at and (not re.fullmatch(r"[\d.]{7,15}", at) or port and not port.isdigit()):
        raise Failed(msg("地址照新电脑屏幕上写的填，例如 192.168.1.23。"))

    def run(m):
        manifest, items = moving.pack(pids, keys, loose)
        if not manifest["projects"]:
            raise Failed(msg("勾上要搬的项目。"))
        met, won, no, turn = set(), [], [], threading.Lock()

        def meet(sock):
            def go():
                with contextlib.suppress(OSError, ValueError, KeyError, TypeError):
                    with contextlib.closing(sock):
                        s = _shown(m, code, sock, met, no, turn)
                        if s:
                            won.append(s)
                            done.wait()
            threading.Thread(target=go, daemon=True).start()
        tried = {}

        def found(at, port, who):
            if who not in met and time.time() - tried.get(who, 0) > 5 and len(tried) < 500:
                tried[who] = time.time()

                def go():
                    with contextlib.suppress(OSError):
                        meet(socket.create_connection((at, port), 4))
                threading.Thread(target=go, daemon=True).start()
        done, end = threading.Event(), time.time() + LOOK
        try:
            _listen(m, meet)
            threading.Thread(target=_call, args=(m, found), daemon=True).start()
            while not won:
                if at:
                    found(at, int(port or 8872), "typed")
                if m.over.wait(0.2):
                    raise Stopped
                if no and time.time() > no[0] + 4:  # another one on this Wi-Fi may be the right one
                    raise Failed(msg("配对码对不上，什么都没有传。看一下新电脑屏幕上现在的那一串，再填一次。"))
                if time.time() > end:
                    raise Failed(msg("找不到新电脑。看看两台是不是连着同一个 Wi-Fi，新电脑的屏幕上是不是还显示着配对码。"))
            _give(m, won[0], manifest, items)
        finally:
            done.set()
    _start("old", run)


def _shown(m, code, sock, met, no, turn):
    """The connection, once each has shown the other that it knows the code."""
    sock.settimeout(15)
    c = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    c.check_hostname, c.verify_mode, c.minimum_version = False, ssl.CERT_NONE, ssl.TLSVersion.TLSv1_2  # the code proves it, not a name
    s = c.wrap_socket(sock)
    d = movewire.hear(s)
    with turn:  # one after the other: the same one may have come by both ways
        if d["id"] in met or m.taken:
            return None
        met.add(d["id"])
        cert, salt, a, b = hashlib.sha256(s.getpeercert(True)).digest(), bytes.fromhex(d["salt"]), bytes.fromhex(d["n"]), secrets.token_bytes(16)
        proof = movewire.proof(code, ("old", "new"), cert, salt, a, b)
        movewire.say(s, n=b.hex(), proof=proof["old"])
        if hmac.compare_digest(proof["new"], str(movewire.hear(s).get("proof"))):
            m.taken = True
            return s
        no.append(time.time())
    return None


def _give(m, s, manifest, items):
    s.settimeout(120)
    m.begun(manifest)
    out, said = movewire.Out(s), {}
    try:
        moving.write(out, manifest, items, m.tick)
        out.end()
        m.phase = "checking"
        s.settimeout(900)
        said = movewire.hear(s)
    except (OSError, ValueError):
        pass
    if not said.get("got"):
        raise Failed(msg("没有传完。新电脑的屏幕上写着原因；这台电脑上什么都没有动，可以再来一次。"))
    m.phase, m.result = "done", _left(manifest)


def _left(manifest):
    """What the old computer's page says at the end."""
    return {"projects": [{"name": p["entry"].get("name") or p["entry"]["id"], "left": p["left"], "cut": p["cut"], "trees": p["trees"]} for p in manifest["projects"]]}


# ---------- through a file ----------

def to_file(pids, keys, loose, folder):
    def run(m):
        manifest, items = moving.pack(pids, keys, loose)
        if not manifest["projects"]:
            raise Failed(msg("勾上要搬的项目。"))
        m.begun(manifest)
        at = moving.to_file(folder, manifest, items, m.tick)
        m.phase, m.result = "done", {**_left(manifest), "file": flowhome.tilde(at)}
    _start("file", run)


def drop(at):
    """This file of a move, deleted: it has no password. The page says which one: it may have been open since before flow began anew."""
    if not at.endswith(moving.END):
        raise Failed(msg("没有删掉：{why}", why=at))
    try:
        Path(at).expanduser().unlink(missing_ok=True)
    except OSError as e:
        raise Failed(msg("没有删掉：{why}", why=e.strerror or str(e))) from e
    if NOW and (NOW.result or {}).get("file") == at:
        NOW.result = {**NOW.result, "file": ""}


def from_file(path):
    def run(m):
        movein.swept()
        m.phase = "moving"
        try:
            with open(Path(path).expanduser(), "rb") as f:
                aside, manifest, missed = movein.lay(f, m.tick, m.begun)
        except OSError as e:
            raise Failed(msg("打不开这个文件：{why}", why=e.strerror or str(e))) from e
        m.phase = "checking"
        m.result, m.phase = {**movein.place(aside, manifest, missed), "file": flowhome.tilde(path)}, "done"
    _start("open", run)
