"""A new project's folder, made when he adds a project on the board (module project-new): by name only, created under ~/code
with a git repository started in it; or brought from a website that keeps code (bring), in the background. Putting the folder
on the board's list is module board-home."""
import contextlib
import os
import re
import shutil
import subprocess
import threading
from pathlib import Path

import codehost  # noqa: E402
import store  # noqa: E402
from msg import msg  # noqa: E402  (server.py put plugin/scripts on the path)

NAME = re.compile(r"^[\w.\-]{1,64}$")


def create(path_text, name_text):
    """The folder he gave (it must exist), or a new one ~/code/<name> with a git repository: (folder, None), or
    (None, the sentence to show him: msg)."""
    if path_text.strip():
        path = Path(os.path.expanduser(path_text.strip())).resolve()
        return (path, None) if path.is_dir() else (None, msg("找不到这个文件夹"))
    if not NAME.match(name_text or ""):
        return None, msg("名字只能用字母、数字、点、横线")
    path = Path.home() / "code" / name_text
    if path.exists():
        return None, msg("这个文件夹已经存在，请填它的路径来添加")
    path.mkdir(parents=True)
    try:
        r = subprocess.run(["git", "init", "-q"], cwd=path, capture_output=True, text=True, errors="replace")
        why = (r.stderr.strip()[-200:] or f"git {r.returncode}") if r.returncode else ""
    except OSError as e:
        why = str(e)
    if why:  # without it nothing could ever be undone: no project rather than one like that
        shutil.rmtree(path)
        return None, msg("项目没建成：Git 没跑起来（{why}）", why=why)
    return path, None


NOW, ONE = {}, threading.Lock()  # the project being brought, or how the last one ended: at, part, path, why


def busy():
    return bool(NOW) and "path" not in NOW and "why" not in NOW


def bring(address):
    """The project at this address begins to come into ~/code. None, or why not (msg); how it goes: coming()."""
    at = codehost.project_at(address)
    if re.match(r"(https?://)?([\w-]+\.)*lovable\.(dev|app)(/|$)", address.strip()):
        return msg("这是 Lovable 的网址，flow 从那里拿不到代码。先在 Lovable 里把项目连上 GitHub，再从 GitHub 拿。")
    if not at:
        return msg("这不像一个项目的网址。它长这样：https://github.com/名字/项目")
    with ONE:
        if busy():
            return None if NOW["at"] == at else msg("另一个项目还在下载，等它好了再拿这个。")
        code = Path.home() / "code"
        code.mkdir(exist_ok=True)
        base = re.sub(r"[^\w.-]+", "-", at.rsplit("/", 1)[1]).strip(".-") or "project"
        for n in ("", *(f"-{i}" for i in range(2, 100))):
            path = code / (base + n)
            if not path.exists():
                break
            if codehost.project_at(codehost.git(path, "config", "--get", "remote.origin.url")[1]) == at and (path / ".git").exists():
                NOW.clear()
                NOW.update(at=at, path=str(path))  # he has it already: this one, not a second copy
                return None
        NOW.clear()
        NOW.update(at=at, part=str(code / f".{base}{n}.coming"))
        threading.Thread(target=_bring, args=(at, Path(NOW["part"]), path), daemon=True).start()
    return None


def _bring(at, part, path):
    """Beside its place first, there under its name only when it is whole."""
    try:
        if part.exists():  # of one that was cut off
            store.wipe(part)
        why = codehost.fetch(at, part)
        if not why:
            store.patient(lambda: part.rename(path), 20)
    except Exception as e:  # noqa: BLE001  whatever it is, the page waits for an answer
        why = msg("下载到一半断了：{why}", why=str(e)[-200:])
    if why and part.exists():
        store.wipe(part)
    NOW.update({"why": why} if why else {"path": str(path)})


def coming():
    """How far it is: mb so far; at the end path, or why."""
    size = 0
    for at, _, files in os.walk(NOW.get("part", "")) if busy() else ():
        for f in files:
            with contextlib.suppress(OSError):
                size += os.path.getsize(os.path.join(at, f))
    return {"on": busy(), "mb": round(size / 1e6, 1), "path": NOW.get("path"), "why": NOW.get("why")}
