"""Part of the ruler (health.py): reads the code itself. Which of the project's own files each Python or JavaScript
file imports, how many lines a file has, and code repeated in three places or more (principle 5). It only reads.
"""
import ast
import hashlib
import re

CODE = {".py", ".js", ".mjs", ".cjs", ".ts", ".tsx", ".jsx", ".html", ".css", ".sh", ".bash", ".ps1", ".bat", ".go", ".rs", ".java", ".kt",
        ".swift", ".c", ".h", ".cpp", ".rb", ".php", ".vue", ".svelte"}
READ = {".py", ".js", ".mjs", ".cjs", ".ts", ".tsx", ".jsx"}  # languages whose calls it can read
NOCALLS = {".css"}  # code that cannot call another module: counted for size only
VENDOR = re.compile(r"(^|/)(vendor|node_modules|third_party|dist|build)/|\.min\.js$")
DUP_LINES = 8  # a piece of code: this many lines in a row the same (spaces ignored)
DUP_TIMES = 3  # reported from its third copy on (principle 5: twice is tolerated)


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
        rel = dotted.replace(".", "/")
        if base is not None:  # relative import: from the package folder only
            for c in (f"{base}/{rel}.py" if base else f"{rel}.py", f"{base}/{rel}/__init__.py" if base else f"{rel}/__init__.py"):
                if c in fileset:
                    return c
            return None
        hits = [c for c in files if c.endswith(".py") and (c == f"{rel}.py" or c.endswith(f"/{rel}.py") or c == f"{rel}/__init__.py" or c.endswith(f"/{rel}/__init__.py"))]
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
    return out


def _common(a, b):
    n = 0
    for x, y in zip(a.split("/"), b.split("/")):
        if x != y:
            break
        n += 1
    return a.split("/")[:n]


JS_IMPORT = re.compile(r"""(?:\bfrom\s*|\bimport\s*\(?\s*|\brequire\s*\(\s*)['"](\.{1,2}/[^'"]+|/[^'"]+)['"]""")


def _js_targets(root, f, fileset):
    try:
        text = (root / f).read_text(encoding="utf-8")
    except (UnicodeDecodeError, OSError):
        return None
    here = f.rsplit("/", 1)[0] if "/" in f else ""
    out = []
    for i, line in enumerate(text.splitlines(), 1):
        for m in JS_IMPORT.finditer(line):
            spec = m.group(1)
            path = spec.lstrip("/") if spec.startswith("/") else _norm(f"{here}/{spec}" if here else spec)
            if path is None:
                continue
            for c in (path, *(path + e for e in (".js", ".mjs", ".cjs", ".ts", ".tsx", ".jsx")), path + "/index.js"):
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


def calls(root, f, files, fileset):
    """[(line, file)] this code file imports from the project; [] for code that cannot call (styles, a page without a
    script, or a page whose scripts are only <script src> of files measured themselves); None when it cannot be read."""
    ext = ext_of(f)
    if ext in NOCALLS:
        return []
    if ext in (".html", ".vue", ".svelte"):
        return [] if not _has_inline_script(root / f) else None
    if ext not in READ:
        return None
    return _py_targets(root, f, files, fileset) if ext == ".py" else _js_targets(root, f, fileset)


def _has_inline_script(path):
    """A page's own code is in <script> elements with a body; `<script src=…></script>` only loads another file."""
    try:
        text = path.read_text(encoding="utf-8", errors="replace").lower()
    except OSError:
        return True
    return any(body.strip() for body in re.findall(r"<script\b[^>]*>(.*?)</script>", text, re.S))


def _norm_line(s):
    s = re.sub(r"\s+", "", s)
    if len(s) < 4 or s.startswith(("#", "//", "/*", "*")):
        return ""  # brackets, blank lines and comments say nothing about repeated code
    return s


def dups(root, files):
    """Pieces of code (DUP_LINES lines in a row, spaces ignored) found in DUP_TIMES places or more, across the
    project's Python and JavaScript files: [{"lines": n, "at": ["file:line", ...]}]. Overlapping windows of one
    longer piece are reported once, at its start."""
    seen = {}
    for f in files:
        if ext_of(f) not in READ or VENDOR.search(f):
            continue
        try:
            raw = (root / f).read_text(encoding="utf-8").splitlines()
        except (UnicodeDecodeError, OSError):
            continue
        kept = [(i, n) for i, n in ((i, _norm_line(x)) for i, x in enumerate(raw, 1)) if n]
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
