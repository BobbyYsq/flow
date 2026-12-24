"""The flow icon on his desktop (module install): a small starter in the form each system gives its own programs, that
runs `install.py open`, so no address or password is written into it. Mac: flow.app in ~/Applications with a link on the
desktop; Windows: a .lnk on the desktop; Linux: a .desktop file in the menu, and on the desktop when there is one.
Made again by each install, taken away by remove()."""
import os
import shlex
import shutil
import struct
import subprocess
import sys
from pathlib import Path

import flowhome

USER = Path.home()
APP = USER / "Applications" / "flow.app"
MENU = USER / ".local" / "share" / "applications" / "flow.desktop"


def desktop():
    """His desktop folder: where the system says it is (moved into OneDrive, or named in his language)."""
    ask = {"nt": ["powershell", "-NoProfile", "-Command", "[Environment]::GetFolderPath('Desktop')"]}.get(
        os.name, ["xdg-user-dir", "DESKTOP"] if sys.platform != "darwin" else None)
    try:
        said = subprocess.run(ask, capture_output=True, text=True, timeout=30).stdout.strip() if ask else ""
    except (OSError, subprocess.SubprocessError):
        said = ""
    folder = Path(said) if said else USER / "Desktop"
    return folder if folder.is_dir() and folder != USER else None


def mac(start, png):
    shutil.rmtree(APP, ignore_errors=True)
    (APP / "Contents" / "MacOS").mkdir(parents=True)
    (APP / "Contents" / "Resources").mkdir()
    (APP / "Contents" / "Info.plist").write_text("""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
<key>CFBundleName</key><string>flow</string><key>CFBundleIdentifier</key><string>ai.flow3.open</string>
<key>CFBundleExecutable</key><string>flow</string><key>CFBundleIconFile</key><string>flow</string>
<key>CFBundlePackageType</key><string>APPL</string><key>LSUIElement</key><true/>
</dict></plist>
""", encoding="utf-8")
    run = APP / "Contents" / "MacOS" / "flow"
    run.write_text(f"#!/bin/sh\nexec {shlex.join(start)}\n", encoding="utf-8")
    run.chmod(0o755)
    drawn = subprocess.run(["sips", "-s", "format", "icns", str(png), "--out", str(APP / "Contents" / "Resources" / "flow.icns")], capture_output=True).returncode == 0
    plain = "" if drawn else " (without its picture)"
    link = desktop() and desktop() / "flow.app"
    try:
        if link and not (link.exists() or link.is_symlink()):
            link.symlink_to(APP)
        return "icon: flow on the desktop and in ~/Applications" + plain
    except OSError:  # he did not allow the terminal to write to his desktop
        return "icon: flow in ~/Applications (the desktop was not allowed)" + plain


def windows(start, png):
    folder = desktop()
    if not folder:
        return "icon: no desktop folder"
    ico = png.with_name("flow.ico")
    data = png.read_bytes()  # an .ico may hold a PNG as it is; 0 = 256 pixels or more
    ico.write_bytes(struct.pack("<HHHBBBBHHII", 0, 1, 1, 0, 0, 0, 0, 1, 32, len(data), 22) + data)
    q = lambda s: "'" + str(s).replace("'", "''") + "'"  # noqa: E731
    args = " ".join(f'"{a}"' for a in start[1:])
    r = subprocess.run(["powershell", "-NoProfile", "-Command",
                        f"$s = (New-Object -ComObject WScript.Shell).CreateShortcut({q(folder / 'flow.lnk')}); $s.TargetPath = {q(start[0])}; "
                        f"$s.Arguments = {q(args)}; $s.IconLocation = {q(ico)}; $s.Save()"], capture_output=True, text=True)
    return "icon: flow on the desktop" if r.returncode == 0 else "icon: not made: " + r.stderr.strip()[-200:]


def linux(start, png):
    text = f"[Desktop Entry]\nType=Application\nName=flow\nExec={' '.join(chr(34) + a + chr(34) for a in start)}\nIcon={png}\nTerminal=false\nCategories=Development;\n"
    folder = desktop()
    for f in [MENU] + ([folder / "flow.desktop"] if folder else []):
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(text, encoding="utf-8")
        f.chmod(0o755)
    return "icon: flow in the menu" + (" and on the desktop" if folder else "")


def there():
    """The icon he sees after an install."""
    name = "flow.app" if sys.platform == "darwin" else "flow.lnk"
    return MENU if sys.platform.startswith("linux") else (desktop() or USER) / name


@flowhome.outside("icon: left to the flow in ~/.flow3")
def make(start, png):
    """start: the command the icon runs; png: its picture."""
    return (mac if sys.platform == "darwin" else windows if os.name == "nt" else linux)(start, png)


@flowhome.outside(())
def remove():
    """What could not be taken away: [path]."""
    shutil.rmtree(APP, ignore_errors=True)
    left = [APP] if APP.exists() else []
    folder = desktop()
    for f in [MENU] + [folder / name for name in ("flow.app", "flow.lnk", "flow.desktop") if folder]:
        try:
            if f.is_symlink() or f.is_file():
                f.unlink()
        except OSError:  # the desktop is not allowed, a guard holds it
            left.append(f)
    return left
