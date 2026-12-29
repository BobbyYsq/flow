"""The websites that keep code (GitHub, GitLab, Gitee) and the key the owner pasted for each (module code-host): one key
for everything flow does there, his backup (backup.py) and his projects brought from there.

  python3 codehost.py credential get          git asks here for the key of a host (git's credential helper protocol)

Keys are in HOME/backup-keys.json, readable by him only: never in a project, an address or a command line."""
import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path
from urllib.parse import urlencode, urlparse

import flowhome
import store
from msg import msg

KEYS = flowhome.HOME / "backup-keys.json"
HOSTS = {  # all a new website needs is here: the page where he makes a key, filled in as far as the host allows; how: what he does there; api: who he is, then a new private repository
    "github": {"name": "GitHub", "host": "github.com", "api": "https://api.github.com",
               "page": "https://github.com/settings/tokens/new?" + urlencode({"description": "flow", "scopes": "repo", "default_expires_at": "none"}),
               "how": msg("页面打开后，什么都不用改，拉到最下面点绿色的「Generate token」，复制出来的那一串。"),
               "who": ("/user", "login"), "new": ("/user/repos", {"private": True})},
    "gitlab": {"name": "GitLab", "host": "gitlab.com", "api": "https://gitlab.com/api/v4",
               "page": "https://gitlab.com/-/user_settings/personal_access_tokens?" + urlencode({"name": "flow", "scopes": "api"}),
               "how": msg("页面打开后，什么都不用改，点「Create」或「Generate token」，复制出来的那一串。"),
               "who": ("/user", "username"), "new": ("/projects", {"visibility": "private"})},
    "gitee": {"name": "Gitee", "host": "gitee.com", "api": "https://gitee.com/api/v5",
              "page": "https://gitee.com/profile/personal_access_tokens/new",
              "how": msg("点「生成新令牌」，勾上 user_info 和 projects，提交，复制出来的那一串。"),
               "who": ("/user", "login"), "new": ("/user/repos", {"private": True})},
}


def git(folder, *args, timeout=60):
    """(worked, what it said). It never stops to ask a question; a host he gave a key for gets that key."""
    cmd = ["git"]
    me = f'!"{Path(sys.executable).as_posix()}" "{Path(__file__).resolve().as_posix()}" credential'
    for host in store.load(KEYS, {}):
        cmd += ["-c", f"credential.https://{host}.helper=", "-c", f"credential.https://{host}.helper={me}"]
    env = {**os.environ, "GIT_TERMINAL_PROMPT": "0", "GCM_INTERACTIVE": "never", "GIT_SSH_COMMAND": "ssh -o BatchMode=yes", "LC_ALL": "C"}
    try:
        r = subprocess.run([*cmd, *args], cwd=folder, capture_output=True, text=True, encoding="utf-8", errors="replace",
                           timeout=timeout, env=env, stdin=subprocess.DEVNULL)
    except (OSError, subprocess.TimeoutExpired) as e:
        return False, str(e)
    return r.returncode == 0, (r.stdout + r.stderr).strip() if r.returncode else r.stdout.strip()


def web_of(at):
    """A host's address as a web page's, "" for a folder: git@host:a/b.git and ssh://git@host/a/b → https://host/a/b."""
    m = re.match(r"(?:ssh://)?[\w.-]+@([\w.-]+)(?::\d+)?[:/](.+)$", at)
    at = f"https://{m[1]}/{m[2]}" if m else at
    if not at.startswith(("https://", "http://")):
        return ""
    u = urlparse(at)
    host = u.netloc.rpartition("@")[2]  # with its port: another port there is another website
    return f"{u.scheme if ':' in host else 'https'}://{host}{u.path.removesuffix('/').removesuffix('.git')}"  # a name or key inside the address is left out


def saved_keys():
    """Every key he saved for a website (feedback.clean takes them out of a note)."""
    return [k for h in store.load(KEYS, {}).values() if len(k := str(h.get("key") or "")) >= 8]


def ask(host, key, path, data=None):
    """(status, answer) from a host's API; status 0: not reached."""
    h = {"Authorization": f"Bearer {key}", "User-Agent": "flow", "Content-Type": "application/json"}
    req = urllib.request.Request(HOSTS[host]["api"] + path, data=json.dumps(data).encode() if data is not None else None, headers=h)
    try:
        with urllib.request.urlopen(req, timeout=40) as r:
            return r.status, json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        return e.code, {}
    except (OSError, ValueError):
        return 0, {}


def user(host):
    """Who he is at a host, as his saved key says; "" without one."""
    return store.load(KEYS, {}).get(HOSTS[host]["host"], {}).get("user", "")


def sign_in(host, key=""):
    """(who he is there, the key, None) with this key, or with the saved one; ("", "", why not). Nothing is saved yet: keep()."""
    h = HOSTS[host]
    key = key.strip() or store.load(KEYS, {}).get(h["host"], {}).get("key", "")
    code, me = ask(host, key, h["who"][0])
    if not code:
        return "", "", msg("没连上 {h}，过一会儿会再试。", h=h["name"])
    if code != 200 or not me.get(h["who"][1]):
        return "", "", msg("{h} 不认这把钥匙。重新复制一次，前后别漏字。", h=h["name"])
    return me[h["who"][1]], key, None


def keep(host, who, key):
    """This key from now on. Given back: the entry whose place it took."""
    had = store.load(KEYS, {}).get(HOSTS[host]["host"])
    store.change(KEYS, lambda keys: {**keys, HOSTS[host]["host"]: {"user": who, "key": key}}, {})
    return had


def main(args):
    if args[:1] != ["credential"]:
        print(__doc__)
        return 2
    asked = dict(line.split("=", 1) for line in sys.stdin.read().splitlines() if "=" in line)
    mine = store.load(KEYS, {}).get(asked.get("host", ""))
    if args[1:] == ["get"] and mine and asked.get("protocol") == "https":
        print(f"username={mine['user']}\npassword={mine['key']}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
