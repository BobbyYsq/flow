"""A copy of a project's saves somewhere else (module backup), only if the owner wants one: git on this computer is
complete without it. Somewhere else is always a git remote: a folder of his (a disk, a folder his cloud drive keeps), or
a private repository at GitHub, GitLab or Gitee that flow makes with the key he pasted.

  python3 backup.py push [project folder]     copy what is new (the AIs run it: a development project after each commit that
                                              lands on develop, a chat project after each commit; RULES.md and CHAT.md)
  python3 backup.py credential get            git asks here for the key of a host (git's credential helper protocol)

Before every push to a host the repository is asked for the way a stranger would: if it shows itself, it is public, and
nothing goes there. `main`, the branch a project of his own shows as its first at the host, and tags do not go to a host (that can release
something); a folder gets everything.
Keys are in HOME/backup-keys.json, readable by him only: never in the project, an address or a command line."""
import contextlib
import hashlib
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from urllib.parse import urlencode, urlparse

import flowhome
import store
import words
from msg import msg

KEYS, STATE = flowhome.HOME / "backup-keys.json", flowhome.HOME / "backup.json"
NAME = "backup"  # the remote flow makes; without it the project's own "origin" is the copy
HOSTS = {  # all a new website needs is here: the page where he makes a key, filled in as far as the host allows; how: what he does there; api: who he is, then a new private repository
    "github": {"name": "GitHub", "host": "github.com", "api": "https://api.github.com",
               "page": "https://github.com/settings/tokens/new?" + urlencode({"description": "flow backup", "scopes": "repo", "default_expires_at": "none"}),
               "how": msg("页面打开后，什么都不用改，拉到最下面点绿色的「Generate token」，复制出来的那一串。"),
               "who": ("/user", "login"), "new": ("/user/repos", {"private": True})},
    "gitlab": {"name": "GitLab", "host": "gitlab.com", "api": "https://gitlab.com/api/v4",
               "page": "https://gitlab.com/-/user_settings/personal_access_tokens?" + urlencode({"name": "flow backup", "scopes": "api"}),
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


def _places(folder, name):
    """Every address a push to this remote goes to (it can fetch from one and push to others)."""
    good, at = git(folder, "remote", "get-url", "--push", "--all", name)
    return at.splitlines() if good else []


def target(folder):
    """(the remote's name, the address a push goes to: a host's before a folder's), ("", "") when the project has no copy anywhere."""
    for name in (NAME, "origin"):
        at = _places(folder, name)
        if at:
            return name, next((a for a in at if _web(a)), at[0])
    return "", ""


def _web(at):
    """A host's address as a web page's, "" for a folder: git@host:a/b.git and ssh://git@host/a/b → https://host/a/b."""
    m = re.match(r"(?:ssh://)?[\w.-]+@([\w.-]+)(?::\d+)?[:/](.+)$", at)
    at = f"https://{m[1]}/{m[2]}" if m else at
    if not at.startswith(("https://", "http://")):
        return ""
    u = urlparse(at)
    host = u.netloc.rpartition("@")[2]  # with its port: another port there is another website
    return f"{u.scheme if ':' in host else 'https'}://{host}{u.path.removesuffix('/').removesuffix('.git')}"  # a name or key inside the address is left out


def seen_by_strangers(web):
    """True: anyone can read it. False: not. None: could not be asked. A website may keep it without .git in its name: what answers
    there counts only when it is a repository's own answer, not a page of the website."""
    try:
        if _asked(web + ".git") is not None or re.match(rb"[0-9a-f]{4}# service=git|[0-9a-f]+\trefs/", _asked(web) or b""):
            return True
        return False
    except (OSError, ValueError):
        return None


def _asked(at):
    """The first of what it answers someone without a key; None: it says no."""
    try:
        with urllib.request.urlopen(urllib.request.Request(at + "/info/refs?service=git-upload-pack", headers={"User-Agent": "git/2"}), timeout=30) as r:
            return r.read(200)
    except urllib.error.HTTPError as e:
        if e.code in (401, 403, 404) or not at.endswith(".git"):
            return None
        raise


def _every(folder):
    return git(folder, "for-each-ref", "--format=%(refname:short)", "refs/heads")[1].split()


def _branches(folder, at):
    """The branches that go to the copy: all into a folder, all but the ones that can release something at a host."""
    every, held = _every(folder), _releases(folder)
    return every if not _web(at) else [b for b in every if b not in held] or every[:1]


def _releases(folder):
    """The branches a host may put his product online from: main, master, and the one his own repository there has as its first
    (as git last heard it: _push asks). develop is flow's, and in a repository flow made it is the first."""
    good, first = git(folder, "symbolic-ref", "--short", "refs/remotes/origin/HEAD")
    return {"main", "master"} | ({first.partition("/")[2]} if good else set()) - {"develop"}


def status(folder):
    """For the project's settings: where the copy is, when it was last brought up to date, what is missing there: behind
    (saves not brought yet), unsaved (files changed and in no save), held (saves only on `main`, which does not go to a
    host; merges, which bring nothing of their own, not counted)."""
    name, at = target(folder)
    if not name:
        return {"where": ""}
    done = store.load(STATE, {}, lost_ok=True).get(str(Path(folder).resolve()), {})
    going = _branches(folder, at)
    missing = lambda args: int(n) if (r := git(folder, "rev-list", "--count", *args, f"--remotes={name}"))[0] and (n := r[1]).isdigit() else 0  # noqa: E731
    held = [b for b in _every(folder) if b not in going]
    return {"where": _web(at) or at, "folder": not _web(at), "own": name == NAME, "t": done.get("t", 0), "why": done.get("why"),
            "behind": missing([*going, "--not"]) if going else 0, "unsaved": len(git(folder, "status", "--porcelain")[1].splitlines()),
            "held": missing(["--no-merges", *held, "--not", *going]) if held else 0}


def push(folder):
    """None when the copy is up to date now, else the sentence that says why not. One at a time for a project: the board, its
    button and an AI may all ask in the same moment."""
    good, at = git(folder, "rev-parse", "--absolute-git-dir")
    try:
        with store.alone(Path(at) / "flow-backup.lock") if good else contextlib.nullcontext():
            why = _push(folder)
    except TimeoutError:
        return msg("上一次备份还在进行，过一会儿再看。")
    me = str(Path(folder).resolve())
    store.change(STATE, lambda all_: {**all_, me: {"t": all_.get(me, {}).get("t", 0) if why else time.time(), "why": why}}, {}, lost_ok=True)
    return why


def _push(folder):
    name, at = target(folder)
    if not name:
        return msg("这个项目没有设备份。")
    if not _branches(folder, at):
        return msg("项目里还没有存档，没有东西可备份。")
    web = _web(at)
    if not web:
        if not Path(at).is_dir():
            return msg("找不到备份的文件夹：{f}。是移动硬盘的话，插上再试。", f=at)
        good, said = git(folder, "push", name, "--all", timeout=900)
        good, said = git(folder, "push", name, "--tags", timeout=900) if good else (good, said)
        return None if good else msg("没备份成：{why}", why=said[-300:])
    for web in filter(None, map(_web, _places(folder, name))):
        public = seen_by_strangers(web)
        if public is None:
            return msg("没连上 {h}，过一会儿会再试。", h=urlparse(web).hostname)
        if public:
            return msg("{u} 是公开的，谁都看得到，所以没有推上去。", u=web)
    if name == "origin":
        first = re.match(r"ref: refs/heads/(\S+)\tHEAD", git(folder, "ls-remote", "--symref", name, "HEAD")[1])
        if first:
            git(folder, "symbolic-ref", "refs/remotes/origin/HEAD", f"refs/remotes/origin/{first[1]}")
    mine = _branches(folder, at)
    if mine[0] in _releases(folder):  # nothing but main yet: kept there under another name
        mine = [f"{mine[0]}:refs/heads/develop"]
    good, said = git(folder, "push", "--no-follow-tags", name, *mine, timeout=900)
    if good:
        return None
    if re.search(r"Authentication failed|could not read Username|403|401|Permission denied|denied to", said):
        return {**msg("{h} 不认这把钥匙了（过期或被删了）。到项目设置的「备份」里重新贴一把。", h=urlparse(web).hostname), "refused": True}
    return msg("没备份成：{why}", why=said[-300:])


def to_folder(folder, where):
    """Keep the copy in a folder of his: (None) or why not."""
    root = Path(os.path.expanduser(where.strip()))
    if not where.strip() or not root.is_absolute() or not root.is_dir():
        return msg("找不到这个文件夹")
    if root.resolve().is_relative_to(Path(folder).resolve()):
        return msg("备份不能放在项目自己的文件夹里：那样一起丢。")
    home = next(p for p in (root / f"{Path(folder).name}{n}.git" for n in ("", *(f"-{i}" for i in range(2, 100)))) if not p.exists())
    good, said = git(folder, "init", "-q", "--bare", str(home))
    return _set(folder, str(home)) if good else msg("没备份成：{why}", why=said[-300:])


def saved_keys():
    """Every key he saved for a website (feedback.clean takes them out of a note)."""
    return [k for h in store.load(KEYS, {}).values() if len(k := str(h.get("key") or "")) >= 8]


def _ask(host, key, path, data=None):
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


def to_host(folder, host, key=""):
    """Make a private repository there with his key (the one kept, or a new one) and copy the project into it."""
    h = HOSTS[host]
    key = key.strip() or store.load(KEYS, {}).get(h["host"], {}).get("key", "")
    code, me = _ask(host, key, h["who"][0])
    if not code:
        return msg("没连上 {h}，过一会儿会再试。", h=h["name"])
    if code != 200 or not me.get(h["who"][1]):
        return msg("{h} 不认这把钥匙。重新复制一次，前后别漏字。", h=h["name"])
    user = me[h["who"][1]]
    keep = lambda: store.change(KEYS, lambda keys: {**keys, h["host"]: {"user": user, "key": key}}, {})  # noqa: E731  only one that did what it is for replaces the one that works
    name, at = target(folder)
    if name == NAME and _web(at).startswith(f"https://{h['host']}/{user}/"):
        had = store.load(KEYS, {}).get(h["host"])
        keep()
        why = push(folder)  # only a new key for the copy he already has
        if had and (why or {}).get("refused"):  # it signs in but may not write there: the one before stays. Any other reason says nothing of the key
            store.change(KEYS, lambda keys: {**keys, h["host"]: had}, {})
        return why
    base = re.sub(r"[^A-Za-z0-9_-]+", "-", Path(folder).name).strip("-_") or "project-" + hashlib.sha1(str(folder).encode()).hexdigest()[:6]
    for n in ("", *(f"-{i}" for i in range(2, 30))):  # a name he already uses there is something else of his: the next one
        code, made = _ask(host, key, h["new"][0], {"name": base + n, **h["new"][1]})
        if code in (200, 201):
            keep()
            return _set(folder, f"https://{h['host']}/{made.get('full_name') or made.get('path_with_namespace') or f'{user}/{base}{n}'}.git")
        if code not in (400, 409, 422):
            break
    return msg("{h} 没让 flow 建仓库（{n}）。看一下做钥匙时有没有勾上页面上说的那几项。", h=h["name"], n=code)


def _clear(folder):
    """The name free again. An address flow did not put there (no mark on it) is his own: it stays under another name, and so does
    one a flow before 3.31.0-beta.4 put there: it cannot be told from his, and one too many does no harm."""
    if git(folder, "config", "--get", f"remote.{NAME}.flow")[0]:
        git(folder, "remote", "remove", NAME)
    elif _places(folder, NAME):
        names = git(folder, "remote")[1].split()
        git(folder, "remote", "rename", NAME, next(n for n in (f"{NAME}-{i}" for i in range(1, 100)) if n not in names))


def _set(folder, at):
    _clear(folder)
    good, said = git(folder, "remote", "add", NAME, at)
    if good:
        git(folder, "config", f"remote.{NAME}.flow", "true")
    return push(folder) if good else msg("没备份成：{why}", why=said[-300:])


def off(folder):
    """No more copies from here; the copy that is there stays."""
    _clear(folder)
    store.change(STATE, lambda all_: {k: v for k, v in all_.items() if k != str(Path(folder).resolve())}, {}, lost_ok=True)


def places():
    """Folders on this computer that a cloud drive keeps, to pick from: [(name, folder)]."""
    home = Path.home()
    known = [("iCloud", home / "Library/Mobile Documents/com~apple~CloudDocs"), ("OneDrive", Path(os.environ.get("OneDrive") or home / "OneDrive")), ("Dropbox", home / "Dropbox"), ("Nutstore", home / "Nutstore Files")]
    return [(n, str(f)) for n, f in known if f.is_dir()]


def about(folder):
    return {**status(folder), "places": places(), "hosts": [{"id": i, "name": h["name"], "page": h["page"], "how": h["how"], "user": store.load(KEYS, {}).get(h["host"], {}).get("user", "")} for i, h in HOSTS.items()]}


def act(folder, do, where="", key=""):
    """What he pressed in the settings: how things stand now, and "said": why it did not work, else None."""
    if do == "off":
        said = off(folder)
    elif do == "folder":
        said = to_folder(folder, where)
    else:
        said = to_host(folder, do, key) if do in HOSTS else push(folder)
    return {**about(folder), "said": said}


def main(args):
    if args[:1] == ["credential"]:
        asked = dict(line.split("=", 1) for line in sys.stdin.read().splitlines() if "=" in line)
        mine = store.load(KEYS, {}).get(asked.get("host", ""))
        if args[1:] == ["get"] and mine and asked.get("protocol") == "https":
            print(f"username={mine['user']}\npassword={mine['key']}")
        return 0
    if args[:1] != ["push"]:
        print(__doc__)
        return 2
    folder = Path(args[1] if len(args) > 1 else ".").resolve()
    if not target(folder)[0]:
        print("no backup set for this project (the owner can choose one in the project's settings): nothing to do")
        return 0
    why = push(folder)
    print(words.word(why["key"], **why["vars"]) if why else f"backed up to {status(folder)['where']}")
    return bool(why)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
