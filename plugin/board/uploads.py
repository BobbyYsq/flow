"""The files he attaches in a chat (~/.flow3/uploads/<project>/): how they are named and kept, and cleared once they are
older than UPLOAD_DAYS (cleaner). Module board-uploads."""
import re
import secrets
import time
from pathlib import Path

import documents  # noqa: E402  (server.py put plugin/scripts on the path)
import flowhome  # noqa: E402

UPLOAD_MAX = 20 * 1024 * 1024  # one attachment, bytes
UPLOAD_DAYS = 30                 # attachments are kept this long, then removed
UPLOAD_COUNT = 5                 # attachments with one line of his
UPLOAD_NAME = re.compile(r"^\d{8}-\d{6}-[0-9a-f]{8}-([^\\/\s\"\'<>&]{1,60})$")  # as save_upload names them: never a path; no \w, which leaves out Chinese in the page
IMAGES = documents.SENT_AS_PICTURES
UPLOADS = {"max": UPLOAD_MAX, "days": UPLOAD_DAYS, "count": UPLOAD_COUNT, "name": UPLOAD_NAME.pattern, "images": IMAGES}  # the page reads these rules here, never keeps its own


def shown_name(f):
    """The file name he gave, without what save_upload put in front."""
    m = UPLOAD_NAME.match(str(f))
    return m.group(1) if m else str(f)


def folder(pid):
    """Where his attachments for a project are kept: outside the project, so a screenshot is never committed; only he
    can read them."""
    d = flowhome.UPLOADS / pid
    d.mkdir(parents=True, exist_ok=True)
    for x in (flowhome.UPLOADS, d):
        x.chmod(0o700)
    return d


def safe_name(name):
    """His file name as kept on disk: only its last part, letters (any language), digits, dot, dash, underscore,
    at most 60 characters; never a path, never hidden. The one rule for every file he puts on the board."""
    return re.sub(r"[^\w.\-]+", "_", Path(str(name)).name)[-60:].strip("._") or "file"


def save_upload(pid, name, data):
    """Keep one attachment; its stored name (date, time, 8 random hex digits, his file name made safe)."""
    f = f"{time.strftime('%Y%m%d-%H%M%S')}-{secrets.token_hex(4)}-{safe_name(name)}"
    path = folder(pid) / f
    path.write_bytes(data)
    path.chmod(0o600)
    clean_uploads(pid)
    return f


def upload_path(pid, f):
    """The file of a stored name, or None (not a name save_upload gives, or removed after UPLOAD_DAYS)."""
    if not UPLOAD_NAME.match(str(f)):
        return None
    path = flowhome.UPLOADS / pid / f
    return path if path.is_file() else None


def clean_uploads(pid):
    d = flowhome.UPLOADS / pid
    if not d.is_dir():
        return
    old = time.time() - UPLOAD_DAYS * 86400
    for f in d.iterdir():
        if f.is_file() and f.stat().st_mtime < old:
            f.unlink(missing_ok=True)


def cleaner():
    """Attachments past their days are removed: once when the board starts, then every hour (server.py runs this in
    a thread of its own)."""
    while True:
        d = flowhome.UPLOADS
        for pid in [x.name for x in d.iterdir() if x.is_dir()] if d.is_dir() else []:  # also those of projects taken off the board
            try:
                clean_uploads(pid)
            except Exception as e:  # one project's folder must not stop the loop for all
                print("clean uploads:", pid, e, flush=True)
        time.sleep(3600)
