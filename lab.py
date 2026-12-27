import glob, os, shutil, socket, ssl, subprocess, sys, tempfile, threading
from pathlib import Path
git = Path(shutil.which("git")); root = git.resolve().parents[1]
print("git", git, "root", root)
found = [str(p) for p in (root / "usr/bin/openssl.exe", root / "mingw64/bin/openssl.exe", root / "clangarm64/bin/openssl.exe") if p.exists()]
print("openssl with git:", found)
t = Path(tempfile.mkdtemp(prefix="搬 家-"))
for exe in found:
    r = subprocess.run([exe, "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-keyout", str(t / "k.pem"), "-out", str(t / "c.pem"), "-days", "1", "-subj", "/CN=flow"], capture_output=True)
    print(exe, r.returncode, r.stderr[-300:])
s = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER); s.load_cert_chain(str(t / "c.pem"), str(t / "k.pem")); print("cert loads", ssl.OPENSSL_VERSION)
ips = {a[4][0] for a in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET)}; print("addresses", ips)
for ip in ips:
    for to in ("255.255.255.255", ip.rsplit(".", 1)[0] + ".255"):
        try:
            r = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); r.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1); r.bind(("", 18872)); r.settimeout(3)
            u = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); u.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1); u.bind((ip, 0)); u.sendto(b"hi", (to, 18872)); print("broadcast", ip, to, r.recvfrom(9)); r.close()
        except OSError as e: print("broadcast", ip, to, repr(e))
    l = socket.create_server((ip, 0)); c = socket.create_connection(l.getsockname(), 4); print("tcp on its own address", ip, "ok"); c.close(); l.close()
print(subprocess.run(["netsh", "advfirewall", "show", "allprofiles", "state"], capture_output=True, text=True).stdout)
