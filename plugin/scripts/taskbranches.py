"""The newest record of each task, when it is not the one in the project's folder. Each task is built on a branch of its name and its
file is written there, while the folder shows one branch at a time: an AI that goes to the main line for a moment (to
publish, to accept another task) would take every task back to how it stood there. Module flowfiles, whose tasks() and
task() are the only readers. Mechanical only: which copy was written last, never what it says. The one way of asking git is here too."""
import datetime
import hashlib
import os
import subprocess
from pathlib import Path

from health_cards import header

READ = {}  # project -> (where its branches stood, what they held): asked again only once one has moved


class Unread(Exception):
    """The history could not be read (no git, not a repository, damaged): never taken for "nothing there"."""


def git(root, *args, given=None):
    """What git says, "" when it says no (1: no such branch). It could not answer at all: Unread, with its reason. given: what it
    is asked on its input, as bytes; the answer is then bytes too."""
    try:
        r = subprocess.run(["git", "-c", "core.quotepath=off", *args], cwd=root, capture_output=True, input=given, text=given is None,
                           env={**os.environ, "GIT_OPTIONAL_LOCKS": "0"})  # only reads: never takes the lock an AI committing needs
    except OSError as e:
        raise Unread(str(e)) from e
    if r.returncode not in (0, 1):
        said = r.stderr if given is None else r.stderr.decode("utf-8", "replace")
        raise Unread((said.strip().splitlines() or [f"git: {r.returncode}"])[0][:200])
    return r.stdout if r.returncode == 0 else r.stdout[:0]


def _held(root):
    """Every task file on a branch not merged into where the folder stands that differs from the one saved there: [(task, its
    text, does that branch go on from where the folder stands, when the branch was last saved, the mark of the one saved where the folder stands)]. Only a task's branch
    counts: it has the file of the task it is named after."""
    ends = {}
    for line in git(root, "for-each-ref", "--no-merged", "HEAD", "--format=%(objectname) %(committerdate:unix) %(refname:short)", "refs/heads").splitlines():
        end, at, name = line.split(" ", 2)
        ends[name] = (end, int(at))
    if not ends:
        return []
    asked = "".join(f"{end}:./flow/tasks/{name}.md\n" for name, (end, _) in ends.items()).encode()
    there = git(root, "cat-file", "--batch-check=%(objecttype)", given=asked).splitlines()
    ends = {name: e for (name, e), said in zip(ends.items(), there) if said == b"blob"}
    if not ends:
        return []
    onward, found = set(git(root, "for-each-ref", "--contains", "HEAD", "--format=%(refname:short)", "refs/heads").splitlines()), []
    for name, (end, at) in ends.items():
        for line in git(root, "diff", "--raw", "--no-abbrev", "--no-renames", "--diff-filter=AMT", "HEAD", end, "--", ":(glob)flow/tasks/*.md").splitlines():
            about, path = line.split("\t", 1)
            found.append((Path(path).stem, about.split()[3], name in onward, at, about.split()[2]))
    out, said = [], git(root, "cat-file", "--batch=%(objectsize)", given="".join(f"{blob}\n" for _, blob, *_ in found).encode())
    for task, _, on, at, was in found:
        size, _, said = said.partition(b"\n")
        out.append((task, said[:int(size)].decode("utf-8", "replace"), on, at, was))
        said = said[int(size) + 1:]
    return out


def newest(root):
    """{task: (its text, when it was saved)} for each task whose newest record is on a branch and not in the folder. One written in the folder since that branch was
    saved, and not saved yet, is the newest, whatever its `updated:` says (an AI writes that by hand). Else by `updated:`; written at the same time, the one that goes on from where the folder stands. One the folder does not have counts only
    from such a branch: one left lying long ago does not come back. No git, or it cannot answer: {}, the folder is all there is."""
    try:
        stand = git(root, "show-ref", "--head", "--heads")
        known = READ.get(str(root))
        if not known or known[0] != stand:
            known = READ[str(root)] = (stand, _held(root) if " HEAD\n" in stand else [])
    except (Unread, ValueError):
        return {}
    best = {}
    for task, text, onward, at, was in known[1]:
        p = Path(root) / "flow" / "tasks" / f"{task}.md"
        try:
            here = p.read_text(encoding="utf-8")
            if p.stat().st_mtime > at and not _is(p.read_bytes(), was):
                continue
        except FileNotFoundError:
            here = None
        except (OSError, UnicodeDecodeError):  # a file that cannot be read is said so, not hidden behind an older copy
            continue
        if here is None and not onward or here == text:
            continue
        mine, its = -1 if here is None else _written(here), (_written(text), onward)
        if (its > (mine, False)) and (task not in best or its > best[task][0]):
            best[task] = (its, text, at)
    return {task: (text, at) for task, (_, text, at) in best.items()}


def _is(data, mark):
    """Is this the file git has under this mark? With either ends of line: Windows' git changes them when it lays a file down."""
    kind = hashlib.sha1 if len(mark) == 40 else hashlib.sha256
    return any(kind(b"blob %d\0" % len(d) + d).hexdigest() == mark for d in (data, data.replace(b"\r\n", b"\n")))


def _written(text):
    """When `updated:` says it was written, in seconds, 0 when it does not: a time in its own zone, UTC when none is named."""
    said = header(text, ("updated",)).get("updated", "").strip(" -")
    try:
        at = datetime.datetime.fromisoformat(said.replace("Z", "+00:00"))
    except ValueError:
        return 0
    return (at if at.tzinfo else at.replace(tzinfo=datetime.timezone.utc)).timestamp()
