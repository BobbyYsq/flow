"""A read-only run of one of his paid-API entries, for the checker role (and a probe from the settings page):
python3 apirun.py <entry id> [model words] [effort words] <dir> <prompt>, the words as the entry's program takes them
(its model_arg and effort_arg: --model <model>, --effort <e>, …); no model: the entry's own, else the vendor's default; no effort: the vendor's default.
python3 apirun.py --open <entry id> [model] [effort] <chat id>: that chat in his terminal (see open_chat).
Prints the answer. The key comes from his file and is never in the command text; his subscription logins are taken
out, so this spends only the API's money; refused before it starts, and stopped as it goes, when today's use reached the
limit he set. What it uses is counted at every step, as its output says it or as the program's own record does."""
import json
import os
import re
import subprocess
import sys
import tempfile
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ending  # noqa: E402
import ais  # noqa: E402
import ais_usage  # noqa: E402
import ais_models  # noqa: E402
import quota  # noqa: E402
import tools  # noqa: E402
from msg import msg  # noqa: E402


def _end(child):
    """The paid program ended, and nothing that comes now stops the counting after it."""
    ending.undisturbed()
    if child.poll() is None:
        child.terminate()
        try:
            child.wait(timeout=5)
        except subprocess.TimeoutExpired:
            child.kill()
            child.wait()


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
    cmd = tool.ask_cmd(ais.address(e), [*tool.READ_ONLY, *fill["{model}"], *fill["{effort}"]], prompt)
    raw, text, sid, used, said, told, ended, over, mem, since, looked = [], "", "", 0, 0, False, False, None, {}, time.time(), 0
    ending.by_own_steps(143)  # what was used is counted
    with tempfile.TemporaryFile("w+", encoding="utf-8", errors="replace") as notes:
        child = subprocess.Popen(cmd, cwd=root, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=notes, encoding="utf-8", errors="replace")
        try:
            for line in child.stdout:
                raw.append(line)
                try:
                    ev = json.loads(line)
                except ValueError:
                    continue
                facts = tool.read(ev, mem) if isinstance(ev, dict) else []
                told = told or ais_usage.answered(facts)
                for f in facts:
                    text, sid = f.get("say") or f.get("failed") or text, f.get("sid") or sid
                    said += f.get("used") or 0
                    ended = ended or f.get("end") is not None
                look = time.time() - looked > ais_usage.LOOK
                looked = time.time() if look else looked
                more = ais_usage.to_count(tool, sid, 0, said, used, since, look)
                if more:
                    used += more
                    ais_usage.add_usage(eid, more)
                    over = None if ended else quota.refuse("api:" + eid)
                    if over:
                        break  # ended below at once: it spends as long as it lives
            else:
                child.wait()
        finally:
            _end(child)
            rest, lost = ais_usage.at_end(tool, sid, 0, used, since, told)
            ais_usage.add_usage(eid, rest)
            lost = lost and ais.metered(entry)
            if lost:
                print(ais_usage.uncounted(entry["name"])["text"], file=sys.stderr, flush=True)
        notes.seek(0)
        errors = notes.read()
    if lost:
        return 4
    print(ais.redact(text or ("" if over else "".join(raw))).strip())  # a vendor may echo his key in an error
    if over:
        print(over["text"], file=sys.stderr)
        return 3
    if child.returncode:
        print(ais.redact(errors)[-1500:], file=sys.stderr)
    return child.returncode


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
    counted, over, lost = 0, None, None
    try:
        held = {sid: tool.spent(sid, since)}  # each chat this program was in, and what it held before: he can begin another there (/clear, /new)
    except NotImplementedError:
        held = {sid: None}
    if held[sid] is None:  # its record cannot be read: he could spend past his limit unseen
        print(ais_usage.uncounted(entry["name"])["text"], file=sys.stderr)
        return 4
    ending.by_own_steps(143)  # what was used is counted
    child = subprocess.Popen(cmd, env=env)

    def count():
        nonlocal counted, lost
        try:
            for s in tool.opened(child.pid, os.getcwd(), since) - set(held):
                held[s] = 0 if (tool.began(s) or since) >= since - 1 else tool.spent(s, since) or 0
            each = {s: tool.spent(s, since) for s in held}
            if each[sid] is None:
                raise NotImplementedError
            now = sum(max(0, (each[s] or 0) - was) for s, was in held.items())  # one just begun has no record until its first word
        except NotImplementedError:
            lost = ais_usage.uncounted(entry["name"])
            return
        ais_usage.add_usage(eid, max(0, now - counted))
        counted = max(counted, now)

    try:
        while child.poll() is None and not over and not lost:
            try:
                child.wait(timeout=5)
            except subprocess.TimeoutExpired:
                count()
                over = quota.refuse("api:" + eid)
    finally:
        _end(child)
        count()
    if lost:
        print("\n" + lost["text"], file=sys.stderr)
        return 4
    if over:
        print("\n" + msg("今天用到了你设的每天上限，终端里的这个对话已经关掉（内容都在）。明天恢复；或在看板设置 → AI 账号里点「改上限」调高。")["text"], file=sys.stderr)
        return 3
    return child.returncode


def options(args):
    """<entry id> [model words] [effort words] <dir> <prompt>, as ais_models.readonly fills them from the entry's own
    model_arg and effort_arg, read back here by those same words, so no vendor's option is written in this file:
    (eid, dir, prompt, model, effort), or None."""
    if len(args) < 3:
        return None
    eid, rest = args[0], args[1:-2]
    entry, got = ais.entries().get("api:" + eid, {}), {"model": "", "effort": ""}
    while rest:
        for k, form in (("model", entry.get("model_arg", [])), ("effort", entry.get("effort_arg", []))):
            m = re.fullmatch(re.escape("\n".join(form)).replace(re.escape("{%s}" % k), "(.*)"), "\n".join(rest[:len(form)])) if form and len(rest) >= len(form) else None
            if m:
                got[k], rest = m.group(1), rest[len(form):]
                break
        else:
            return None
    if (got["model"] and not ais.MODEL_NAME.fullmatch(got["model"])) or (got["effort"] and not re.fullmatch(r"[a-z]+", got["effort"])):
        return None
    return eid, args[-2], args[-1], got["model"], got["effort"]


if __name__ == "__main__":
    if sys.argv[1:2] == ["--open"]:  # --open <entry id> [model words] [effort words] <chat id>
        o = options(sys.argv[2:] + ["-"])
        sys.exit(open_chat(o[0], o[1], o[3], o[4]) if o else 2)
    o = options(sys.argv[1:])
    if not o:
        print(__doc__, file=sys.stderr)
        sys.exit(2)
    sys.exit(main(*o))
