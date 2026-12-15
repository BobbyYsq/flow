"""A turn the board runs as its own process (Codex, Antigravity, and every paid API key: those run through Claude Code,
Codex or Antigravity as their format says, each read by its
tool, scripts/tools): the board started the process, so the board owns its facts —
which process, how far its output was read, whether he asked it to stop. Only this module writes them (memory, plus
chats/<project>/turn.json so a restarted board reads on from the output file). A background chat is not a turn
here: its program keeps it and is asked about it each time (scripts/tools).
"""
import json
import os
import re
import shutil
import signal
import subprocess
import threading
import time

import flowfiles  # noqa: E402  (server.py put plugin/scripts on the path)
from chatlog import STOPPED, log_append  # noqa: E402
from msg import msg  # noqa: E402
import ais  # noqa: E402
import ais_usage  # noqa: E402
import tools  # noqa: E402
from home import ai_env, chat_dir, jload, jsave, projects, session_update  # noqa: E402

LOCK = threading.Lock()
LIVE = {}      # project id -> {"ai", "pid", "pos", "stop"}
INPUT = {}     # project id -> the open input of its turn (a stream_input AI): only in this board's memory; a board
               # restarted mid-turn has none, the cut input lets that turn finish (measured), and his words wait in the queue
CHILDREN = {}  # process id -> Popen, for processes this board started (start adds, tail removes)


def _save(pid, t):
    jsave(chat_dir(pid) / "turn.json", t)


def running(pid):
    with LOCK:
        return pid in LIVE


def start(pid, root, ai, cmd, events, first=None):
    """Start the process. Its output goes to a file in the chat folder, never to this server's pipes, so restarting
    the board (an update) never cuts a running AI off: a new board reads on from the file. first: his words for an AI
    that takes them on its input (stream_input): written there, and the input kept open for interject until the
    turn's result. The caller made sure the project is free (module conversation, under its lock)."""
    exe = shutil.which(cmd[0])
    if not exe:
        log_append(pid, {"who": "error", **msg("这台电脑上找不到 {cmd}。", cmd=cmd[0])})
        log_append(pid, {"who": "end"})
        return
    d = chat_dir(pid)
    try:
        with open(d / "out.jsonl", "w") as out, open(d / "err.txt", "w") as err:
            proc = subprocess.Popen([exe] + cmd[1:], cwd=root, stdout=out, stderr=err,
                                    stdin=subprocess.DEVNULL if first is None else subprocess.PIPE,
                                    start_new_session=True, env=ai_env(pid, ai))
            if first is not None:
                proc.stdin.write(tools.reading(events).input_line(first))
                proc.stdin.flush()
    except OSError as e:
        log_append(pid, {"who": "error", **msg("启动 {ai} 失败：{e}", ai=ai, e=e)})
        log_append(pid, {"who": "end"})
        return
    CHILDREN[proc.pid] = proc
    t = {"ai": ai, "pid": proc.pid, "pos": 0, "stop": False, "events": events}
    with LOCK:
        LIVE[pid] = t
        if first is not None:
            INPUT[pid] = proc.stdin
        _save(pid, t)
    threading.Thread(target=tail, args=(pid,), daemon=True).start()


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


def stop(pid):
    """He pressed stop: recorded on the turn and its process group ended. False if no turn runs."""
    with LOCK:
        t = LIVE.get(pid)
        if t is None:
            return False
        t["stop"] = True
        _save(pid, t)
        ospid = t["pid"]
    try:
        os.killpg(ospid, signal.SIGTERM)  # its whole group; Windows has no groups (AttributeError) and stops the one
    except (OSError, AttributeError):
        try:
            os.kill(ospid, signal.SIGTERM)
        except OSError:
            pass
    return True


def alive(ospid):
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
            return msg("{err}\n\n{name} 的密钥可能不对：在看板设置 → API 密钥里检查密钥。", err=text, name=entry.get("name", ai))
        return msg("{err}\n\n{name} 可能还没登录：在电脑终端里运行一次 {how}，用你自己的账号登录，再回来发。",
                   err=text, name=entry.get("name", ai), how=entry.get("login") or ai)
    return {"text": text}


def count(ai, tokens, turn=None):
    """What a paid-API run used (tokens), toward his daily limit; turn: one turn of his ended, having used this many in
    all (toward the average turn shown beside the limit)."""
    if ai.startswith("api:"):
        ais_usage.add_usage(ai[4:], tokens, turn_tokens=turn)


def apply(pid, ai, facts):
    """What a tool read from its turn's output (tools/base.py), into the chat: True when the turn is over."""
    ended = any("end" in f for f in facts)
    if ended:
        close_input(pid)  # words sent from now on wait for the next turn
    for f in facts:
        if "sid" in f:
            session_update(pid, **{f"{ai}_sid": f["sid"]})
        elif "say" in f:
            log_append(pid, {"who": "ai", "text": f["say"]})
        elif "do" in f:
            log_append(pid, {"who": "tool", **f["do"]})
        elif "failed" in f:
            log_append(pid, {"who": "error", **explain(f["failed"], ai)})
        elif "used" in f:
            count(ai, f["used"])  # as it goes: his limit knows the turn's use before it ends
        elif "end" in f:
            if f["end"] is not None:
                count(ai, 0, turn=f["end"])
            log_append(pid, {"who": "end"})
    return ended


def tail(pid):
    """Read the turn's output file into the chat until its process ends; the turn ends here, whatever happens."""
    with LOCK:
        turn = dict(LIVE.get(pid) or {})
    if not turn:
        return
    d = chat_dir(pid)
    try:
        ended, pos, buf, mem, tool = False, turn.get("pos", 0), b"", turn.get("mem") or {}, tools.reading(turn["events"])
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
                ended = apply(pid, turn["ai"], tool.read(ev, mem)) or ended
            with LOCK:
                t = LIVE.get(pid)
                if t is not None and t["pos"] != pos - len(buf):
                    t["pos"], t["mem"] = pos - len(buf), mem  # together: a restarted board reads on and counts nothing twice
                    _save(pid, t)
            if done:
                break
            time.sleep(0.3)
        proc = CHILDREN.pop(turn["pid"], None)
        code = proc.returncode if proc is not None else None
        if not ended:
            err = flowfiles.read(d / "err.txt").strip()
            with LOCK:
                stopped = (LIVE.get(pid) or {}).get("stop")
            if stopped:
                log_append(pid, dict(STOPPED))
            else:
                log_append(pid, {"who": "error", **explain(err, turn["ai"], code)})
            log_append(pid, {"who": "end"})
    except Exception as e:  # whatever goes wrong reading it, the turn ends visibly, never silently (decision 30)
        log_append(pid, {"who": "error", **msg("看板没读懂 {ai} 这一轮的输出：{e}", ai=turn.get("ai"), e=repr(e)[:500])})
        log_append(pid, {"who": "end"})
    finally:
        close_input(pid)
        with LOCK:
            LIVE.pop(pid, None)
            (chat_dir(pid) / "turn.json").unlink(missing_ok=True)


def resume_all():
    """At board start: read on the turns that were running when the board last stopped. A turn file it cannot read
    (not as start() writes it) is dropped, never guessed at."""
    for p in projects():
        f = chat_dir(p["id"]) / "turn.json"
        t = jload(f, None)
        if not t:
            continue
        if not isinstance(t, dict) or not all(k in t for k in ("ai", "pid", "pos", "stop", "events")) or not tools.reading(t["events"]):
            f.unlink(missing_ok=True)
            continue
        with LOCK:
            LIVE[p["id"]] = t
        threading.Thread(target=tail, args=(p["id"],), daemon=True).start()
