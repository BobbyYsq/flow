"""The practice project (module practice): a small shopping list he learns flow on, in three minutes and with no AI. Its folder is a
real project (flow's records, module cards, a version, one red and one yellow fault), so every page draws it as it draws his
own; its chat is written beforehand: what he sends moves it one step on, and nothing here reads what his words mean (the
page says it is practice). Made anew each time he begins, in flow's own folder, and on no list of projects: so what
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
import projectlist
import store
from chatlog import log_append, log_len
from msg import refusal
from words import word

ROOT = flowhome.PRACTICE / "p"
TASK = ROOT / "flow" / "tasks" / "list.md"
STEP = 2.5  # seconds one step of the work takes here
LOCK = threading.Lock()
PAGE = """<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>{t}</title>
<style>body{{font:18px -apple-system,sans-serif;margin:24px;background:#fff;color:#111}}label{{display:block;padding:14px 4px;border-bottom:1px solid #ddd}}input{{width:22px;height:22px;margin-right:12px;vertical-align:-4px}}input:checked+span{{text-decoration:line-through;color:#999}}</style>
<h2>{t}</h2>{rows}"""


def title():
    return word("买菜清单网页")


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
    where that one needs more to look at: a task that waits for him (tasks), a chat that is nearly full (length)."""
    with LOCK:
        _gone()
        lost, twice = word("没有网的时候点「发送」，写好的清单会不见"), word("清单在两个地方各存一份：只改一处，另一处还是旧的")
        _card("page", word("清单页面"), word("显示清单，买好的打勾。"), "keep")
        _card("keep", word("存清单"), word("把清单存下来，关掉再打开还在。"), fits="no", gap="4" + word("：{w}", w=twice), harm="silent")
        _card("send", word("发给家人"), word("把清单发给家里人。"), "keep")
        _write("flow/health/proven.md", "# " + word("证实过的毛病"), "", f"PROVEN | send | open | 10 | lost | {lost} | flow/health/send.md")
        _write("flow/health/send.md", "# " + word("发给家人"), word("关掉网络，写三样东西，点「发送」，再打开：清单是空的。"))
        _write("flow/decisions.md", "# " + word("你的决定"), "", "1. " + word("只给家里人用，不公开。"))
        _write("flow/overview.md", "# " + word("购物清单"), "", word("这是练习用的项目：随便点，什么都不会坏。"))
        _write("README.md", "# " + word("购物清单"), "", word("这是练习用的项目：随便点，什么都不会坏。"))
        _write("CHANGELOG.md", "# " + word("版本历史"), "", "## 0.1.0 · 2026-01-05 · " + word("已收"), word("第一版：能写要买的东西。"))
        _git("init", "-q")
        _git("add", "-A")
        _git("commit", "-q", "-m", "practice: the first version")
        _git("tag", "v0.1.0")
        store.save(flowhome.PRACTICE / "project.json", {"id": projectlist.PRACTICE, "name": word("练习"), "path": str(ROOT), "kind": "practice", "show": show, "language": boarddata.language.language()})
        log_append(projectlist.PRACTICE, {"who": "ai", "text": word("这里是练习：回答是事先写好的，不用 AI，也不花额度。随便点，不会弄坏任何东西。")})
        if show == "tasks":
            _task("awaiting-acceptance", word("做好了，等你试"), 3, needs=word("试一下，没问题就收下"))
    return projectlist.PRACTICE


def _ai(*texts):
    log_append(projectlist.PRACTICE, {"who": "ai", "text": "\n\n".join(texts)})
    log_append(projectlist.PRACTICE, {"who": "end"})


def _task(state, line, step=0, wishes=(), planned=(), needs="-"):
    """The task as it stands: his wishes written down, and those the plan holds."""
    says = [word("一张能在手机上打开的清单，买好的打勾。"), *planned]
    _write("flow/tasks/list.md", "# " + title(), f"state: {state}", f"line: {line}", f"needs-him: {needs}", "queue: -", f"step: {step}/3", "ai: -", "checks: 0", f"wishes: {len(wishes)}",
           "broke: -", "repairs: -", "chat: -", "modules: page, keep", "classes: -", "updated: " + time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "",
           "## 他要的", "**要解决的问题**：" + word("买菜时总忘记买了什么。"), "**解决了会看到**：" + word("手机上有一张清单，买好一样勾一样。"), *(f"- {w}" for w in (*planned, *wishes)), "",  # not shown to him: the names flowfiles reads
           "## 方案", "**" + word("做完你会看到") + "**", *(f"- {x}" for x in says), "", "**" + word("你会少掉什么") + "**：" + word("没有。"), "**" + word("要多久") + "**：" + word("练习里几秒；真的项目，小的几分钟，大的几小时。"), "",  # not shown to him: the headings flowfiles reads
           "## 设计", "1. [do] " + word("画出清单"), "2. [do] " + word("加上打勾"), "3. [done] " + word("交给你试"))  # not shown to him: the heading flowfiles reads


def _wishes(n):
    """The last n things he asked for, as he said them; and those before."""
    said = [x[2:] for x in flowfiles.read(TASK).split("## 方案")[0].splitlines() if x.startswith("- ")]  # not shown to him
    return said[len(said) - n:], said[:len(said) - n]


def _is(text, key):
    """The sentence a button of the page sends (compose.js goText), or the word alone."""
    head = word(key, t="\n").split("\n")[0]
    return text.startswith(head) or text.strip().rstrip("。.!！") == head.rstrip("：「:“\" ")


def say(text):
    """He sent something: his line, and the next step of what is written."""
    with LOCK:
        log_append(projectlist.PRACTICE, {"who": "him", "text": text})
        t = next(iter(flowfiles.tasks(str(ROOT))), None)
        state, n = (t["state"], t["wishes"]) if t else ("", 0)
        waits = word("看方案：没有要改的就开工")
        if not t:
            _task("awaiting-approval", word("方案写好了，等你看"), needs=waits)
            return _ai(word("好。我先写了一份方案，还没动手做。"), word("点开输入框上方的方案看看。"))
        wishes, planned = _wishes(n)
        if state == "awaiting-approval" and n and _is(text, "说完了，更新方案：「{t}」"):
            _task(state, word("方案更新好了，等你看"), planned=(*planned, *wishes), needs=waits)
            return _ai(word("方案更新了，加上了：{w}", w=word("、").join(wishes)), word("没有要改的了，就点「开工」。"))
        if state == "awaiting-approval" and not n and _is(text, "开工：「{t}」"):
            _task("in-progress", word("正在做"), planned=planned)
            return _ai(word("开工了。你可以离开，做完我会说一声。"))
        if state == "awaiting-approval":
            one = " ".join(text.split())[:200]
            _task(state, word("记下了，还没写进方案"), wishes=(*wishes, one), planned=planned, needs=waits)
            return _ai(word("记下了，第 {n} 条：{w}", n=n + 1, w=one), word("还有就接着说；说完了，点「说完了，更新方案」。"))
        if state == "awaiting-acceptance" and _is(text, "收：「{t}」"):
            _task("done", word("收下了"), 3, planned=planned)
            _write("CHANGELOG.md", "# " + word("版本历史"), "", "## 0.2.0 · " + time.strftime("%Y-%m-%d") + " · " + word("已收"), title(), "", "## 0.1.0 · 2026-01-05 · " + word("已收"), word("第一版：能写要买的东西。"))
            return _ai(word("收下了，记成版本 0.2.0。以后不满意，说一声就能退回来。"))
        return _ai({"in-progress": word("还在做，几秒就好。"), "awaiting-acceptance": word("真的项目里，我会先写好怎么改，给你看过再动手。练习里，点「没问题，收下」接着走。")}.get(state) or word("这次练习走完了。"))


def _tick():
    """The work goes on by the clock: looked at whenever the page asks."""
    with LOCK:
        t = next(iter(flowfiles.tasks(str(ROOT))), None) if TASK.is_file() else None
        if not t or t["state"] != "in-progress" or time.time() - TASK.stat().st_mtime < STEP:
            return
        step, (_, planned) = t["done"] + 1, _wishes(0)
        if step < 3:
            return _task("in-progress", word("正在做"), step, planned=planned)
        _task("awaiting-acceptance", word("做好了，等你试"), 3, planned=planned, needs=word("试一下，没问题就收下"))
        name = f"output/{title()}.html"
        _write(name, PAGE.format(t=title(), rows="".join(f"<label><input type=checkbox><span>{x}</span></label>" for x in (word("鸡蛋"), word("牛奶"), word("西红柿")))))
        _ai(word("做好了，在这里：{f}", f=name), word("点开试试：勾一样，看它划掉没有。"))


def data(pid):
    _tick()
    d = boarddata.project_data(pid)
    if store.load(flowhome.PRACTICE / "project.json", {}).get("show") == "length":
        t = time.time()
        d["length"] = chatlength.judge({"now": 300_000, "full": 370_000, "started": t - 2.5 * 86400, "compactions": [[t, 370_000]] * chatlength.COMPACTIONS})
    return d


def marks(p):
    _tick()
    return [*boarddata.project_marks(p), str(log_len(p["id"]))]


boarddata.KINDS["practice"] = (data, marks)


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
