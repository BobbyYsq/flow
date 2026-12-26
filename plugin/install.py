"""Install flow on this computer, or print the board's address.

  python3 install.py          copy this plugin to ~/.flow3/plugin, install it into Claude Code, put the rules page and
                              skills an AI reads in his language (where translated), link its
                              skills for Codex and Antigravity, start the board at login (macOS launchd,
                              Linux systemd user service, Windows Startup folder), and give Claude Code
                              flow's status line if he has none (it keeps Claude's quota for the board); gives git a
                              name to sign with if it has none, and puts a flow icon on the desktop
  python3 install.py open     open the board in his browser, started first if it is not running (what the icon does)
  python3 install.py public <web address>   on a rented Linux server: the board at https://<web address>/ behind a
                              password, which is printed once ("public off": closed again)
  python3 install.py url      print the board's addresses (with the access token)
  python3 install.py update   a newer version of flow, if there is one (the board does this by itself)
  python3 install.py remove   take flow off this computer, his settings kept for a later install ("remove all": those and
                              his keys too). Projects are never touched
"""
import os
import platform
import secrets
import shutil
import subprocess
import sys
import webbrowser
from pathlib import Path

SRC = Path(__file__).resolve().parent
sys.path.insert(0, str(SRC / "scripts"))
import ais_setup  # noqa: E402
import flowhome  # noqa: E402
import intoais  # noqa: E402
import keeper  # noqa: E402
import projectlist  # noqa: E402
import shortcut  # noqa: E402
import remote  # noqa: E402
import signin  # noqa: E402
import uninstall  # noqa: E402
import update  # noqa: E402
import words  # noqa: E402
from flowhome import HOME, PORT  # noqa: E402
DEST = flowhome.PLUGIN


def copy_plugin():
    HOME.mkdir(parents=True, exist_ok=True)
    HOME.chmod(0o700)  # nobody else gets in here, whatever the rights of a file inside
    for d, folders, names in os.walk(HOME):  # his chats and settings: readable by him only (older boards wrote them 644)
        for p in (os.path.join(d, n) for n in [*folders, *names]):
            try:
                if not os.path.islink(p):
                    os.chmod(p, 0o700 if os.path.isdir(p) else os.stat(p).st_mode & 0o700)
            except OSError as e:  # he locked it, or another program took it away just now: no reason to be without flow
                print(f"rights left as they are: {e}")
    if DEST.resolve() != SRC:
        if DEST.exists():  # the version before is kept there: what a keeper goes back to (flowhome.OLD: never leave this out)
            if flowhome.OLD.exists():
                shutil.rmtree(flowhome.OLD)
            import subprocess, time  # DIAGNOSIS ONLY, never merged
            def note(*a, **k):
                with open(Path.home() / "diag.txt", "a", encoding="utf-8") as o:
                    o.write(time.strftime("%H:%M:%S ") + " ".join(map(str, a)) + "\n")
            began = time.time()
            for n in range(200):
                try:
                    DEST.rename(flowhome.OLD)
                    note(f"DIAG renamed at try {n}, {time.time() - began:.2f} s")
                    break
                except OSError as e:
                    if n in (0, 5, 20):
                        r = subprocess.run([r"C:\\handle\\handle64.exe", "-accepteula", "-nobanner", str(DEST)], capture_output=True, text=True, errors="replace")
                        ps = subprocess.run(["powershell", "-NoProfile", "-Command", "Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -like '*flow3*' } | ForEach-Object { \"$($_.ProcessId) $($_.ParentProcessId) $($_.CommandLine)\" }"], capture_output=True, text=True, errors="replace")
                        note(f"DIAG held at try {n}, {time.time() - began:.2f} s: {e}\n{(r.stdout + r.stderr)[-3000:]}\nDIAG PS\n{ps.stdout[-3000:]}", flush=True)
                    time.sleep(0.1)
            else:
                raise SystemExit("DIAG never let go")
        shutil.copytree(SRC, DEST, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        update.installed_from(SRC)


@flowhome.outside("git: left as it is")
def git_name():
    """Git signs every save and refuses to make one without a name and an address. Someone who never used git has
    neither: flow gives it this computer's name and an address that is nobody's. His own are never changed."""
    if not shutil.which("git"):
        return "git: not found"
    said = []
    for key, value in (("user.name", platform.node().split(".")[0] or "flow"), ("user.email", f"{secrets.token_hex(4)}@flow.local")):
        if subprocess.run(["git", "config", "--global", key], capture_output=True).returncode:
            if not subprocess.run(["git", "config", "--global", key, value], capture_output=True).returncode:
                said.append(f"{key} = {value}")
    return "git: " + (", ".join(said) or "his own name kept")


def his_language():
    """flow's files an AI reads (the rules page, the chat rules, the skills) go into every installed copy in his
    language, from this computer's translations (translations.render); English where none is current yet."""
    import translations
    moved = translations.adopt(flowhome.TRANSLATIONS) + sum(  # translations stamped the old way, into their record
        translations.adopt(Path(p["path"]) / translations.IN_PROJECT) for p in projectlist.projects() if Path(p["path"]).is_dir())
    return f"his language: {translations.render()} of flow's files an AI reads" + (f" ({moved} translations' stamps moved into their record)" if moved else "")


def project_keys():
    """Each project's key file written again from his keys and switches (projectkeys), so switches made before this
    version, and a file a test overwrote, hold what the board says."""
    import projectkeys
    moved = projectlist.apart()
    projectkeys.write()
    return "".join(f"project {a} is now {b}: the computer took its name for another's\n" for a, b in moved) + f"project keys: {len(list(projectkeys.KEYS_DIR.glob('*.env')))} key files"


def board_https():
    """The board also at https://<this computer's Tailscale name>/: a phone's share panel (save to Files, to Photos) opens
    only for https pages. Tailscale's own serve hands the board on, with Tailscale's certificate, reachable only from his
    own devices as before (not Funnel: nothing is open to the internet); the board still asks for its token."""
    remote.network(fresh=True)
    if remote.public():  # its web server hands on by what the version before wrote
        remote.publicdoor.renew()
    return "board https: " + (remote.address(PORT, make=True) or "not yet (the board's 「在手机上用」 sets it up)")


def board_https_out():
    print("board https: " + ("removed" if remote.close_board(PORT) else "nothing to remove"))


def desktop_icon():
    told = [f"{k}={v}" for k, v in flowhome.where().items()] if os.name != "nt" else []  # a flow in a folder of its own: its icon opens that one
    return shortcut.make([*(["/usr/bin/env", *told] if told else []), signin.gui_python(), str(DEST / "install.py"), "open"], DEST / "board" / "icon-512.png")


def said(line, file):
    """For taking flow's line out of his file: how it went is shown, and handed on as left behind when it could not be done
    (into-ais: UNREADABLE), so that he does not delete the file itself."""
    print(line)
    return [words.word("{f}（只删里面 flow 的那几行，别删整个文件）", f=file)] if intoais.UNREADABLE in line else []


def taken(take):
    """One part taken out: [what could not be]. Whatever stops it, the parts after it are still taken out."""
    try:
        return take() or []
    except Exception as e:  # its own fault must not keep his keys on this computer
        print(f"not taken out: {getattr(take, '__name__', take)}: {e!r}")
        return [str(e)]


# Everything the install makes outside flow's own folder, in the order it is made: (how it is put there, how it is taken away
# again, which gives a list of what could not be). One list for both, so a new part cannot be left behind: without a way back
# it says why. flow's own folder is copy_plugin and, at the end of an uninstall, uninstall.clean. On Windows install.ps1 adds
# flow's bin folder to his PATH before any of this runs, and uninstall.clean takes it out. What a second flow on this computer
# leaves alone is said by each part itself (flowhome.outside).
PARTS = (
    (intoais.claude_plugin, intoais.claude_plugin_out),
    (his_language, None),  # his texts in his language, inside flow's own folder and his projects' records
    (project_keys, None),  # the key files in flow's own folder
    (intoais.claude_statusline, lambda: said(intoais.claude_statusline(install=False), intoais.CLAUDE_SETTINGS)),
    (intoais.skill_links, intoais.skill_links_out),
    (intoais.codex_hooks, lambda: said(intoais.codex_hooks(install=False), intoais.CODEX_HOOKS)),
    (git_name, None),  # his projects' saves need it from then on
    (signin.put, signin.take),
    (board_https, board_https_out),
    (desktop_icon, shortcut.remove),
)


def open_board():
    if not keeper.answers():
        signin.open_now()
        if not keeper.comes(0.5):
            print(f"the board did not start; what it said: {HOME / 'board.log'}")
            return 1
    webbrowser.open(f"http://127.0.0.1:{PORT}/?token={flowhome.TOKEN.read_text().strip()}")
    return 0


def public(args):
    sys.path.insert(0, str(DEST / "board"))
    import webaddress
    done = webaddress.at(args)
    return print(__doc__) or done if done == 2 else done


def url():
    token = flowhome.TOKEN.read_text().strip() if flowhome.TOKEN.exists() else "(start the board first)"
    if remote.address(PORT):
        print(remote.address(PORT) if remote.public() else f"{remote.address(PORT)}?token={token}")
    for a in remote.addresses():
        print(f"http://{a}:{PORT}/?token={token}")


def remove(everything=False):
    if update.about()["busy"]:
        return print(words.word(uninstall.BUSY["key"])) or 1
    door = taken(lambda: remote.public() and public(["off"]) and None)
    taken(signin.take)  # first: a board still running would write into what is taken away
    left = door + [x for _, take in PARTS if take and take is not signin.take for x in taken(take)]
    print(uninstall.clean(everything, left, shortcut.desktop()))
    print("projects kept")


def give_way():
    """An earlier version is about to be put in, which knows nothing of what this one has added in the other AIs: this one takes
    its own out, the earlier one puts its own in (keeper.py)."""
    for part in (intoais.claude_statusline, intoais.codex_hooks):
        print(part(install=False))
    print("skills taken out" + "".join(f"; still there: {x}" for x in intoais.skill_links_out()))


def stay():
    """The earlier version did not go in and this one is still here: what give_way took out is put in again."""
    for part in (intoais.claude_statusline, intoais.codex_hooks, intoais.skill_links):
        print(part())


def main(args):
    if args[:1] == ["url"]:
        return url() or 0
    if args[:1] == ["public"]:
        return public(args[1:])
    if args == ["start"]:  # what Windows runs at sign-in (signin.put)
        return signin.start()
    if args[:1] == ["update"]:
        return print(keeper.put_in(pressed=True)) or 0
    if args[:1] == ["open"]:
        return open_board()
    if args == ["give-way"]:
        return give_way() or 0
    if args == ["stay"]:
        return stay() or 0
    if args[:1] == ["remove"]:
        return remove(args[1:] == ["all"]) or 0
    if args:  # anything else asks what it can do; only the bare command installs
        return print(__doc__) or (0 if args[0] in ("help", "-h", "--help") else 2)
    copy_plugin()
    ais_setup.find_programs()  # an AI installed from the board is not on the PATH an update runs with
    for put, _ in PARTS:
        print(put())
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
