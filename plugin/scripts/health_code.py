"""Part of the ruler (health.py): reads the code itself. Which of the project's own files each file uses (imports in
Python, JavaScript and styles, programs a Python file or a Mac, Linux or Windows script runs, files a page loads), how many lines and how much text a file has, and code repeated in three places or more (principle 5). It only reads.
"""
import ast
import hashlib
import re
import sys

JS = {".js", ".mjs", ".cjs", ".ts", ".mts", ".cts", ".tsx", ".jsx", ".wxs"}
STYLE = {".css", ".scss", ".less", ".wxss"}
SCRIPT = {".sh", ".bash", ".zsh", ".ps1", ".bat", ".cmd"}
PAGE = {".html", ".vue", ".svelte", ".wxml"}
NOCALLS = {".sql"}  # code that cannot call another module: counted for size only
READ = {".py"} | JS | STYLE | SCRIPT  # languages whose calls it can read whole (a page: unless it holds a program)
CODE = READ | PAGE | NOCALLS | {".go", ".rs", ".java", ".kt", ".swift", ".c", ".h", ".cpp", ".m", ".rb", ".php",
                                ".lua", ".dart", ".cs", ".scala", ".pl", ".ex"}
VENDOR = re.compile(r"(^|/)(vendor|node_modules|third_party|dist|build)/|\.min\.js$")
DUP_LINES = 8  # a piece of code: this many lines in a row the same (spaces ignored)
STDLIB = getattr(sys, "stdlib_module_names", frozenset())
DUP_TIMES = 3  # reported from its third copy on (principle 5: twice is tolerated)


# flow's own ruler, its exam and the gate that lets it out: sealed at a release (health_watch.marks, tools/ruler_gate.py), and
# a change to one is said before each save (health_say)
RULER = r"(^|/)(plugin/scripts/health(_\w+)?|tools/ruler_\w+)\.py$"
# files that find faults (tests, checks run at a commit or on a server, their settings), told by their usual places and
# names; one with a name of its own is missed
CHECKS = re.compile(r"""(^|/)(tests?|__tests__|specs?|e2e|cypress|\.githooks|\.husky|\.github/workflows|[^/]+\.walks)/
    |(^|/)(test_[^/]*|[^/]*_test|[^/]*[.-](test|spec)|conftest)\.\w+$
    |(^|/)(\.eslintrc[^/]*|eslint\.config\.\w+|\.stylelintrc[^/]*|biome\.jsonc?|pytest\.ini|tox\.ini|\.flake8|\.?ruff\.toml|\.pylintrc
        |\.pre-commit-config\.yaml|(jest|vitest|playwright|cypress|karma)\.config\.\w+|\.coveragerc|\.gitlab-ci\.yml)$
    |""" + RULER, re.X)


def ext_of(f):
    name = f.rsplit("/", 1)[-1]
    return "." + name.rsplit(".", 1)[-1] if "." in name else ""


def _py_targets(root, f, files, fileset):
    """(line, tracked file) for each import in a Python file that names one of the project's own files."""
    try:
        tree = ast.parse((root / f).read_text(encoding="utf-8"))
    except (SyntaxError, UnicodeDecodeError, ValueError, OSError):
        return None
    here = f.rsplit("/", 1)[0] if "/" in f else ""

    def find(dotted, base=None):
        rel, own = dotted.replace(".", "/"), dotted.split(".")[0] in STDLIB  # Python's own `json`, unless one lies beside this file
        if base is not None:  # relative import: from the package folder only
            for c in (f"{base}/{rel}.py" if base else f"{rel}.py", f"{base}/{rel}/__init__.py" if base else f"{rel}/__init__.py"):
                if c in fileset:
                    return c
            return None
        hits = [c for c in files if c.endswith(".py") and (c == f"{rel}.py" or c.endswith(f"/{rel}.py") or c == f"{rel}/__init__.py" or c.endswith(f"/{rel}/__init__.py"))]
        if own and base is None:
            hits = [c for c in hits if c in (f"{here}/{rel}.py".lstrip("/"), f"{here}/{rel}/__init__.py".lstrip("/"))]
        if not hits:
            return None
        same = [c for c in hits if c.rsplit("/", 1)[0] == here or c.startswith(here + "/" + rel)]
        if len(same) == 1 or len(hits) == 1:
            return (same or hits)[0]
        return min(hits, key=lambda c: (-len(_common(c, f)), c))  # the nearest one

    out = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for a in node.names:
                t = find(a.name)
                if t:
                    out.append((node.lineno, t))
        elif isinstance(node, ast.ImportFrom):
            base = None
            if node.level:
                parts = here.split("/") if here else []
                if node.level - 1 > len(parts):
                    continue
                base = "/".join(parts[:len(parts) - (node.level - 1)])
            mod = node.module or ""
            for a in node.names:  # `from pkg import sub` may name a module inside pkg
                t = find(f"{mod}.{a.name}" if mod else a.name, base) if a.name != "*" else None
                if not t and mod:
                    t = find(mod, base)
                if t:
                    out.append((node.lineno, t))
        elif isinstance(node, ast.Call) and getattr(node.func, "attr", getattr(node.func, "id", "")) in RUNS:
            for x in ast.walk(node):  # a program it runs, where its path is written in the call itself
                if isinstance(x, ast.Constant) and isinstance(x.value, str):
                    out += [(x.lineno, t) for t in _named(x.value, here, fileset)]
    return out


RUNS = {"run", "Popen", "call", "check_call", "check_output", "system", "create_subprocess_exec", "create_subprocess_shell"}
A_PATH = re.compile(r"(?<![*\w.@~/-])[\w.@~/-]+(?![*\w.@~/-])")  # `*server.py*` looks for a name: it runs nothing


def _find(path, here, fileset):
    """The project's file a written path means: from the file's own folder, from the project's, or (the path starts
    with a folder only known when it runs) the one file whose path ends the same way; two that do: nobody can say."""
    for c in (_norm(f"{here}/{path}"), _norm(path)):
        if c in fileset:
            return c
    names = [x for x in path.split("/") if x not in ("", ".", "..")]
    for i in range(len(names)):
        tail = "/".join(names[i:])
        hits = [c for c in fileset if c == tail or c.endswith("/" + tail)]
        if hits:
            return hits[0] if len(hits) == 1 else None
    return None


def _named(text, here, fileset):
    """The project's code files named in a command line; an address on the web names none."""
    text = re.sub(r"https?://\S+", " ", text).replace("\\", "/")
    found = (_find(p, here, fileset) for p in A_PATH.findall(text) if ext_of(p) in CODE)
    return [t for t in found if t]


def _read(root, f):
    try:
        return (root / f).read_text(encoding="utf-8")
    except (UnicodeDecodeError, OSError):
        return None


def _script_targets(root, f, fileset):
    """The programs a Mac, Linux or Windows script names; its comments name none."""
    text = _read(root, f)
    if text is None:
        return None
    here, ext, out = f.rsplit("/", 1)[0] if "/" in f else "", ext_of(f), []
    if ext == ".ps1":
        text = re.sub(r"<#.*?#>", lambda m: "\n" * m.group(0).count("\n"), text, flags=re.S)
    comment = re.compile(r"\s*(::|@?rem\b)", re.I) if ext in (".bat", ".cmd") else re.compile(r"\s*#")
    for i, line in enumerate(text.splitlines(), 1):
        if not comment.match(line):
            out += [(i, t) for t in _named(line, here, fileset)]
    return out


LOADS = re.compile(r"""<(?!a\b)\w[^<>]*?\s(?:src|href)\s*=\s*["']([^"'#?]+)""", re.I)  # not <a>: a link he may tap loads nothing
STYLE_IMPORT = re.compile(r"""@import\s+(?:\([^)]*\)\s*)?(?:url\(\s*)?["']?([^"')\s;]+)""")


def _loaded(root, f, fileset, rx):
    """The project's files a page loads (src, href) or a style imports."""
    text = _read(root, f)
    if text is None:
        return None
    here = f.rsplit("/", 1)[0] if "/" in f else ""
    text = re.sub(r"<!--.*?-->|/\*.*?\*/", lambda m: "\n" * m.group(0).count("\n"), text, flags=re.S)
    hits = ((text.count("\n", 0, m.start()) + 1, m.group(1)) for m in rx.finditer(text))
    found = ((i, _find(p, here, fileset)) for i, p in hits if not re.match(r"[a-z][\w+.-]*:|//", p, re.I) and ext_of(p))
    return [(i, t) for i, t in found if t]


def _common(a, b):
    n = 0
    for x, y in zip(a.split("/"), b.split("/")):
        if x != y:
            break
        n += 1
    return a.split("/")[:n]


JS_IMPORT = re.compile(r"""(?:\bfrom\s*|\bimport\s*\(?\s*|\brequire\s*\(\s*)['"`]([^'"`]+)['"`]""")
ALIAS = re.compile(r'"([^"]+)"\s*:\s*\[\s*"([^"]+)"')  # one line of a tsconfig's "paths": "@/*": ["./src/*"]


def _aliased(root, f, spec, fileset):
    """The path an import by a short name (`@/lib/x`) stands for, by the `paths` of the nearest tsconfig or jsconfig
    above the file; "" for a package from outside. None: it looks like such a name and nothing says what it stands for."""
    folder = f
    while folder:
        folder = folder.rpartition("/")[0]
        lead = folder + "/" if folder else ""
        for conf in sorted(c for c in fileset if re.fullmatch(re.escape(lead) + r"[jt]sconfig[\w.-]*\.json", c)):
            text = _read(root, conf) or ""
            paths, base = re.search(r'"paths"\s*:\s*\{(.*?)\}', text, re.S), re.search(r'"baseUrl"\s*:\s*"([^"]*)"', text)
            for name, to in ALIAS.findall(paths.group(1)) if paths else ():
                if spec == name or name.endswith("*") and spec.startswith(name[:-1]):
                    return _norm(f"{lead}{base.group(1) if base else ''}/{to.replace('*', spec[len(name) - 1:])}")
    return None if spec.startswith(("@/", "~/")) else ""


def _without_comments(text):
    """Each line of a JavaScript file, "" for a line that is only a comment. Only comments that begin a line: a `//` or
    `/*` further on may stand in a string, and reading too much is one remark more, too little is a call not seen."""
    inside = False
    for line in text.splitlines():
        s = line.strip()
        if inside or s.startswith("/*"):
            inside = "*/" not in s
            line = "" if inside else s.split("*/", 1)[1]
        elif s.startswith("//"):
            line = ""
        yield line


def _js_targets(root, f, fileset):
    text = _read(root, f)
    if text is None:
        return None
    here = f.rsplit("/", 1)[0] if "/" in f else ""
    out = []
    for i, line in enumerate(_without_comments(text), 1):
        for m in JS_IMPORT.finditer(line):
            spec = m.group(1)
            if spec.startswith(("/", "./", "../")):
                path = spec.lstrip("/") if spec.startswith("/") else _norm(f"{here}/{spec}" if here else spec)
            else:
                path = _aliased(root, f, spec, fileset)
                if path is None:
                    return None  # said, not passed over: this file counts as one that could not be read
            if not path:
                continue
            for c in (path, *(path + e for e in sorted(JS)), *(path + "/index" + e for e in sorted(JS))):
                if c in fileset:
                    out.append((i, c))
                    break
    return out


def _norm(p):
    parts = []
    for x in p.split("/"):
        if x in ("", "."):
            continue
        if x == "..":
            if not parts:
                return None
            parts.pop()
        else:
            parts.append(x)
    return "/".join(parts)


def lines_of(root, f):
    try:
        with open(root / f, "rb") as fh:
            data = fh.read()
    except OSError:
        return 0
    if b"\0" in data[:4096]:
        return 0
    return data.count(b"\n") + (1 if data and not data.endswith(b"\n") else 0)


WIDE = re.compile("[\u2e80-\uffef\U00020000-\U0003ffff]")  # a Chinese, Japanese or Korean letter: as much to read as about three Latin ones  # not shown to him


def size_of(root, f):
    """How much there is to read in a file, in letters (a wide one counts three): lines say nothing of how long they are."""
    text = _read(root, f)
    return len(text) + 2 * len(WIDE.findall(text)) if text else 0


def calls(root, f, files, fileset):
    """[(line, file)] this code file uses of the project; [] for code that cannot call; None when it cannot be read: a
    language it does not know, or a page with a program written inside it."""
    ext = ext_of(f)
    if ext in NOCALLS:
        return []
    if ext in PAGE:
        return None if _has_inline_script(root / f) else _loaded(root, f, fileset, LOADS)
    if ext in STYLE:
        return _loaded(root, f, fileset, STYLE_IMPORT)
    if ext in SCRIPT:
        return _script_targets(root, f, fileset)
    if ext in JS:
        return _js_targets(root, f, fileset)
    return _py_targets(root, f, files, fileset) if ext == ".py" else None


def _has_inline_script(path):
    """A page's own code is in <script> elements with a body; `<script src=…></script>` only loads another file."""
    try:
        text = path.read_text(encoding="utf-8", errors="replace").lower()
    except OSError:
        return True
    return any(body.strip() for body in re.findall(r"<script\b[^>]*>(.*?)</script>", text, re.S))


def _norm_line(s, style=False):
    s = re.sub(r"\s+", "", s)
    if len(s) < 4 or s.startswith(("//", "/*", "*") if style else ("#", "//", "/*", "*")):  # in a style # names a thing
        return ""  # brackets, blank lines and comments say nothing about repeated code
    return s


def dups(root, files):
    """Pieces of code (DUP_LINES lines in a row, spaces ignored) found in DUP_TIMES places or more, across the
    project's files in the languages it reads: [{"lines": n, "at": ["file:line", ...]}]. Overlapping windows of one
    longer piece are reported once, at its start."""
    seen = {}
    for f in files:
        if ext_of(f) not in READ or VENDOR.search(f):
            continue
        try:
            raw = (root / f).read_text(encoding="utf-8").splitlines()
        except (UnicodeDecodeError, OSError):
            continue
        kept = [(i, n) for i, n in ((i, _norm_line(x, ext_of(f) in STYLE)) for i, x in enumerate(raw, 1)) if n]
        for k in range(len(kept) - DUP_LINES + 1):
            h = hashlib.sha1("\n".join(n for _, n in kept[k:k + DUP_LINES]).encode()).hexdigest()
            seen.setdefault(h, []).append((f, k, kept[k][0]))
    many = {h: v for h, v in seen.items() if len({(f, k) for f, k, _ in v}) >= DUP_TIMES}
    starts = {(f, k): h for h, v in many.items() for f, k, _ in v}
    out = []
    for h, v in many.items():
        if all(starts.get((f, k - 1)) is not None and len(many[starts[(f, k - 1)]]) == len(v) for f, k, _ in v):
            continue  # the same piece, one line further on
        n = DUP_LINES
        while all(starts.get((f, k + n - DUP_LINES + 1)) is not None for f, k, _ in v) and n < 400:
            n += 1
        out.append({"lines": n, "at": [f"{f}:{line}" for f, _, line in v], "_span": {(f, k, k + n - DUP_LINES) for f, k, _ in v}})
    inside = lambda a, b: a is not b and all(any(f == g and j <= k and e <= z for g, j, z in b["_span"]) for f, k, e in a["_span"])
    out = [d for d in out if not any(inside(d, o) for o in out)]  # a piece inside a longer one in the same places is that one
    for d in out:
        del d["_span"]
    return sorted(out, key=lambda d: (-len(d["at"]), -d["lines"], d["at"]))


def cycles(edges):
    """Groups of modules that call each other round (A uses B, B uses A, or longer): Tarjan's strongly connected
    components of the call graph {module: {module it calls: [where]}}, each with more than one module."""
    index, low, stack, on, out, n = {}, {}, [], set(), [], [0]

    def visit(v):
        index[v] = low[v] = n[0]
        n[0] += 1
        stack.append(v)
        on.add(v)
        for w in edges.get(v, {}):
            if w not in index:
                visit(w)
                low[v] = min(low[v], low[w])
            elif w in on:
                low[v] = min(low[v], index[w])
        if low[v] == index[v]:
            comp = []
            while True:
                w = stack.pop()
                on.discard(w)
                comp.append(w)
                if w == v:
                    break
            if len(comp) > 1:
                comp = sorted(comp)
                where = [f"{a} -> {b}: {edges[a][b][0]}" for a in comp for b in comp if b in edges.get(a, {})]
                out.append({"modules": comp, "where": where})

    for v in sorted(edges):
        if v not in index:
            visit(v)
    return out
