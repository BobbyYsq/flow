"""His paid-API keys file (~/.flow3/apikeys.json, only he can read it), changed one way: under one lock, so two
saves at once never undo each other (his limit is money). Every change of it also writes the projects' own key files again
(projectkeys.py). Module ai-keys."""
import re
import secrets

import ais  # scripts folder, beside it
import ais_models
import projectkeys
import projectlist
import store
from msg import msg


NEW_CAP, CAPS = 1_000_000, (1, 10**10)  # his daily limit (tokens): what a new key gets until he says, and what he may type. The page is told NEW_CAP (boarddata), never writes it itself


def cap_of(typed):
    """A daily limit he typed: (the number, None) or (None, why not, for him). The one rule, for a new key and for a
    limit changed on its own."""
    try:
        n = int(typed)
    except (TypeError, ValueError):
        return None, msg("每天上限要写数字")
    return (n, None) if CAPS[0] <= n <= CAPS[1] else (None, msg("每天上限要大于 0"))


def merged(rows, e):
    """This entry as it would be saved beside these rows; an empty key keeps the one already saved, but only when the entry still goes to
    the same place (a key belongs to the site it was saved for). daily_tokens None (he did not type one): a saved entry
    keeps its own limit, a new one gets NEW_CAP. A new key on a card where nobody can tell (ais.unsure) counts as paid by use
    until he says otherwise (set_monthly). None when it would have no key."""
    old = next((r for r in rows if r["id"] == e["id"]), {})
    if not e.get("key") and (not old.get("key") or destination(old) != destination({**old, **e})):
        return None
    new = {**old, **{k: v for k, v in e.items() if (v not in (None, "") or k != "key") and not (k == "daily_tokens" and v is None)}}
    new.setdefault("daily_tokens", NEW_CAP)
    if ais.unsure(new.get("vendor") or "") and new["key"] != old.get("key"):
        new["monthly"] = False
    return new


def save_entry(e, tried=False, had=False):
    """Add or replace one entry by id (merged, with what is saved now). tried: it was tried just before, so what the trial
    found stays. had: only while he still has it. Returns the saved entry, or None (nothing saved)."""
    def change(rows):
        new = merged(rows, e) if not had or any(r["id"] == e["id"] for r in rows) else None
        return ([r for r in rows if r["id"] != e["id"]] + [new], new) if new else (None, None)
    e = change_keys(change)
    if e is None:
        return None
    if not tried:
        ais_models.forget("api:" + e["id"])
    return e


def destination(e):
    """Where an entry's key is sent: vendor, format and the address actually used (its own, else its vendor's)."""
    return (e.get("vendor") or "", e.get("format") or "", ais.address(e))


def change_keys(change):
    """The one way the keys file is changed: read, change, write under one lock, so two saves at once (a limit lowered
    while another entry is saved) never undo each other (his limit is money). change(rows) -> (new rows, result), or
    (None, result) to write nothing. Returns the result."""
    out = []

    def put(d):
        rows, said = change(ais.paid_of(d))
        out[:] = [said, rows is not None]
        # a vendor's address is the table's (ais.PRESETS): an entry keeps only one he typed himself, so a vendor that moves is changed in one place
        return None if rows is None else {**d, "entries": [{**r, "url": ""} if r.get("url") and r["url"] == ais.PRESETS.get(r.get("vendor") or "", {}).get("url") else r for r in rows]}
    store.change(ais.KEYS, put, {})
    if out[1]:
        projectkeys.write()
    return out[0]


def delete_entry(eid):
    """A key gone, with everything that named it: the projects' roles and switches (projectlist.without_key), and the list of
    AIs that answered him (a role he has not chosen goes to those), so a key added later under the same name is never used
    without his yes (money)."""
    projectlist.without_key(eid)
    ais.answered("api:" + eid, False)
    change_keys(lambda rows: ([r for r in rows if r["id"] != eid], None))
    ais_models.forget("api:" + eid)


def _set(eid, new):
    """One entry changed on its own (no key pasted again, nothing else touched); new(entry) -> what changes in it. The saved
    entry, or None when there is no such entry."""
    def change(rows):
        if not any(r["id"] == eid for r in rows):
            return None, None
        rows = [{**r, **new(r)} if r["id"] == eid else r for r in rows]
        return rows, next(r for r in rows if r["id"] == eid)
    return change_keys(change)


def set_cap(eid, tokens):
    """His daily limit for one entry."""
    return _set(eid, lambda r: {"daily_tokens": int(tokens)})


def set_monthly(eid, yes):
    """He says whether this key is his monthly plan's (no daily limit) or paid by use, where only he can know (ais.unsure)."""
    return _set(eid, lambda r: {"monthly": yes, "daily_tokens": r.get("daily_tokens") or NEW_CAP} if ais.unsure(r.get("vendor") or "") else {})


def entry_id(vendor, name):
    """Which entry a save from the board is: the saved one of the same vendor and name (a listed vendor's own sheet has
    no name: its entry), never guessed from an id made of the name; else the vendor's own id, or a new label (nothing
    names a deleted entry any more: delete_entry)."""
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


NO_KEY = msg("要贴上密钥（换了地址也要重新贴）")  # a new entry or a new address: a key saved for another site is never carried over


def read_page(body):
    """What he filled in on the board, not saved: (the entry, None) or (None, why not, for him). Only a limit he typed is sent:
    left as shown, a saved entry keeps its own, a new one gets NEW_CAP."""
    vendor, pre = str(body.get("vendor") or "other"), ais.PRESETS.get(str(body.get("vendor") or "other"))
    fmt, name = str(body.get("format") or (pre or {}).get("format") or ""), str(body.get("name") or "").strip()
    if vendor == "other" and not name:  # his name is how he and the board tell his own entries apart
        return None, msg("要写一个名字")
    if len(name) > 200:
        return None, msg("名字太长了，200 个字以内")
    if not pre or fmt not in ais.FORMATS:
        return None, msg("这一家或这种格式不认识")
    cap, why = cap_of(body["daily_tokens"]) if "daily_tokens" in body else (None, None)
    if why:
        return None, why
    return {"id": entry_id(vendor, name), "vendor": vendor, "format": fmt, "name": name,  # a vendor's own name is shown from the table, in his language
                    "url": str(body.get("url") or "")[:200], "model": str(body.get("model") or "")[:80],
                    "key": str(body.get("key") or "").strip(), "daily_tokens": cap}, None


def from_page(body):
    """The same, saved."""
    e, why = read_page(body)
    e = None if why else save_entry(e)
    return (e, None) if e else (None, why or NO_KEY)
