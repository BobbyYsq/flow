"""Before flow starts a run: refuse it when it would spend money he did not allow (decision 11): a Codex run
near Codex's own quota line (past it Codex spends his credits), a paid-API run past the daily limit he set. Mechanical: the numbers are
the tool's own (tools/codex.py: the last ones Codex wrote into its session files). No numbers in the last week, or none it can read → not refused; the rings say so (tools/codex.py, usage).
What it cannot do (said in flow/overview.md): stop a run that crosses the line halfway (the line is 90% so one run
rarely gets there; a check used 5–7% of the 5-hour window on 2026-12-11), or know the line before Codex ever ran here.
Only his OpenAI account can forbid credits outright.

    python3 quota.py codex | api:<id>     exit 0 = go; exit 1 = refused, the reason printed
"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ais  # noqa: E402
import ais_usage  # noqa: E402
import tools  # noqa: E402
from msg import msg  # noqa: E402

LINE = 90  # percent of a window used; above it the next run could cross into credits


def refuse(vendor):
    """Why a run must not start, as a sentence for him (msg: shown in his language); None to go.
    A paid-API entry (api:<id>) stops at the daily limit he set (decision 11: money only up to what he allowed).
    Codex signed in with his account charges his credits past its quota, so it stops near its line.
    Claude and Antigravity signed in with his account stop at their limit instead of charging (unless he turned on
    paid overage in that account: his account setting, said in flow/overview.md); their paid way is an API key, which
    what flow starts for a subscription never sees (ais.ai_env, tools/claude.py)."""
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
        if used >= cap:
            return {**msg("{name} 今天已用 {used} 字（上限 {cap}），没有开始。明天恢复；或在看板设置 → AI 账号里点「改上限」调高，或在项目设置里换一个 AI。",
                          name=ais.entry_name(e), used=used, cap=cap), "fix": {"cap": eid}}  # the page offers the edit right there
        return None
    entry = ais.entries().get(vendor)
    if not entry:
        return msg("没有叫 {ai} 的 AI：在项目设置里换一个。", ai=vendor)
    tool = tools.of(entry)
    return tool.refuse(LINE) if tool.past_quota == "charges" else None


def usage():
    """Every AI's quota as the board's rings show it: [{ai, name, five_hour, seven_day (or limit: one whose window is not known), at, note}]; used in percent.
    What can't be read says so in note (a msg, shown in his language)."""
    now = time.time()
    rows = []
    entries = {e["runs_with"]: (ai, e) for ai, e in ais.entries().items() if not e.get("paid")}
    for name, tool in tools.ALL.items():
        if name in entries:
            (ai, e), said = entries[name], tool.usage()
            if said:  # one that cannot say has no ring
                rows.append({"ai": ai, "name": e["name"], **said})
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
