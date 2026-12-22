"""The board's home on this computer (~/.flow3, FLOW3_HOME): the project list, the access token, each project's chat
folder, the roles he chose per project, each project's conversation file (session.json) and the files he attached in
the chat (uploads/<project>/), cleared once they are older than UPLOAD_DAYS (cleaner). Plain file reading and writing;
no state of its own."""
import re
import secrets
import time
from pathlib import Path

import ais  # noqa: E402  (server.py put plugin/scripts on the path)
import ais_keys  # noqa: E402
import flowhome  # noqa: E402
import store  # noqa: E402
import tools  # noqa: E402
from flowhome import HOME, projects  # noqa: E402,F401  (projects: read by the board's other parts through here)


def token():
    p = flowhome.TOKEN
    if not p.exists():
        store.write(p, secrets.token_urlsafe(24))
    return p.read_text().strip()


def add_project(path, language, kind=""):
    """Put a folder on the board: its id from the folder's name (made unique), the language it is written in (his,
    now), its kind ("chat" for a chat project, flowhome.kind; nothing written for a software project). The new id, or
    None when that folder is already on the board."""
    new = []

    def put(plist):
        if any(Path(x["path"]) == Path(path) for x in plist):
            return None
        pid = re.sub(r"[^\w.\-]", "-", Path(path).name)[:64] or "project"
        while any(x["id"] == pid for x in plist) or store.load(chat_dir(pid) / "folder.json", {}).get("path", str(path)) != str(path):  # nor the id of another folder taken off the board: its conversation is kept under it
            pid += "-2"
        new.append(pid)
        return plist + [{"id": pid, "name": Path(path).name, "path": str(path), "language": language,
                         **({"kind": "chat"} if kind == "chat" else {})}]
    flowhome.change_projects(put)
    return new[0] if new else None


def _set(pid, change):
    """One project's entry in the list changed: change(entry) → the entry from now on."""
    flowhome.change_projects(lambda plist: [change(x) if x["id"] == pid else x for x in plist])


def project_key(pid, eid, on):
    """Switch paid entry eid on or off for this project's own program (board → project settings → 高级; his yes,
    decision 11), and write the project's key file again (ais_keys)."""
    def change(x):
        ids = [i for i in x.get("project_keys") or [] if i != eid] + ([eid] if on else [])
        return {**{k: v for k, v in x.items() if k != "allow_keys"}, "project_keys": ids}
    _set(pid, change)
    ais_keys.write_project_files()


def set_web(pid, port):
    """The port this project's own web product runs on (0: none), kept so the board can open it on his phone
    (project settings → 高级 → 产品网页)."""
    _set(pid, lambda x: {**{k: v for k, v in x.items() if k != "web_port"}, **({"web_port": port} if port else {})})


def remove_project(pid):
    """Take a project off the board; nothing of the project is deleted (only its key file, a copy of keys kept on the
    board, goes with its switches)."""
    gone = project(pid)
    if gone:
        store.save(chat_dir(pid) / "folder.json", {"path": str(gone["path"])})  # whose conversation this is, should another folder of that name come
    flowhome.change_projects(lambda plist: [x for x in plist if x["id"] != pid])
    ais_keys.write_project_files()


def project(pid):
    for p in projects():
        if p["id"] == pid:
            return p
    return None


def ai_env(pid, ai):
    """The settings the AI the board starts may see: ais.ai_env (a Claude background chat is started by Claude's own
    program and keeps Claude's settings, said in flow/overview.md)."""
    return ais.ai_env(ai)


def chat_dir(pid):
    return HOME / "chats" / pid


UPLOAD_MAX = 20 * 1024 * 1024  # one attachment, bytes
UPLOAD_DAYS = 30                 # attachments are kept this long, then removed
UPLOAD_COUNT = 5                 # attachments with one line of his
UPLOAD_NAME = re.compile(r"^\d{8}-\d{6}-[0-9a-f]{8}-([^\\/\s\"\'<>&]{1,60})$")  # as save_upload names them: never a path; no \w, which leaves out Chinese in the page
IMAGES = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".gif": "image/gif", ".webp": "image/webp"}  # attachments shown as pictures, given to an AI as images
UPLOADS = {"max": UPLOAD_MAX, "days": UPLOAD_DAYS, "count": UPLOAD_COUNT, "name": UPLOAD_NAME.pattern, "images": IMAGES}  # the page reads these rules here, never keeps its own


def shown_name(f):
    """The file name he gave, without what save_upload put in front."""
    m = UPLOAD_NAME.match(str(f))
    return m.group(1) if m else str(f)


def uploads(pid):
    """Where his attachments for a project are kept: outside the project, so a screenshot is never committed; only he
    can read them."""
    d = HOME / "uploads" / pid
    d.mkdir(parents=True, exist_ok=True)
    for x in (HOME / "uploads", d):
        x.chmod(0o700)
    return d


def safe_name(name):
    """His file name as kept on disk: only its last part, letters (any language), digits, dot, dash, underscore,
    at most 60 characters; never a path, never hidden. The one rule for every file he puts on the board."""
    return re.sub(r"[^\w.\-]+", "_", Path(str(name)).name)[-60:].strip("._") or "file"


def save_upload(pid, name, data):
    """Keep one attachment; its stored name (date, time, 8 random hex digits, his file name made safe)."""
    f = f"{time.strftime('%Y%m%d-%H%M%S')}-{secrets.token_hex(4)}-{safe_name(name)}"
    path = uploads(pid) / f
    path.write_bytes(data)
    path.chmod(0o600)
    clean_uploads(pid)
    return f


def upload_path(pid, f):
    """The file of a stored name, or None (not a name save_upload gives, or removed after UPLOAD_DAYS)."""
    if not UPLOAD_NAME.match(str(f)):
        return None
    path = HOME / "uploads" / pid / f
    return path if path.is_file() else None


def clean_uploads(pid):
    d = HOME / "uploads" / pid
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
        d = HOME / "uploads"
        for pid in [x.name for x in d.iterdir() if x.is_dir()] if d.is_dir() else []:  # also those of projects taken off the board
            try:
                clean_uploads(pid)
            except Exception as e:  # one project's folder must not stop the loop for all
                print("clean uploads:", pid, e, flush=True)
        time.sleep(3600)


def roles(pid):
    """Which AI fills each role (ais.with_defaults for what he has not chosen)."""
    return ais.with_defaults((project(pid) or {}).get("roles"))


def set_role(pid, role, ai, model="", effort=""):
    """The one place a role is written: which AI, which model and which effort ("" = the AI's own default) fill it."""
    _set(pid, lambda x: {**x, **{k: {**(x.get(k) or {}), role: v} for k, v in (("roles", ai), ("models", model), ("efforts", effort))}})


def drop_ai(ai):
    """An AI gone (his paid entry deleted): every role that named it goes back to its default, with its model and
    effort, so no project keeps a name a later entry could be given (it would run on another key: money)."""
    def without(x):
        gone = [role for role, now in (x.get("roles") or {}).items() if now == ai]
        return {**x, **{k: {r: v for r, v in x[k].items() if r not in gone} for k in ("roles", "models", "efforts") if x.get(k)}}
    flowhome.change_projects(lambda plist: [without(x) for x in plist])


def roles_at(folder):
    """(roles, models, efforts) of the project in this folder; the defaults when the folder is not on the board."""
    p = flowhome.project_at(folder)
    if p:
        return roles(p["id"]), models(p["id"]), efforts(p["id"])
    none = {"developer": "", "checker": ""}
    return ais.with_defaults({}), none, dict(none)


def models(pid):
    """The model he chose for each role ({developer, checker}); "" means he chose none: runs use the AI's default
    (ais_models.pick; running gives the developer's as it runs)."""
    m = (project(pid) or {}).get("models") or {}
    return {k: str(m.get(k) or "") for k in ("developer", "checker")}


def efforts(pid):
    """The effort he chose for each role ({developer, checker}); "" means he chose none (ais_models.pick, as for models)."""
    m = (project(pid) or {}).get("efforts") or {}
    return {k: str(m.get(k) or "") for k in ("developer", "checker")}


def session(pid):
    """The project's conversation (chats/<project>/session.json, read now): the developer's chat now under its entry's
    id, <entry>_sid (the chat's full id; for a background chat also <entry>_from, where in its record the page starts
    showing, and <entry>_opened, the board started it), handover_wanted, handover_to, handover_said (a handover a chat
    asked for on his words, waiting for its turn to end: who to, and those words), handover (the next turn first takes
    over from the project files), conversation (its number); parked (the chats of the developers he switched away from, by chat_key, each
    with those same fields, kept to be taken up again when he switches back); plus "ai", his developer now."""
    s = store.load(chat_dir(pid) / "session.json", {})
    s["ai"] = roles(pid)["developer"]
    return s


def background_chat(sess):
    """The chat of this conversation that its program keeps itself (an entry with background): (entry id, its tool, the
    chat's full id), or (None, None, None)."""
    for k, e in ais.entries().items():
        if e.get("background") and sess.get(f"{k}_sid"):
            return k, tools.of(e), sess[f"{k}_sid"]
    return None, None, None


def chat_notes(pid):
    """What a chat's own record cannot say, by chat id (chats/<project>/chat-notes.json): entry (which AI ran it: the
    subscription one or which paid key), name (his name for it), hidden (he asked it out of the list; nothing deleted),
    tasks (the tasks it worked on, from the task files' headers: board/chatlist.worked_on)."""
    return store.load(chat_dir(pid) / "chat-notes.json", {})


def note_chat(pid, sid, **fields):
    """The one place chat-notes.json is written: these fields of one chat (None removes one)."""
    store.change(chat_dir(pid) / "chat-notes.json", lambda notes: {
        **notes, sid: {k: v for k, v in {**notes.get(sid, {}), **fields}.items() if v is not None}}, {})


def session_update(pid, **changes):
    """The one place session.json is written: read now, change these keys (None removes one), save. No caller keeps
    an old copy to write back, so one change never undoes another. A chat id set here (<entry>_sid) is noted with its
    entry (chat-notes.json): the record itself never says which paid key ran it."""
    def put(s):
        for k, v in changes.items():
            if k.endswith("_sid") and isinstance(v, str) and v and s.get(k) != v:
                note_chat(pid, v, entry=k[:-4])
        return {k: v for k, v in {**s, **changes}.items() if v is not None and k != "ai"}
    return {**store.change(chat_dir(pid) / "session.json", put, {}), "ai": roles(pid)["developer"]}
