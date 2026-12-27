"""What he is told without looking at the board, and when (module notices): a task is done, a plan is ready, something waits for
him, a round of the AI ended. Decided here once, for the open page on his computer (it asks at every beat: beat) and for his
phones (phones.py wakes them, and they ask: for_phone). Only plain values are compared: a task's state, and whether the AI is
at work. What he is looking at right now is not told, nor is what was so before anybody listened. A page in front on his computer
is not yet he: the computer says nothing, but his phone waits for his hand on that page, and is woken when none comes (HAND)."""
import threading
import time
import traceback
from collections import deque

import feedback
import phones
from words import word

WORDS = {"awaiting-acceptance": lambda t: word("做完了，等你试：{t}", t=t["title"]),
         "awaiting-approval": lambda t: word("方案写好了，等你看：{t}", t=t["title"]),
         "stuck": lambda t: word("等你处理：{w}", w=t["needs"] if t["needs"] not in ("", "-") else t["title"])}
FRESH, HAND, STILL, OLD = 5, 60, 90, 4 * 3600  # seconds: a page is in front (it says so every 1 to 2, and at once when he turns away); he was there and has seen it, if he touches the page by then; a page listens (a hidden one asks once a minute at worst); worth telling a phone that was off
LOCK = threading.Lock()
NEWS, LOOKS, GOT, TRY, HELD = deque(maxlen=200), {}, {}, set(), []  # HELD: what came while its project was in front of him; TRY: phones that asked for one to try; what was told, each with its number n; page: (its project, when it last was in front, when he last touched it); phone: the last n it has
BEFORE = {}  # project: {running, states: {task: state}, told: a task of it was told in this round}
NOW = {"n": int(time.time() * 1000), "heard": 0.0}  # n goes on rising when the board starts again


def beat(me, at, front, idle, since):
    """A page asks: what is new since the number it has (None: it does not want to be told). at: its project; front: it is in front of him; idle: seconds since he touched it."""
    with LOCK:
        now = time.time()
        for gone in [k for k, (_, t, _) in LOOKS.items() if now - t > 3600]:
            del LOOKS[gone]
        if me and at:
            LOOKS[me] = (at, now if front else min(LOOKS.get(me, (at, 0, 0))[1], now - FRESH), now - idle)
        if since is None:
            return None
        NOW["heard"] = time.time()
        return {"n": NOW["n"], "news": [e for e in NEWS if e["n"] > since and not e["front"]] if since >= 0 else []}


def for_phone(end):
    """A phone that was woken asks: what it has not shown yet. Nothing new (two wakings came at once): the last one again, in its
    own place, since a phone that wakes must show something."""
    with LOCK:
        had, now = GOT.get(end, 0), time.time()
        GOT[end] = NOW["n"]
        if end in TRY:
            TRY.discard(end)
            return [{"p": "", "title": "flow", "text": word("提醒打开了。AI 做完，或者在等你时，就这样告诉你。"), "tag": "try"}] + [e for e in NEWS if e["n"] > had][-5:]
        fresh = [e for e in NEWS if now - e["t"] < OLD]
        return [e for e in fresh if e["n"] > had][-5:] or fresh[-1:]


def joined(end):
    """A phone was put in: what was before is not told to it."""
    with LOCK:
        GOT[end] = NOW["n"]


def to_try(end):
    """The next waking of this phone shows how one looks."""
    with LOCK:
        TRY.add(end)


def _tell(pid, name, what, text):
    e = {"t": time.time(), "p": pid, "title": name, "text": text, "tag": f"{pid}/{what}"}
    with LOCK:
        if any(p == pid and e["t"] - t < FRESH for p, t, _ in LOOKS.values()):
            HELD.append(e)
            return
    _out(e, False)


def _out(e, front):
    with LOCK:
        NOW["n"] += 1
        NEWS.append({**e, "n": NOW["n"], "front": front})
    phones.wake_all()


def settle():
    """What came while its project was in front of him: he touched that page since, so he has seen it; or nobody was there."""
    for e in list(HELD):
        with LOCK:
            seen = any(p == e["p"] and hand > e["t"] for p, _, hand in LOOKS.values())
            late = time.time() - e["t"] > HAND
            if seen or late:
                HELD.remove(e)
        if late and not seen:
            _out(e, True)


def compare(rows):
    """The projects as they are now, beside what they were."""
    for p in rows:
        was, run, news = BEFORE.get(p["id"]), bool(p["running"]), []
        begun = run and was and not was["running"]
        now = {"running": run, "states": dict(was["states"]) if was else {}, "told": bool(was and was["told"] and not begun)}  # a task that is not in the folder for a moment (another branch) is remembered
        for t in p["tasks"]:
            if was and t["state"] in WORDS and was["states"].get(t["id"]) != t["state"]:
                news.append((t["id"], WORDS[t["state"]](t)))
            now["states"][t["id"]] = t["state"]
        if news:
            now["told"] = True
        elif was and was["running"] and not run and not now["told"]:
            news.append(("round", word("{ai} 这一轮结束了，回来看看", ai=p["ai"])))
        BEFORE[p["id"]] = now
        for what, text in news:
            _tell(p["id"], p["name"], what, text)


def watch(mark, rows):
    """While the board runs. mark(): changes when anything of the projects does; rows(): what compare reads. Nobody listens: nothing is read."""
    last, wrong = None, ""
    while True:
        time.sleep(2)
        try:
            if time.time() - NOW["heard"] > STILL and not phones.ends():
                BEFORE.clear()
                HELD.clear()
                last = None
                continue
            now = mark()
            if now != last:
                compare(rows())
                last = now
            settle()
            wrong = ""
        except Exception as e:  # a file being written, a damaged one: the next beat reads again
            if repr(e) != wrong:
                wrong = repr(e)
                traceback.print_exc()
                feedback.error()
