"""The websites that keep code (GitHub, GitLab, Gitee) and the keys the owner pasted (module code-host), for everything flow
does there: his backup (backup.py) and his projects brought from there. One key for each account of his: another account's never
takes its place; git gets the one of the account the project belongs to.

  python3 codehost.py credential get          git asks here for the key of a host (git's credential helper protocol)

Keys are in HOME/backup-keys.json, readable by him only: never in a project, an address or a command line. For each host the
account in use, {"user", "key"}, and "others": {account: key}."""
import base64
import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.request
from datetime import datetime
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
               "who": ("/user", "login"), "new": ("/user/repos", {"private": True}),
               "list": ("/user/repos?per_page=100&sort=pushed&page=", "full_name", "html_url", "pushed_at")},
    "gitlab": {"name": "GitLab", "host": "gitlab.com", "api": "https://gitlab.com/api/v4",
               "page": "https://gitlab.com/-/user_settings/personal_access_tokens?" + urlencode({"name": "flow", "scopes": "api"}),
               "how": msg("页面打开后，什么都不用改，点「Create」或「Generate token」，复制出来的那一串。"),
               "who": ("/user", "username"), "new": ("/projects", {"visibility": "private"}),
               "list": ("/projects?membership=true&per_page=100&order_by=last_activity_at&page=", "path_with_namespace", "web_url", "last_activity_at")},
    "gitee": {"name": "Gitee", "host": "gitee.com", "api": "https://gitee.com/api/v5",
              "page": "https://gitee.com/profile/personal_access_tokens/new",
              "how": msg("点「生成新令牌」，勾上 user_info 和 projects，提交，复制出来的那一串。"),
               "who": ("/user", "login"), "new": ("/user/repos", {"private": True}),
              "list": ("/user/repos?per_page=100&sort=pushed&page=", "full_name", "html_url", "pushed_at")},
}


def git(folder, *args, timeout=60, keys=True):
    """(worked, what it said). It never stops to ask a question; a host he gave a key for gets that key;
    keys=False: what this computer itself is signed in with."""
    cmd = ["git"]
    me = f'!"{Path(sys.executable).as_posix()}" "{Path(__file__).resolve().as_posix()}" credential'
    for host in store.load(KEYS, {}) if keys else ():
        cmd += ["-c", f"credential.https://{host}.helper=", "-c", f"credential.https://{host}.helper={me}", "-c", f"credential.https://{host}.useHttpPath=true"]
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
    return [k for h in store.load(KEYS, {}).values() for v in (h.get("key"), *h.get("others", {}).values()) if len(k := str(v or "")) >= 8]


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


def account(hostname, name="", path=""):
    """(account, key) for something at this host: of the account asked for, else of the one whose name the project's address
    begins with (path: owner/project), else the one in use; None without any."""
    held = store.load(KEYS, {}).get(hostname)
    if not held:
        return None
    all_ = {held["user"]: held["key"], **held.get("others", {})}
    names = {n.lower(): n for n in all_}
    who = next((names[n] for n in (name.lower(), path.split("/")[0].lower()) if n in names), held["user"])
    return who, all_[who]


def user(host):
    """Who he is at a host, as the key in use says; "" without one."""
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


def both(low, high):
    """Two such files in one, no account lost (his two computers): where both have an account or one in use, high's."""
    def held(a, b):
        others = {n: k for e in (a, b) for n, k in (*e.get("others", {}).items(), (e["user"], e["key"])) if n != b["user"]}
        return {"user": b["user"], "key": b["key"], **({"others": others} if others else {})}
    return {**low, **{h: held(low[h], e) if h in low else e for h, e in high.items()}}


def keep(host, who, key):
    """This account and its key are the ones in use from now on; another account's stays beside it. Only once it is known to do
    what it is for: the one it takes the place of is gone."""
    store.change(KEYS, lambda keys: both(keys, {HOSTS[host]["host"]: {"user": who, "key": key}}), {})


def may_write(at, who, key):
    """Does the website let this key send into the project at this web address? Only asked, nothing is sent. None: it could not be
    asked. A key never goes over a connection that is not encrypted: there it may not."""
    if not at.startswith("https://"):
        return False
    req = urllib.request.Request(at + ".git/info/refs?service=git-receive-pack", headers={"User-Agent": "git/2.0 flow"})
    req.add_unredirected_header("Authorization", "Basic " + base64.b64encode(f"{who}:{key}".encode()).decode())  # to this address alone
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return r.status == 200
    except urllib.error.HTTPError as e:
        return False if e.code in (401, 403, 404) else None
    except (OSError, ValueError):
        return None


def about():
    """The websites as a page offers them: where he makes a key and how, and who he is there already."""
    return [{"id": i, "name": h["name"], "page": h["page"], "how": h["how"], "user": user(i)} for i, h in HOSTS.items()]


def repos(host, key=""):
    """(his projects at a host, the last changed first, None), with this key, which is saved once it did that, or with the
    saved one; ([], why not)."""
    who, key, why = sign_in(host, key)
    if why:
        return [], why
    path, name, at, when = HOSTS[host]["list"]
    found = []
    for page in range(1, 6):  # the 500 changed last: he can paste the address of an older one
        code, some = ask(host, key, f"{path}{page}")
        if code != 200 or not isinstance(some, list):
            return [], msg("没连上 {h}，过一会儿会再试。", h=HOSTS[host]["name"]) if not code else msg("{h} 没给出项目名单（{n}）。看一下做钥匙时有没有勾上页面上说的那几项。", h=HOSTS[host]["name"], n=code)
        found += [{"name": r[name], "at": r[at], "t": _when(r.get(when))} for r in some]
        if len(some) < 100:
            break
    found.sort(key=lambda r: -r["t"])
    had = account(HOSTS[host]["host"], who)
    if had and had[0] == who and had[1] != key and ask(host, had[1], HOSTS[host]["who"][0])[0] == 200:  # the one kept for this account works
        his = sorted(found, key=lambda r: not r["name"].lower().startswith(who.lower() + "/"))
        if not any(may_write(r["at"], who, key) for r in his[:5]):
            return [], msg("这把钥匙不能把改好的送回去，所以没有换，原来那把还在用。重新做一把：做钥匙的页面上勾好的，别改。")
    keep(host, who, key)
    return found, None


def _when(text):
    try:
        return datetime.fromisoformat(re.sub(r"\.\d+", "", str(text)).replace("Z", "+00:00")).timestamp()
    except ValueError:
        return 0


def project_at(address):
    """The web address of a project as he pasted it, from any page of it: https://host/owner/name; "" when it is none."""
    text = address.strip()
    at = web_of(text if re.match(r"\w+://|[\w.-]+@", text) else "https://" + text)
    at = re.sub(r"[?#].*", "", at)
    if urlparse(at).hostname in ("github.com", "gitee.com"):
        at = "/".join(at.split("/")[:5])
    at = at.split("/-/")[0].removesuffix(".git")  # GitLab's own pages of a project
    return at if re.fullmatch(r"https?://[\w.:-]+(/[\w.~+-]+){2,}", at) else ""


def fetch(at, into):
    """Download the project at this web address (project_at) with its whole history into this new folder. None, or why not."""
    u = urlparse(at)
    host, his = u.hostname, account(u.hostname, path=u.path.lstrip("/"))
    for mine in (True, False) if his else (False,):
        ok, said = git(into.parent, "ls-remote", at + ".git", keys=mine)
        if ok:
            break
    if not ok:
        away = re.search(r"resolve host|connect to|timed out|timeout|unable to access.*(SSL|reset|closed)", said, re.I)
        return msg("没连上 {h}，检查一下网络再试。", h=host) if away else msg("打不开这个项目：网址不对，或者它是私有的，flow 还没有能打开它的钥匙。回到「添加项目」，点那家网站，贴一把钥匙，再选它。")
    if not said:
        return msg("这个项目在网站上还是空的，没有东西可以下载。")
    ok, said = git(into.parent, "clone", "--quiet", "--", at + ".git", str(into), timeout=3600, keys=mine)
    if not ok:
        return msg("下载到一半断了：{why}", why=said[-200:])
    if mine and (may_write(at, *his) or not git(into, "ls-remote", at + ".git", keys=False)[0]):  # his key does something here: so whoever works in it (an AI, he himself) can fetch and send with his key too; the key itself is not written there
        _signs_in(into, f"credential.https://{u.netloc}", his[0])
    return None


OURS, LEFT = flowhome.git_line("scripts/codehost.py", "credential"), "flow.signedin"  # LEFT: in a project's own Git settings, what enter_projects puts back


def _signs_in(folder, scheme, who):
    """In this project Git asks flow for the key of this website, and nobody else: this account's, whichever is in use later."""
    git(folder, "config", scheme + ".username", who, keys=False)
    git(folder, "config", "--replace-all", scheme + ".helper", "", keys=False)
    git(folder, "config", "--add", scheme + ".helper", OURS, keys=False)


def leave_projects(folders):
    """flow is taken off: in these projects Git asks his own login again (with flow gone nobody would answer, and nobody else is asked)."""
    for folder in folders:
        for line in git(folder, "config", "--local", "--get-regexp", r"^credential\..*\.helper$", keys=False)[1].splitlines():
            name, _, value = line.partition(" ")
            if value == OURS:
                scheme = name.removesuffix(".helper")
                git(folder, "config", LEFT, f"{scheme} {git(folder, 'config', '--local', scheme + '.username', keys=False)[1]}")
                for each in ("helper", "username"):
                    git(folder, "config", "--unset-all", f"{scheme}.{each}", keys=False)


def enter_projects(folders):
    """flow is here again: those it had left ask it as before."""
    for folder in folders:
        scheme, _, who = git(folder, "config", "--local", LEFT, keys=False)[1].partition(" ")
        if scheme.startswith("credential.") and who:
            _signs_in(folder, scheme, who)
            git(folder, "config", "--unset", LEFT, keys=False)


def main(args):
    if args[:1] != ["credential"]:
        print(__doc__)
        return 2
    asked = dict(line.split("=", 1) for line in sys.stdin.read().splitlines() if "=" in line)
    mine = account(asked.get("host", ""), asked.get("username", ""), asked.get("path", ""))
    if args[1:] == ["get"] and mine and asked.get("protocol") == "https":
        print(f"username={mine[0]}\npassword={mine[1]}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
