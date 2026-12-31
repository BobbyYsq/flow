"""Taking his projects to a new computer: what goes, as one stream of bytes, and putting it in its place there (module
moving). How the stream gets across is movelink.py's. The stream is a tar: first what is in it (the manifest), then
the files, last the fingerprint of each as it was read here. Taking it in is movein.py's.

What goes is said where it is known: flow's own files by flowhome.MOVES, each AI's chats and rules by its tool
(tools/base.py carried, rules), a project by its folder. Nothing on the old computer is changed or deleted."""
import contextlib
import hashlib
import io
import json
import os
import platform
import re
import shutil
import stat
import subprocess
import tarfile
import time
import unicodedata
from pathlib import Path

import ais
import flowhome
import movekeys
import projectlist
import store
import tools
import update
from msg import msg

KIND, CHUNK = 1, 1 << 20
AGAIN = {"node_modules": "", ".next": "", "__pycache__": "", ".venv": "pyvenv.cfg", "venv": "pyvenv.cfg"}  # folders a project's own programs fill again; what must lie in it to be one
LOOSE = (flowhome.UPLOADS, flowhome.REMOVED)  # what he attached in a chat, or deleted on the board: never saved to Git
LIVE = re.compile(r"\.lock$|^turn\.json|\.tmp$")  # of a chat that runs, on this computer


class Failed(Exception):
    """It did not get there; why: a msg for him."""

    def __init__(self, why):
        super().__init__(why["text"])
        self.why = why


# ---------- what goes ----------

def _git(root, *args):
    try:
        r = subprocess.run(["git", *args], cwd=root, capture_output=True, timeout=60, stdin=subprocess.DEVNULL)
    except (OSError, subprocess.TimeoutExpired):
        return ""
    return r.stdout.decode("utf-8", "surrogateescape") if r.returncode == 0 else ""


def under(top, name, leave=lambda rel, path: False):
    """Everything in a folder as [(name in the stream, path)], the folder itself first; None for a folder that cannot be
    read. leave(rel, path): not this one."""
    top = Path(top)
    if not top.is_dir() or top.is_symlink():
        return [(name, top)]
    out = [(name, top)]
    shut = []
    for at, folders, files in os.walk(top, onerror=lambda e: shut.append(Path(e.filename))):
        here = Path(at).relative_to(top)
        keep = []
        for n in sorted(folders + files):
            rel, path = (here / n).as_posix(), Path(at) / n
            if leave(rel, path):
                continue
            out.append((f"{name}/{rel}", path))
            keep.append(n)
        folders[:] = [n for n in folders if n in keep and not (Path(at) / n).is_symlink()]
    return out + [(f"{name}/{at.relative_to(top).as_posix()}/…", None) for at in shut]


def _gits(root, rel, path):
    """What Git keeps in this file of a .git folder (movekeys.gits)."""
    parts = rel.split("/")
    return movekeys.gits(root.joinpath(*parts[:parts.index(".git") + 1]), path)


def _untouched(root, rel, path):
    """A file Git puts into every .git (examples of hooks, a description), still as it made it: the page says that they are not listed."""
    try:
        made = Path(_git(root, "--exec-path").strip()).parents[1] / "share/git-core/templates" / re.search(r"(hooks/|info/)?[^/]+$", rel)[0]
        return made.is_file() and made.read_bytes() == path.read_bytes()
    except (OSError, IndexError):
        return False


def _files(root, name, unsaved):
    """What of a project's folder goes: (items, what its programs fill again, what was never saved to Git and stays, is anything
    saved at all). A file nobody saved may hold a password, and no program can tell which: he says whether they go (unsaved)."""
    saved, holds, again, left = set(), set(), [], []
    how = {k: _git(root, "config", "--type=bool", k).strip() == "true" for k in ("core.ignorecase", "core.precomposeunicode")}

    def one(n):  # a name as Git compares it on this disk
        n = unicodedata.normalize("NFC", n) if how["core.precomposeunicode"] else n
        return n.lower() if how["core.ignorecase"] else n

    def has(at):  # what Git has of this folder: a project, one inside it, or another working copy
        if at and _git(root / at, "rev-parse", "--show-toplevel").strip() != (root / at).resolve().as_posix():
            return  # its .git speaks of another folder
        for f in _git(root / at, "ls-files", "-z").split("\0"):
            if f:
                parts = one(at + f).split("/")
                saved.add("/".join(parts))
                holds.update("/".join(parts[:i]) for i in range(1, len(parts)))
    has("")

    def leave(rel, path):
        ours = ".git" not in rel.split("/")  # not Git's own files, here or of a project inside this one
        folder = path.is_dir() and not path.is_symlink()
        if path.name == ".DS_Store" and not folder:
            return True
        if path.name in AGAIN and one(rel) not in holds and ours and path.is_dir() and (not AGAIN[path.name] or (path / AGAIN[path.name]).exists()):
            again.append(rel)
            return True
        if folder:
            if ours and (path / ".git").exists():
                has(rel + "/")
        elif not unsaved and (one(rel) not in saved if ours else not _gits(root, rel, path)):
            if ours or not _untouched(root, rel, path):
                left.append(rel)
            return True
        return not folder and not ours and path.name.endswith(".lock")
    return under(root, name, leave), again, left, bool(saved)


def _beside(p, root):
    """The folders of flow's own home that hold something of this project: (which, where)."""
    return [(folder, folder / mine) for folder, mine in ((flowhome.CHATS, p["id"]), (flowhome.UPLOADS, p["id"]), (flowhome.VITALS, p["id"]), (flowhome.REMOVED, root.name)) if (folder / mine).is_dir()]


def unsaved(p):
    """(how many files of this project were never saved to Git, was anything ever), for the page where he decides about them."""
    root = Path(p["path"]).expanduser().resolve()
    _, _, left, any_saved = _files(root, "", False)
    return len(left) + sum(path is not None and path.is_file() for folder, at in _beside(p, root) if folder in LOOSE for _, path in under(at, "")), any_saved


def _project(p, n, keys, loose):
    """One project: ([(name, path or bytes)], what the manifest says of it). loose: what was never saved to Git too."""
    root = Path(p["path"]).expanduser().resolve()
    trees = [Path(w[9:]) for w in _git(root, "worktree", "list", "--porcelain").splitlines() if w.startswith("worktree ")]
    items, again, left, _ = _files(root, f"p/{n}", loose)
    cut = []
    if not keys:  # Git's own settings go, the keys in them do not
        own = len(f"p/{n}/")
        for i, (name, path) in enumerate(items):
            if path and "/.git/" in name and path.is_file() and not path.is_symlink() and (kind := _gits(root, name[own:], path)) in ("record", "settings") and (clean := movekeys.git(path, kind == "settings")) is not None:
                items[i] = (name, clean)
                cut.append(name[own:])
    titles, unread = {}, []
    spoke = {n.get("entry") for n in store.load(flowhome.chat_dir(p["id"]) / "chat-notes.json", {}, lost_ok=True).values()} | set((p.get("roles") or {}).values())
    used = [tools.of(e) for a, e in ais.entries().items() if a in spoke]
    for tool in tools.ALL.values():
        mine = tool.carried(root)
        for path, rel in mine:
            items += under(path, f"t/{tool.name}/{n}/{rel}")
        ids = {s["id"] for _, s in tool.mine(root)}
        titles[tool.name] = {i: t for i, t in tool.names().items() if i in ids}
        if tool.records is None and tool in used:
            unread.append(tool.name)
        if tool.closed():
            unread.append(tool.name + "/closed")
    for folder, at in _beside(p, root):
        for name, path in under(at, f"f/{folder.name}/{n}", lambda rel, path, folder=folder: folder == flowhome.CHATS and bool(LIVE.search(path.name))):
            if not loose and folder in LOOSE and path and path.is_file():
                left.append(path.name)
            else:
                items.append((name, path))
    entry = {k: v for k, v in p.items() if k not in ("web_port", *(() if keys else ("project_keys",)))}  # web_port: handed on by this computer
    return items, {"entry": entry, "path": str(root), "crlf": _git(root, "config", "core.autocrlf").strip(), "again": again, "left": left, "cut": cut, "titles": titles, "unread": unread, "trees": [str(t) for t in trees if not t.is_relative_to(root)]}


def pack(pids, keys, loose):
    """(the manifest, [(name, path or bytes)]) of these projects; keys: his keys too; loose: the files never saved to Git too."""
    items, projects = [], []
    for p in projectlist.projects():
        if p["id"] in pids and Path(p["path"]).expanduser().is_dir():
            mine, said = _project(p, len(projects), keys, loose)
            items += mine
            projects.append(said)
    for name, how in flowhome.MOVES.items():
        if how == flowhome.GOES or how == flowhome.KEY and keys:
            if (flowhome.HOME / name).exists():
                items += under(flowhome.HOME / name, f"h/{name}", lambda rel, path: bool(LIVE.search(path.name)))
    for tool in tools.ALL.values():
        for place in tool.rules:
            if (Path.home() / place).exists():
                mine = under(Path.home() / place, f"m/{place}", lambda rel, path: path.is_symlink() or path.name.startswith("flow-") or path.name == ".DS_Store")
                items += [(name, None if not keys and at and movekeys.holds(at) else at) for name, at in mine]  # None: said there that it did not come
    size = 0
    for _, at in items:
        with contextlib.suppress(OSError, AttributeError):  # AttributeError: None
            size += len(at) if isinstance(at, bytes) else st.st_size if stat.S_ISREG((st := at.lstat()).st_mode) else 0
    switches = update.state()
    return {"flow_move": KIND, "version": update.installed(), "machine": platform.node().split(".")[0], "nt": os.name == "nt", "home": str(Path.home()), "flow": str(flowhome.HOME), "keys": bool(keys), "loose": bool(loose),
            "projects": projects, "files": len(items), "bytes": size, "switches": {k: switches[k] for k in ("auto", "testers") if k in switches}}, items


class _Read(io.RawIOBase):
    """A file as it goes into the stream: exactly `size` bytes of it, whatever is written to it meanwhile, and its fingerprint."""

    def __init__(self, file, size, tick):
        self.file, self.left, self.tick, self.sum, self.whole = file, size, tick, hashlib.sha256(), True

    def read(self, n=-1):
        want = self.left if n < 0 else min(n, self.left)
        got = self.file.read(want)
        if len(got) < want:  # shorter than it was: said to be not whole
            got, self.whole = got + bytes(want - len(got)), False
        self.left -= len(got)
        self.sum.update(got)
        self.tick(len(got))
        return got


def write(out, manifest, items, tick=lambda n: None):
    """The stream, written to a file object. tick(n): n more bytes went; it may raise to stop."""
    sums, links = {}, {}
    with tarfile.open(fileobj=out, mode="w|", format=tarfile.PAX_FORMAT, bufsize=CHUNK, encoding="utf-8", errors="surrogateescape", copybufsize=CHUNK) as tar:
        def put(name, data):
            info = tarfile.TarInfo(name)
            info.size = len(data)
            tar.addfile(info, io.BytesIO(data))
        put("manifest.json", json.dumps(manifest, ensure_ascii=False).encode("utf-8", "surrogatepass"))
        for name, at in items:
            if isinstance(at, bytes):
                put(name, at)
                sums[name] = hashlib.sha256(at).hexdigest()
                tick(len(at))
                continue
            if at is None:
                sums[name] = None
                continue
            try:
                st = at.lstat()
                info = tarfile.TarInfo(name)
                info.mode, info.mtime = st.st_mode & 0o777, int(st.st_mtime)
                if stat.S_ISLNK(st.st_mode):
                    links[name] = os.readlink(at)
                elif stat.S_ISDIR(st.st_mode):
                    info.type = tarfile.DIRTYPE
                    tar.addfile(info)
                elif stat.S_ISREG(st.st_mode):
                    with open(at, "rb") as f:
                        info.size = st.st_size
                        body = _Read(f, st.st_size, tick)
                        tar.addfile(info, body)
                        sums[name] = body.sum.hexdigest() if body.whole else None
            except (PermissionError, FileNotFoundError):  # gone meanwhile, or not his to read: said there
                sums[name] = None
        put("sums.json", json.dumps({"sums": sums, "links": links}, ensure_ascii=False).encode("utf-8", "surrogatepass"))


# ---------- as a file, for when the two computers cannot reach each other ----------

END = ".flowmove"


def places():
    """Folders worth offering for the file: his desktop, and every disk that is plugged in."""
    out = [Path.home() / "Desktop"]
    if os.name == "nt":
        out += [Path(f"{x}:\\") for x in "DEFGHIJKLMNOP" if os.path.exists(f"{x}:\\")]
    else:
        for top in (Path("/Volumes"), Path("/media") / Path.home().name, Path("/run/media") / Path.home().name):
            with contextlib.suppress(OSError):
                out += [p for p in sorted(top.iterdir()) if p.is_dir() and not p.is_symlink() and os.access(p, os.W_OK)]
    return [str(p) for p in out if p.is_dir()]


def files():
    """Such files lying where he would have put them, the newest first."""
    found = []
    for at in dict.fromkeys([*places(), str(Path.home() / "Downloads")]):
        with contextlib.suppress(OSError):
            found += [p for p in Path(at).glob("*" + END) if p.is_file()]
    return [{"path": str(p), "bytes": p.stat().st_size, "t": int(p.stat().st_mtime)} for p in sorted(found, key=lambda p: -p.stat().st_mtime)]


def to_file(folder, manifest, items, tick):
    """The stream as a file in this folder; it has its name only when it is whole."""
    folder = Path(folder).expanduser()
    if not folder.is_dir():
        raise Failed(msg("找不到这个文件夹"))
    free = shutil.disk_usage(folder).free
    if free < manifest["bytes"] * 1.02 + (50 << 20):
        raise Failed(msg("那里放不下：要 {a} GB，只剩 {b} GB。", a=f"{manifest['bytes'] / 1e9:.1f}", b=f"{free / 1e9:.1f}"))
    at = folder / f"flow-{time.strftime('%Y%m%d-%H%M%S')}{END}"
    part = at.with_name(at.name + ".part")
    try:
        with os.fdopen(os.open(part, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "wb") as f:
            write(f, manifest, items, tick)
            f.flush()
            os.fsync(f.fileno())
        os.replace(part, at)
    except OSError as e:  # a stick formatted the old way takes no file over 4 GB
        raise Failed(msg("没存成：{why}。换一个地方试试；有的 U 盘放不下超过 4 GB 的文件。", why=e.strerror or str(e))) from e
    finally:
        part.unlink(missing_ok=True)
    return at
