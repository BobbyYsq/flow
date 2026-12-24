"""The versions of one file of a project, from its version history (git): which there are, the file as it was in one, and
taking a file out so that it can always be brought back. Module doc-versions. It knows paths, not which files are documents
(documents.py)."""
import re
import shutil
import subprocess
import time
from pathlib import Path

import flowhome

HISTORY = 60  # versions listed for one file, newest first


def git(root, *args, binary=False):
    r = subprocess.run(["git", "-c", "core.quotepath=off", *args], cwd=root, capture_output=True)
    return r.stdout if binary else r.stdout.decode("utf-8", "replace") if r.returncode == 0 else ""


def history(root, path):
    """A file's versions, newest first: [{v, t}] from the version history (every commit that changed it, across
    renames). A file never committed has none; git not answering also gives none (known, flow/overview.md)."""
    out = []
    for line in git(root, "log", "--follow", f"-n{HISTORY}", "--format=%H %ct", "--", path).splitlines():
        v, t = (line.split() + ["0"])[:2]
        out.append({"v": v[:12], "t": int(t)})
    return out


def version_ok(v):
    return bool(re.fullmatch(r"[0-9a-f]{7,40}", v or ""))


def at(root, path, v):
    """A file of the project as it was in version v (bytes), or None when it did not exist then. The path is the one
    it has now; a document renamed since is followed back."""
    if not version_ok(v):
        return None
    data = git(root, "show", f"{v}:{path}", binary=True)
    if data:
        return data
    for line in git(root, "log", "--follow", "--name-only", "--format=", "--", path).splitlines():  # its older names
        data = line.strip() and git(root, "show", f"{v}:{line.strip()}", binary=True)
        if data:
            return data
    return None


def paths_at(root, v, folder):
    """The files under a folder of the project in version v."""
    return git(root, "ls-tree", "-r", "--name-only", v, "--", folder).splitlines() if version_ok(v) else []


def take_out(root, doc, message):
    """Take one file out of a project so that it can always be brought back: "ok", or "failed" (it is still there).
    In a repository the removal is committed on its own (only that path, whatever else is in progress; its name taken as it is: [1] and * mean nothing) and the version
    history keeps the file. What the history does not hold as it is now is first put into the removed/ folder of flow's
    home (~/.flow3), under the project's folder and the time."""
    root = Path(root)
    def git(*args):
        return subprocess.run(["git", "--literal-pathspecs", *args, "--", doc], cwd=root, capture_output=True).returncode == 0
    tracked = git("ls-files", "--error-unmatch")
    keep = None
    if not tracked or not git("diff", "--quiet", "HEAD"):
        keep = flowhome.REMOVED / root.name / time.strftime("%Y%m%d-%H%M%S") / doc
        try:
            keep.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(root / doc, keep)
        except OSError:
            return "failed"
    if not tracked:
        try:
            (root / doc).unlink()
        except OSError:
            return "failed"
        return "ok"
    if git("rm", "-q", "-f") and git("commit", "-q", "-m", message):
        return "ok"
    git("reset", "-q")  # a merge in progress, a hook that refused: the file back as it was
    if keep:
        shutil.copy2(keep, root / doc)
    else:
        git("checkout", "-q")
    return "failed"
