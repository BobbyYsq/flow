"""Keeping things in files: the one way flow reads and writes what must not be lost (module store). It knows nothing of
what the files hold.

  load(path, default)         what the file holds; default when there is no such file
  change(path, fn, default)   read it, give it to fn, keep what fn returns (None: keep nothing), one program at a time
  save(path, value)           keep this whole, when what was there does not matter
  write(path, text)           the same for a file that is words, not JSON
  remove(path)                the file and its copy gone
  alone(path)                 hold this lock while several files are written from others
  patient(do)                 do this, again for a moment while Windows refuses it
  wipe(folder)                a folder gone with all in it, what is marked read-only too (git's files on Windows)

A file is never half written: the new one is complete on the disk before it takes the old one's place. Beside it stays
a second copy of the same (<name>.last), read when the file itself cannot be. When neither can be read: Broken, and
nothing is written over it; so a file that is damaged is never taken for an empty one. lost_ok=True: only for what can
be made again or asked again (a list of models, a measure): then it counts as not there.

A file that belongs to another program (Claude's settings, Codex's) is changed with theirs=<flow's folder>: nothing of
flow's is put beside it, what it was is kept in that folder (the last five), and a damaged one is never replaced. When
that program lets others wait their turn, by a folder <name>.lock beside the file: queue=True, and flow waits its turn too."""
import contextlib
import json
import locale
import os
import secrets
import shutil
import time
from pathlib import Path

ORIGINALS = "-originals"  # the end of the name of a folder that keeps another program's file as it was
WAIT = 30  # seconds for another program to finish with a file
LEFT = 10  # seconds after which such a program takes a <name>.lock nobody renews for one left behind (measured 2026-12-28, Claude Code 2.1.358)


class Broken(OSError):
    """This file cannot be read, nor its copy. Nothing was changed."""

    def __init__(self, path):
        super().__init__(f"{path} is damaged and cannot be read; flow changed nothing")
        self.path = Path(path)


def patient(do, wait=2):
    """Windows refuses a file for a moment while another program has it open, and to rename a folder while one has a file in it
    open. wait: the seconds after which it is refused for good."""
    for left in range(wait * 20, -1, -1):
        try:
            return do()
        except PermissionError:
            if os.name != "nt" or not left:
                raise
            time.sleep(0.05)


def _parse(path, default):
    """What one file holds. FileNotFoundError: there is none; another OSError or ValueError: it cannot be read."""
    raw = patient(Path(path).read_bytes)
    try:
        text = raw.decode("utf-8-sig")
    except ValueError:
        text = raw.decode(locale.getpreferredencoding(False))  # kept by flow 3.35.1 or older on Windows
    value = json.loads(text)
    if default is not None and not isinstance(value, type(default)):
        raise ValueError("it holds another kind of thing")
    return value


def _last(path):
    return path.with_name(path.name + ".last")


def load(path, default=None, lost_ok=False, theirs=None):
    path = Path(path)
    try:
        return _parse(path, default)
    except (FileNotFoundError, NotADirectoryError):
        return default
    except (OSError, ValueError):
        pass
    if not theirs:
        with contextlib.suppress(OSError, ValueError):
            return _parse(_last(path), default)
    if lost_ok:
        return default
    raise Broken(path)


def write(path, text):
    """Readable by him only, unless the file was there with other rights."""
    path = Path(os.path.realpath(path))  # a link stays a link
    path.parent.mkdir(parents=True, exist_ok=True)
    mode = path.stat().st_mode & 0o777 if path.exists() else 0o600
    new = path.with_name(f".{path.name}.{os.getpid()}.{secrets.token_hex(4)}.tmp")
    try:
        with os.fdopen(os.open(new, os.O_WRONLY | os.O_CREAT | os.O_EXCL, mode), "w", encoding="utf-8", newline="\n") as f:
            if os.name != "nt":
                os.fchmod(f.fileno(), mode)  # as it was, whatever this program's umask takes away
            f.write(text)
            f.flush()
            os.fsync(f.fileno())
        patient(lambda: os.replace(new, path))
    finally:
        new.unlink(missing_ok=True)


def _text(value, indent):
    return json.dumps(value, ensure_ascii=False, indent=indent) + "\n"


def save(path, value, indent=1):
    text = _text(value, indent)
    write(path, text)
    write(_last(Path(path)), text)


def remove(path):
    for p in (Path(path), _last(Path(path))):
        p.unlink(missing_ok=True)


@contextlib.contextmanager
def alone(at):
    """One program, and one thread of it, at a time, while this file (made for it) is held. The system itself lets go of it when a program ends in between."""
    at.parent.mkdir(parents=True, exist_ok=True)
    fd, end = os.open(at, os.O_RDWR | os.O_CREAT, 0o600), time.time() + WAIT
    try:
        while True:
            try:
                if os.name == "nt":
                    import msvcrt
                    msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
                else:
                    import fcntl
                    fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except (BlockingIOError, PermissionError):
                if time.time() > end:
                    raise TimeoutError(f"another program does not let go of {at}") from None
                time.sleep(0.02)
        yield
    finally:
        os.close(fd)


@contextlib.contextmanager
def _turn(path):
    """Its program's own turn at this file: a folder <name>.lock beside it, there while somebody writes."""
    at, end = path.with_name(path.name + ".lock"), time.time() + WAIT
    while True:
        try:
            at.mkdir()
            break
        except (FileExistsError, PermissionError) as e:
            if isinstance(e, PermissionError) and os.name != "nt":  # Windows says this too while the folder is just being taken away
                raise
            with contextlib.suppress(OSError):
                if time.time() - at.stat().st_mtime > LEFT:
                    at.rmdir()
            if time.time() > end:
                raise TimeoutError(f"another program does not let go of {path}") from None
            time.sleep(0.01)
    try:
        yield
    finally:
        with contextlib.suppress(OSError):
            at.rmdir()


def originals(name):
    """The folder that keeps another program's file of this name as it was."""
    return name.strip(".").replace(".", "-") + ORIGINALS


def _keep_theirs(path, folder):
    """Another program's file as it is now, kept before flow changes it: the last five."""
    olds = Path(folder) / originals(path.name)
    olds.mkdir(mode=0o700, parents=True, exist_ok=True)
    for stale in sorted(olds.iterdir())[:-4]:
        stale.unlink()
    write(olds / f"{time.time_ns()}.json", path.read_text(encoding="utf-8"))


def change(path, fn, default=None, lost_ok=False, theirs=None, indent=1, queue=False):
    """Returns what the file holds afterwards. fn may be called again (another program wrote its file meanwhile)."""
    path = Path(path)
    with alone((Path(theirs) if theirs else path.parent) / f"{path.name}.lock"), _turn(path) if queue else contextlib.nullcontext():
        while True:
            seen = path.stat().st_mtime_ns if theirs and path.exists() else None
            now = load(path, default, lost_ok, theirs)
            new = fn(now)
            if new is None:
                return now
            if not theirs:
                save(path, new, indent)
                return new
            if path.exists():
                _keep_theirs(path, theirs)
            if (path.stat().st_mtime_ns if path.exists() else None) == seen:
                write(path, _text(new, indent))
                return new


def wipe(folder):
    def again(do, path, _):
        with contextlib.suppress(OSError):
            os.chmod(path, 0o700)
            do(path)
    shutil.rmtree(folder, onerror=again)
