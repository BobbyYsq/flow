"""His paid-API keys file (~/.flow3/apikeys.json, only he can read it), changed one way: under one lock, so two
saves at once never undo each other (his limit is money); and each project's key file (~/.flow3/keys/<project id>.env),
written from it: the keys he switched on for the project, read by the project's own program whenever it runs, never
handed to an AI. Part of module ai-usage."""
import os
import re
import secrets

import ais  # scripts folder, beside it
import ais_models
import flowhome
from msg import msg

KEYS_DIR = flowhome.HOME / "keys"  # outside every project folder: never committed, never read by an AI program as its own login


def save_entry(e):
    """Add or replace one entry by id; an empty key keeps the one already saved, but only when the entry still goes to
    the same place (a key belongs to the site it was saved for). daily_tokens None (he did not type one): a saved entry
    keeps its own limit, a new one gets 1,000,000; a number he typed is taken as he typed it. Returns the saved entry,
    or None (nothing saved) when it would have no key."""
    def change(rows):
        old = next((r for r in rows if r["id"] == e["id"]), {})
        if not e.get("key") and (not old.get("key") or destination(old) != destination({**old, **e})):
            return None, None
        new = {**old, **{k: v for k, v in e.items() if (v not in (None, "") or k != "key") and not (k == "daily_tokens" and v is None)}}
        new.setdefault("daily_tokens", 1_000_000)
        return [r for r in rows if r["id"] != e["id"]] + [new], new
    e = change_keys(change)
    if e is None:
        return None
    ais_models.forget("api:" + e["id"])
    return e


def destination(e):
    """Where an entry's key is sent: vendor, format and the address actually used (its own, else its vendor's)."""
    return (e.get("vendor") or "", e.get("format") or "", ais.address(e))


def change_keys(change):
    """The one way the keys file is changed: read, change, write under one lock, so two saves at once (a limit lowered
    while another entry is saved) never undo each other (his limit is money). change(rows) -> (new rows, result), or
    (None, result) to write nothing. Returns the result."""
    ais.KEYS.parent.mkdir(parents=True, exist_ok=True)
    with ais.locked(ais.KEYS.with_name(ais.KEYS.name + ".lock")):
        rows, out = change(ais.paid())
        if rows is not None:
            ais.jsave_private(ais.KEYS, {"entries": rows})
            write_project_files()
    return out


def delete_entry(eid):
    change_keys(lambda rows: ([r for r in rows if r["id"] != eid], None))
    ais_models.forget("api:" + eid)


def set_cap(eid, tokens):
    """His daily limit for one entry, changed on its own (no key pasted again, nothing else touched). The saved entry,
    or None when there is no such entry."""
    def change(rows):
        if not any(r["id"] == eid for r in rows):
            return None, None
        rows = [{**r, "daily_tokens": int(tokens)} if r["id"] == eid else r for r in rows]
        return rows, next(r for r in rows if r["id"] == eid)
    return change_keys(change)


def entry_id(vendor, name):
    """Which entry a save from the board is: the saved one of the same vendor and name (a listed vendor's own sheet has
    no name: its entry), never guessed from an id made of the name; else a new label never used before, so a project
    still naming a deleted entry never gets this key."""
    rows = {e["id"]: e for e in ais.paid()}
    same = [i for i, e in rows.items() if e.get("vendor") == vendor
            and ((e.get("name") or "").strip() == name or vendor != "other" and not name and i == vendor)]
    if same:
        return same[0]
    base = re.sub(r"[^a-z0-9-]+", "-", (name or vendor).lower())[:20].strip("-")
    eid = vendor if vendor != "other" and vendor not in rows else ""
    while not eid or eid in rows:
        eid = (base + "-" if base else "") + secrets.token_hex(3)
    return eid


def from_page(body):
    """Save what he filled in on the board: (the entry, None) or (None, why not, for him). Only a limit he typed is sent:
    left as shown, a saved entry keeps its own, a new one gets 1,000,000."""
    vendor, pre = str(body.get("vendor") or "other"), ais.PRESETS.get(str(body.get("vendor") or "other"))
    fmt, name = str(body.get("format") or (pre or {}).get("format") or ""), str(body.get("name") or "").strip()
    if vendor == "other" and not name:  # his name is how he and the board tell his own entries apart
        return None, msg("要写一个名字")
    if len(name) > 200:
        return None, msg("名字太长了，200 个字以内")
    if not pre or fmt not in ais.FORMATS:
        return None, msg("这一家或这种格式不认识")
    try:
        cap = max(0, int(body["daily_tokens"])) if "daily_tokens" in body else None
    except (TypeError, ValueError):
        return None, msg("每天上限要写数字")
    e = save_entry({"id": entry_id(vendor, name), "vendor": vendor, "format": fmt, "name": name,  # a vendor's own name is shown from the table, in his language
                    "url": str(body.get("url") or pre["url"])[:200], "model": str(body.get("model") or "")[:80],
                    "key": str(body.get("key") or "").strip(), "daily_tokens": cap})
    return (e, None) if e else (None, msg("要贴上密钥（换了地址也要重新贴）"))  # a new entry or a new address: a key saved for another site is never carried over


def project_file(pid):
    """Where project pid's own program reads its keys."""
    return KEYS_DIR / f"{pid}.env"


def project_file_names(p, rows=None):
    """[(entry id, name)] of the keys switched on for project p: the name its program reads each by (ais.env_name, fixed
    for the entry; the board shows the same)."""
    by_id = {e["id"]: e for e in (ais.paid() if rows is None else rows)}
    return [(eid, ais.env_name(by_id[eid])) for eid in p.get("project_keys") or [] if by_id.get(eid, {}).get("key")]


def write_project_files():
    """Write every project's key file again from his keys and switches: NAME=key lines, readable only by him; a project
    with none switched on, or no longer on the board, has no file. Called whenever a key, a switch or the project list
    changes, and at install."""
    rows = {e["id"]: e for e in ais.paid()}
    KEYS_DIR.mkdir(parents=True, exist_ok=True)
    os.chmod(KEYS_DIR, 0o700)
    plist = flowhome.projects()
    for old in KEYS_DIR.glob("*.env"):
        if old.stem not in {p["id"] for p in plist}:
            old.unlink(missing_ok=True)
    for p in plist:
        f = project_file(p["id"])
        lines = [f"{n}={rows[eid]['key']}" for eid, n in project_file_names(p, list(rows.values()))]
        if not lines:
            f.unlink(missing_ok=True)
            continue
        tmp = f.with_name(f.name + ".tmp")
        fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as out:
            out.write("# Written by flow from the board (project settings, keys for the project's own program). Changes here are overwritten.\n"
                      + "\n".join(lines) + "\n")
        os.replace(tmp, f)
