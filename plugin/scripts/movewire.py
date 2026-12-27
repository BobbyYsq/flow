"""What the two computers of a move say to each other on the wire (module moving; who talks when: movelink.py): the one-time
certificate, the proof that both know the code, short lines, and the stream in pieces."""
import hashlib
import hmac
import json
import os
import re
import shutil
import ssl
import subprocess
import tempfile
from pathlib import Path

from moving import Failed
from msg import msg

ROUNDS, MOST = 1_000_000, 1 << 24


# ---------- they prove it ----------

def _openssl():
    git = shutil.which("git")
    roots = [Path(git).resolve().parents[i] for i in (1, 2)] if git and os.name == "nt" else []  # Git for Windows brings its own
    found = [shutil.which("openssl"), "/usr/bin/openssl", *(str(r / x / "openssl.exe") for r in roots for x in ("usr/bin", "mingw64/bin"))]
    return next((f for f in found if f and os.path.exists(f)), None)


def identity():
    """(the TLS side of the new computer, its certificate's fingerprint), made for this one time."""
    program = _openssl()
    if not program:
        raise Failed(msg("这台电脑上没有加密要用的程序（openssl），不能无线传。可以改用「存成一个文件」。"))
    with tempfile.TemporaryDirectory(prefix="flow-move-") as d:
        key, cert = Path(d) / "k.pem", Path(d) / "c.pem"
        r = subprocess.run([program, "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-keyout", str(key), "-out", str(cert), "-days", "2", "-subj", "/CN=flow"],
                           capture_output=True, text=True, errors="replace", timeout=60, stdin=subprocess.DEVNULL)
        if r.returncode or not cert.exists():
            raise Failed(msg("加密没准备好：{why}。可以改用「存成一个文件」。", why=r.stderr.strip()[-200:]))
        c = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        c.minimum_version = ssl.TLSVersion.TLSv1_2
        c.load_cert_chain(cert, key)
        return c, hashlib.sha256(ssl.PEM_cert_to_DER_cert(cert.read_text())).digest()


def proof(code, who, cert, salt, a, b):
    k = hashlib.pbkdf2_hmac("sha256", code.encode(), salt, ROUNDS)
    return {w: hmac.new(k, b"|".join((w.encode(), cert, salt, a, b)), "sha256").hexdigest() for w in who}


def say(s, **d):
    s.sendall(json.dumps(d).encode() + b"\n")


def hear(s):
    line = b""
    while not line.endswith(b"\n"):
        got = s.recv(1)
        if not got or len(line) > 4000:
            raise ConnectionError("no answer")
        line += got
    d = json.loads(line)
    if not isinstance(d, dict):
        raise ValueError("not flow's")
    return d


def plain(code):
    """The code as he typed it: small letters, spaces, and the digits it never has for the letters they look like."""
    return re.sub(r"[^A-Z2-7]", "", code.upper().translate(str.maketrans("018", "OIB")))


# ---------- the stream on the connection: pieces with their length before them, so that its end is known ----------

class Out:
    def __init__(self, s):
        self.s = s

    def write(self, data):
        for i in range(0, len(data), MOST - 1):
            part = data[i:i + MOST - 1]
            self.s.sendall(len(part).to_bytes(3, "big") + part)
        return len(data)

    def end(self):
        self.s.sendall(bytes(3))


class In:
    def __init__(self, s):
        self.s, self.left, self.over = s, 0, False

    def _some(self, n):
        got = self.s.recv(n)
        if not got:
            raise EOFError
        return got

    def read(self, n):
        if not self.left and not self.over:
            head = b""
            while len(head) < 3:
                head += self._some(3 - len(head))
            self.left = int.from_bytes(head, "big")
            self.over = not self.left
        if self.over:
            return b""
        got = self._some(min(n, self.left, 1 << 16))
        self.left -= len(got)
        return got
