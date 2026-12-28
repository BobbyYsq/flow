"""PDFs on a computer without Chrome or Edge (module pdf-browser), in a home of its own: python3 tools/public/.github/workflows/pdf_walk.py [a page.html] [the pdf to write]
Run by install.yml on every new computer too, on the flow that is installed there. The real download, once (about 110 MB). In place of his browsers: none. What the page looks like is looked at by eye."""
import os, pathlib, sys, tempfile, threading, time  # noqa: E401
T = pathlib.Path(tempfile.mkdtemp(prefix="flow-pdf-walk-")); os.environ["FLOW3_HOME"] = str(T)
here = pathlib.Path(__file__).resolve(); sys.path.insert(0, str(next(p for p in (here.parents[4] / "plugin/scripts" if len(here.parents) > 4 else here, pathlib.Path.home() / ".flow3/plugin/scripts") if (p / "printer.py").is_file())))
import docmake, flowhome, printer, shutil  # noqa: E402,E401
bad = 0
def ok(what, good, more=""):
    global bad; bad += not good; print("PASS" if good else "FAIL", what, "" if good else more, flush=True)
if sys.argv[1:] == ["his"]:  # what the one-line install left here is what prints
    printer.OWN = pathlib.Path.home() / ".flow3" / "browser"
    exe = printer.browser(); ok("the install left a browser", bool(exe)); print("    ", exe); ok("with all it needs", not printer.lacks(), printer.lacks())
    made = docmake.pdf_of("<!doctype html><meta charset=utf-8><h1>存成 PDF</h1>".encode(), exe) if exe else b""
    ok("a PDF is made", made.startswith(b"%PDF")); ok("with a font that has Chinese", b"CJK" in made or b"Noto" in made or b"Hei" in made, made[:60])
    sys.exit(bool(bad))
printer.HIS = []
ok("nothing here: said so", printer.browser() is None and printer.coming() is None)
real, printer.PLACES = printer.PLACES, ("http://127.0.0.1:9", "http://127.0.0.1:9")
why = printer.fetch(); ok("no network: why, and nothing left behind", why and not printer.PART.exists() and not printer.OWN.exists(), why)
printer.PLACES = ("http://127.0.0.1:9", real[0]); marks, printer.PACKAGES = printer.PACKAGES, {k: ("0" * 64, n) for k, (_, n) in printer.PACKAGES.items()}
printer.PART.write_bytes(b"left"); os.utime(printer.PART, (1, 1)); ok("one broken off long ago is not on its way", printer.coming() is None)
(T / "browser.new-x").mkdir(); printer.PACKAGES, seen, begun = marks, [], time.time()
t = threading.Thread(target=lambda: seen.append(printer.fetch())); t.start(); time.sleep(0.6)
ok("a second one does not begin", bool(printer.fetch())); far = []
while t.is_alive(): far.append(printer.coming()); time.sleep(.1)
ok("it comes, from the second place when the first does not answer", seen == [""] and printer.own() and printer.browser() == printer.own(), seen); print(f"     {time.time() - begun:.0f} s")
ok("how far it is can be seen", any(far), far[:5]); ok("nothing else is left in flow's folder", [p.name for p in T.iterdir()] == ["browser"], list(T.iterdir())); ok("it goes when flow goes", printer.OWN in flowhome.program())
lacks = printer.lacks(); ok("this system has what it needs", not lacks, lacks)
page = pathlib.Path(sys.argv[1]).read_bytes() if len(sys.argv) > 1 else "<!doctype html><meta charset=utf-8><style>@page{margin:2cm}</style><h1>存成 PDF</h1><script>document.body.innerHTML=''</script>".encode()
made = docmake.pdf_of(page, printer.browser()); ok("a PDF is made", made.startswith(b"%PDF") and b"%%EOF" in made[-64:], made[:80]); ok("with a font in it that has the words", b"/FontFile" in made or b"/Type3" in made)
if len(sys.argv) > 2: pathlib.Path(sys.argv[2]).write_bytes(made)
shutil.rmtree(T); sys.exit(bool(bad))
