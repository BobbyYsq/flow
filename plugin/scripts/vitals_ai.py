"""The vital signs told by the AIs' own records of their chats, by the quota they report, and by this computer (module vitals)."""
import os
import shutil
import time
import urllib.request

import ais_usage
import backup
import chatlength
import documents
import feedback
import flowfiles
import flowhome
import quota
import tools
import tools.base
import vitals_records
import vitals_samples
from vitals_book import RECENT, last_days, most

WEB = ("WebSearch", "WebFetch", "Extension")  # how the tools name a look at the web (Extension: Codex's search)
HELPERS = ("Agent", "Task")


def chats(book, records):
    """records: what vitals_records.read gives."""
    every, his = vitals_records.by_day(records), vitals_records.by_day(records, "chat")
    if not every:
        return

    def total(i, key, of=every):
        days = {d: x[key] for d, x in of.items() if key in x}
        book.put(i, round(sum(days.values())), days)
        return sum(days.values())

    def named(key, of=every, only=None):
        out = {}
        for x in of.values():
            for k, n in (x.get(key) or {}).items():
                if not only or k in only:
                    out[k] = out.get(k, 0) + n
        return out

    def per_day(i, key, only=None):
        days = {d: sum(n for k, n in x[key].items() if not only or k in only) for d, x in every.items() if key in x}
        book.put(i, sum(days.values()), days)

    def middle(i, key):
        """From how many there were of each size (tools/tally.py): right to about a fifth."""
        def of(sizes):
            left = sum(sizes.values()) / 2
            for k in sorted(sizes, key=int):
                left -= sizes[k]
                if left <= 0:
                    return 2 ** (int(k) / 2)
        sizes = named(key + "_size", his)
        if sizes:
            book.put(i, of(sizes), {d: of(x[key + "_size"]) for d, x in his.items() if x.get(key + "_size")})

    total("answers", "answers")
    total("turns", "turn_n", his)
    middle("turn_mid", "turn")
    longest = {d: x["turn_max"] for d, x in his.items() if "turn_max" in x}
    book.put("turn_max", max(longest.values(), default=None), longest)
    total("turn_sum", "turn_s", his)
    for i in ("wrote", "read", "read_again"):
        total(i, i)
    per_day("tools", "tools")
    book.put("tools_by", most(named("tools")) or None)
    errors = total("errors", "tool_errors")
    if book.now.get("tools"):
        book.put("error_share", errors / book.now["tools"], {d: x.get("tool_errors", 0) / sum(x["tools"].values()) for d, x in every.items() if x.get("tools")})
    per_day("skills", "skills")
    book.put("skills_by", most({k: n for k, n in named("skills").items() if k != "other"}, 30) or None)
    per_day("web", "tools", WEB)
    per_day("helpers", "tools", HELPERS)
    book.put("models", most(named("models")) or None)

    total("compactions", "compactions")
    if book.now.get("compactions"):
        book.put("compact_lost", sum(x.get("compacted_away", 0) for x in every.values()) / book.now["compactions"])
    near = [his[d] for d in last_days(RECENT) if d in his]
    squeezed = sum(x.get("compactions", 0) for x in near)
    book.put("compact_every", sum(x.get("turn_s", 0) for x in near) / squeezed if squeezed else None)
    mine = {k: r for k, r in records.items() if r["whose"] == "chat" and r["days"]}
    begun = {}
    for r in mine.values():
        d = min(r["days"])
        begun[d] = begun.get(d, 0) + 1
    book.put("chats", len(mine), begun)

    said = total("said", "said", his)
    talked = [x["said"] for x in near if x.get("said")]
    book.put("said_day", sum(talked) / len(talked) if talked else None, book.days.get("said"))
    book.put("said_long", sum(x.get("said_chars", 0) for x in his.values()) / said if said else None)
    ended = book.recent("t_done")
    book.put("said_task", sum(talked) / ended if ended else None)
    total("sent_files", "files", his)
    middle("wait_you", "he_waited")
    middle("wait_ai", "ai_waited")
    total("midway", "midway", his)


def newest(book, root):
    """The chat in use: how full it is, and since when."""
    found = [(f.stat().st_mtime, tool, rid) for tool in tools.ALL.values() for f, whose, rid in tool.tallied(root) or () if whose == "chat" and f.exists()]
    if found:
        _, tool, sid = max(found, key=lambda x: x[0])
        j = chatlength.judge(chatlength.measure(tool, sid))
        if j["known"]:
            book.put("full", j["share"])
            book.put("chat_age", j["days"])


def used(book, kept):
    """Quota, of the AIs whose own files say it: no program is asked. kept: what was noted before (vitals_samples.read)."""
    rows = quota.usage(only=[n for n, t in tools.ALL.items() if type(t).tallied is not tools.base.Tool.tallied])
    now, looked = time.time(), kept["rows"]
    for i, window in zip(vitals_samples.QUOTA, ("five_hour", "seven_day")):
        book.put(i, [[r["name"], 0 if (r[window].get("resets_at") or now) < now else r[window]["used"]] for r in rows if r.get(window)] or None)
    looked = [*looked, {"t": now, **{i: book.now[i] for i in vitals_samples.QUOTA if i in book.now}}]
    spent = vitals_samples.spent(looked)
    if spent and now - (kept["since"] or now) >= 86400:  # less than a day tells nothing of a day
        first, days = vitals_samples.day(kept["since"] or now), last_days(RECENT)
        week = [spent.get(d, 0) for d in days[-7:] if d >= first]
        book.put("q_day", sum(week) / len(week), spent)
        ended = sum(book.days.get("t_done", {}).get(d, 0) for d in days if d >= first)
        book.put("q_task", sum(spent.get(d, 0) for d in days) / ended if ended else None)
    if kept["rows"]:
        hits = vitals_samples.hits(looked, {r["name"]: r["stops"] for r in rows if r.get("stops")})
        book.put("q_line", sum(hits.values()), hits)
    paid = {}
    for r in kept["rows"]:
        paid.update(r.get(vitals_samples.PAID) or {})
    paid.update({d: sum(n for k, n in x.items() if k != "#turns") for d, x in ais_usage.usage_days().items()})
    today = ais_usage.today()
    book.put("paid_day", paid.get(today, 0), paid)
    if vitals_samples.day((kept["since"] or now) - (ais_usage.USAGE_DAYS - 1) * 86400) <= today[:8] + "01":  # watched since before the month began
        book.put("paid_month", sum(n for d, n in paid.items() if d[:7] == today[:7]))


def size(folder):
    """What a folder takes, links not followed."""
    n, stack = 0, [str(folder)]
    while stack:
        try:
            with os.scandir(stack.pop()) as here:
                for x in here:
                    if x.is_dir(follow_symlinks=False):
                        stack.append(x.path)
                    else:
                        n += x.stat(follow_symlinks=False).st_size
        except OSError:
            continue
    return n


def computer(book, root, up=None):
    """up: since when the board runs (seconds), None when it is not the board that asks."""
    b = backup.status(root)
    if b["where"]:
        book.put("b_last", b["t"] or None)
        book.put("b_behind", b["behind"] + b["held"])
    notes = feedback.notes()
    book.put("p_errors", sum(n["source"] == "board-error" for n in notes))
    book.put("p_stuck", sum(n["source"] == "wall" for n in notes))
    rules = flowhome.PLUGIN / documents.PLUGIN_DOCS[documents.RULES]
    book.put("rules_long", len(flowfiles.read(rules)) if rules.is_file() else None)
    book.put("p_size", size(root))
    book.put("p_flow", size(flowhome.HOME))
    book.put("p_free", shutil.disk_usage(root).free)
    if up:
        book.put("p_up", time.time() - up)
        began = time.time()
        try:
            here = urllib.request.build_opener(urllib.request.ProxyHandler({}))  # the address holds the board's token: never through a proxy
            with here.open(f"http://127.0.0.1:{flowhome.PORT}/api/home?token={flowhome.TOKEN.read_text().strip()}", timeout=30) as r:
                r.read()
            book.put("p_open", (time.time() - began) * 1000)
        except (OSError, ValueError):
            pass
