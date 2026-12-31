"""Taking flow off this computer, asked on the board (module uninstall): what stays and what goes, the start, and the last
step, flow's own folder. The board only asks (flowhome.ask); the keeper then runs install.py's remove(), which undoes what
the install set up (the start at sign-in, the icon, the links) and calls clean() at the end.

Never touched: his projects, the programs flow uses (Git, the AIs, Tailscale: others may use them too), and the
conversations the AIs keep themselves."""
import contextlib
import os
import shutil
import subprocess
from pathlib import Path

import ais
import ais_setup
import flowhome
import projectlist
import remote
import signin
import update
import words
from flowhome import HOME
from msg import msg


def used():
    """The programs flow uses and leaves here: {command: name}; and Tailscale, which only module remote knows how to find."""
    return {"git": "Git", **ais.programs()}


def _goes():
    """What flow put into its folder and may be deleted whole: never a folder one of his projects lies in, whatever its name."""
    his = [Path(p["path"]).expanduser().resolve() for p in projectlist.projects() if p.get("path")]
    return [p for p in flowhome.ours() if not any(at.is_relative_to(p.resolve()) or p.exists() and any(up.samefile(p) for up in (at, *at.parents) if up.exists()) for at in his)]


def about():
    """What the page says before he decides. own: what he put into flow's folder himself, which stays. commands: the same from a terminal, [his settings kept, all gone], for when the
    board does not do it (README.md and web/pages/help.html give the first)."""
    ais_setup.find_programs()
    return {"his": [msg(said) for said in dict.fromkeys(said for _, said in flowhome.HIS.values()) if said], "projects": [flowhome.tilde(p["path"]) for p in projectlist.projects() if p.get("path")], "home": flowhome.tilde(HOME),
            "programs": [name for cmd, name in used().items() if shutil.which(cmd)] + (["Tailscale"] if remote.program() else []), "commands": [flowhome.line("remove"), flowhome.line("remove all")], "own": [flowhome.tilde(p) for p in flowhome.not_ours()], "stuck": signin.stuck()}


# a version on its way in would put flow back after it was taken off
BUSY = msg("flow 正在换新版本。等它换完（最多一刻钟）再卸载。")


def start(everything, quiet):
    """His yes: the keeper is asked to take flow off. quiet: no AI is working and nothing is being moved."""
    if not quiet:
        return {"said": msg("AI 还在做事，或者正在搬家。等做完，或先停下，再卸载。")}
    if update.about()["busy"]:
        return {"said": BUSY}
    flowhome.ask("remove all" if everything else "remove")
    return {"started": True}


def clean(everything, left, desktop):
    """The last step: what flow itself put into its folder, or only the program in it; the folder goes
    when nothing of his own is left in it. Windows cannot delete the Python running
    this, so there the system's own shell does it once this program has ended. What is still there afterwards, and
    left (what the steps before could not take away), is named in a file on his desktop: the board is gone and can no
    longer say it."""
    home = HOME.resolve()
    if home == Path.home().resolve() or home in Path.home().resolve().parents:
        return "flow's folder: left alone, it is the home folder"
    if not everything and flowhome.NOW.is_dir():  # an update was broken off: what it had saved first may be the only good copy of his settings
        flowhome.aside(flowhome.NOW)
    keep = [] if everything else set(flowhome.ours()) - set(flowhome.program())
    gone = [p for p in _goes() if p not in keep]
    note = words.word("flow 没删干净") + ".txt"
    head = words.word("flow 已经停了。下面这些没能删掉，请你自己删：")
    if os.name == "nt":
        q = flowhome.quoted
        line = ("$m = [Environment]::GetEnvironmentVariable('Path', 'User'); "
                f"[Environment]::SetEnvironmentVariable('Path', (($m -split ';' | Where-Object {{ $_ -and $_ -ne {q(HOME / 'bin')} }}) -join ';'), 'User'); "
                f"Wait-Process -Id {os.getpid()} -ErrorAction SilentlyContinue; "
                # a program still running on flow's own Python keeps its files in use: it ends with flow
                f"Get-CimInstance Win32_Process | Where-Object {{ $_.ExecutablePath -and $_.ExecutablePath.StartsWith({q(str(home) + os.sep)}, 'OrdinalIgnoreCase') }} | "
                f"ForEach-Object {{ Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }}; foreach ($p in {', '.join(map(q, gone)) or '@()'}) {{ "
                # waits only when it is still there: looked at again a second after it went, a flow just installed anew would be deleted
                "for ($i = 0; $i -lt 20 -and (Test-Path -LiteralPath $p); $i++) { if ($i) { Start-Sleep 1 }; Remove-Item -LiteralPath $p -Recurse -Force -ErrorAction SilentlyContinue } }; "
                f"if (-not (Get-ChildItem -LiteralPath {q(home)} -Force)) {{ Remove-Item -LiteralPath {q(home)} -Force -ErrorAction SilentlyContinue }}; "
                f"$left = @({', '.join(map(q, left))}) + @(@({', '.join(map(q, ([] if flowhome.second() else [signin.STARTUP]) + gone))}) | Where-Object {{ Test-Path -LiteralPath $_ }}); "
                f"if ($left) {{ (@({q(head)}) + $left) | Out-File -LiteralPath {q((desktop or Path.home()) / note)} -Encoding utf8 }}")
        subprocess.Popen(["powershell", "-NoProfile", "-Command", line], cwd=Path.home(), creationflags=subprocess.CREATE_NO_WINDOW,
                         stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return "flow's folder: being removed; anything left is named on the desktop"
    for p in gone:
        if p.is_dir() and not p.is_symlink():
            shutil.rmtree(p, ignore_errors=True)
        else:
            with contextlib.suppress(OSError):
                p.unlink()
    with contextlib.suppress(OSError):  # something of his own is in it: it stays
        home.rmdir()
    left = [*map(str, left), *(str(p) for p in gone if os.path.lexists(p))]
    if left:
        for folder in (desktop, Path.home()):  # a Mac may not let a program write to the desktop
            with contextlib.suppress(OSError, TypeError):
                (folder / note).write_text("\n".join([head, *left]) + "\n", encoding="utf-8")
                break
        return "not everything could be removed: " + ", ".join(left)
    if not everything:
        return "flow's folder: the program removed, his settings kept"
    return "flow's folder: " + ("what flow put there removed; his own kept: " + ", ".join(sorted(p.name for p in home.iterdir())) if home.exists() else "removed")
