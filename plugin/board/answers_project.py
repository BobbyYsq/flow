"""What the page asks about projects and their files: the list, one project, a task, a document and its versions, his files,
adding and taking off a project, its web product, its backup (module answers-project). Each answer is one function, (h, pid, q) for what the
page reads and (h, pid, body) for what he does: h is the open request (server.Handler), h.send and h.send_file answer it.
LOOK, DO and TAKE (h, pid, name, bytes: a file he sends) at the end say which address each one is; the page calls them by it (plugin/board/*.js)."""
import threading
from pathlib import Path

import backup  # (server.py put plugin/scripts on the path)
import chatproj
import codehost
import conversation
import docmake
import documents
import docversions
import projectlist
import taskwork
import language
import longrun
import newproject
import printer
import remote
from boarddata import doc as doc_text, doc_file, home_data, langs, KINDS, project_files
from flowhome import PORT
from home import add_project as home_add_project, project, remove_project, set_web
from uploads import upload_path
from msg import refusal, refused


def his_file(kind, pid, f):
    """One of his files by what the page calls it, or None: an attachment he sent (file), a file he put into a chat
    project (chat-file), one of his documents exactly as the document list names it, made by an AI for him (output/)
    written for others, or any other document of the project (doc)."""
    if kind == "file":
        return upload_path(pid, f) if project(pid) else None
    if kind == "chat-file":
        return chatproj.file_path(pid, f) if chatproj.is_chat(pid) else None
    if kind == "doc-file":
        p = project(pid)
        ok = p and f not in documents.PLUGIN_DOCS and documents.has(p["path"], f)
        return Path(p["path"]) / f if ok else None
    return None


def add_project(path_text, name_text, kind=""):
    """His 「添加项目」: the folder (module project-new makes a new one; a new chat project's files are made by module
    chat-project), then onto the board's list with its kind (module board-home): of a folder he names, the kind it already
    is, nothing in it touched."""
    kind = "chat" if kind == "chat" else ""
    if kind and path_text.strip():  # making one would save everything in that folder as its own
        return refusal("聊天项目只能新建：填名字就行")
    path, why = newproject.create(path_text, name_text)
    if why:
        return refused(why)
    if kind:
        chatproj.create(path)
    kind = projectlist.kind_of(path)
    pid = home_add_project(path, language.language(), kind)
    if pid:
        conversation.unsent(pid)  # taken off by a flow from before `remove` did this: its lines still wait there
    return {"id": pid, "kind": kind} if pid else refusal("这个项目已经在看板上了")


def home(h, pid, q):
    """The home page: every project."""
    return h.send(200, home_data())


def one_project(h, pid, q):
    """One project's page."""
    data = KINDS[projectlist.kind(project(pid))][0](pid)
    return h.send(200, data) if data else h.send(404, {"error": "no such project"})


def task(h, pid, q):
    """One task."""
    p = project(pid)
    t = taskwork.task(p["path"], q.get("t", [""])[0], *langs(p)) if p else None
    return h.send(200, t) if t else h.send(404, {"error": "no such task"})


def doc(h, pid, q):
    """One of his documents, as written or in a language it was translated into."""
    p = project(pid)
    d = q.get("d", [""])[0]
    lang, v = q.get("lang", [""])[0], q.get("v", [""])[0]
    if not p or not documents.has(p["path"], d) or (v and not docversions.version_ok(v)):
        return h.send(404, {"error": "no such doc"})
    return h.send(200, doc_text(p["path"], d, lang, v))


def versions(h, pid, q):
    """A document's versions, newest first."""
    p = project(pid)
    return h.send(200, {"versions": documents.history(p["path"], q.get("d", [""])[0]) if p else []})


def file(kind):
    """The answer that sends one of his files of this kind, for the page to show (his_file)."""
    return lambda h, pid, q: h.send_file(his_file(kind, pid, q.get("f", [""])[0]))


def files(h, pid, q):
    """Every other document of the project."""
    return h.send(200, {"files": project_files(pid)})


def doc_file_any(h, pid, q):
    """A document's file: as it is now, or in a language or an older version."""
    return doc_file_then(h, pid, q) if q.get("lang", [""])[0] or q.get("v", [""])[0] else file("doc-file")(h, pid, q)


def doc_file_then(h, pid, q):
    """A document in a language or an older version."""
    p, d, v = project(pid), q.get("f", [""])[0], q.get("v", [""])[0]
    if not p or not his_file("doc-file", pid, d) or (v and not docversions.version_ok(v)):
        return h.send(404, {"error": "gone"})
    name, data = doc_file(p["path"], d, q.get("lang", [""])[0], v)
    return h.send_file(None, name, data)


def backup_about(h, pid, q):
    """Where its copy goes."""
    return h.send(200, backup.about(project(pid)["path"])) if project(pid) else h.send(404, {"error": "no such project"})


def output_remove(h, pid, body):
    """He swiped away something an AI made for him (both kinds of project)."""
    p = project(pid)
    return h.send(200, {"result": documents.remove_output(p["path"], str(body.get("f", ""))) if p else "gone"})


def web(h, pid, body):
    """产品网页: this project's own web product handed on to his devices (Tailscale serve), or stopped."""
    p = project(pid)
    try:
        port = int(body.get("port") or 0)
    except (TypeError, ValueError):
        port = -1
    if not p or not 0 <= port <= 65535 or port == PORT or remote.boards(port, PORT):
        return h.send(400, refusal("这个端口不能用：填产品网页在这台电脑上用的端口，例如 8787"))
    if not port:
        set_web(pid, 0)
        return h.send(200, {"result": "ok", "url": ""})
    done, said = remote.serve(port)
    if not done:
        return h.send(200, {"result": "failed", "why": said})
    set_web(pid, port)
    return h.send(200, {"result": "ok", "url": said, "said": remote.try_it(said)})


def backup_do(h, pid, body):
    """His project's copy somewhere else: choose the place, copy now, stop (module backup)."""
    at = (project(pid) or {}).get("path", "")
    if at and chatproj.is_chat(pid) and body.get("do") != "off":
        chatproj.save_all(pid)
    return h.send(200, backup.act(at, *(str(body.get(k) or "") for k in ("do", "where", "key")))) if at else h.send(404, {"error": "no such project"})


def add(h, pid, body):
    """「添加项目」."""
    res = add_project(str(body.get("path", "")), str(body.get("name", "")), str(body.get("kind", "")))
    return h.send(200 if "id" in res else 400, res)


def repos(h, pid, q):
    """The websites a project can be brought from; with one named, his projects there."""
    return h.send(200, _repos(q["host"][0]) if q.get("host", [""])[0] in codehost.HOSTS else {"hosts": codehost.about()})


def repos_with(h, pid, body):
    """The same, with a key he just pasted."""
    host = body.get("host")
    return h.send(200, _repos(host, str(body.get("key") or ""))) if host in codehost.HOSTS else h.send(400, {"error": "no such host"})


def _repos(host, key=""):
    found, why = codehost.repos(host, key)
    return {"said": why} if why else {"repos": found}


def bring(h, pid, body):
    """A project from there begins to come (module project-new); asked again, how far it is."""
    why = newproject.bring(str(body.get("from") or ""))
    return h.send(200, {"said": why} if why else newproject.coming())


def remove(h, pid, body):
    """Off the board, no file deleted; what its AI is doing or holds now is stopped first."""
    if conversation.stop(pid) == "not stopped":
        return h.send(200, {"result": "not stopped"})  # still on the board: its AI would run on unseen
    conversation.unsent(pid)
    remove_project(pid)
    return h.send(200, {"result": "ok"})


def pdf(h, pid, name, page):
    """A page he keeps as a PDF: the page as the viewer made it, printed here by a browser (module pdf-browser). None
    here yet, a computer that got this version by an update a moment ago: it is fetched now, and he is told how far it is."""
    exe = printer.browser()
    if not exe:
        if printer.coming() is None:
            threading.Thread(target=printer.fetch, daemon=True).start()
        return h.send(200, refusal("正在准备存 PDF 要用的东西，不用你装（{n}%）。过一会儿再点一次；一直停在 0 就是没连上网。", n=printer.coming() or 0))
    if lacks := printer.lacks():
        return h.send(200, refusal("这台 Linux 还缺几样系统零件，存不了 PDF。把这句话发给 AI，让它帮你装：{names}", names=" ".join(lacks)))
    made = docmake.pdf_of(page, exe)
    return h.send(200, made, "application/pdf") if made else h.send(200, refusal("没印成 PDF，再试一次。"))


def long_run(h, pid, q):
    """How the project goes in the long run: the six on top and every vital sign; at: the counting the page has already."""
    if not project(pid):
        return h.send(404, {"error": "no such project"})
    at = q.get("at", ["0"])[0]
    return h.send(200, longrun.shown(pid, float(at) if at.replace(".", "", 1).isdigit() else 0))


LOOK = {"/api/home": home,
        "/api/longrun": long_run,
        "/api/project": one_project,
        "/api/task": task,
        "/api/doc": doc,
        "/api/versions": versions,
        "/api/backup": backup_about,
        "/api/repos": repos, "/api/bring": lambda h, pid, q: h.send(200, newproject.coming()),
        "/api/files": files, "/api/file": file("file"), "/api/chat-file": file("chat-file"), "/api/doc-file": doc_file_any}
DO = {"/api/output/remove": output_remove,
      "/api/web": web,
      "/api/backup": backup_do,
      "/api/add": add,
      "/api/repos": repos_with, "/api/bring": bring,
      "/api/remove": remove}
TAKE = {"/api/pdf": (pdf, lambda name: refusal("太大了，印不成 PDF"))}
