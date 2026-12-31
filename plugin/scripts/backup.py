"""A copy of a project's saves somewhere else (module backup), only if the owner wants one: git on this computer is
complete without it. Somewhere else is always a git remote: a folder of his (a disk, a folder his cloud drive keeps), or
a private repository at GitHub, GitLab or Gitee that flow makes with the key he pasted.

  python3 backup.py push [project folder]     copy what is new (the AIs run it: a development project after each commit that
                                              lands on develop, a chat project after each commit; RULES.md and CHAT.md)

Before every push to a host the repository is asked for the way a stranger would: if it shows itself, it is public, and
nothing goes there. `main`, the branch a project of his own shows as its first at the host, and tags do not go to a host (that can release
something); a folder gets everything."""
import contextlib
import hashlib
import os
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from urllib.parse import urlparse

import codehost
import flowhome
import store
import words
from codehost import git, web_of
from msg import msg

STATE = flowhome.HOME / "backup.json"
NAME = "backup"  # the remote flow makes; without it the project's own "origin" is the copy
def _places(folder, name):
    """Every address a push to this remote goes to (it can fetch from one and push to others)."""
    good, at = git(folder, "remote", "get-url", "--push", "--all", name)
    return at.splitlines() if good else []


def target(folder):
    """(the remote's name, the address a push goes to: a host's before a folder's), ("", "") when the project has no copy anywhere."""
    for name in (NAME, "origin"):
        at = _places(folder, name)
        if at:
            return name, next((a for a in at if web_of(a)), at[0])
    return "", ""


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
    return every if not web_of(at) else [b for b in every if b not in held] or every[:1]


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
    return {"where": web_of(at) or at, "folder": not web_of(at), "own": name == NAME, "t": done.get("t", 0), "why": done.get("why"),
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
    web = web_of(at)
    if not web:
        if not Path(at).is_dir():
            return msg("找不到备份的文件夹：{f}。是移动硬盘的话，插上再试。", f=at)
        good, said = git(folder, "push", name, "--all", timeout=900)
        good, said = git(folder, "push", name, "--tags", timeout=900) if good else (good, said)
        return None if good else msg("没备份成：{why}", why=said[-300:])
    for web in filter(None, map(web_of, _places(folder, name))):
        public = seen_by_strangers(web)
        if public is None:
            return msg("没连上 {h}，过一会儿会再试。", h=urlparse(web).hostname)
        if public:
            return msg("{u} 是公开的，谁都看得到，所以没有推上去。", u=web)
    if name == "origin":
        good, said = git(folder, "ls-remote", "--symref", name, "HEAD")
        first = re.match(r"ref: refs/heads/(\S+)\tHEAD", said)
        if not good or said and not first:  # which branch may put his product online is not known: nothing goes
            return _why(said, web)
        if first:
            git(folder, "symbolic-ref", "refs/remotes/origin/HEAD", f"refs/remotes/origin/{first[1]}")
    mine = _branches(folder, at)
    if mine[0] in _releases(folder):  # nothing but main yet: kept there under another name
        mine = [f"{mine[0]}:refs/heads/develop"]
    good, said = git(folder, "push", "--no-follow-tags", name, *mine, timeout=900)
    return None if good else _why(said, web)


def _why(said, web):
    if re.search(r"Authentication failed|could not read Username|403|401|Permission denied|denied to", said):
        return msg("{h} 不认这把钥匙了（过期或被删了）。到项目设置的「备份」里重新贴一把。", h=urlparse(web).hostname)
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


def to_host(folder, host, key=""):
    """Make a private repository there with his key (the one kept, or a new one) and copy the project into it."""
    h = codehost.HOSTS[host]
    user, key, why = codehost.sign_in(host, key)
    if why:
        return why
    name, at = target(folder)
    if name == NAME and web_of(at).startswith(f"https://{h['host']}/{user}/"):
        if codehost.may_write(web_of(at), user, key) is False:  # it signs in but may not write there: the one before stays. Not reached says nothing of the key
            return msg("这把钥匙不能往备份的地方存，所以没有用它，原来存的没有动。重新做一把：做钥匙的页面上勾好的，别改。")
        codehost.keep(host, user, key)
        return push(folder)  # only a new key for the copy he already has
    base = re.sub(r"[^A-Za-z0-9_-]+", "-", Path(folder).name).strip("-_") or "project-" + hashlib.sha1(str(folder).encode()).hexdigest()[:6]
    for n in ("", *(f"-{i}" for i in range(2, 30))):  # a name he already uses there is something else of his: the next one
        code, made = codehost.ask(host, key, h["new"][0], {"name": base + n, **h["new"][1]})
        if code in (200, 201):
            codehost.keep(host, user, key)  # only one that did what it is for replaces the one that works
            return _set(folder, f"https://{h['host']}/{made.get('full_name') or made.get('path_with_namespace') or f'{user}/{base}{n}'}.git")
        if code not in (400, 409, 422):
            break
    return msg("{h} 没让 flow 建仓库（{n}）。看一下做钥匙时有没有勾上页面上说的那几项。", h=h["name"], n=code)


def _clear(folder):
    """The name free again. An address flow did not put there (no mark on it) is his own: it stays under another name, and so does
    one a flow before 3.48.0 put there: it cannot be told from his, and one too many does no harm."""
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
    return {**status(folder), "places": places(), "hosts": codehost.about()}


def act(folder, do, where="", key=""):
    """What he pressed in the settings: how things stand now, and "said": why it did not work, else None."""
    if do == "off":
        said = off(folder)
    elif do == "folder":
        said = to_folder(folder, where)
    else:
        said = to_host(folder, do, key) if do in codehost.HOSTS else push(folder)
    return {**about(folder), "said": said}


def main(args):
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
