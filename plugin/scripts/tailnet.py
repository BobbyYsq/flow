"""This computer in his Tailscale network (module flow-home): its https name, and Tailscale's own serve, which hands a
local web page on to his own devices with Tailscale's certificate (never Funnel: nothing is opened to the internet).
The board itself is served this way at https://<name>/ (install.py); a project's web product at https://<name>:<port>/
(the project's settings, 「在手机上打开」). Mechanical: it runs Tailscale's command and reports what it said."""
import json
import subprocess
import time

_NAME = {"t": 0, "v": ""}


def tailscale(*args):
    """Run Tailscale's own command (on a Mac also the app's copy); (exit code, output), or None without Tailscale."""
    for exe in ("tailscale", "/Applications/Tailscale.app/Contents/MacOS/Tailscale"):
        try:
            r = subprocess.run([exe, *args], capture_output=True, text=True, timeout=20)
            return r.returncode, (r.stdout + r.stderr).strip()
        except (OSError, subprocess.SubprocessError):
            continue
    return None


def https_name(fresh=False):
    """This computer's https name in his Tailscale (mac.tailXXXX.ts.net), once he turned on HTTPS certificates there;
    "" without. Asked at most once a minute (the board reads it with every project page)."""
    if fresh or time.time() - _NAME["t"] > 60:
        r = tailscale("status", "--json")
        try:
            _NAME["v"] = (json.loads(r[1]).get("CertDomains") or [""])[0] if r and r[0] == 0 else ""
        except ValueError:
            _NAME["v"] = ""
        _NAME["t"] = time.time()
    return _NAME["v"]


def serve(port, on=True, target=None):
    """Hand http://127.0.0.1:<target or port> on at https://<name>:<port>/ (on), or stop it: (True, address or "") or
    (False, why in Tailscale's words). port 443 means the address without a number."""
    if not on:
        r = tailscale("serve", f"--https={port}", "off")
        return (True, "") if r and r[0] == 0 else (False, (r[1] if r else "Tailscale not found")[-300:])
    name = https_name(fresh=True)
    if not name:
        return False, "no https name: Tailscale missing, or its HTTPS certificates are off (login.tailscale.com/admin/dns)"
    r = tailscale("serve", "--bg", f"--https={port}", f"http://127.0.0.1:{target or port}")
    if not r or r[0] != 0:
        return False, (r[1] if r else "Tailscale not found")[-300:]
    return True, f"https://{name}/" if port == 443 else f"https://{name}:{port}/"
