"""The AI's own commands on the task files: what is not finished, and a step written down as done. Module task-note.

  tasknote.py <project> list
      every task that is not finished: those that wait for him first and what he must do, each with its bar and its steps
  tasknote.py <project> step <task> <n> "<what was done>" --next "<how far it is, for the board>" [--commit "<message>"]
      step n is done: the header (step, line, updated), one line in 进度, and a commit of what is staged with the task file

The AI says that a step is done and what was done; the program only writes it down in every place at once. Whatever does not fit
(no such step, done already, a header that cannot be read, another branch) is said, and nothing is written. Exit 0: done; 1: not."""
import argparse
import re
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import flowfiles
import store
import words
from language import chosen_language

FULL, WIDTH = "▓", 10


class No(Exception):
    """It does not fit; nothing was written."""


def word(key, **values):
    return words.word(key, _in=chosen_language() or "English", **values)


def bar(t):
    n = round(WIDTH * t["done"] / t["total"]) if t["total"] else 0
    return FULL * n + "░" * (WIDTH - n) + f" {t['done']}/{t['total']}"


def steps(t):
    """Each step on a line with how far it is, by the header alone."""
    standing = {"queued": word("排队中"), "paused": word("暂停了"), "stuck": word("等你处理")}.get(t["state"], word("进行中") if t["started"] else word("还没做"))
    for n, name in enumerate(t["steps"], 1):
        how = word("做完了") if n in t["finished"] else word("在等结果") if n in t["waits"] else standing if n == t["now"] else word("还没做")
        yield f"  {n}. {name} — {how}"


def listed(root):
    every = [t for t in flowfiles.tasks(root) if t["open"]]
    his = [t for t in every if t["needs"].strip() not in ("", "-") or t["wishes"] or t["state"] in ("awaiting-approval", "awaiting-acceptance", "stuck")]  # the state alone says it too: a line left at "-" hides nothing
    out = [word("在等你的：{n} 件", n=len(his))]
    for t in his:
        out.append(f"- {t['title']} ({t['id']}, {t['state']}): {t['needs']}" + (" · " + word("记下了 {n} 条，还没写进方案", n=t["wishes"]) if t["wishes"] else ""))
    out.append(word("没结束的：{n} 件", n=len(every)))
    for t in every:
        out += [f"\n{t['title']} ({t['id']}, {t['state']})", f"  {bar(t)}  {t['line']}", *(() if t["done"] == t["total"] else steps(t))]
    return "\n".join(out)


def git(root, *args):
    return subprocess.run(["git", *args], cwd=root, capture_output=True, text=True)


def counted(ends, now, total):
    """`step:` as the rules write it: 3/6 the first three; 2,3/6 each by itself; the one being done, when it is not simply the next."""
    first = ends == list(range(1, len(ends) + 1))
    text = f"{len(ends)}/{total}" if first else ",".join(map(str, ends)) + ("," if len(ends) == 1 else "") + f"/{total}"
    return text + (f" now {now}" if now and now not in ends and flowfiles.step(text)["now"] != now else "")


def put(text, key, value):
    new, n = re.subn(rf"(?m)\A((?:(?!## ).*\n)*?){key}:.*$", lambda m: f"{m[1]}{key}: {value}", text, count=1)
    if not n:
        raise No(word("文件头里没有 {key}: 这一行，先补上", key=key))
    return new


def noted(text, line):
    """The line at the end of 进度: the section by its name, or, in another language, by its place in the template."""
    heads = [(m.start(), m[1].strip()) for m in re.finditer(r"(?m)^## (.*)$", text)]
    at = next((i for i, (_, name) in enumerate(heads) if name in flowfiles.PARTS["progress"]), list(flowfiles.PARTS).index("progress") if len(heads) == len(flowfiles.PARTS) else None)
    if at is None:
        raise No(word("找不到「进度」那一节，先补上"))
    end = heads[at + 1][0] if at + 1 < len(heads) else len(text)
    return text[:end].rstrip() + f"\n- {line}\n" + ("\n" + text[end:] if end < len(text) else "")


def done(root, tid, n, what, line, message):
    path = Path(root) / "flow" / "tasks" / f"{tid}.md"
    t = next((t for t in flowfiles.tasks(root) if t["id"] == tid), None)
    if not t:
        raise No(word("没有这件任务：{task}", task=tid))
    if t["state"] != "in-progress":
        raise No(word("{task} 不是正在做的任务（state: {state}）", task=tid, state=t["state"]))
    if t["total"] != len(t["steps"]):
        raise No(word("文件头写着共 {n} 步，设计里列着 {m} 步：先改到一致", n=t["total"], m=len(t["steps"])))
    if not 1 <= n <= t["total"]:
        raise No(word("没有第 {n} 步，一共 {m} 步", n=n, m=t["total"]))
    if n in t["finished"]:
        raise No(word("第 {n} 步已经记过做完了", n=n))
    if "\n" in what + line or not what.strip() or not line.strip():
        raise No(word("做了什么、做到哪了，各写一行"))
    here = git(root, "branch", "--show-current")
    if here.returncode == 0 and here.stdout.strip() != tid:
        raise No(word("现在在分支 {here} 上，不在 {task} 上", here=here.stdout.strip() or "-", task=tid))
    was = path.read_text(encoding="utf-8")
    at = t["now"] if re.search(r"\bnow\b", flowfiles.header(was, ("step",)).get("step", ""), re.I) else 0  # only when it was written: else it is simply the next
    text = put(was, "step", counted(sorted({*t["finished"], n}), at, t["total"]))
    text = put(put(text, "line", line.strip()), "updated", datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"))
    text = noted(text, f"{time.strftime('%Y-%m-%d')} " + word("第 {n} 步做完：{what}", n=n, what=what.strip()))
    store.write(path, text)
    if here.returncode:
        return word("第 {n} 步记好了（这个文件夹没有 git，没有存档）", n=n)
    rel = str(path.relative_to(root))
    got = git(root, "add", "--", rel)
    got = got if got.returncode else git(root, "commit", "-m", f"{tid} {n}: {message or what}")
    if got.returncode:  # not saved: not done either, so it can be said again
        store.write(path, was)
        git(root, "add", "--", rel)
        raise No(word("存档没成功，什么都没记：{why}", why=(got.stderr or got.stdout).strip()))
    left = git(root, "status", "--porcelain").stdout.splitlines()
    out = word("第 {n} 步记好了，也存档了：{commit}", n=n, commit=git(root, "log", "-1", "--format=%h").stdout.strip())
    return out + ("\n" + word("还有 {n} 个改动不在这次存档里：", n=len(left)) + "\n" + "\n".join(left[:20]) if left else "")


def main(argv):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("project", type=Path)
    s = p.add_subparsers(dest="do", required=True)
    s.add_parser("list")
    d = s.add_parser("step")
    d.add_argument("task")
    d.add_argument("n", type=int)
    d.add_argument("what")
    d.add_argument("--next", required=True)
    d.add_argument("--commit", default="")
    a = p.parse_args(argv)
    root = a.project.resolve()
    try:
        print(listed(root) if a.do == "list" else done(root, a.task, a.n, a.what, a.next, a.commit))
    except No as e:
        print(e, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
