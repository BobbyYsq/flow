"""Taking flow off this computer, asked on the board (module uninstall): what stays and what goes, the start, and the last
step, flow's own folder. The board only asks (flowhome.ask); the keeper then runs install.py's remove(), which undoes what
the install set up (the start at sign-in, the icon, the links) and calls clean() at the end.

Never touched: his projects, the programs flow uses (Git, the AIs, Tailscale: others may use them too), and the
conversations the AIs keep themselves."""
import os
import shutil
import subprocess
from pathlib import Path

import ais_setup
import flowhome
from flowhome import HOME
from msg import msg

PROGRAM = ("plugin", "plugin.old", "python", "bin", ".claude-plugin")  # flow itself; the rest of HOME is his: settings, keys, attachments
USED = {"git": "Git", "claude": "Claude Code", "codex": "Codex", "agy": "Antigravity", "copilot": "GitHub Copilot", "grok": "Grok", "tailscale": "Tailscale"}


def _projects_inside():
    """Projects he keeps inside flow's own folder: then that folder is never deleted whole."""
    home = HOME.resolve()
    return [p for p in flowhome.projects() if p.get("path") and Path(p["path"]).expanduser().resolve().is_relative_to(home)]


def command(everything=False):
    """The same from a terminal, for when the board does not open. PowerShell gives a program `~` as it is written."""
    where = '"$HOME\\.flow3\\plugin\\install.py"' if os.name == "nt" else "~/.flow3/plugin/install.py"
    return f"python3 {where} remove" + (" all" if everything else "")


def stuck():
    """Windows: the file that opens flow at sign-in, when this computer does not let flow delete it; else ""."""
    try:
        if os.name == "nt" and flowhome.STARTUP.exists():
            flowhome.STARTUP.open("r+b").close()
    except OSError:
        return str(flowhome.STARTUP)
    return ""


def about():
    """What the page says before he decides."""
    ais_setup.find_programs()
    return {"projects": [flowhome.tilde(p["path"]) for p in flowhome.projects() if p.get("path")], "home": flowhome.tilde(HOME),
            "programs": [name for cmd, name in USED.items() if shutil.which(cmd)], "command": command(True), "whole": not _projects_inside(), "stuck": stuck()}


def start(everything, quiet):
    """His yes: the keeper is asked to take flow off. quiet: no AI is working."""
    if not quiet:
        return {"said": msg("AI 还在做事。等它做完，或先停下它，再卸载。")}
    flowhome.ask("remove all" if everything else "remove")
    return {"started": True}


def clean(everything):
    """The last step: flow's own folder, whole, or only the program in it. Windows cannot delete the Python running
    this, so there the system's own shell does it once this program has ended."""
    home = HOME.resolve()
    if home == Path.home().resolve() or home in Path.home().resolve().parents:
        return "flow's folder: left alone, it is the home folder"
    everything = everything and not _projects_inside()
    gone = [home] if everything else [home / n for n in PROGRAM if (home / n).exists()]
    if os.name == "nt":
        q = lambda p: "'" + str(p).replace("'", "''") + "'"  # noqa: E731
        subprocess.run(["powershell", "-NoProfile", "-Command", "$m = [Environment]::GetEnvironmentVariable('Path', 'User'); "
                        f"[Environment]::SetEnvironmentVariable('Path', (($m -split ';' | Where-Object {{ $_ -and $_ -ne {q(HOME / 'bin')} }}) -join ';'), 'User')"],
                       capture_output=True)
        line = (f"Wait-Process -Id {os.getpid()} -ErrorAction SilentlyContinue; "
                # a program still running on flow's own Python keeps its files in use: it ends with flow
                f"Get-CimInstance Win32_Process | Where-Object {{ $_.ExecutablePath -and $_.ExecutablePath.StartsWith({q(str(home) + os.sep)}, 'OrdinalIgnoreCase') }} | "
                f"ForEach-Object {{ Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }}; foreach ($p in {', '.join(map(q, gone)) or '@()'}) {{ "
                "for ($i = 0; $i -lt 20 -and (Test-Path -LiteralPath $p); $i++) { Remove-Item -LiteralPath $p -Recurse -Force -ErrorAction SilentlyContinue; Start-Sleep 1 } }")
        subprocess.Popen(["powershell", "-NoProfile", "-Command", line], cwd=Path.home(), creationflags=subprocess.CREATE_NO_WINDOW,
                         stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    else:
        for p in gone:
            shutil.rmtree(p, ignore_errors=True)
    return "flow's folder: " + ("removed" if everything else "the program removed, his settings kept")
