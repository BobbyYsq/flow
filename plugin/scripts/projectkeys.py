"""Each project's key file (~/.flow3/keys/<project id>.env): the paid keys he switched on for the project, read by the
project's own program whenever it runs, never handed to an AI. Written from his keys file (ais_keys.py), his switches and
the project list. Module ai-keys."""
import os

import ais  # scripts folder, beside it
import flowhome
import projectlist
import store

KEYS_DIR = flowhome.KEYS  # outside every project folder: never committed, never read by an AI program as its own login


def file_of(pid):
    """Where project pid's own program reads its keys."""
    return KEYS_DIR / f"{pid}.env"


def names(p, rows=None):
    """[(entry id, name)] of the keys switched on for project p: the name its program reads each by (ais.env_name, fixed
    for the entry; the board shows the same). One key a name, the one switched on last: a program reading a name gets one."""
    by_id = {e["id"]: e for e in (ais.paid() if rows is None else rows)}
    by_name = {ais.env_name(by_id[eid]): eid for eid in p.get("project_keys") or [] if by_id.get(eid, {}).get("key")}
    return [(eid, name) for name, eid in by_name.items()]


def in_its_place(p, eid):
    """The entry that project p's program now gets under the name entry eid would have there, or None: switching eid on
    would take its place, so he is asked first."""
    rows = {e["id"]: e for e in ais.paid()}
    name = ais.env_name(rows[eid]) if eid in rows else None
    return next((rows[i] for i, n in names(p, list(rows.values())) if n == name and i != eid), None)


def write():
    """Write every project's key file again from his keys and switches: NAME=key lines, readable only by him; a project
    with none switched on, or no longer on the board, has no file. Called whenever a key, a switch or the project list
    changes, and at install."""
    with store.alone(KEYS_DIR / ".lock"):  # read and written together: the last one writes what holds now
        rows = {e["id"]: e for e in ais.paid()}
        KEYS_DIR.mkdir(parents=True, exist_ok=True)
        os.chmod(KEYS_DIR, 0o700)
        plist = projectlist.projects()
        for old in KEYS_DIR.glob("*.env"):
            if old.stem not in {p["id"] for p in plist}:
                old.unlink(missing_ok=True)
        for p in plist:
            f = file_of(p["id"])
            lines = [f"{n}={rows[eid]['key']}" for eid, n in names(p, list(rows.values()))]
            if not lines:
                f.unlink(missing_ok=True)
                continue
            store.write(f, "# Written by flow from the board (project settings, keys for the project's own program). Changes here are overwritten.\n"
                        + "\n".join(lines) + "\n")
