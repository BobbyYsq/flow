"""flow put into the AIs on this computer, and taken out again (module into-ais): Claude Code's plugin and status line,
the skills in the folders Codex and Antigravity read, Codex's hook. What is his in those places is never changed. For each
part, putting in and taking out stand side by side: a new part gets both here, the mark flowhome.outside,
and a line in install.py's PARTS."""
import json
import os
import shutil
import subprocess
from pathlib import Path

import flowhome
import store
from flowhome import CLAUDE_HAS, HOME, IN_CLAUDE, MARKET

NOT_IN_CLAUDE = "claude plugin install failed: "  # tools/public/install.sh and install.ps1 look for this line and tell him
SKILL_DIRS = {"codex": Path.home() / ".agents" / "skills", "antigravity": Path.home() / ".gemini" / "skills"}  # a folder the Antigravity CLI reads (antigravity.google/docs/skills); ais.json's _doc names this place
COPY = ".flow-copy"  # the mark in a skill's folder that is a copy, not a link


def sh(*cmd):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True)
    except OSError as e:  # the program is not on this system (launchctl on Linux, systemctl on a Mac)
        return 127, str(e)
    return r.returncode, (r.stdout + r.stderr).strip()


@flowhome.outside("claude: left to the flow in ~/.flow3")
def claude_plugin():
    """flow as a plugin of Claude Code, from the marketplace file in flow's own folder."""
    (HOME / ".claude-plugin").mkdir(exist_ok=True)
    (HOME / ".claude-plugin" / "marketplace.json").write_text(
        '{"name": "%s", "owner": {"name": "flow"}, "plugins": [{"name": "flow", "source": "./plugin", '
        '"description": "flow on this computer"}]}\n' % MARKET)
    if not shutil.which("claude"):
        return "claude not found: skipped"
    sh("claude", "plugin", "marketplace", "add", str(HOME))
    sh("claude", "plugin", "marketplace", "update", MARKET)
    code, out = sh("claude", "plugin", "install", IN_CLAUDE)
    if code != 0 and "already" not in out.lower():
        return NOT_IN_CLAUDE + out[-300:]
    code, out = sh("claude", "plugin", "update", IN_CLAUDE)
    if code != 0:
        return NOT_IN_CLAUDE + out[-300:]
    return "claude: " + IN_CLAUDE


@flowhome.outside(())
def claude_plugin_out():
    """[what is still there: the line he can run himself]"""
    sh("claude", "plugin", "uninstall", IN_CLAUDE)
    sh("claude", "plugin", "marketplace", "remove", MARKET)
    try:
        there = IN_CLAUDE in CLAUDE_HAS.read_text(encoding="utf-8")
    except OSError:
        there = False
    return [f"Claude Code: claude plugin uninstall {IN_CLAUDE}"] if there else []


@flowhome.outside(())
def skill_links_out():
    """flow's skills out of those folders: the links, and the copies that carry the mark. [what could not be deleted]"""
    left = []
    for folder in SKILL_DIRS.values():
        for old in folder.glob("flow-*"):
            try:
                if old.is_symlink():
                    if Path(os.readlink(old)).parts[-3:-1] == ("plugin", "skills"):  # flow's; one of his own by such a name stays
                        old.unlink()
                elif (old / COPY).exists():
                    shutil.rmtree(old)
            except OSError:
                left.append(old)
    return left


@flowhome.outside(())
def claude_copies():
    """The folders of Claude Code's own copy of the plugin: it reads flow's skills and hooks there."""
    try:
        there = json.loads(CLAUDE_HAS.read_text(encoding="utf-8")).get("plugins") or {}
        return [Path(i["installPath"]) for i in there.get(IN_CLAUDE, []) if i.get("installPath")]
    except (OSError, ValueError, TypeError, KeyError, AttributeError):
        return []


@flowhome.outside({})
def copied_skills():
    """The folders of skills that are copies (Windows without developer mode), {folder: the skill's name}: a link shows what
    changes in flow's own folder, a copy has to be written again (flowtexts.put)."""
    return {d: d.name.removeprefix("flow-") for folder in SKILL_DIRS.values() for d in folder.glob("flow-*") if (d / COPY).exists()}


@flowhome.outside("skills: left to the flow in ~/.flow3")
def skill_links():
    """Each AI that reads skills from a folder of its own gets flow's skills there (Claude has them as a plugin).
    A link where the system allows one, else a copy (Windows without developer mode). One of his own by such a name stays as it
    is, and the others go in beside it."""
    said = []
    skill_links_out()  # those of an earlier install: made again below
    for ai, folder in SKILL_DIRS.items():
        folder.mkdir(parents=True, exist_ok=True)
        there = {p.name for p in folder.glob("flow-*")}  # flow's are out: his own, or what could not be deleted
        for skill in sorted((flowhome.PLUGIN / "skills").iterdir()):
            if (skill / "SKILL.md").exists() and f"flow-{skill.name}" not in there:
                try:
                    (folder / f"flow-{skill.name}").symlink_to(skill, target_is_directory=True)
                except OSError:
                    shutil.copytree(skill, folder / f"flow-{skill.name}")
                    (folder / f"flow-{skill.name}" / COPY).write_text("made by flow's install; replaced on update\n")
        said.append(f"{ai}: {len(list(folder.glob('flow-*'))) - len(there)} skills" + "".join(f"; {n} was there already, left as it is" for n in sorted(there)))
    return ", ".join(said)


UNREADABLE = "unreadable"  # in what a part says when it could not touch his file: flow's line is then still in it
CLAUDE_SETTINGS = Path.home() / ".claude" / "settings.json"
STATUSLINE = f"python3 {flowhome.tilde(flowhome.PLUGIN / 'scripts' / 'statusline.py')}"  # the same text as installs before, so his is recognized


@flowhome.outside("status line: left to the flow in ~/.flow3")
def claude_statusline(install=True):
    """Claude gives its 5-hour and weekly quota only to the status line, so flow's status line keeps the numbers for
    the board's rings (his yes, 2026-12-11). Added only when he has no status line of his own; removed only if it is
    flow's. The rest of his Claude settings is kept as it is."""
    said = []

    def put(cfg):
        mine = (cfg.get("statusLine") or {}).get("command") == STATUSLINE
        if install and not cfg.get("statusLine"):
            said[:] = ["flow's added"]
            return {**cfg, "statusLine": {"type": "command", "command": STATUSLINE}}
        if not install and mine:
            said[:] = ["flow's removed"]
            return {k: v for k, v in cfg.items() if k != "statusLine"}
        said[:] = ["flow's" if mine else "his own, left alone (the board shows Claude's quota as unknown)"]
    try:
        store.change(CLAUDE_SETTINGS, put, {}, theirs=HOME, indent=2)
    except (store.Broken, OSError):  # not to be read, or locked
        return f"Claude settings {UNREADABLE}: status line left alone (the board shows Claude's quota as unknown)"
    return "status line: " + said[0]


CODEX_HOOKS = Path.home() / ".codex" / "hooks.json"
OF_FLOW = str(flowhome.PLUGIN / "scripts") + os.sep  # in a command of Codex's hooks: it is flow's, whichever version wrote it
CODEX_CARD = {event: f'python3 "{flowhome.PLUGIN / "scripts" / "card.py"}" {mode}' for event, mode in (("PostToolUse", "step"), ("PostCompact", "compacted"))}


@flowhome.outside("codex's hook: left to the flow in ~/.flow3")
def codex_hooks(install=True):
    """Codex gets what Claude gets from hooks/hooks.json after every tool call: his language and the step's skill (card.py
    step); and card.py hears of a compaction (Claude says it at SessionStart). They are in Codex's own hooks file. His own
    hooks there are kept; only flow's entries (known by the folder of the program they run) are added or removed. Codex runs a new hook only
    once he trusts it (/hooks in Codex): its own safety, never bypassed; an entry is written as earlier versions wrote it,
    so a trust he gave then still holds."""
    said = ["codex: flow's reminders " + ("already there" if install else "not there")]

    def put(cfg):
        hooks = new = cfg.get("hooks") or {}
        for event in dict.fromkeys([*hooks, *CODEX_CARD]):
            was, command = hooks.get(event, []), CODEX_CARD.get(event) if install else None
            flows = lambda h: OF_FLOW in (h.get("command") or "")  # noqa: E731
            kept = [g if not any(map(flows, g.get("hooks", []))) else {**g, "hooks": [h for h in g["hooks"] if not flows(h)]} for g in was]
            kept = [g for g, old in zip(kept, was) if g.get("hooks") or g is old]  # he may have put one of his own beside flow's
            new = {**new, event: kept + ([{"matcher": ".*", "hooks": [{"type": "command", "command": command, "timeout": 5}]}] if command else [])}
        new = {k: v for k, v in new.items() if v or k in hooks and not hooks[k]}
        if new == hooks:
            return None
        said[:] = ["codex: flow's reminders " + ("added (Codex asks him once to trust them: /hooks)" if install else "removed")]
        return {**cfg, "hooks": new}
    if not CODEX_HOOKS.parent.is_dir():
        return "codex: not installed, no hooks"
    try:
        store.change(CODEX_HOOKS, put, {}, theirs=HOME, indent=2)
    except (store.Broken, OSError):
        return f"Codex hooks file {UNREADABLE}: left alone (Codex runs without flow's reminders)"
    return said[0]


def put_in():
    """Every part, for an AI that came after flow was installed (ais-setup: it answered him). [what each said]"""
    return [claude_plugin(), claude_statusline(), skill_links(), codex_hooks()]
