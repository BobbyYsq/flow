"""The stream moving.py makes, taken in on the new computer (module moving). Everything is first laid in a folder of its
own, compared with the fingerprints, and only then moved to where it belongs: broken off, nothing of his has changed.
What comes in is another computer's word: a name that would leave its folder, or a link that points out of it, is never
made. Nothing that is here already is overwritten: a project of the same name gets another."""
import contextlib
import filecmp
import hashlib
import json
import os
import re
import secrets
import shutil
import tarfile
from pathlib import Path

import ais
import ais_usage
import backup
import codehost
import flowhome
import projectkeys
import projectlist
import store
import tools
import translations
import update
from moving import CHUNK, KIND, Failed, under
from msg import msg

FOLDER = re.compile(r"[A-Za-z]:[\\/]|/|~|\\\\|file:")  # an address that is a folder on the computer it was written on


# ---------- there: laid aside and compared ----------

def _long(path):
    """Windows takes a path of more than 260 letters only so written."""
    return "\\\\?\\" + str(path) if os.name == "nt" else str(path)


def _fits(name):
    parts = name.split("/")
    bad = any(x in ("", ".", "..") for x in parts) or "\0" in name
    if os.name == "nt":
        bad = bad or any(re.search(r'[<>:"\\|?*\x00-\x1f]|[. ]$', x) or re.fullmatch(r"(?i)(con|prn|aux|nul|com\d|lpt\d)(\..*)?", x) for x in parts)
    return not bad


def manifest_of(data):
    try:
        m = json.loads(data.decode("utf-8", "surrogatepass"))
        good = m["flow_move"] == KIND and all(isinstance(p["entry"]["id"], str) and isinstance(p["path"], str) for p in m["projects"]) and int(m["bytes"]) >= 0
    except (ValueError, KeyError, TypeError):
        good = False
    if not good:
        raise Failed(msg("这不是能搬进来的东西，或者两台电脑的 flow 版本差太多。两边都更新到最新版再试。"))
    return m


def room(manifest):
    """Raises Failed when this disk has no place for it (twice the chats' copies are small beside it; 1 GB is left free)."""
    at = Path.home()
    need, free = int(manifest["bytes"]) + (1 << 30), shutil.disk_usage(at).free
    if free < need:
        raise Failed(msg("这台电脑的硬盘不够放：还要腾出约 {n} GB。", n=round((need - free) / 1e9 + 0.5)))


def swept():
    """What a move that was cut off (the computer went off) left lying about; asked for only while none is on its way."""
    for left in (Path.home() / "code").glob(".flow-move-*"):
        store.wipe(left)


def lay(src, tick=lambda n: None, begun=lambda manifest: None):
    """Read a stream into a folder of its own and compare: (that folder, the manifest, the names that could not come). Failed:
    nothing is left of it. tick(n): n more bytes came; it may raise to stop. begun: called when the manifest is read."""
    code = Path.home() / "code"
    code.mkdir(exist_ok=True)
    aside = code / f".flow-move-{secrets.token_hex(4)}"
    aside.mkdir(mode=0o700)
    try:
        got, missed, manifest, last = {}, [], None, None
        try:
            with tarfile.open(fileobj=src, mode="r|", bufsize=CHUNK, encoding="utf-8", errors="surrogateescape") as tar:
                for info in tar:
                    if manifest is None or info.name == "sums.json":
                        if info.size > 1 << 28 or manifest is None and info.name != "manifest.json":
                            raise ValueError("not flow's")
                        data = tar.extractfile(info).read()
                        if manifest is None:
                            manifest = manifest_of(data)
                            room(manifest)
                            begun(manifest)
                        else:
                            last = json.loads(data.decode("utf-8", "surrogatepass"))
                        continue
                    if not _fits(info.name) or not (info.isreg() or info.isdir()):
                        missed.append(info.name)
                        got[info.name] = None
                        continue
                    at = aside / info.name
                    if info.isdir():
                        os.makedirs(_long(at), exist_ok=True)
                        continue
                    _one(tar.extractfile(info), info, at, got, missed, tick)
        except (tarfile.TarError, ValueError, EOFError) as e:
            raise Failed(msg("传的时候断了，或者内容坏了。什么都没有动，请再来一次。")) from e
        if last is None:
            raise Failed(msg("传的时候断了，或者内容坏了。什么都没有动，请再来一次。"))
        for name, was in last["sums"].items():
            if was is None:
                missed.append(name)
                with contextlib.suppress(OSError):
                    os.unlink(_long(aside / name)) if _fits(name) else None
            elif name not in got or got[name] is not None and got[name] != was:
                raise Failed(msg("传的时候断了，或者内容坏了。什么都没有动，请再来一次。"))
        for name, to in last["links"].items():
            if not _link(aside, name, to):
                missed.append(name)
        missed += _astray(aside, last["links"])
        return aside, manifest, sorted(set(missed))
    except BaseException:
        store.wipe(aside)
        raise


def _one(body, info, at, got, missed, tick):
    """One file, written and its fingerprint taken from what came. One this computer cannot name or keep is read past."""
    sum_, out = hashlib.sha256(), None
    try:
        os.makedirs(_long(at.parent), exist_ok=True)
        out = open(_long(at), "xb")  # "x": two names this disk takes for one are not laid over each other
    except OSError:
        missed.append(info.name)
    try:
        while data := body.read(CHUNK):
            sum_.update(data)
            if out:
                out.write(data)
            tick(len(data))
    finally:
        if out:
            out.close()
    got[info.name] = sum_.hexdigest() if out else None
    if out:
        os.utime(_long(at), (info.mtime, info.mtime))
        if os.name != "nt":
            os.chmod(at, (info.mode & 0o777) | 0o600 if ".git/objects" not in info.name else info.mode & 0o777)


def _link(aside, name, to):
    """A link inside a project, to a place inside it."""
    top = "/".join(name.split("/")[:2])
    if not _fits(name) or not name.startswith("p/") or os.path.isabs(to) or "\\" in to:
        return False
    inside = os.path.normpath(os.path.join(os.path.dirname(name), to)).replace(os.sep, "/")
    if inside != top and not inside.startswith(top + "/"):
        return False
    try:
        os.symlink(to, aside / name, target_is_directory=(aside / inside).is_dir())
    except OSError:
        return False
    return True


def _astray(aside, links):
    """Links that lead out of their project by way of another link: taken away again."""
    out = []
    while bad := [n for n in links if n not in out and _fits(n) and os.path.islink(aside / n)
                  and not Path(os.path.realpath(aside / n)).is_relative_to(os.path.realpath(aside.joinpath(*n.split("/")[:2])))]:
        for n in bad:
            os.unlink(aside / n)
        out += bad
    return out


# ---------- there: to its place ----------

def _free(name):
    code = Path.home() / "code"
    name = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "-", name).strip(". ") or "project"
    at, n = code / name, 2
    while os.path.lexists(at):
        at, n = code / f"{name}-{n}", n + 1
    return at


def _repath(data, pairs, other, only=b""):
    """Old folders in what was written there, as the new ones (JSON text: a Windows \\ stands twice). only: just where this comes right before. other: the two systems
    write folders differently, so the rest of the path is written anew too."""
    for old, new in pairs:
        o, n = (json.dumps(x, ensure_ascii=False)[1:-1].encode("utf-8", "surrogatepass") for x in (old, new))
        ours = json.dumps(os.sep)[1:-1].encode()
        rest = rb'((?:\\\\|/)[^"\\/\n<>|*?]*)*' if other else rb""
        def put(m, n=n):
            tail = m.group(0)[len(only) + len(o):]
            return only + n + re.sub(rb"\\\\|/", lambda _: ours, tail)
        data = re.sub(re.escape(only) + re.escape(o) + rest + rb'(?=["\\/\s]|$)', put, data)
    return data


def _merge(name, came, fresh, key):
    """One of flow's settings files: what is new here is added; what is here already stays his, but on a computer with no
    project yet the old one's word counts. Returns what could not be both: a paid key by a name that another key has here."""
    here = flowhome.HOME / name
    value = store.load(came, None, lost_ok=True)
    twice = []
    if isinstance(value, dict):
        value.pop(flowhome.PAST, None)
        def both(now):
            low, high = (now, value) if fresh else (value, now)
            if name == codehost.KEYS.name:
                return codehost.both(low, high)
            rows = {k: [*{r["id"]: r for r in low[k] + high[k]}.values()] for k in low if isinstance(low[k], list) and isinstance(high.get(k), list)}  # his keys: a list, each with its id
            twice[:] = [r.get("name") or r["id"] for k in rows if key for r in low[k] if any(h["id"] == r["id"] and h.get("key") != r.get("key") for h in high[k])]
            return {**low, **high, **rows}
        store.change(here, both, {}, lost_ok=not key)
    return [msg("付费密钥「{name}」（两台电脑上各有一把，只留了一把）", name=n) for n in twice]


def _lay_in(came, to, done, change=None):
    """Files from a folder laid aside to where they belong, each only where nothing is there yet; each
    one laid is added to done. change(bytes): what is written instead, for a .json or .jsonl. Returns the names where
    something else is already: those did not come, and he must be told."""
    left = []
    for name, path in under(came, "")[1:] if came.is_dir() else [("", came)]:
        at = Path(str(to) + name)
        if path.is_dir():
            continue
        if os.path.lexists(_long(at)):
            if not (os.path.isfile(_long(at)) and filecmp.cmp(_long(path), _long(at), shallow=False)):
                left.append(name.lstrip("/") or at.name)
            continue
        os.makedirs(_long(at.parent), exist_ok=True)
        if change and path.suffix in (".json", ".jsonl"):
            when = os.stat(_long(path)).st_mtime
            with open(_long(path), "rb") as f, open(_long(path) + ".new", "wb") as g:
                g.writelines(map(change, f))
            os.replace(_long(path) + ".new", _long(path))
            os.utime(_long(path), (when, when))
        shutil.move(_long(path), _long(at))
        done.append(at)
    return left


def place(aside, manifest, missed):
    """Everything laid aside goes to where it belongs, and the folder it lay in is gone. What the page then says: {"projects": [...], "missed", "beside"}."""
    try:
        return _place(aside, manifest, missed)
    finally:
        store.wipe(aside)


def _place(aside, manifest, missed):
    """All of it, or nothing: what has its place already is taken back when a later step fails."""
    done = []
    try:
        return _put(aside, manifest, missed, done)
    except Exception as e:  # whatever it was: no half project may stay
        for at in reversed(done):
            if at.is_dir() and not at.is_symlink():
                store.wipe(at)
            else:
                with contextlib.suppress(OSError):
                    os.unlink(_long(at))
        if isinstance(e, Failed):
            raise
        raise Failed(msg("放到位的时候没成：{why}。什么都没有动，请再来一次。", why=str(e)[:200])) from e


def _put(aside, manifest, missed, done):
    fresh, other = not projectlist.projects(), manifest["nt"] != (os.name == "nt")
    said, moved, entries = [], [], []
    for n, p in enumerate(manifest["projects"]):
        at = _free(re.split(r"[\\/]", p["path"].rstrip("\\/"))[-1])
        os.rename(_long(aside / f"p/{n}"), _long(at))
        moved.append(at)
        done.append(at)
    for n, (p, at) in enumerate(zip(manifest["projects"], moved)):
        plist = projectlist.projects() + entries
        pid = projectlist.free(re.sub(r"[^\w.\-]", "-", p["entry"]["id"])[:64] or "project", plist, lambda i: flowhome.chat_dir(i).exists())
        old_id = p["entry"]["id"]
        sep = "\\" if manifest["nt"] else "/"
        here = [(sep.join((manifest["flow"], flowhome.UPLOADS.name, old_id)), str(flowhome.UPLOADS / pid)), (p["path"], str(at)), (manifest["flow"], str(flowhome.HOME))]
        ids, unread, kept = {}, list(p["unread"]), []
        for tool in tools.ALL.values():
            came, laid = aside / "t" / tool.name / str(n), []
            if came.is_dir() and tool.records is not None:
                try:
                    new = _apart(came, tool.lands(at))
                    kept += _lay_in(came, tool.lands(at), laid, change=lambda line, new=new: _renamed(_repath(line, here[1:2], other, b'"cwd":"'), new))
                    tool.rename({new.get(i, i): t for i, t in (p["titles"].get(tool.name) or {}).items() if re.fullmatch(r"[\w-]{8,64}", i) and isinstance(t, str)})
                    ids.update(new)
                    done += laid
                except OSError:  # that AI's own folder cannot be written: the project comes all the same, and it is said
                    for x in laid:
                        with contextlib.suppress(OSError):
                            os.unlink(_long(x))
                    unread.append(tool.name)
        for folder, name in ((flowhome.CHATS, pid), (flowhome.UPLOADS, pid), (flowhome.VITALS, pid), (flowhome.REMOVED, at.name)):
            came = aside / "f" / folder.name / str(n)
            if came.is_dir():
                kept += _lay_in(came, folder / name, done, change=(lambda line: _renamed(_repath(line, here, other), ids)) if folder == flowhome.CHATS else None)
        if os.name == "nt":
            codehost.git(at, "config", "core.filemode", "false")  # else every program in it counts as changed here
        if p.get("crlf") in ("true", "false", "input"):  # his files' line ends are as that computer kept them
            codehost.git(at, "config", "core.autocrlf", p["crlf"])
        if codehost.git(at, "config", "--get", f"remote.{backup.NAME}.flow")[0] and FOLDER.match(codehost.git(at, "remote", "get-url", backup.NAME)[1]):
            codehost.git(at, "remote", "remove", backup.NAME)  # a folder on the old computer
            p["backup"] = True
        _trees(at, p["path"])
        entries.append({**p["entry"], "id": pid, "name": p["entry"].get("name") or at.name, "path": str(at)})
        said.append({"id": pid, "name": entries[-1]["name"], "path": flowhome.tilde(at), "again": p["again"], "left": p["left"], "cut": p.get("cut", []), "trees": p["trees"], "unread": unread, "backup": p.get("backup", False),
                     "missed": [m.split("/", 2)[2] for m in missed if m.startswith(f"p/{n}/")] + kept})
    beside, lost = _his_own(aside, manifest, fresh, done)
    projectlist.change(lambda plist: plist + entries)
    done.clear()  # it is his now: what follows is written anew at every update too, and takes nothing back
    for after in ([projectkeys.write] if manifest["keys"] else []) + [_no_key, translations.render]:  # render: what every AI reads of flow, in the language that came
        with contextlib.suppress(Exception):
            after()
    return {"projects": said, "missed": [m.partition("/")[2] for m in missed if not m.startswith("p/")] + lost, "beside": beside, "keys": manifest["keys"], "loose": manifest.get("loose", False), "machine": str(manifest.get("machine") or "")[:60]}


ID = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")


def _apart(came, to):
    """{id: a new one} for each chat that is here already, from a move before: Codex keeps all projects' chats in one place, by their id, and
    both go on from here, each in its own project. Their files get the new name."""
    new = {}
    for name, path in under(came, "")[1:]:
        if path.suffix == ".jsonl" and os.path.lexists(_long(str(to) + name)) and (i := ID.search(path.name)):
            new[i[0]] = i[0][:-12] + secrets.token_hex(6)
    for _, path in reversed(under(came, "")[1:]):
        if (i := ID.search(path.name)) and i[0] in new:
            os.rename(_long(path), _long(path.with_name(path.name.replace(i[0], new[i[0]]))))
    return new


def _renamed(data, new):
    for old, now in new.items():
        data = data.replace(old.encode(), now.encode())
    return data


def _trees(at, old):
    """Git's second working copies inside the project: each side names the other by its whole path, which is a new one here."""
    root = old.replace("\\", "/").rstrip("/") + "/"
    for link in (at / ".git" / "worktrees").glob("*/gitdir"):
        was = link.read_text(encoding="utf-8").strip().replace("\\", "/")
        if was.casefold().startswith(root.casefold()) and _fits(was[len(root):]):
            dot = at / was[len(root):]
            if dot.name == ".git" and dot.is_file() and not dot.is_symlink():
                link.write_bytes(f"{dot.as_posix()}\n".encode())
                dot.write_bytes(f"gitdir: {link.parent.as_posix()}\n".encode())


def _his_own(aside, manifest, fresh, done):
    """flow's own files and what he told each AI. A rules file that is here and says something else stays; the old one is put beside it. Returns the names of those, and of what
    could not be written here."""
    beside, lost, merge, spent = [], [], [], {}
    for name, how in flowhome.MOVES.items():
        came = aside / "h" / name
        if how not in (flowhome.GOES, flowhome.KEY) or not came.exists():
            continue
        if came.suffix == ".json":
            merge.append((name, came, fresh, how == flowhome.KEY))
        else:
            left = _lay_in(came, flowhome.HOME / name, done)
            if name == flowhome.USAGE.name:
                spent = store.load(came / ais_usage.USAGE.name, {}, lost_ok=True) if ais_usage.USAGE.name in left else {}
            elif name not in (flowhome.WORDS.name, flowhome.TRANSLATIONS.name):  # these are made again here
                lost += left
    for tool in tools.ALL.values():
        for rule in tool.rules:
            came, at = aside / "m" / rule, Path.home() / rule
            if not came.exists():
                continue
            try:
                if came.is_file() and at.exists() and at.read_bytes() != came.read_bytes():
                    at, first, n = at.with_name(f"{at.stem}.old-computer{at.suffix}"), at, 2
                    while at.exists() and at.read_bytes() != came.read_bytes():
                        at, n = first.with_name(f"{first.stem}.old-computer-{n}{first.suffix}"), n + 1
                    beside.append(flowhome.tilde(at))
                    _lay_in(came, at, done)
                else:
                    lost += [f"{flowhome.tilde(at)}/{n}" for n in _lay_in(came, at, done)]
            except OSError:
                lost.append(flowhome.tilde(at))
    for m in merge:  # last: these add to files that are here, and are not taken back
        lost += _merge(*m)
    if spent:
        ais_usage.taken_in(spent)
    if fresh:
        update.state(**{k: v for k, v in manifest["switches"].items() if k in ("auto", "testers") and isinstance(v, bool)})
    return beside, lost


def _no_key():
    """A paid key that did not come fills no role."""
    have = set(ais.entries())
    for gone in {a for p in projectlist.projects() for a in (p.get("roles") or {}).values() if a.startswith("api:") and a not in have}:
        projectlist.without_key(gone[4:])
