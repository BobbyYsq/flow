"""The practice project (module practice): a small shopping list he learns flow on, in three short parts and with no AI. Its folder is a
real project (flow's records, module cards, a version, one red and one yellow fault), so every page draws it as it draws his
own; its chat is written beforehand: what he sends moves it one step on, and nothing here reads what his words mean (the
page says it is practice). Two tasks, one after the other (_tasks): the list, whose first page is not what he asked for, so he sends
it back; and, once that is accepted, another one. Made anew each time he begins, in flow's own folder, and on no list of projects: so what
counts, copies, moves or tells of his projects never meets it. The one place that knows it is project-list (practice, PRACTICE),
and server.py hands everything he does in it to do() here, which refuses all but sending and deleting it."""
import subprocess
import threading
import time
from pathlib import Path

import boarddata
import chatlength
import flowfiles
import flowhome
import longrun
import projectlist
import store
import update
from chatlog import log_append, log_len
from home import roles
from msg import refusal
from vitals_book import DAY, day, last_days, middle
from words import word

ROOT = flowhome.PRACTICE / "p"
STEP = 2.5  # seconds one step of the work takes here
LOCK = threading.Lock()
PAGE = """<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>{t}</title>
<style>body{{font:{px}px -apple-system,sans-serif;margin:24px;background:#fff;color:#111}}h2{{font-size:1.3em}}label{{display:block;padding:.7em 4px;border-bottom:1px solid #ddd}}input{{font:inherit;width:1.2em;height:1.2em;margin-right:.6em;vertical-align:-.2em}}input:checked+span{{text-decoration:line-through;color:#999}}b{{float:right}}summary{{margin-top:1.4em;color:#06c}}</style>
<h2>{t}</h2>{rows}{more}"""
SMALL, BIG = 11, 24  # the letters of the first page, too small to read (what he finds wrong), and of the one made after he said so


def _tasks():
    """The two tasks in the order he comes to them: {id: what is written of each}. Its steps are those of its first plan."""
    return {"list": {"title": word("买菜清单网页"), "modules": "page, keep", "problem": word("买菜时总忘记买了什么。"), "solved": word("手机上有一张清单，买好一样勾一样。"),
                     "says": word("一张能在手机上打开的清单，买好的打勾。"), "steps": ("[do] " + word("画出清单"), "[do] " + word("加上打勾"), "[done] " + word("交给你试"))},
            "send": {"title": word("把清单发给家人"), "modules": "send", "problem": word("清单只有自己看得到。"), "solved": word("点一下，家里人也能看到清单。"),
                     "says": word("清单下面多一个「发给家人」，点一下，问过你一句再发出去。"), "steps": ("[do] " + word("加上「发给家人」"), "[do] " + word("先问一句再发"), "[done] " + word("交给你试"))}}


def _write(rel, *lines):
    f = ROOT / rel
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _git(*args):
    subprocess.run(["git", "-c", "user.name=flow", "-c", "user.email=flow@localhost", "-c", "commit.gpgsign=false", "-c", "tag.gpgsign=false", *args], cwd=ROOT, capture_output=True, check=True)


def _card(mid, name, does, uses="-", fits="yes", gap="-", harm="-"):
    _write(f"flow/map/{mid}.md", f"# {mid}", f"name: {name}", "group: " + word("购物清单"), f"does: {does}", "inputs: -", "outputs: -", f"uses: {uses}", "classes: -",
           f"files: {mid}.js", f"fits: {fits}", f"gap: {gap}", f"harm: {harm}", "waits: -", "state: ok")
    _write(f"{mid}.js", f"export const {mid} = [];")


def _gone():
    for old in (flowhome.PRACTICE, flowhome.chat_dir(projectlist.PRACTICE)):
        if old.exists():
            store.wipe(old)


def begin(show=""):
    """The practice project as it is at the start; what was there of an earlier time goes. show: the lesson it is begun for,
    where that one needs more to look at: a task that waits for him (tasks), a chat that is nearly full (length), the parts of the
    practice before it done (practicefix, practicemore). He comes to such a part straight from the one before: the project stays."""
    with LOCK:
        if _ready(show):
            return projectlist.PRACTICE
        _gone()
        lost, twice = word("没有网的时候点「发送」，写好的清单会不见"), word("清单在两个地方各存一份：只改一处，另一处还是旧的")
        _card("page", word("清单页面"), word("显示清单，买好的打勾。"), "keep")
        _card("keep", word("存清单"), word("把清单存下来，关掉再打开还在。"), fits="no", gap="4" + word("：{w}", w=twice), harm="silent")
        _card("send", word("发给家人"), word("把清单发给家里人。"), "keep")
        _write("flow/health/proven.md", "# " + word("证实过的毛病"), "", f"PROVEN | send | open | 10 | lost | {lost} | flow/health/send.md")
        _write("flow/health/send.md", "# " + word("发给家人"), word("关掉网络，写三样东西，点「发送」，再打开：清单是空的。"))
        _write("flow/decisions.md", "# " + word("你的决定"), "", "1. " + word("只给家里人用，不公开。"))
        _write("flow/overview.md", "# " + word("购物清单"), "", word("这是练习用的项目：什么都不会坏。"))
        _write("README.md", "# " + word("购物清单"), "", word("这是练习用的项目：什么都不会坏。"))
        _write("CHANGELOG.md", "# " + word("版本历史"), "", "## 0.1.0 · 2026-01-05 · " + word("已收"), word("第一版：能写要买的东西。"))
        _git("init", "-q")
        _git("add", "-A")
        _git("commit", "-q", "-m", "practice: the first version")
        _git("tag", "v0.1.0")
        store.save(flowhome.PRACTICE / "project.json", {"id": projectlist.PRACTICE, "name": word("练习"), "path": str(ROOT), "kind": "practice", "show": show, **_made_by()})
        log_append(projectlist.PRACTICE, {"who": "ai", "text": word("这里是练习：回答是事先写好的，不用 AI，也不花额度。照着蓝框点就行，不会弄坏任何东西。")})
        if show in ("tasks", "practicefix", "practicemore"):
            _task("list", "in-progress", word("正在做"), 2, planned=(word("买好的自动划掉"), word("字大一点，老人也看得清")))
            _built("list")
        if show == "practicemore":
            _sent_back("list", word("字还是太小；再加上每样买几个"))
            _built("list")
            _accepted("list")
    return projectlist.PRACTICE


def _made_by():
    """What the project is written by: another language or another flow writes another one, and the lessons are of this one."""
    return {"language": boarddata.language.language(), "flow": update.installed()}


def _ready(show):
    """The project is where the part (show) begins, and made as it is made now: what he said himself in the part before stays."""
    kept = store.load(flowhome.PRACTICE / "project.json", {})
    if not ROOT.is_dir() or any(kept.get(k) != v for k, v in _made_by().items()):
        return False
    states = {t["id"]: (t["state"], t["total"]) for t in flowfiles.tasks(str(ROOT))}
    return show == "practicefix" and states.get("list") in (("in-progress", 3), ("awaiting-acceptance", 3)) or show == "practicemore" and states.get("list", ("",))[0] == "done" and "send" not in states


def _ai(*texts):
    log_append(projectlist.PRACTICE, {"who": "ai", "text": "\n\n".join(texts)})
    log_append(projectlist.PRACTICE, {"who": "end"})


def _task(tid, state, line, step=None, steps=None, wishes=(), planned=(), needs="-"):
    """The task as it stands: his wishes written down, and those the plan holds. step, steps: as they are when not given."""
    own, was = _tasks()[tid], _was(tid)
    steps = steps or (was["steps"] if was else own["steps"])
    step = step if step is not None else was["done"] if was else 0
    _write(f"flow/tasks/{tid}.md", "# " + own["title"], f"state: {state}", f"line: {line}", f"needs-him: {needs}", "queue: -", f"step: {step}/{len(steps)}", "ai: -", "checks: 0", "looks: 0", f"wishes: {len(wishes)}",
           "broke: -", "repairs: -", "chat: -", f"modules: {own['modules']}", "classes: -", "updated: " + time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "",
           "## 他要的", "**要解决的问题**：" + own["problem"], "**解决了会看到**：" + own["solved"], *(f"- {w}" for w in (*planned, *wishes)), "",  # not shown to him: the names flowfiles reads
           "## 方案", "**" + word("做完你会看到") + "**", *(f"- {x}" for x in (own["says"], *planned)), "", "**" + word("你会少掉什么") + "**：" + word("没有。"), "**" + word("要多久") + "**：" + word("练习里几秒；真的项目，小的几分钟，大的几小时。"), "",  # not shown to him: the headings flowfiles reads
           "## 设计", *(f"{i}. {x}" for i, x in enumerate(steps, 1)))  # not shown to him: the heading flowfiles reads


def _was(tid):
    return next((t for t in flowfiles.tasks(str(ROOT)) if t["id"] == tid), None)


def _wishes(tid, n):
    """The last n things he asked for in a task, as he said them; and those before."""
    said = [x[2:] for x in flowfiles.read(ROOT / "flow" / "tasks" / f"{tid}.md").split("## 方案")[0].splitlines() if x.startswith("- ")]  # not shown to him
    return said[len(said) - n:], said[:len(said) - n]


def _built(tid):
    """The work is done: a page he can try. That of the list is as he asked only once he sent it back."""
    t, own = _was(tid), _tasks()
    again = tid != "list" or t["total"] > len(own["list"]["steps"])
    _task(tid, "awaiting-acceptance", word("做好了，等你试"), t["total"], planned=_wishes(tid, 0)[1], needs=word("试一下，没问题就收下"))
    name = f"output/{own[tid]['title']}.html"
    rows = "".join(f"<label><input type=checkbox><span>{x}</span>{f'<b>× {n}</b>' if again else ''}</label>" for x, n in ((word("鸡蛋"), 6), (word("牛奶"), 2), (word("西红柿"), 4)))
    more = f"<details><summary>{word('发给家人')}</summary>{word('这是练习，不会真的发出去。')}</details>" if tid == "send" else ""
    _write(name, PAGE.format(t=own[tid]["title"], px=BIG if again else SMALL, rows=rows, more=more))
    _ai(word("做好了，在这里：{f}", f=name), word("点开试试：看看是不是你要的。"))


def _sent_back(tid, one):
    """He says what is not right: written down as steps of the same task, and a plan first."""
    was = _was(tid)
    _task(tid, "awaiting-approval", word("写好了怎么改，等你看"), was["total"], (*was["steps"], "[fix] " + word("照你说的改"), "[done] " + word("再交给你试")),
          planned=(*_wishes(tid, 0)[1], word("改好：{w}", w=one)), needs=word("看方案：没有要改的就开工"))


def _accepted(tid):
    """Kept as a version: the task is over."""
    _task(tid, "done", word("收下了"), planned=_wishes(tid, 0)[1])
    n, old = {"list": "0.2.0", "send": "0.3.0"}[tid], flowfiles.read(ROOT / "CHANGELOG.md").partition("\n## ")
    _write("CHANGELOG.md", old[0].rstrip(), "", f"## {n} · " + time.strftime("%Y-%m-%d") + " · " + word("已收"), _tasks()[tid]["title"], "", "## " + old[2].rstrip())
    return n


def _is(text, key):
    """The sentence a button of the page sends (compose.js goText), or the word alone."""
    head = word(key, t="\n").split("\n")[0]
    return text.startswith(head) or text.strip().rstrip("。.!！") == head.rstrip("：「:“\" ")


def say(text):
    """He sent something: his line, and the next step of what is written, in the task that is not accepted yet; when all are, in the next one."""
    with LOCK:
        log_append(projectlist.PRACTICE, {"who": "him", "text": text})
        there = {t["id"]: t for t in flowfiles.tasks(str(ROOT))}
        tid = next((x for x in _tasks() if there.get(x, {}).get("state") != "done"), None)
        if not tid:
            return _ai(word("这次练习走完了。"))
        t = there.get(tid)
        waits, one = word("看方案：没有要改的就开工"), " ".join(text.split())[:200]
        if not t:
            _task(tid, "awaiting-approval", word("方案写好了，等你看"), needs=waits)
            return _ai(word("好。我先写了一份方案，还没动手做。") if tid == "list" else word("这是一样新东西，所以另开一件，单独写了一份方案。刚才那件收好了，不会动它。"), word("点开输入框上方的方案看看。"))
        state, n = t["state"], t["wishes"]
        wishes, planned = _wishes(tid, n)
        if state == "awaiting-approval" and n and _is(text, "说完了，更新方案：「{t}」"):
            _task(tid, state, word("方案更新好了，等你看"), planned=(*planned, *wishes), needs=waits)
            return _ai(word("方案更新了，加上了：{w}", w=word("、").join(wishes)), word("先点开方案看一眼；没有别的要改，再点「开工」。"))
        if state == "awaiting-approval" and not n and _is(text, "开工：「{t}」"):
            _task(tid, "in-progress", word("正在做"), planned=planned)
            return _ai(word("开工了。你可以离开，做完我会说一声。"))
        if state == "awaiting-approval":
            _task(tid, state, word("记下了，还没写进方案"), wishes=(*wishes, one), planned=planned, needs=waits)
            return _ai(word("记下了，第 {n} 条：{w}", n=n + 1, w=one), word("还有就接着说；说完了，点「说完了，更新方案」。"))
        if state == "awaiting-acceptance" and _is(text, "收：「{t}」"):
            return _ai(word("收下了，记成版本 {v}。以后不满意，说一声就能退回来。", v=_accepted(tid)))
        if state == "awaiting-acceptance":
            one = one.removeprefix(word("「{t}」有地方不对：", t=t["title"]).strip()).strip() or one  # what the button wrote before his words (compose.js wrong)
            _sent_back(tid, one)
            return _ai(word("我写好了怎么改，还没动手：{w}", w=one), word("先点开方案看一眼；没有别的要改，再点「开工」。"))
        return _ai(word("还在做，几秒就好。"))


def _tick():
    """The work goes on by the clock: looked at whenever the page asks."""
    with LOCK:
        t = next((t for t in flowfiles.tasks(str(ROOT)) if t["state"] == "in-progress"), None)
        if not t or time.time() - t["mtime"] < STEP:
            return
        if t["done"] + 1 < t["total"]:
            return _task(t["id"], "in-progress", word("正在做"), t["done"] + 1, planned=_wishes(t["id"], 0)[1])
        _built(t["id"])


def data(pid):
    _tick()
    d = boarddata.project_data(pid)
    if store.load(flowhome.PRACTICE / "project.json", {}).get("show") in ("length", "oldchat"):
        t = time.time()
        d["length"] = chatlength.judge({"now": 300_000, "full": 370_000, "started": t - 2.5 * 86400, "compactions": [[t, 370_000]] * chatlength.COMPACTIONS})
    return d


def marks(p):
    _tick()
    return [*boarddata.project_marks(p), str(log_len(p["id"]))]


boarddata.KINDS["practice"] = (data, marks)


def _numbers():
    """What module vitals would have counted of a project that has gone on for two months: made up, kept nowhere. What is said of
    it (better, worse) is worked out by the same program as of his own (longrun.page)."""
    now, ids = time.time(), [word("第 {n} 件", n=n) for n in range(1, 21)]
    handed = {t: now - DAY * (2 * (20 - n) + 1) for n, t in enumerate(ids, 1)}  # every second day, the last one yesterday
    done = {day(t): 1 for t in handed.values()}
    took = {t: 60 * (150 + 7 * (n * 5 % 9) if n <= 10 else 95 + 6 * (n * 5 % 9)) for n, t in enumerate(ids, 1)}
    said = {d: (3 if n < 46 else 6) for n, d in enumerate(last_days(60))}
    near = last_days(28)
    week = sum(done.get(d, 0) for d in last_days(7))
    spoiled, broke = [ids[n] for n in (0, 2, 3, 5, 7, 8, 14)], [ids[n] for n in (4, 12)]
    return {"now": {"last": now - DAY / 24, "active": 41, "saves_week": 23, "t_all": 20, "t_done": 20, "t_week": week, "build_time": middle(took.values()), "steps_each": 4.2, "mods_each": 1.8, "redo_bad": len(spoiled), "redo_aim": 1, "redo_wish": 3,
                    "once": 9, "broke_old": len(broke), "f_open": 1, "f_all": 4, "f_fixed": 3, "said_task": 12, "said_day": 6},
            "days": {"t_done": done, "said": said, "said_day": said, "f_all": {near[4]: 1, near[15]: 1, near[21]: 1}, "f_fixed": {near[6]: 1, near[18]: 1}},
            "of": {"t_week": [t for t in ids if day(handed[t]) in last_days(7)], "redo_bad": spoiled, "broke_old": broke, "broke_no": [t for t in ids if t not in broke]},
            "each": {"handed": handed, "build_time": took}}


def long_run(h, pid, q):
    """The page 「长期」 of the practice project."""
    at = (flowhome.PRACTICE / "project.json").stat().st_mtime if projectlist.practice() else 0
    return h.send(200, {"watched": True, "at": at, **({} if q.get("at") == [str(at)] else longrun.page({"t": at, **_numbers()}))})


def chats(h, pid, q):
    """The chats before this one: one, made up, so there is something to go back to."""
    if not projectlist.practice():
        return h.send(200, {"chats": []})
    t = (flowhome.PRACTICE / "project.json").stat().st_mtime - 3 * DAY  # the same time each time he looks
    return h.send(200, {"chats": [{"id": "before", "ai": roles(pid)["developer"], "paid": False, "name": word("想做一张买菜清单"), "model": "", "started": t - DAY, "last": t, "state": "off", "board": False,
                                   "parked": False, "hidden": False, "attach": "", "compactions": 4}]})


LOOK = {"/api/longrun": long_run, "/api/chats": chats}  # what is made up here; all else he looks at is read as of any project


def mine(pid):
    return pid == projectlist.PRACTICE


def do(h, address, body):
    """Everything he does in the practice project: sending moves it on, taking it off the board deletes it, all else is only looked at."""
    if address == "/api/remove":
        with LOCK:
            _gone()
        return h.send(200, {"result": "ok"})
    text = str(body.get("text", "")).strip()
    if address != "/api/say" or not text or body.get("files"):
        return h.send(400, refusal("这是练习，这一下只看不做。"))
    say(text[:2000])
    return h.send(200, {"result": "ok"})


def start(h, pid, body):
    """He begins the practice: the project made anew."""
    return h.send(200, {"id": begin(str(body.get("show", "")))})
