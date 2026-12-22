"""flow's board: a front end only.

It shows the project's flow files and passes his words to the project's AI chat (Claude Code or Codex, his choice),
streaming the reply back. Only HTTP lives here (module board-server): the page's data is module board-data
(boarddata.py); sending, stopping, a new conversation and what waits for a chat's turn are module board-conversation
(conversation.py, chatjobs.py; it asks a background chat each time, module ai-tools, and runs a turn itself,
module codex-turn); turning chat records into page lines is module board-chatlog; ~/.flow3 files are module
board-home; a new project's folder is module project-new. This file starts the background loops those modules own.

Home: ~/.flow3 (FLOW3_HOME): projects.json, settings.json, token, chats/<project>/.
Access: a token given once as ?token= and kept in a cookie; listens on localhost and his Tailscale address.
"""
import html
import json
import mimetypes
import os
import re
import sys
import threading
import time
import traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import quote, unquote, parse_qs, urlparse

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import ais  # noqa: E402
import ais_models  # noqa: E402
import ais_keys  # noqa: E402
import words  # noqa: E402
import language  # noqa: E402
import flowfiles  # noqa: E402
import quota  # noqa: E402
import documents  # noqa: E402
import translations  # noqa: E402
import remote  # noqa: E402
import login  # noqa: E402
import publicdoor  # noqa: E402
import backup  # noqa: E402
import ais_setup  # noqa: E402
import feedback  # noqa: E402
import flowhome  # noqa: E402
import store  # noqa: E402
import uninstall  # noqa: E402
import update  # noqa: E402
import chatlist  # noqa: E402
import conversation  # noqa: E402
import chatjobs  # noqa: E402
import newproject  # noqa: E402
import chatproj  # noqa: E402
import tools  # noqa: E402
import turns  # noqa: E402
from chatlog import chat_entries, log_append  # noqa: E402
from home import (IMAGES, UPLOAD_COUNT, UPLOAD_DAYS, UPLOAD_MAX, add_project as home_add_project, project_key, set_web, cleaner, drop_ai, efforts, models, project,  # noqa: E402
                  projects, remove_project, roles, save_upload, set_role, session, shown_name, token,
                  upload_path)
from boarddata import (BOARD, ai_states, doc as doc_text, doc_file, home_data, langs, language_preview, project_data, project_files,  # noqa: E402
                       version, board_words)
from msg import msg  # noqa: E402
from flowhome import PORT  # noqa: E402

USAGE_CACHE, USAGE_LOCK = {}, threading.Lock()


STATIC = {"/manifest.webmanifest": ("manifest.webmanifest", "application/manifest+json"),
          "/icon-180.png": ("icon-180.png", "image/png"), "/logo.svg": ("logo.svg", "image/svg+xml"), "/wordmark.svg": ("wordmark.svg", "image/svg+xml"), "/favicon.png": ("favicon.png", "image/png"), "/icon-512.png": ("icon-512.png", "image/png"),
          "/elk.js": ("vendor/elk.bundled.js", "text/javascript"),
          "/idiomorph.js": ("vendor/idiomorph.min.js", "text/javascript"),
          # what the viewer draws files with, loaded only when such a file is opened (viewer.js)
          "/pdf.js": ("vendor/pdf.min.mjs", "text/javascript"), "/pdf.worker.js": ("vendor/pdf.worker.min.mjs", "text/javascript"),
          "/xlsx.js": ("vendor/xlsx.full.min.js", "text/javascript"), "/jszip.js": ("vendor/jszip.min.js", "text/javascript"),
          "/qrcode.js": ("vendor/qrcode.mjs", "text/javascript"),
          "/docx.js": ("vendor/docx-preview.min.js", "text/javascript")}


PAGE_FILE = re.compile(r"^/board/([a-z]+\.(?:js|css))$")


def page_version():
    """When the page last changed, any of its files: an open page reloads itself when this moves (a change to one of
    its scripts alone must reach a phone left open too)."""
    return str(max(f.stat().st_mtime for f in BOARD.iterdir() if f.suffix in (".html", ".js", ".css")))


NAME = re.compile(r"^[\w.\-]{1,64}$")
SHOWN = {*IMAGES.values(), "image/svg+xml", "application/pdf", "text/plain", "text/markdown"}  # files opened in the page (svg: a logo, shown as a picture; see send_file)


ROLES = ("developer", "checker")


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


def drop_web(port):
    """A port no project's 产品网页 uses any more is no longer handed on to his devices; one another project still
    uses stays (two projects may name the same web product)."""
    if port and not any(x.get("web_port") == port for x in projects()):
        remote.serve(port, on=False)


def refused(m):
    """An error answer the page shows in his language (m: a msg, whose Chinese original is the key into the word lists)."""
    return {"error": m["text"], "key": m["key"], "vars": m["vars"]}


def refusal(key, **values):
    return refused(msg(key, **values))


def add_project(path_text, name_text, kind=""):
    """His 「添加项目」: the folder (module project-new makes a new one; a chat project is always new, its files made by
    module chat-project), then onto the board's list with its kind (module board-home)."""
    kind = "chat" if kind == "chat" else ""
    if kind and path_text.strip():
        return refusal("聊天项目只能新建：填名字就行")
    path, why = newproject.create(path_text, name_text)
    if why:
        return refused(why)
    if kind:
        chatproj.create(path)
    pid = home_add_project(path, language.language(), kind)
    return {"id": pid} if pid else refusal("这个项目已经在看板上了")


class Handler(BaseHTTPRequestHandler):
    server_version = "flow-board"

    def log_message(self, *args):
        pass

    def handle_one_request(self):
        try:
            super().handle_one_request()
        except store.Broken as e:  # nothing was changed: he is told which file, instead of an empty board
            self.send(500, refusal("flow 存东西的一个文件坏了，读不出来：{file}。flow 没有改动它。把它修好，或者挪走它，flow 会重新建一个空的。", file=flowhome.tilde(e.path)))

    def authed(self):
        q = parse_qs(urlparse(self.path).query)
        tok = token()
        if q.get("token", [""])[0] == tok:
            return "new"
        cookie = self.headers.get("Cookie") or ""
        return "ok" if f"flow3={tok}" in cookie else ""

    def not_in(self, url):
        said = words.word("请用带口令的地址打开看板（在电脑终端里运行 {cmd} 可以看到）。", cmd="\0")  # \0: where the command goes
        return self.send(401, "<meta name=viewport content='width=device-width'><p style='font:17px -apple-system;padding:2em'>"
                              + html.escape(said).replace("\0", "<code>python3 ~/.flow3/plugin/install.py url</code>"),
                         "text/html; charset=utf-8")

    def send(self, code, body, ctype="application/json; charset=utf-8", extra=None):
        if isinstance(body, (dict, list)):
            body = json.dumps(body, ensure_ascii=False)
        data = body.encode("utf-8") if isinstance(body, str) else body
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        extra = dict(extra or {})
        self.send_header("Cache-Control", extra.pop("Cache-Control", "no-store"))
        for k, v in extra.items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(data)

    def send_file(self, f, name=None, data=None):
        """One of his files for the page (a path, or its name and bytes): shown when the page can show it safely, else
        downloaded."""
        if not f and data is None:
            return self.send(404, {"error": "gone"})
        name, data = (name, data) if data is not None else (f.name, f.read_bytes())
        ctype = mimetypes.guess_type(name)[0] or ""
        if ctype not in SHOWN:  # anything that could run in the page (html) is downloaded, never opened here
            return self.send(200, data, "application/octet-stream", {
                "Content-Disposition": "attachment; filename*=UTF-8''" + quote(shown_name(name)), "X-Content-Type-Options": "nosniff"})
        # an svg can carry a script: the page shows it as a picture (<img>, where scripts never run), and this header
        # keeps one opened on its own from running anything either
        guard = {"Content-Security-Policy": "default-src 'none'; style-src 'unsafe-inline'; img-src data:; sandbox"} if ctype == "image/svg+xml" else {}
        return self.send(200, data, ctype, {"Cache-Control": "private, max-age=86400", "X-Content-Type-Options": "nosniff", **guard})

    def do_GET(self):
        url = urlparse(self.path)
        own = PAGE_FILE.match(url.path)  # the page's own code and styles (plugin/board/*.js, *.css): public, as the plugin is
        if own and (BOARD / own[1]).is_file():
            return self.send(200, (BOARD / own[1]).read_bytes(), "text/css" if own[1].endswith(".css") else "text/javascript")
        if url.path in STATIC:
            name, ctype = STATIC[url.path]
            cache = {"Cache-Control": "max-age=31536000, immutable"} if name.startswith("vendor/") else None
            return self.send(200, (BOARD / name).read_bytes(), ctype, cache)
        auth = self.authed()
        if not auth:
            return self.not_in(url)
        extra = {"Set-Cookie": f"flow3={token()}; Path=/; Max-Age=31536000; SameSite=Lax; HttpOnly"} if auth == "new" else None
        q = parse_qs(url.query)
        pid = q.get("p", [""])[0]
        # one page per project: /p/<project> is the same page; the page reads the project from its address
        if url.path == "/" or (url.path.startswith("/p/") and NAME.match(unquote(url.path[3:]))):
            return self.send(200, chatproj.on_page((BOARD / "index.html").read_bytes()), "text/html; charset=utf-8", extra)
        if url.path == "/api/home":
            return self.send(200, home_data())
        if url.path == "/api/project":
            data = chatproj.data(pid) if chatproj.is_chat(pid) else project_data(pid)
            return self.send(200, data) if data else self.send(404, {"error": "no such project"})
        if url.path == "/api/task":
            p = project(pid)
            t = flowfiles.task(p["path"], q.get("t", [""])[0], *langs(p)) if p else None
            return self.send(200, t) if t else self.send(404, {"error": "no such task"})
        if url.path == "/api/doc":  # one of his documents, as written or in a language it was translated into
            p = project(pid)
            d = q.get("d", [""])[0]
            lang, v = q.get("lang", [""])[0], q.get("v", [""])[0]
            if not p or not documents.has(p["path"], d) or (v and not documents.version_ok(v)):
                return self.send(404, {"error": "no such doc"})
            return self.send(200, doc_text(p["path"], d, lang, v))
        if url.path == "/api/versions":  # a document's versions, newest first
            p = project(pid)
            return self.send(200, {"versions": documents.history(p["path"], q.get("d", [""])[0]) if p else []})
        if url.path == "/api/chat":
            conv = session(pid)
            entries, nxt, reset = chat_entries(pid, q.get("since", ["0"])[0], conv)
            rows = tools.running()
            return self.send(200, {"entries": entries, "next": nxt, "reset": reset, "running": conversation.busy(pid, rows), "took": conversation.took(pid),
                                   "open": conversation.held(pid, rows), "handover": bool(session(pid).get("handover_wanted")), "ai": conv["ai"],
                                   "queue": [{"id": conversation.qid(q), "text": q.get("text", ""), "files": q.get("files") or []} for q in session(pid).get("queue") or []],
                                   "with": conversation.chat_info(pid, rows)})
        if url.path == "/api/doc-file" and (q.get("lang", [""])[0] or q.get("v", [""])[0]):  # a document in a language or an older version
            p, d, v = project(pid), q.get("f", [""])[0], q.get("v", [""])[0]
            if not p or not his_file("doc-file", pid, d) or (v and not documents.version_ok(v)):
                return self.send(404, {"error": "gone"})
            name, data = doc_file(p["path"], d, q.get("lang", [""])[0], v)
            return self.send_file(None, name, data)
        if url.path in ("/api/file", "/api/doc-file", "/api/chat-file"):  # one of his files, for the page to show (his_file)
            return self.send_file(his_file(url.path[5:], pid, q.get("f", [""])[0]))
        if url.path == "/api/usage":  # every AI's quota for the rings; read at most once a minute (agy usage runs a program)
            with USAGE_LOCK:
                if time.time() - USAGE_CACHE.get("t", 0) > 60:
                    USAGE_CACHE.update(t=time.time(), rows=quota.usage())
                return self.send(200, {"rows": USAGE_CACHE["rows"]})
        if url.path == "/api/chats":  # the Claude and Codex chats working in this project's folder (his own too)
            return self.send(200, {"chats": chatlist.chats(pid, limit=200)})  # the page groups them by AI, 5 shown each
        if url.path == "/api/ais":  # each AI: can it be used here now, its version, its models for his account, last probes
            return self.send(200, {"ais": ai_states()})
        if url.path == "/api/remote":  # 「在手机上用」: the step he is at (module remote)
            return self.send(200, {**remote.status(PORT), "devices": login.devices() if remote.public() else 0})
        about = {"/api/files": lambda: {"files": project_files(pid)}, "/api/accounts": ais_setup.accounts, "/api/feedback": feedback.page, "/api/update": update.about, "/api/uninstall": uninstall.about}.get(url.path)
        if about:  # a page whose module says it all
            return self.send(200, about())
        if url.path == "/api/backup":
            return self.send(200, backup.about(project(pid)["path"])) if project(pid) else self.send(404, {"error": "no such project"})
        if url.path == "/api/language/preview":
            return self.send(200, language_preview(q.get("lang", [""])[0][:40] or language.language()))
        if url.path == "/api/words":
            return self.send(200, board_words(q.get("lang", [""])[0] or language.language()))
        if url.path == "/api/version":
            # page: the board page itself; an open page whose flow was updated reloads, so it never runs old code
            return self.send(200, {"v": version(pid or None), "page": page_version()})
        return self.send(404, {"error": "not found"})

    def do_POST(self):
        if self.authed() != "ok" or self.headers.get("X-Flow-Board") != "1":
            return self.send(401, {"error": "not allowed"})
        url = urlparse(self.path)
        try:
            n = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            return self.send(400, {"error": "bad body"})
        if url.path in ("/api/upload", "/api/chat-file", "/api/pdf"):  # raw bytes, a file's name in the address
            q = parse_qs(url.query)
            pid, name = q.get("p", [""])[0], q.get("name", ["file"])[0]
            if n > UPLOAD_MAX:
                self.close_connection = True  # the body is not read
                return self.send(413, refusal("太大了，印不成 PDF") if url.path == "/api/pdf" else
                                 refusal("「{name}」超过 {mb}MB，没加上。", name=name[:80], mb=UPLOAD_MAX // 1048576))
            if url.path == "/api/upload":  # one file he attached in the chat
                return self.send(200, {"f": save_upload(pid, name, self.rfile.read(n))}) if project(pid) else self.send(404, {"error": "no such project"})
            if url.path == "/api/chat-file":  # a file he puts into a chat project
                return self.send(200, dict(zip(("f", "kept"), chatproj.add_file(pid, name, self.rfile.read(n))))) if chatproj.is_chat(pid) else self.send(404, {"error": "not a chat project"})
            pdf = documents.pdf_of(self.rfile.read(n))  # a page he keeps as a PDF: the page as the viewer made it, printed here by Chrome or Edge
            if pdf is None:
                return self.send(200, refusal("这台电脑上没有 Chrome 或 Edge。装上 Chrome，就能存成 PDF。"))
            return self.send(200, pdf, "application/pdf") if pdf else self.send(200, refusal("没印成 PDF，再试一次。"))
        try:
            body = json.loads(self.rfile.read(min(n, 200_000)) or b"{}")
        except ValueError:
            return self.send(400, {"error": "bad body"})
        pid = str(body.get("p", ""))
        if url.path == "/api/say":
            text = str(body.get("text", "")).strip()
            names = [str(f) for f in body.get("files") or []]
            if len(names) > UPLOAD_COUNT:
                return self.send(400, refusal("一次最多 {n} 个附件。", n=UPLOAD_COUNT))
            files = [upload_path(pid, f) for f in names]
            if None in files:
                return self.send(400, refusal("附件「{name}」已经不在了（超过 {days} 天会清掉），拿掉它再发。", name=shown_name(names[files.index(None)]), days=UPLOAD_DAYS))
            if not text and not files:
                return self.send(400, {"error": "empty"})
            return self.send(200, {"result": conversation.say(pid, text[:20000], bool(body.get("take")), files=files,
                                                              queue=bool(body.get("queue")))})
        if url.path == "/api/queue":  # what he sent while the AI answered: take one back, or stop now so it goes at once
            if body.get("now"):
                return self.send(200, {"result": conversation.stop(pid)})
            return self.send(200, {"result": conversation.unqueue(pid, str(body.get("drop", "")))})
        if url.path == "/api/stop":
            return self.send(200, {"result": conversation.stop(pid)})
        if url.path == "/api/adopt":  # 「换成它」: a chat of the project's list (any AI's) becomes the board's chat for this project
            if not project(pid):
                return self.send(400, {"error": "no such project"})
            return self.send(200, {"result": conversation.adopt(pid, str(body.get("chat", "")), bool(body.get("take")))})  # anything but ok: nothing changed
        if url.path == "/api/probe":  # his 「检测」: one short read-only line to that AI with that model and effort
            ai, model, effort = body.get("ai"), str(body.get("model") or ""), str(body.get("effort") or "")
            if ai not in ais.entries() or (model and not ais.MODEL_NAME.fullmatch(model)) or (effort and effort not in ais_models.efforts_of(ai, model)):
                return self.send(400, {"error": "bad ai"})
            why = quota.refuse(ai)  # the same gate as a chat turn, asked here so its reason reaches him in his language
            if why:
                return self.send(200, {"s": "refused", "said": why})
            return self.send(200, ais_models.probe(ai, model, effort))
        if url.path == "/api/role":  # who fills a role, with which model and effort ("" = that AI's own default)
            role, ai = body.get("role"), body.get("ai")
            model, effort = str(body.get("model") or "").strip(), str(body.get("effort") or "").strip()
            if role not in ROLES or ai not in ais.entries() or not project(pid) or (model and not ais.MODEL_NAME.fullmatch(model)):
                return self.send(400, {"error": "bad role or ai"})
            entry = ais.entries()[ai]
            model = model if entry.get("model_arg") else ""  # a paid entry carries its own model
            effort = effort if effort in ais_models.efforts_of(ai, model) else ""
            why = ais_models.usable(ai, model)
            if why:  # an AI or model that cannot run here is never chosen
                return self.send(200, {"result": "unavailable", "why": why})
            if (roles(pid)[role], models(pid)[role], efforts(pid)[role]) == (ai, model, effort):
                return self.send(200, {"result": "ok"})
            if role == "developer":  # the chat now is parked; never while it works; held: his yes first (take)
                return self.send(200, {"result": conversation.switch_developer(pid, ai, model, effort, bool(body.get("take")))})
            set_role(pid, role, ai, model, effort)
            log_append(pid, {"who": "note", **msg("以后代码审查由 {ai} 来做。", ai=entry["name"] + "".join(f" · {x}" for x in (model, effort) if x))})
            return self.send(200, {"result": "ok"})
        if url.path.startswith("/api/chat-") and not chatproj.is_chat(pid):  # a chat project's own requests (module chat-project)
            return self.send(404, {"error": "not a chat project"})
        if url.path == "/api/chat-new":  # 「＋」: a new chat, the one now stays in the list
            return self.send(200, {"result": chatproj.new_chat(pid, bool(body.get("take")))})
        if url.path == "/api/chat-doc":  # his about text, instructions or what is remembered, written back whole
            which, text = str(body.get("doc", "")), str(body.get("text", ""))
            if len(text) > 100_000:
                return self.send(400, refusal("太长了，10 万字以内"))
            return self.send(200, {"result": chatproj.set_doc(pid, which, text)})
        if url.path == "/api/output/remove":  # he swiped away something an AI made for him (both kinds of project)
            p = project(pid)
            return self.send(200, {"result": documents.remove_output(p["path"], str(body.get("f", ""))) if p else "gone"})
        if url.path == "/api/chat-file/remove":
            return self.send(200, {"result": chatproj.remove_file(pid, str(body.get("f", "")))})
        if url.path == "/api/chat-note":  # 「…」: rename, hide, show
            return self.send(200, {"result": chatproj.note(pid, str(body.get("chat", "")), None if body.get("name") is None else str(body["name"]),
                                                           body.get("hidden"))})
        if url.path == "/api/handover":  # his 「交接」: a fresh chat continues from the files at once (a chat project: "chat", none)
            return self.send(200, {"result": conversation.handover(pid, bool(body.get("take")))})
        if url.path == "/api/apikey":  # one of his paid-API entries: saved, or deleted (his yes, decision 11)
            if body.get("delete"):
                ais_keys.delete_entry(str(body["delete"]))
                drop_ai("api:" + str(body["delete"]))
                return self.send(200, {"result": "ok"})
            e, why = ais_keys.from_page(body)
            return self.send(400, {"error": why["text"], "said": why}) if why else self.send(200, {"result": "ok", "entry": ais.shown(e)})
        if url.path == "/api/account":  # 「AI 账号」: install, sign in, or one real question (module ais-setup)
            return self.send(200, ais_setup.pressed(body))
        if url.path == "/api/feedback":  # 「反馈」: his yes or no, his own words, one taken back (module feedback)
            return self.send(200, feedback.act(body))
        if url.path == "/api/update":
            return self.send(200, update.act(body.get("do"), body.get("on")))
        if url.path == "/api/uninstall":  # 「卸载 flow」, after his yes
            return self.send(200, uninstall.start(body.get("all") is True, conversation.quiet()))
        if url.path == "/api/cap":  # his daily limit for one paid entry, changed on its own (decision 11: he sets it)
            try:
                cap = int(body.get("daily_tokens"))
            except (TypeError, ValueError):
                return self.send(400, refusal("每天上限要写数字"))
            if not 1 <= cap <= 10**10:
                return self.send(400, refusal("每天上限要大于 0"))
            if not ais_keys.set_cap(str(body.get("id") or ""), cap):
                return self.send(400, refusal("这条 API 密钥已经不在了"))
            with USAGE_LOCK:
                USAGE_CACHE.clear()  # the rings show the new limit at once
            return self.send(200, {"result": "ok"})
        if url.path == "/api/projectkey":  # a paid key he switches on or off for this project's own program (his yes, decision 11)
            eid = str(body.get("id") or "")
            if not any(e["id"] == eid and not ais.is_plan(e) for e in ais.paid()):  # (a plan's key is for coding tools only)
                return self.send(400, refusal("这条 API 密钥已经不在了"))
            project_key(pid, eid, bool(body.get("on")))
            return self.send(200, {"result": "ok"})
        if url.path == "/api/remote":  # one step of 「在手机上用」 done for him, or the address his phone scans
            do = body.get("do")
            if do == "address":
                at = remote.address(PORT)
                if not at:
                    return self.send(400, refusal("还没有手机能用的地址"))
                return self.send(200, {"url": at if remote.public() else f"{at}?token={token()}"})  # a public address asks for the password instead
            if do == "signout":
                login.sign_out_all()
                return self.send(200, {"said": None})
            if do == "install":
                return self.send(200, {"said": remote.install()})
            if do in ("login", "https", "wake"):
                {"login": remote.login, "https": lambda: remote.allow_https(PORT), "wake": remote.wake}[do]()
                return self.send(200, {"said": None})
            return self.send(400, {"error": "unknown"})
        if url.path == "/api/web":  # 产品网页: this project's own web product handed on to his devices (Tailscale serve), or stopped
            p = project(pid)
            try:
                port = int(body.get("port") or 0)
            except (TypeError, ValueError):
                port = -1
            if not p or not 0 <= port <= 65535 or port in (443, PORT):
                return self.send(400, refusal("这个端口不能用：填产品网页在这台电脑上用的端口，例如 8787"))
            old = p.get("web_port") or 0
            if not port:
                set_web(pid, 0)
                drop_web(old)
                return self.send(200, {"result": "ok", "url": ""})
            done, said = remote.serve(port)
            if not done:
                return self.send(200, {"result": "failed", "why": said})
            set_web(pid, port)
            if old != port:
                drop_web(old)
            return self.send(200, {"result": "ok", "url": said, "said": remote.try_it(said)})
        if url.path == "/api/backup":  # his project's copy somewhere else: choose the place, copy now, stop (module backup)
            at = (project(pid) or {}).get("path", "")
            return self.send(200, backup.act(at, *(str(body.get(k) or "") for k in ("do", "where", "key")))) if at else self.send(404, {"error": "no such project"})
        if url.path == "/api/language":
            lang = str(body.get("language") or language.DEFAULT_LANGUAGE)[:40]
            if "/" in lang or lang.startswith("."):
                return self.send(400, refusal("这个语言名字不能用"))
            language.set_language(lang)
            translations.render(lang)  # the rules page and skills every AI reads, in the language he now reads
            ticked = body["projects"] if isinstance(body.get("projects"), list) else None
            return self.send(200, {"result": "ok", "sent": chatjobs.translate_all(lang, language_preview(lang, ticked))
                                               if body.get("translate") else {}})
        if url.path == "/api/add":
            res = add_project(str(body.get("path", "")), str(body.get("name", "")), str(body.get("kind", "")))
            return self.send(200 if "id" in res else 400, res)
        if url.path == "/api/remove":  # off the board, no file deleted; what its AI is doing or holds now is stopped first
            if conversation.stop(pid) == "not stopped":
                return self.send(200, {"result": "not stopped"})  # still on the board: its AI would run on unseen
            web = (project(pid) or {}).get("web_port") or 0
            remove_project(pid)
            drop_web(web)  # its 产品网页 is no longer handed on to his devices (unless another project names it)
            return self.send(200, {"result": "ok"})
        return self.send(404, {"error": "not found"})


def listen(addr, port=PORT, handler=Handler):
    """One more address the board answers on."""
    try:
        s = ThreadingHTTPServer((addr, port), handler)
        s.handle_error = lambda *_: (traceback.print_exc(), feedback.error())
    except OSError as e:
        print(f"cannot listen on {addr}:{port}: {e}", file=sys.stderr, flush=True)
        return False
    threading.Thread(target=s.serve_forever, daemon=True).start()
    print(f"board on http://{addr}:{port}/", flush=True)
    return True


def serve():
    token()
    ais_setup.find_programs()
    turns.resume_all()
    threading.Thread(target=cleaner, daemon=True).start()  # attachments past their days (module board-home)
    threading.Thread(target=feedback.watch, daemon=True).start()
    threading.Thread(target=update.watch, args=(conversation.quiet,), daemon=True).start()
    threading.Thread(target=chatjobs.watch, daemon=True).start()  # what waits for a chat's turn (module board-conversation)
    on, awake = set(), False
    if not listen("127.0.0.1"):
        return 1
    if login.address():  # only once a password is set
        listen("127.0.0.1", publicdoor.ENTRANCE, login.entrance(Handler))
    try:
        while True:  # his network may come later than the board (he sets up his phone, the computer just started)
            on |= {a for a in remote.addresses()[1:] if a not in on and listen(a)}
            if not awake and remote.address(PORT):
                awake = True
                threading.Thread(target=remote.stay_awake, daemon=True).start()
            time.sleep(60)
    except KeyboardInterrupt:
        return 0


if __name__ == "__main__":
    os.umask(0o077)  # everything the board writes (his chats, AI output, settings) is readable by him only
    sys.exit(serve())
