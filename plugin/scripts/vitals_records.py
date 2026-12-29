"""What a project's chats add up to, day by day, kept for good (module vitals). The AI programs throw their own records away (Claude
Code after about 30 days), so what each record adds up to (tools/tally.py: numbers, never words) is written down here while it is
there, and stays when the record is gone. One file a project: ~/.flow3/vitals/<id>/records.json."""
import threading
from pathlib import Path

import flowhome
import store
import tools

ONE = threading.Lock()  # a first reading takes seconds: a second one of the same program waits for it instead of doing it too


def place(pid):
    return flowhome.VITALS / pid


def read(pid, root):
    """Every record of the project, those that grew read on from where the last reading stopped, and written down when anything is new:
    {tool:id: {tool, whose ("chat" | "helper"), way, pos, days, at}}. One that cannot be read now stays as it was. The file damaged:
    store.Broken, and nothing is written over it."""
    file, root = place(pid) / "records.json", str(Path(root).resolve())
    with ONE:
        had = store.load(file, {})
        kept = had.get("records") or {}
        moved = had.get("root") not in (None, root)  # its records were written anew for another folder: read from the start
        new = {}
        for tool in tools.ALL.values():
            for f, whose, rid in tool.tallied(root) or ():
                key = f"{tool.name}:{rid}"
                was = kept.get(key) or {}
                try:
                    same = was.get("way") == tool.TALLY and not moved
                    if same and f.stat().st_size == was.get("pos"):
                        continue
                    got = tool.tally(f, was if same else {})
                except OSError:
                    continue
                got = {"tool": tool.name, "whose": whose, "way": tool.TALLY, **got}
                if got != was:
                    new[key] = got
        if not new and not moved:
            return kept

        def put(d):
            return {"root": root, "records": {**(d.get("records") or {}), **new}}
        return store.change(file, put, {}, indent=None)["records"]


def by_day(records, whose=None):
    """{day: {key: number or {name: number}}} of all of them together; whose: only the chats, or only the helpers."""
    out = {}
    for r in records.values():
        if whose and r["whose"] != whose:
            continue
        for day, x in r["days"].items():
            to = out.setdefault(day, {})
            for k, v in x.items():
                if isinstance(v, dict):
                    of = to.setdefault(k, {})
                    for name, n in v.items():
                        of[name] = of.get(name, 0) + n
                else:
                    to[k] = max(to.get(k, 0), v) if k.endswith("_max") else round(to.get(k, 0) + v, 1)
    return dict(sorted(out.items()))
