"""His documents: the one place that says which documents a project has, what each is, the pictures it carries, its
versions, and how one is kept as a PDF. Module documents. Every drawer of the board's documents page (the version
history, what AIs made for him, the agreed records, the documents for others) is listed and opened through here;
its languages come from module translations, which uses this module (never the other way round).

A document is one original. Its versions are the version history's (git) commits that changed it; its languages are
translations of it (module translations); its formats are made when he keeps it (the page draws it; a PDF is printed
here by Chrome or Edge on this computer). Nothing here judges meaning: listing files, reading a version, printing.
"""
import base64
import re
import subprocess
import tempfile
import shutil
import time
from pathlib import Path
from urllib.parse import unquote

import flowhome

OUTPUT = "output"  # what an AI made for him to look at (a picture, a draft, a report)
REPORTS = "flow/health/"  # the health checkers' reports, each word for word; opened from a module's details
AGREED = {"decisions": "flow/decisions.md", "lessons": "flow/lessons.md", "how": "flow/how-we-build.md",
          "overview": "flow/overview.md"}
RULES = "flow-rules"  # the rules page's id among his documents
PRINCIPLES = "flow-principles"  # why each engineering principle (the health page explains them from it)
CHAT_RULES = "flow-chat-rules"  # how an AI behaves in a chat project (his decision 38)
PLUGIN_DOCS = {RULES: "RULES.md", PRINCIPLES: "principles.md", CHAT_RULES: "CHAT.md"}  # flow's own documents he reads
TEXT = (".md", ".markdown", ".html", ".htm", ".txt", ".docx", ".pdf")  # documents made to be read as words, whatever the format: read in a language
WORDS = (".md", ".markdown", ".html", ".htm", ".txt")  # of those, the ones the page shows from their text (the others it draws from the file)
PICTURES = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".gif": "image/gif", ".webp": "image/webp",
            ".svg": "image/svg+xml"}  # the pictures a document can carry: listed under it, put into it when shown or kept
TABLES = (".csv", ".tsv", ".xlsx", ".xls", ".pptx", ".ppt", ".doc")  # documents too: tables, slides, old Word
MEDIA = (".mp3", ".m4a", ".wav", ".mp4", ".mov", ".webm")
OUTWARD = "flow/outward.md"  # which files are for others, as the project's AI judged: one path (a file or a folder) per "- " line
FOR_AIS = ("AGENTS.md", "CLAUDE.md", "GEMINI.md", "SKILL.md")  # instructions to AIs, not documents of his
HISTORY = 60  # versions listed for one document, newest first


def files_in(root, folder):
    """Every file under a folder of the project, its path in the project; hidden ones (.git, .DS_Store) left out."""
    if not (root / folder).is_dir():
        return []
    return sorted(str(f.relative_to(root)) for f in (root / folder).rglob("*")
                  if f.is_file() and not any(x.startswith(".") for x in f.relative_to(root).parts))


_TIMES = {}


def changed(root):
    """A function path -> when that file last changed: its newest commit (a copied or cloned project gives every file
    the day of the copy), or the file's own time while it has changes not committed yet, or outside git."""
    root = Path(root)
    head = git(root, "rev-parse", "HEAD").strip()
    if _TIMES.get(str(root), ("",))[0] != head or not head:
        times, t = {}, 0
        for line in git(root, "-c", "core.quotepath=off", "log", "--format=@%ct", "--name-only", "--no-renames").splitlines() if head else []:
            if re.fullmatch(r"@\d+", line):
                t = int(line[1:])
            elif line:
                times.setdefault(line, t)
        _TIMES[str(root)] = (head, times)
    times = _TIMES[str(root)][1]
    dirty = {x[3:] for x in git(root, "status", "--porcelain", "-z", "-uno", "--no-renames").split("\0")}
    return lambda path: times[path] if path in times and path not in dirty else (root / path).stat().st_mtime


def outward(root):
    """The paths of the documents for others: what flow/outward.md names (the AI's judgment), else README and docs/.
    Only kinds he can read, look at or listen to: no program file, no leftovers of one."""
    root = Path(root)
    try:
        names = re.findall(r"^\s*[-*]\s+`?([^`\n（]+?)`?\s*(?:（.*)?$", (root / OUTWARD).read_text(encoding="utf-8"), re.M)  # not shown to him
    except OSError:
        names = ["README.md", "docs"]
    out = []
    for n in names:
        n = n.strip().strip("/")
        inside = (root / n).resolve().is_relative_to(root.resolve())
        out += [] if not inside else [n] if (root / n).is_file() else files_in(root, n)
    return [p for p in dict.fromkeys(out) if p.lower().endswith((*TEXT, *TABLES, *PICTURES, *MEDIA))]


def rest(root):
    """Every other document of the project, wherever it sits: the kinds of TEXT and TABLES among the files git knows
    or would take (nothing ignored), without flow's own records, what docs() lists, and instructions to AIs. A big
    project has over a thousand, so the board asks for these only when he opens Documents."""
    root = Path(root)
    listed = {d["path"] for d in docs(root)}
    names = git(root, "ls-files", "-z", "-co", "--exclude-standard").split("\0")
    when = changed(root)
    return [{"id": p, "path": p, "group": "rest", "text": is_text(p), "t": when(p)} for p in sorted(set(names))
            if p.lower().endswith((*TEXT, *TABLES)) and p not in listed and not p.startswith(("flow/", OUTPUT + "/"))
            and p.split("/")[-1] not in FOR_AIS and (root / p).is_file() and not (root / p).is_symlink()]


def has(root, doc):
    """Whether doc is one of his documents, by the id the lists give it, or a health report: what the board may open."""
    return bool(re.fullmatch(REPORTS + r"[\w-]+\.md", doc)) or any(d["id"] == doc for d in docs(root)) or any(d["id"] == doc for d in rest(root))


def path_of(doc):
    """A document's path in the project ("decisions" and the other agreed records by their id)."""
    return AGREED.get(doc, doc)


def is_text(doc):
    """Whether a document is made to be read as words (md, txt, a web page, Word, PDF): read in his language."""
    return doc in PLUGIN_DOCS or path_of(doc).lower().endswith(TEXT)


def docs(root):
    """His documents (the board's pages only draw what this says):
    group: the version history (CHANGELOG.md, shown first), what AIs made for him (output: output/, newest first),
    the agreed records (agreed) or the documents for others (outward()); every other one is in rest();
    text: made to be read as words (is_text); flow: one of flow's own documents (it lives in the plugin);
    t: when it last changed (changed()).
    A document for others carries the pictures beside it: pictures in the same folder as one or more documents in
    words belong to them (pics on the document, of on the picture) and are not listed on their own; a picture in a
    folder without one is a document by itself. What AIs made for him is each one thing on its own."""
    root = Path(root)
    when = changed(root)
    out = [{"id": "CHANGELOG.md", "path": "CHANGELOG.md", "group": "history"}] if (root / "CHANGELOG.md").is_file() else []
    out += sorted(({"id": p, "path": p, "group": "output"} for p in files_in(root, OUTPUT)), key=lambda d: -when(d["path"]))
    out += [{"id": k, "path": v, "group": "agreed"} for k, v in AGREED.items() if (root / v).is_file()]
    out += [{"id": k, "path": v, "group": "agreed", "flow": True} for k, v in PLUGIN_DOCS.items()]
    others = [{"id": p, "path": p, "group": "outward"} for p in outward(root)]
    texts = {}
    for d in others:
        if is_text(d["id"]):
            texts.setdefault(str(Path(d["path"]).parent), []).append(d["id"])
    for d in others:
        folder = str(Path(d["path"]).parent)
        if Path(d["path"]).suffix.lower() in PICTURES and texts.get(folder):
            d["of"] = texts[folder]
        elif d["id"] in texts.get(folder, []):
            d["pics"] = [x["id"] for x in others if str(Path(x["path"]).parent) == folder and Path(x["path"]).suffix.lower() in PICTURES]
    out += others
    for d in out:
        d["text"] = is_text(d["id"])
        if not d.get("flow"):
            d["t"] = when(d["path"])
    return out


def git(root, *args, binary=False):
    r = subprocess.run(["git", *args], cwd=root, capture_output=True)
    return r.stdout if binary else r.stdout.decode("utf-8", "replace") if r.returncode == 0 else ""


def history(root, doc):
    """A document's versions, newest first: [{v, t}] from the version history (every commit that changed it, across
    renames). Flow's own documents and files never committed have none."""
    if doc in PLUGIN_DOCS:
        return []
    out = []
    for line in git(root, "log", "--follow", f"-n{HISTORY}", "--format=%H %ct", "--", path_of(doc)).splitlines():
        v, t = (line.split() + ["0"])[:2]
        out.append({"v": v[:12], "t": int(t)})
    return out


def version_ok(v):
    return bool(re.fullmatch(r"[0-9a-f]{7,40}", v or ""))


def at(root, path, v):
    """A file of the project as it was in version v (bytes), or None when it did not exist then. The path is the one
    it has now; a document renamed since is followed back."""
    if not version_ok(v):
        return None
    data = git(root, "show", f"{v}:{path}", binary=True)
    if data:
        return data
    for line in git(root, "log", "--follow", "--name-only", "--format=", "--", path).splitlines():  # its older names
        data = line.strip() and git(root, "show", f"{v}:{line.strip()}", binary=True)
        if data:
            return data
    return None


def paths_at(root, v, folder):
    """The files under a folder of the project in version v."""
    return git(root, "ls-tree", "-r", "--name-only", v, "--", folder).splitlines() if version_ok(v) else []


def remove_output(root, doc):
    """Take something an AI made for the owner out of output/ (swiped away on the board): take_out's answers."""
    return take_out(root, doc, f"board: output {doc} removed by the owner") if doc in {d["id"] for d in docs(root) if d["group"] == "output"} else "gone"


def take_out(root, doc, message):
    """Take one file out of a project so that it can always be brought back: "ok", or "failed" (it is still there).
    In a repository the removal is committed on its own (only that path, whatever else is in progress) and the version
    history keeps the file. What the history does not hold as it is now is first put into the removed/ folder of flow's
    home (~/.flow3), under the project's folder and the time."""
    root = Path(root)
    def git(*args):
        return subprocess.run(["git", *args, "--", doc], cwd=root, capture_output=True).returncode == 0
    tracked = git("ls-files", "--error-unmatch")
    keep = None
    if not tracked or not git("diff", "--quiet", "HEAD"):
        keep = flowhome.HOME / "removed" / root.name / time.strftime("%Y%m%d-%H%M%S") / doc
        try:
            keep.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(root / doc, keep)
        except OSError:
            return "failed"
    if not tracked:
        try:
            (root / doc).unlink()
        except OSError:
            return "failed"
        return "ok"
    if git("rm", "-q", "-f") and git("commit", "-q", "-m", message):
        return "ok"
    git("reset", "-q")  # a merge in progress, a hook that refused: the file back as it was
    if keep:
        shutil.copy2(keep, root / doc)
    else:
        git("checkout", "-q")
    return "failed"


# where a document names a picture beside it: src="a.png", srcset="a.png 1x, b.png 2x", url(a.png) in its styles,
# ![words](a.png) in markdown. Addresses (https:, data:, #, /…) are left alone.
NOT_HERE = r'(?!https?:|data:|#|/)'
REFS = [re.compile(r'(\bsrc=["\'])' + NOT_HERE + r'([^"\']+)()(?=["\'])', re.I),
        re.compile(r'(url\(\s*["\']?)' + NOT_HERE + r'([^"\')\s]+)()(?=["\']?\s*\))', re.I),
        re.compile(r'(!\[[^\]]*\]\(\s*<?)' + NOT_HERE + r'([^)\s>]+)()', re.I)]
SRCSET = re.compile(r'(\bsrcset=)(["\'])([^"\']+)\2', re.I)


def with_pictures(root, path, text, v=None):
    """A document in words (html or md, the original or a translation of it) carrying its pictures: each picture in
    the project it names beside the original (path) is put into the text itself, the way a saved web page or an email
    carries its pictures; in version v, the pictures as they were then. What the page shows and what he keeps both
    come from here, so a kept document opened on its own has every picture. Anything else stays as written."""
    root = Path(root).resolve()
    here = (root / path).parent
    def data(ref):
        f = (here / unquote(ref.split("#")[0].split("?")[0])).resolve()
        kind = PICTURES.get(f.suffix.lower())
        if not kind or not f.is_relative_to(root):
            return None
        raw = at(root, str(f.relative_to(root)), v) if v else (f.read_bytes() if f.is_file() else None)
        return f"data:{kind};base64,{base64.b64encode(raw).decode()}" if raw else None
    for rx in REFS:
        text = rx.sub(lambda m: m[1] + (data(m[2]) or m[2]) + m[3], text)
    def srcset(m):
        parts = []
        for item in m[3].split(","):
            bits = item.strip().split(None, 1)
            if bits and re.match(NOT_HERE, bits[0]):
                bits[0] = data(bits[0]) or bits[0]
            parts.append(" ".join(bits))
        return f"{m[1]}{m[2]}{', '.join(parts)}{m[2]}"
    return SRCSET.sub(srcset, text)


BROWSERS = ["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
            "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
            "/Applications/Chromium.app/Contents/MacOS/Chromium",
            "google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "microsoft-edge",
            r"C:\Program Files\Google\Chrome\Application\chrome.exe", r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"]


def browser():
    """Chrome, Edge or Chromium on this computer (what prints a page as a PDF), or None."""
    for b in BROWSERS:
        found = b if Path(b).is_file() else shutil.which(b)
        if found:
            return found
    return None


def pdf_of(html):
    """A web page (bytes, everything inside it) printed as a PDF by the browser on this computer, the way Chrome's
    「打印 → 存储为 PDF」 does: bytes, or None when no such browser is here. Scripts in the page never run."""
    exe = browser()
    if not exe:
        return None
    seal = b'<meta http-equiv="Content-Security-Policy" content="script-src \'none\'">'  # the browser's own switch for scripts stops printing too
    m = re.search(rb"<head[^>]*>", html, re.I) or re.search(rb"<!doctype[^>]*>", html, re.I)
    html = html[:m.end()] + seal + html[m.end():] if m else seal + html
    with tempfile.TemporaryDirectory(prefix="flow-pdf-") as tmp:
        page, out = Path(tmp) / "page.html", Path(tmp) / "page.pdf"
        page.write_bytes(html)
        try:
            subprocess.run([exe, "--headless=new", "--disable-gpu", "--no-first-run", "--no-default-browser-check",
                            f"--user-data-dir={tmp}/profile", "--no-pdf-header-footer",
                            "--run-all-compositor-stages-before-draw", "--virtual-time-budget=4000",
                            f"--print-to-pdf={out}", page.as_uri()], capture_output=True, timeout=120)
        except (OSError, subprocess.TimeoutExpired):
            return b""  # it did not come to an end: nothing was made
        return out.read_bytes() if out.is_file() and out.stat().st_size else b""
