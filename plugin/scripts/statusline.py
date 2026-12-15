"""Claude Code's status line for flow: Claude gives the subscription's 5-hour and weekly use only to the status line
(code.claude.com/docs/en/statusline: rate_limits.five_hour / seven_day, used_percentage, resets_at), so this keeps the
last numbers in ~/.flow3/usage/claude.json for the board's quota rings, and prints a short line under his chat.
Installed by install.py only when he has no status line of his own; removed on uninstall."""
import json
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from flowhome import HOME  # noqa: E402


def main():
    try:
        data = json.loads(sys.stdin.read() or "{}")
    except ValueError:
        data = {}
    rl = data.get("rate_limits") or {}
    out = {"at": time.time()}
    for k in ("five_hour", "seven_day"):
        w = rl.get(k) or {}
        if isinstance(w.get("used_percentage"), (int, float)):
            out[k] = {"used": float(w["used_percentage"]), "resets_at": w.get("resets_at")}
    if len(out) > 1:
        f = HOME / "usage" / "claude.json"
        f.parent.mkdir(parents=True, exist_ok=True)
        tmp = f.with_name("claude.json.tmp")
        tmp.write_text(json.dumps(out))
        os.replace(tmp, f)
    parts = [f"{name} {out[k]['used']:.0f}%" for k, name in (("five_hour", "5h"), ("seven_day", "7d")) if k in out]
    model = (data.get("model") or {}).get("display_name") or ""
    print(" · ".join([x for x in [model] + parts if x]))


if __name__ == "__main__":
    main()
