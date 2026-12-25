---
name: move
description: Moves the owner's projects and flow to another computer: lists what moves, gets the owner's yes, moves, checks the new computer works. Open this when the owner is moving to a new computer or asks how to move (new computer, move, migrate; 换电脑、搬过去、迁移、新电脑).
---

# Move

Changing computers should need no work from the owner beyond logging in to their own AI accounts, but work, settings or logins lost in a move cannot be got back. So nothing moves before the owner says yes to the full list, and keys, tokens and logins are never copied without the owner's explicit yes.

## How
1. **Ask first**: the user name on the new computer, and whether flow is already there. Then, on the old computer, one screen for the owner:
   - projects: folders, unpushed branches, uncommitted work; what a project starts by itself from outside its folder (sign-in items, crontab);
   - flow's home, `~/.flow3`: the `*.json` files and what `HIS` in `~/.flow3/plugin/scripts/flowhome.py` lists, except what stays (below);
   - what was said in the chats, not in flow's home: each AI keeps its own, Claude in `~/.claude/projects` (its memory of each project too), Codex in `~/.codex/sessions`; look where any other AI the owner uses keeps them;
   - the owner's own rules for the AIs: `~/.claude/CLAUDE.md`, `~/.claude/skills`, `~/.codex/AGENTS.md`. `~/.claude/settings.json` and `~/.codex/config.toml` name folders of the old computer: take over only the lines the owner needs;
   - **keys, asked for on their own**, by file name, never their content: `apikeys.json`, `backup-keys.json`, `login.json`, `logins.json` (each also as `.last`), `token`, `keys/`, and `.env` files in the projects. Without that yes they stay, and the owner puts the keys in again on the board. Say too that a key once typed into a chat is in that chat's record;
   - **what stays, because it is about the old computer**: `update.json`, `*-originals`, `*.lock`, logs, and flow's own program (`PROGRAM` in flowhome.py);
   - to do there by the owner: log in to each AI and to GitHub; sleep off, power, Tailscale ("Use on your phone" in the board's settings sets it up).
   End by asking for a yes to the list, and a separate one for the keys.
2. **With the yes**: commit every project's work (never a file that holds a key) and write the list to `~/.flow3/move-list.md`, each item with its size or number of files, and below it steps 3 and 4: the AI on the new computer has no flow yet and works from this file. A project with a backup: `python3 ~/.flow3/plugin/scripts/backup.py push <folder>`, never a push of your own (it looks first whether the place is public). Carry everything over (a disk, a direct copy between the two computers), each project as its whole folder: that also brings what is in no save and projects with no remote. The chats go last, when every other chat on the old computer has ended; the one that does the move is copied once more at its very end, or its last words are missing.
3. **On the new computer, the owner's things first, then flow**: a board that is already open could write over them.
   - flow is there already: `python3 ~/.flow3/plugin/install.py remove` (it keeps the settings there: look at them, and ask the owner before replacing any).
   - Put the things in `~/.flow3`. Another user name or folder: correct each `path` in `projects.json`; run `git worktree repair` in a project with worktrees; rename each project's folder in `~/.claude/projects` to its new path with every character other than A-Z, a-z, 0-9 written as `-`, or Claude starts there without its memory of the project (a chat resumed by its id is found either way); the board lists by folder, so say that chats from before may be missing from its list.
   - Install flow with the public line in its README (https://github.com/BobbyYsq/flow), as any owner does. Never `install.py` from a folder with the source code: such an install is not updated.
   - Check every item against the list (the same number of files, the same last commit); open each project on the board, run it, and go on with one old chat of each AI. Until all of it agrees, the old computer stays as it is, and no project is worked on at both.
4. Tell the owner the new board address, what did not come over, and 2–5 things to try.
