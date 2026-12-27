"""A new project's folder, made when he adds a project on the board by name only (module project-new): checked,
created under ~/code, a git repository started in it. Putting the folder on the board's list is module board-home."""
import os
import re
import shutil
import subprocess
from pathlib import Path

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
        why = r.stderr.strip()[-200:] if r.returncode else ""
    except OSError as e:
        why = str(e)
    if why:  # without it nothing could ever be undone: no project rather than one like that
        shutil.rmtree(path)
        return None, msg("项目没建成：Git 没跑起来（{why}）", why=why)
    return path, None
