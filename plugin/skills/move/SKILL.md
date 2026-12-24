---
name: move
description: Moves the owner's projects and flow to another computer: lists what moves, gets the owner's yes, moves, checks the new computer works. Open this when the owner is moving to a new computer or asks how to move (new computer, move, migrate; 换电脑、搬过去、迁移、新电脑).
---

# Move

Changing computers should need no work from the owner beyond logging in to their own AI accounts, but work, settings or logins lost in a move cannot be got back. So nothing moves before the owner says yes to the full list, and keys, tokens and logins are never copied without the owner's explicit yes.

## How
1. On the old computer, one screen for the owner: projects (folders, unpushed branches, uncommitted work), flow's home (everything in `~/.flow3` that is the owner's: the `*.json` files and what `HIS` in `~/.flow3/plugin/scripts/flowhome.py` lists, such as the board's notes on the chats, translations and the plugin issues log), what was said in the chats (not in flow's home: each AI keeps its own, Claude in `~/.claude/projects`, Codex in `~/.codex/sessions`; look where any other AI the owner uses keeps them), AI logins (to log in again on the new computer), system settings to set there (sleep off, Tailscale, power; "Use on your phone" in the board's settings sets up Tailscale there). End by asking for a yes.
2. With the yes: commit every project's work and write the list, each item with its size or number of files, to `~/.flow3/move-list.md`. Then carry everything on it over (a disk, a direct copy between the two computers): each project's whole folder, which also brings what is in no save and projects with no remote, and what is the owner's in flow's home; keys and tokens only with their own yes. A project with a backup: also `python3 ~/.flow3/plugin/scripts/backup.py push <folder>`, never a push of your own (it looks first whether the place is public).
3. On the new computer (a chat there): install flow (`python3 <plugin>/install.py`), put the owner's things in its home, correct the folders in the project list, start the board; check every item of the list against the old computer (the same number of files, the same last commit); open each project on the board and run it. Until all of it agrees, tell the owner to leave the old computer as it is.
4. Tell the owner the new board address and 2–5 things to try.
