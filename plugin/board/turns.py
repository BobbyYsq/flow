"""A turn the board runs as its own process: every entry without `background` in ais.json (Codex, Antigravity, Copilot,
Grok) and every paid API key (run through Claude Code, Codex or Antigravity as its format says), each read by its
tool, scripts/tools: the board started the process, so the board owns its facts —
which process, how far its output was read, whether he asked it to stop. Only this module writes them (memory, plus
chats/<project>/turn.json so a restarted board reads on from the output file). A background chat is not a turn
here: its program keeps it and is asked about it each time (scripts/tools).
"""
import json
import os
import re
import shutil
import subprocess
import threading
import time

import flowfiles  # noqa: E402  (server.py put plugin/scripts on the path)
from chatlog import STOPPED, his_words, log_append, log_end  # noqa: E402
from msg import msg  # noqa: E402
import ais  # noqa: E402
import ais_usage  # noqa: E402
import projectlist  # noqa: E402
import quota  # noqa: E402
import store  # noqa: E402
import tools  # noqa: E402
from flowhome import chat_dir  # noqa: E402
from sessions import queue_change, queued, session, session_update  # noqa: E402

LOCK = threading.Lock()
LIVE = {}      # project id -> {"ai", "pid", "pos", "stop"}
INPUT = {}     # project id -> the open input of its turn (a stream_input AI): only in this board's memory; a board
               # restarted mid-turn has none, the cut input lets that turn finish (measured), and his words wait in the queue
CHILDREN = {}  # process id -> Popen, for processes this board started (start adds, tail removes)


def _save(pid, t):
    store.save(chat_dir(pid) / "turn.json", t)


def running(pid):
    with LOCK:
        return pid in LIVE


def no_program(cmd):
    """Said wherever a turn cannot start because its AI's program is not on this computer."""
    return msg("这台电脑上找不到 {cmd}。先装好它（见 flow 的技术手册），再发。", cmd=cmd[0])


def start(pid, root, ai, cmd, events, first=None, begun=lambda: None):
    """Start the process. Its output goes to a file in the chat folder, never to this server's pipes, so restarting
    the board (an update) never cuts a running AI off: a new board reads on from the file. first: his words for an AI
    that takes them on its input (stream_input): written there, and the input kept open for interject until the
    turn's result. begun: called once the process runs, before any of its output is read. None when it runs; else why it
    did not start (a msg; nothing was written, begun was not called). The caller made sure the project is free (module
    conversation, under its lock)."""
    exe = shutil.which(cmd[0])
    if not exe:
        return no_program(cmd)
    d, since = chat_dir(pid), time.time()
    sid = session(pid).get(ais.sid_key(ai)) or ""
    before = ais_usage.before(tools.reading(events), sid, since) if ai.startswith("api:") else 0
    try:
        d.mkdir(parents=True, exist_ok=True)  # a project's first words
        with open(d / "out.jsonl", "w") as out, open(d / "err.txt", "w") as err:
            proc = subprocess.Popen([exe, *cmd[1:]] if first is None else tools.reading(events).live([exe, *cmd[1:]]), cwd=root, stdout=out, stderr=err,
                                    stdin=subprocess.DEVNULL if first is None else subprocess.PIPE,
                                    start_new_session=True, env=ais.ai_env(ai))
            if first is not None:
                proc.stdin.write(tools.reading(events).input_line(first))
                proc.stdin.flush()
    except OSError as e:
        return msg("启动 {ai} 失败：{e}", ai=ai, e=e)
    CHILDREN[proc.pid] = proc
    t = {"ai": ai, "pid": proc.pid, "pos": 0, "stop": False, "events": events, "sid": sid, "before": before, "used": 0, "since": since, "began": tools.base.began(proc.pid)}
    with LOCK:
        LIVE[pid] = t
        if first is not None:
            INPUT[pid] = proc.stdin
        _save(pid, t)
    try:
        begun()
    except BaseException:  # never an AI at work that no page shows
        _over(pid, t)
        raise
    threading.Thread(target=tail, args=(pid,), daemon=True).start()


def _over(pid, t):
    """The turn is over: its process (still there when reading it broke down) ended, its place free."""
    close_input(pid)
    if alive(t["pid"]):
        tools.base.end_group(t["pid"])
    CHILDREN.pop(t["pid"], None)
    _settle(pid, t)  # before its place is free: the next turn writes in the same record
    with LOCK:
        LIVE.pop(pid, None)
        store.remove(chat_dir(pid) / "turn.json")


def takes_words(pid):
    """Whether the turn running now has its input open for his words (a stream_input AI started by this board)."""
    with LOCK:
        return pid in INPUT


def interject(pid, text):
    """His words into the turn running now (its input still open): True when written; False when there is none (not a
    stream_input AI, its turn over, or a board restarted since it began), so the caller queues them."""
    with LOCK:
        w = INPUT.get(pid)
        if w is None:
            return False
        try:
            w.write(tools.reading(LIVE[pid]["events"]).input_line(text))
            w.flush()
            return True
        except (OSError, ValueError):
            INPUT.pop(pid, None)
            return False


def close_input(pid):
    """The turn's result came (or it ended): no more words go in, so the program ends instead of waiting for more."""
    with LOCK:
        w = INPUT.pop(pid, None)
    if w is not None:
        try:
            w.close()
        except OSError:
            pass


def stop(pid, why=True):
    """He pressed stop, or his daily limit was reached (why: the sentence for him): recorded on the turn and its process
    group ended. False if no turn runs."""
    with LOCK:
        t = LIVE.get(pid)
        if t is None:
            return False
        t["stop"] = t["stop"] or why
        _save(pid, t)
        ospid = t["pid"]
    close_input(pid)  # what he says from now on waits, never goes into a turn on its way out
    if not ospid:
        return True
    threading.Thread(target=tools.base.end_group, args=(ospid,), daemon=True).start()  # its whole group; tail sees it end
    return True


def alive(ospid):
    if not ospid:  # it was of before the computer started again (resume_all)
        return False
    proc = CHILDREN.get(ospid)
    if proc is not None:
        return proc.poll() is None
    try:
        os.kill(ospid, 0)
        return True
    except OSError:
        return False


def explain(err, ai, code=None):
    """An error for him (a msg, shown in his language): the AI's own words, plus what to do when they say it is out of
    quota or not signed in. Nothing said at all: that it ended, and how."""
    text = ais.redact(err).strip()[-600:]  # a vendor may echo his key in an error
    entry = ais.entries().get(ai) or {}
    if not text:
        return msg("{ai} 意外结束（{code}）", ai=entry.get("name", ai), code=code) if code is not None else msg("出错了")
    own = tools.of(entry).explain(text) if entry else None
    if own:
        return own
    if re.search(r"usage limit|rate limit|quota|out of credits|额度|insufficient", text, re.I):  # not shown to him; out of quota or balance only: a busy or overloaded vendor is not (ais_models.BUSY answers another question)
        return msg("{err}\n\n额度或余额可能用完了：可以在项目设置里换另一个 AI 接着做。", err=text)
    if re.search(r"auth|not logged in|log ?in|sign ?in|unauthori[sz]ed|401|api key", text, re.I):
        if entry.get("paid"):
            return msg("{err}\n\n{name} 的密钥可能不对：在看板设置 → AI 账号里检查密钥。", err=text, name=entry.get("name", ai))
        return msg("{err}\n\n{name} 可能还没登录：在看板设置 → AI 账号里点它，登录，再回来发。",
                   err=text, name=entry.get("name", ai))
    return {"text": text}


def count(ai, tokens, turn=None):
    """What a paid-API run used (tokens), toward his daily limit; turn: one turn of his ended, having used this many in
    all (toward the average turn shown beside the limit)."""
    if ai.startswith("api:"):
        ais_usage.add_usage(ai[4:], tokens, turn_tokens=turn)


def apply(pid, ai, facts):
    """What a tool read from its turn's output (tools/base.py), into the chat: True when the turn is over. What it used is counted by tail."""
    ended = any("end" in f for f in facts)
    if ended:
        close_input(pid)  # words sent from now on wait for the next turn
    for f in facts:
        if "sid" in f:
            session_update(pid, **{ais.sid_key(ai): f["sid"]})
        elif "say" in f:
            log_append(pid, {"who": "ai", "text": f["say"]})
        elif "do" in f:
            log_append(pid, {"who": "tool", **f["do"]})
        elif "failed" in f:
            log_append(pid, {"who": "error", **explain(f["failed"], ai)})
        elif "unread" in f:  # it waits first in the queue, for a turn of its own
            text, files = his_words(f["unread"]) or (f["unread"], [])
            queue_change(pid, lambda q: [queued(text, files), *q])
            log_append(pid, {"who": "note", **msg("上面这句它这一轮没读到，先排着，下一轮交给它：「{t}」", t=text[:60])})
        elif "end" in f:
            if f["end"] is not None:
                count(ai, 0, turn=f["end"])
            log_end(pid)
    return ended


def tail(pid):
    """Read the turn's output file into the chat until its process ends; the turn ends here, whatever happens."""
    with LOCK:
        turn = dict(LIVE.get(pid) or {})
    if not turn:
        return
    d = chat_dir(pid)
    try:
        ended, looked, pos, buf, mem, tool = False, time.time(), turn.get("pos", 0), b"", turn.get("mem") or {}, tools.reading(turn["events"])
        turn = {"sid": "", "before": 0, "used": 0, "since": 0, "told": False, "said": turn.get("used", 0), **turn}  # a turn an older board began has not all of them
        while True:
            done = not alive(turn["pid"])
            with open(d / "out.jsonl", "rb") as f:
                f.seek(pos)
                chunk = f.read()
            pos += len(chunk)
            buf += chunk
            *lines, buf = buf.split(b"\n")
            for line in lines:
                try:
                    ev = json.loads(line)
                except ValueError:
                    continue
                facts = tool.read(ev, mem) if isinstance(ev, dict) else []
                for x in facts:
                    turn["sid"], turn["said"] = x.get("sid") or turn["sid"], turn["said"] + (x.get("used") or 0)
                    turn["told"] = turn["told"] or x.get("end") is not None
                ended = apply(pid, turn["ai"], facts) or ended
            more = 0
            if turn["ai"].startswith("api:") and (turn["said"] or time.time() - looked > ais_usage.LOOK):  # as it goes: his limit knows the turn's use before it ends
                look = time.time() - looked > ais_usage.LOOK
                looked = time.time() if look else looked
                more = ais_usage.to_count(tool, turn["sid"], turn["before"], turn["said"], turn["used"], turn["since"], look)
                count(turn["ai"], more)
                turn["used"] += more
            with LOCK:
                t = LIVE.get(pid)
                if t is not None and (more or t["pos"] != pos - len(buf)):
                    t.update({k: turn[k] for k in ("sid", "used", "said", "told")}, pos=pos - len(buf), mem=mem)  # together: a restarted board reads on and counts nothing twice
                    _save(pid, t)
            if done:
                break
            if more and not ended:  # his limit holds the turn at work too
                why = quota.refuse(turn["ai"])
                if why:
                    stop(pid, why)
            time.sleep(0.3)
        proc = CHILDREN.get(turn["pid"])
        code = proc.returncode if proc is not None else None
        if not ended:
            err = flowfiles.read(d / "err.txt").strip()
            with LOCK:
                stopped = (LIVE.get(pid) or {}).get("stop")
            if stopped:
                log_append(pid, dict(STOPPED) if stopped is True else {"who": "error", **stopped})
            log_end(pid, None if stopped else explain(err, turn["ai"], code))
    except Exception as e:  # whatever goes wrong reading it, the turn ends visibly, never silently (decision 30), and so does the AI: two would change one folder
        if alive(turn["pid"]):
            tools.base.end_group(turn["pid"])
        log_end(pid, msg("看板没读懂 {ai} 这一轮的输出：{e}", ai=turn.get("ai"), e=repr(e)[:500]))
    finally:
        _over(pid, turn)


def _settle(pid, turn):
    """What a turn on a paid key used that was not counted as it went (it did not say, or its helpers did it): counted from the
    program's own record, or he is told it could not be."""
    if not turn["ai"].startswith("api:"):
        return
    rest, lost = ais_usage.at_end(tools.reading(turn["events"]), turn.get("sid"), turn.get("before", 0), turn.get("used", 0), turn.get("since", 0), turn.get("told"))
    entry = ais.entries().get(turn["ai"])
    count(turn["ai"], rest)
    if lost and ais.metered(entry):
        log_append(pid, {"who": "error", **ais_usage.uncounted(entry["name"])})


def resume_all():
    """At board start: read on the turns that were running when the board last stopped. A turn file it cannot read
    (not as start() writes it) is dropped, never guessed at."""
    for pid in projectlist.ids():
        f = chat_dir(pid) / "turn.json"
        t = store.load(f, lost_ok=True)
        if not t:
            continue
        if not isinstance(t, dict) or not all(k in t for k in ("ai", "pid", "pos", "stop", "events")) or not tools.reading(t["events"]):
            store.remove(f)
            continue
        if t.get("since") and t["since"] < tools.base.booted() or t.get("began") and tools.base.began(t["pid"]) not in ("", t["began"]):  # its process ended while no board was here, or with the computer; the number may be anyone's now
            t["pid"] = 0
        with LOCK:
            LIVE[pid] = t
        threading.Thread(target=tail, args=(pid,), daemon=True).start()
