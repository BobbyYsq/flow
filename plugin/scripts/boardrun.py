"""The board as a running program: what the system runs at sign-in to have it (command), and how it is ended (stop). Part of
module signin. It needs nothing but flow-home, so the keeper, which puts a version back that does not start, runs without
the rest of that version."""
import os
import re
import subprocess

from flowhome import PLUGIN

BOARD = PLUGIN / "board" / "server.py"


def command():
    """What the system runs at sign-in. On Windows with the board's file named in it: there a program is found by its
    command line, and flow 3.26.0-beta.7 and older, put back over this one, look for that file."""
    return [str(PLUGIN / "scripts" / "keeper.py")] + ([str(BOARD)] if os.name == "nt" else [])


def stop(keeper=False):
    """End the board running now, found by its program file (the AIs it started run on); keeper: that one too,
    where no system runs it (Windows, a second flow: signin.start)."""
    if os.name == "nt":
        mine = "" if keeper else " -and $_.CommandLine -notlike '*keeper.py*'"
        cmd = ["powershell", "-NoProfile", "-Command", "Get-CimInstance Win32_Process -Filter \"Name like 'python%'\" | Where-Object { $_.CommandLine -like '*"
               + str(BOARD).replace("'", "''") + "*'" + mine + " } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }"]
    else:
        what = f"({re.escape(str(BOARD))}|{re.escape(command()[0])})" if keeper else re.escape(str(BOARD))
        cmd = ["pkill", "-U", str(os.getuid()), "-f", "[Pp]ython[^ ]* " + what + "$"]
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, errors="replace")
        if r.returncode not in (0, 1):  # 1: none was running
            print(f"the board running before could not be ended: {r.stderr.strip()[-300:]}", flush=True)
    except OSError as e:
        print(f"the board running before could not be looked for: {e}", flush=True)
