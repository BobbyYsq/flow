"""A read-only run of one of his paid-API entries, for the checker role (and a probe from the settings page):
python3 apirun.py <entry id> [--model <model> | -m <model>] [--effort <e> | -c model_reasoning_effort=<e>] <dir> <prompt>;
no model: the entry's own, else the vendor's default; no effort: the vendor's default.
python3 apirun.py --open <entry id> [model] [effort] <chat id>: that chat in his terminal (see open_chat).
Prints the answer. The key comes from his file and is never in the command text; his subscription logins are taken
out, so this spends only the API's money; refused before it starts when today's use reached the limit he set."""
import json
import os
import re
import subprocess
import time
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ais  # noqa: E402
import ais_usage  # noqa: E402
import ais_models  # noqa: E402
import quota  # noqa: E402
import tools  # noqa: E402
from msg import msg  # noqa: E402


def main(eid, root, prompt, chosen="", effort=""):
    why = quota.refuse("api:" + eid)
    if why:
        print(why["text"], file=sys.stderr)
        return 3
    e = next(r for r in ais.paid() if r["id"] == eid)  # quota.refuse already said so when the entry is gone
    env = ais.ai_env("api:" + eid)
    entry = ais.entries()["api:" + eid]
    tool = tools.of(entry)
    chosen, effort = ais_models.pick("api:" + eid, chosen, effort if effort in entry.get("efforts", []) else "")
    fill = {"{model}": ais.model_words(entry, chosen), "{effort}": ais.effort_words(entry, effort)}
    cmd = tool.ask_cmd(ais.address(e), fill["{model}"] + fill["{effort}"], prompt)
    r = subprocess.run(cmd, cwd=root, env=env, stdin=subprocess.DEVNULL, capture_output=True, text=True)
    text, used, mem = r.stdout, 0, {}
    for line in r.stdout.splitlines():
        try:
            ev = json.loads(line)
        except ValueError:
            continue
        if not isinstance(ev, dict):
            continue
        for f in tool.read(ev, mem):
            text, used = f.get("say") or f.get("failed") or text, used + f.get("used", 0)
    ais_usage.add_usage(eid, used)
    print(ais.redact(text).strip())  # a vendor may echo his key in an error
    if r.returncode:
        print(ais.redact(r.stderr)[-1500:], file=sys.stderr)
    return r.returncode


def open_chat(eid, sid, chosen="", effort=""):
    """Open the board's chat of a paid entry in his terminal (he typed the command the chat's details gave him): the
    format's own program, interactive, with the paid environment (the key is never in the command). Refused before it
    starts past his daily limit, like every paid run. While it is open, what it used is read from the chat's own record
    every few seconds and counted toward the limit (the board sees it as it goes); past the limit it is closed and he is
    told why, so a chat open in a terminal cannot run on past his limit (only the answer under way can, as on the board)."""
    why = quota.refuse("api:" + eid)
    if why:
        print(why["text"], file=sys.stderr)
        return 3
    e = next(r for r in ais.paid() if r["id"] == eid)  # quota.refuse already said so when the entry is gone
    env = ais.ai_env("api:" + eid)
    if not re.fullmatch(r"[0-9a-f-]{8,64}", sid):
        print(msg("对话编号不对：{sid}（从对话详情里复制完整的命令再试）", sid=sid[:80])["text"], file=sys.stderr)
        return 2
    entry = ais.entries()["api:" + eid]
    tool = tools.of(entry)
    chosen, effort = ais_models.pick("api:" + eid, chosen, effort if effort in entry.get("efforts", []) else "")
    fill = {"{model}": ais.model_words(entry, chosen), "{effort}": ais.effort_words(entry, effort)}
    if tool.no_open:
        print(tool.no_open["text"], file=sys.stderr)
        return 2
    cmd = tool.open_cmd(ais.address(e), fill["{model}"] + fill["{effort}"], sid)
    since = time.time()
    counted = tool.spent(sid, since)
    child = subprocess.Popen(cmd, env=env)
    over = None
    while True:
        try:
            code = child.wait(timeout=5)
        except subprocess.TimeoutExpired:
            code = None
        now = tool.spent(sid, since)
        ais_usage.add_usage(eid, max(0, now - counted))
        counted = max(counted, now)
        if code is not None:
            break
        over = over or quota.refuse("api:" + eid)
        if over:
            child.terminate()
            try:
                child.wait(timeout=5)
            except subprocess.TimeoutExpired:
                child.kill()
    if over:
        print("\n" + msg("今天用到了你设的每天上限，终端里的这个对话已经关掉（内容都在）。明天恢复；或在看板设置 → API 密钥里点「改上限」调高。")["text"], file=sys.stderr)
        return 3
    return code


def options(args):
    """<entry id> [model words] [effort words] <dir> <prompt>, as ais_models.readonly fills them from the entry's model_arg and
    effort_arg (--model M or -m M; --effort E or -c model_reasoning_effort=E): (eid, dir, prompt, model, effort), or None."""
    if len(args) < 3:
        return None
    eid, rest, model, effort = args[0], args[1:-2], "", ""
    while rest:
        k = rest.pop(0)
        v = rest.pop(0) if rest else ""
        if k in ("--model", "-m"):
            model = v
        elif k == "--effort":
            effort = v
        elif k == "-c" and v.startswith("model_reasoning_effort="):
            effort = v.split("=", 1)[1]
        else:
            return None
    if (model and not ais.MODEL_NAME.fullmatch(model)) or (effort and not re.fullmatch(r"[a-z]+", effort)):
        return None
    return eid, args[-2], args[-1], model, effort


if __name__ == "__main__":
    if sys.argv[1:2] == ["--open"]:  # --open <entry id> [model words] [effort words] <chat id>
        o = options(sys.argv[2:] + ["-"])
        sys.exit(open_chat(o[0], o[1], o[3], o[4]) if o else 2)
    o = options(sys.argv[1:])
    if not o:
        print(__doc__, file=sys.stderr)
        sys.exit(2)
    sys.exit(main(*o))
