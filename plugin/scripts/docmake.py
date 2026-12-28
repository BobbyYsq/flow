"""The form a document is shown and kept in: its pictures put into the text itself, and a page printed as a PDF by a
browser on this computer (printer.py). Module doc-make."""
import base64
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from urllib.parse import unquote

import documents
import docversions
import printer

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
        kind = documents.PICTURES.get(f.suffix.lower())
        if not kind or not f.is_relative_to(root):
            return None
        raw = docversions.at(root, str(f.relative_to(root)), v) if v else (f.read_bytes() if f.is_file() else None)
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


def pdf_of(html, exe):
    """A web page (bytes, everything inside it) printed as a PDF by the browser on this computer, the way Chrome's
    「打印 → 存储为 PDF」 does: bytes, b"" when nothing was made. Scripts in the page never run. exe: the browser (printer.browser)."""
    seal = b'<meta http-equiv="Content-Security-Policy" content="script-src \'none\'">'  # the browser's own switch for scripts stops printing too
    m = re.search(rb"<head[^>]*>", html, re.I) or re.search(rb"<!doctype[^>]*>", html, re.I)
    html = html[:m.end()] + seal + html[m.end():] if m else seal + html
    with tempfile.TemporaryDirectory(prefix="flow-pdf-") as tmp:
        page, out = Path(tmp) / "page.html", Path(tmp) / "page.pdf"
        page.write_bytes(html)
        # flow's own on Linux: many a Linux lets only programs it installed itself shut themselves in (AppArmor), and it would not start.
        # As root, on a rented server, no Chrome starts without this either. What it opens is his own document, with every script in it off
        free = ["--no-sandbox"] if sys.platform == "linux" and (exe == printer.own() or os.geteuid() == 0) else []
        try:
            subprocess.run([exe, *free, "--headless=new", "--disable-gpu", "--no-first-run", "--no-default-browser-check",
                            f"--user-data-dir={tmp}/profile", "--no-pdf-header-footer",
                            "--run-all-compositor-stages-before-draw", "--virtual-time-budget=4000",
                            f"--print-to-pdf={out}", page.as_uri()], capture_output=True, timeout=120)
        except (OSError, subprocess.TimeoutExpired):
            return b""  # it did not come to an end: nothing was made
        return out.read_bytes() if out.is_file() and out.stat().st_size else b""
