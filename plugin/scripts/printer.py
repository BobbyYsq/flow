"""The browser that prints a page as a PDF (docmake.py): Chrome, Edge or Chromium where this computer has one, else a small one
of flow's own. Module pdf-browser.

flow's own is Google's chrome-headless-shell, Chrome without a window, in ~/.flow3/browser: nobody has to install anything for a
PDF (his words, 2026-12-27: "你安装程序的时候，安装 Flow 的时候，就全部安装到位"). The one-line installs run this file and wait for it; on
a computer that has flow already the keeper runs it, now and then until it is there. Without it all of flow works but the PDFs.

  python3 printer.py          get it when there is none, showing how far it is. Ends with 0: PDFs can be made here; 1: not yet;
                              3: it is here, and this Linux lacks libraries it needs (their names are printed)
"""
import hashlib
import os
import platform
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request
import zipfile
from pathlib import Path

import flowhome
import store

OWN, PART = flowhome.HOME / "browser", flowhome.HOME / "browser.part"  # both in flowhome.PROGRAM, so they go when flow is taken off
VERSION = "159.0.8154.112"
# each system's package: its fingerprint and its size. The same at both places (all looked at on 2026-12-27)
PACKAGES = {"mac-arm64": ("8f64b835cbc04ab0a6f6cf014fcf5b1acd97bc386045e96d5e3d8fddc9714a54", 105866992),
            "mac-x64": ("07deeee4d25bd2e561f7c5c215dd777e0d691f2088956f73d473323a8d3075a8", 112225692),
            "linux64": ("698e182d4e1144476a76e1453057a7cd8b4a5532270ff8813942df620b02a802", 131970436),
            "linux-arm64": ("c9133d3f2ab193c266b6b5611e65d30813c8168896e15d00440df4030757bd00", 130065932),
            "win64": ("7ad3b156ffc0c19e6cb6ecb2767c00b4d97496425d1792688e1a98bed58e8ccd", 130120919)}
PLACES = ("https://storage.googleapis.com/chrome-for-testing-public", "https://registry.npmmirror.com/-/binary/chrome-for-testing")  # Google's own, and one that answers in China
HIS = ["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
       "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
       "/Applications/Chromium.app/Contents/MacOS/Chromium",
       "google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "microsoft-edge",
       r"C:\Program Files\Google\Chrome\Application\chrome.exe", r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"]


def own():
    """flow's own one, or None."""
    exe = OWN / ("chrome-headless-shell" + (".exe" if os.name == "nt" else ""))
    return str(exe) if exe.is_file() else None


def browser():
    """What prints a page here, his before flow's own; None: nothing yet."""
    for b in HIS:
        found = b if Path(b).is_file() else shutil.which(b)
        if found and Path(found).resolve().name != "snap":  # one from Ubuntu's snap store may not read the page: it is in a folder it does not see
            return found
    return own()


def start(exe):
    """How that browser is started without a window; whoever starts it adds a profile folder of its own and what it is to do."""
    # flow's own on Linux: many a Linux lets only programs it installed itself shut themselves in (AppArmor), and it would not start.
    # As root, on a rented server, no Chrome starts without this either. What is opened is his own: a document, or the page he is making
    free = ["--no-sandbox"] if sys.platform == "linux" and (exe == own() or os.geteuid() == 0) else []
    return [exe, *free, "--headless=new", "--disable-gpu", "--no-first-run", "--no-default-browser-check"]


def system():
    """This computer as PACKAGES calls it; "": there is none for it."""
    arm = platform.machine().lower() in ("arm64", "aarch64")
    name = {"Darwin": "mac-arm64" if arm else "mac-x64", "Linux": "linux-arm64" if arm else "linux64", "Windows": "win64"}.get(platform.system(), "")
    return name if name in PACKAGES else ""


def lacks():
    """The libraries this Linux has not got and flow's own browser needs."""
    if platform.system() != "Linux" or not own() or browser() != own():
        return []
    try:
        said = subprocess.run(["ldd", own()], capture_output=True, text=True).stdout
    except OSError:
        return []
    return sorted(set(re.findall(r"^\s*(\S+) => not found", said, re.M)))


def coming():
    """How much of 100 is here of one that is on its way now, whoever fetches it; None: none is. A file nothing was written to
    for two minutes was left by one that was broken off."""
    try:
        s = PART.stat()
    except OSError:
        return None
    return min(99, 100 * s.st_size // PACKAGES[system()][1]) if system() and time.time() - s.st_mtime < 120 else None


def _get(url, least, told):
    """The package into PART; OSError when nothing comes for 20 seconds, or less than `least` bytes a second."""
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "flow"}), timeout=20) as r, open(PART, "wb") as out:
        got, since, then = 0, time.time(), 0
        while data := r.read(1 << 18):
            out.write(data)
            out.flush()  # coming() reads how far it is from the file
            got += len(data)
            told(got)
            if time.time() - since > 15:
                if (got - then) / (time.time() - since) < least:
                    raise OSError("too slow")
                since, then = time.time(), got


def fetch(told=lambda got: None):
    """flow's own browser put here. "" when it is, else why not. Never half of one: it is looked at whole beside its place first."""
    name = system()
    if not name:
        return "there is none for this kind of computer"
    if coming() is not None:
        return "it is on its way already"
    try:
        PART.unlink(missing_ok=True)  # one broken off
        os.close(os.open(PART, os.O_CREAT | os.O_EXCL))
    except OSError as e:  # another one began just now
        return str(e)
    for left in flowhome.HOME.glob("browser.new-*"):  # one that was ended while it unpacked
        shutil.rmtree(left, ignore_errors=True)
    try:
        return _comes(name, told) or _put_in(name)
    except (OSError, zipfile.BadZipFile) as e:  # no room for it
        return str(e)
    finally:
        store.patient(lambda: PART.unlink(missing_ok=True))


def _comes(name, told):
    """The package whole in PART: "", else why not."""
    why = ""
    for least in (200_000, 0):  # each place at a fair speed first, then at any
        for place in PLACES:
            try:
                _get(f"{place}/{VERSION}/{name}/chrome-headless-shell-{name}.zip", least, told)
                if hashlib.sha256(PART.read_bytes()).hexdigest() == PACKAGES[name][0]:
                    return ""
                why = "what came does not match its fingerprint"
            except (OSError, ValueError) as e:
                why = f"{place.split('/')[2]}: {e}"
    return why


def _put_in(name):
    with tempfile.TemporaryDirectory(dir=flowhome.HOME, prefix="browser.new-") as tmp:
        zipfile.ZipFile(PART).extractall(tmp)
        new = Path(tmp) / f"chrome-headless-shell-{name}"
        for f in new.iterdir():
            f.chmod(0o755)  # a zip's own rights are not kept
        shutil.rmtree(OWN, ignore_errors=True)
        store.patient(lambda: os.replace(new, OWN), 10)
    return ""


def main():
    if not browser():
        shown = [0.0]

        def told(got):
            live = sys.stdout.isatty()
            if time.time() - shown[0] > (0.3 if live else 5):
                shown[0] = time.time()
                print(f"\r   {got // 1_000_000} / {PACKAGES[system()][1] // 1_000_000} MB " if live else f"   {got // 1_000_000} MB", end="" if live else "\n", flush=True)
        why = fetch(told)
        print(why and f"\n{why}", flush=True)
        if why:
            return 1
    print("\n".join(lacks()), end="")
    return 3 if lacks() else 0


if __name__ == "__main__":
    sys.exit(main())
