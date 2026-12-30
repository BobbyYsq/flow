"""Claude Code's status line for flow: Claude gives the subscription's 5-hour and weekly use only to the status line
(code.claude.com/docs/en/statusline: rate_limits.five_hour / seven_day, used_percentage, resets_at), so this keeps the
last numbers (flowhome.CLAUDE_QUOTA) for the board's quota rings, and prints a short line under his chat.
Installed by install.py only when he has no status line of his own; removed on uninstall."""
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import store  # noqa: E402
from flowhome import CLAUDE_QUOTA  # noqa: E402


def newest(kept, said, sid, spent):
    """What is known of the quota after a chat said these windows. Every open chat says the numbers of its own last answer
    again and again, also hours later: only one that had an answer since it last spoke (spent, its time with the AI, went on)
    surely has news. Of any other a window counts when it is a later one, or the same one further used. One not said stays."""
    heard = kept.get("heard") or {}
    news = isinstance(spent, (int, float)) and sid in heard and spent > heard[sid]
    out = {**kept, "at": time.time()}
    for k, w in said.items():
        far = lambda x: (x.get("resets_at") or 0, x["used"])  # noqa: E731
        if news or not kept.get(k) or far(w) >= far(kept[k]):
            out[k] = w
    if sid and isinstance(spent, (int, float)):
        out["heard"] = dict([*((s, n) for s, n in heard.items() if s != sid), (sid, spent)][-50:])
    return out


def main():
    try:
        data = json.loads(sys.stdin.read() or "{}")
    except ValueError:
        data = {}
    rl = data.get("rate_limits") or {}
    out = {k: {"used": float(w["used_percentage"]), "resets_at": w.get("resets_at")} for k in ("five_hour", "seven_day")
           if isinstance((w := rl.get(k) or {}).get("used_percentage"), (int, float))}
    if out:
        store.change(CLAUDE_QUOTA, lambda kept: newest(kept, out, data.get("session_id"), (data.get("cost") or {}).get("total_api_duration_ms")), {}, lost_ok=True)
    parts = [f"{name} {out[k]['used']:.0f}%" for k, name in (("five_hour", "5h"), ("seven_day", "7d")) if k in out]
    model = (data.get("model") or {}).get("display_name") or ""
    print(" · ".join([x for x in [model] + parts if x]))


if __name__ == "__main__":
    main()
