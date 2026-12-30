"""The one gate for money he did not allow (decision 11), asked before flow starts a run and, for a paid API, again each time
its use is counted (apirun.py, the board's turns.py): a subscription near the line past which his account may be charged
(each tool's `line`), a paid-API run at the daily limit he set. Mechanical: the numbers are the tool's own, the last it wrote
down. No numbers that can be read: not refused; the rings say so (tools, usage).
What it cannot do (said in flow/overview.md): stop a subscription run that crosses the line halfway, stop the answer in
which a paid run reaches the limit, or know a quota nobody wrote down.

    python3 quota.py codex | claude | api:<id>     exit 0 = go; exit 1 = refused, the reason printed
"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ais  # noqa: E402
import ais_usage  # noqa: E402
import flowhome  # noqa: E402
import store  # noqa: E402
import tools  # noqa: E402
from language import SETTINGS  # noqa: E402
from msg import msg  # noqa: E402

LINE = 90  # percent used from which the board's rings are red; where a run is refused is each tool's own `line`


def goes_past():
    return store.load(SETTINGS, {}, lost_ok=True).get(flowhome.PAST) is True


def go_past(on):
    store.change(SETTINGS, lambda s: {**s, flowhome.PAST: on is True}, {}, lost_ok=True)


def refuse(vendor):
    """Why a run must not start, or a paid one not go on, as a sentence for him (msg: shown in his language); None to go.
    A paid-API entry (api:<id>) stops at the daily limit he set (decision 11: money only up to what he allowed).
    A subscription stops at its tool's `line`; Claude's not while he has switched that on (goes_past). An API key is never
    seen by what flow starts for a subscription (ais.ai_env, tools/claude.py)."""
    if vendor.startswith("api:"):
        eid = vendor[4:]
        e = next((r for r in ais.paid() if r["id"] == eid), None)
        if not e:
            return msg("没有叫 {id} 的 API 密钥了：在看板设置 → AI 账号里看一下，或在项目设置里换一个 AI。", id=eid)
        if not ais.metered(ais.entries().get(vendor)):
            return None  # paid by the month: it stops by itself when used up, and never costs more
        cap = int(e.get("daily_tokens") or 0)
        if cap <= 0:
            return {**msg("{name} 还没设每天上限，为了不乱花钱没有开始：在看板设置 → AI 账号里点「改上限」设一个。", name=ais.entry_name(e)), "fix": {"cap": eid}}
        used = ais_usage.used_today(eid)
        if used >= cap and ais.on_plan_card(e):
            return {**msg("{name} 今天用了 {used} 字，到了每天上限（{cap}），所以停在这里。已经写出来的都留着，明天可以接着说。这把密钥要是包月套餐的，在看板设置 → AI 账号里点开它，打开「这是包月的」，就没有上限了；是按量付费的，在那里点「改上限」。",
                          name=ais.entry_name(e), used=used, cap=cap), "fix": {"cap": eid}}
        if used >= cap:
            return {**msg("{name} 今天用了 {used} 字，到了你设的每天上限（{cap}），所以停在这里。已经写出来的都留着，明天可以接着说；想现在接着：在看板设置 → AI 账号里点「改上限」调高，或在项目设置里换一个 AI。",
                          name=ais.entry_name(e), used=used, cap=cap), "fix": {"cap": eid}}  # the page offers the edit right there
        return None
    entry = ais.entries().get(vendor)
    if not entry:
        return msg("没有叫 {ai} 的 AI：在项目设置里换一个。", ai=vendor)
    return None if vendor == "claude" and goes_past() else tools.of(entry).refuse()


def usage(only=None):
    """Every AI's quota as the board's rings show it: [{ai, name, five_hour, seven_day (or limit: one whose window is not known), at, note}]; used in percent.
    What can't be read says so in note (a msg, shown in his language). only: the names of the tools to ask, nothing else (some are a program to start)."""
    now = time.time()
    rows = []
    entries = {e["runs_with"]: (ai, e) for ai, e in ais.entries().items() if not e.get("paid")}
    for name, tool in tools.ALL.items():
        if name in entries and (only is None or name in only):
            (ai, e), said = entries[name], tool.usage()
            if said:  # one that cannot say has no ring
                rows.append({"ai": ai, "name": e["name"], "stops": tool.line, **said})
    if only is not None:
        return rows
    by_use = {e["id"] for e in ais.metered_keys()}
    for e in ais.paid():
        if e["id"] not in by_use:
            rows.append({"ai": "api:" + e["id"], "name": ais.entry_name(e), "at": now, "note": msg("这家没有给程序读额度的办法，到它的网站上看。")})
            continue
        cap, used = int(e.get("daily_tokens") or 0), ais_usage.used_today(e["id"])
        rows.append({"ai": "api:" + e["id"], "name": ais.entry_name(e),
                     "today": {"used": round(100 * used / cap, 1) if cap else None, "tokens": used, "cap": cap},
                     "at": now, "note": None if cap else msg("还没设每天上限：设了才会开始。")})
    return rows


if __name__ == "__main__":
    why = refuse(sys.argv[1] if len(sys.argv) > 1 else "")
    if why:
        print(why["text"])
        sys.exit(1)
