---
name: move
description: Moves the owner's projects and flow to another computer: lists what moves, gets the owner's yes, moves, checks the new computer works. Open this when the owner is moving to a new computer or asks how to move (new computer, move, migrate; 换电脑、搬过去、迁移、新电脑).
---

# Move

Changing computers should need no work from the owner beyond logging in to their own AI accounts, but work, settings or logins lost in a move cannot be got back. So nothing moves before the owner says yes to the full list, and keys, tokens and logins are never copied without the owner's explicit yes.

## How
1. On the old computer, one screen for the owner: projects (folders, unpushed branches, uncommitted work), flow's home (`~/.flow3`: project list, settings, board address, the plugin issues log `plugin-issues.md`, translations of the rules page), AI logins (to log in again on the new computer), system settings to set there (sleep off, Tailscale, power; "Use on your phone" in the board's settings sets up Tailscale there). End by asking for a yes.
2. With the yes: commit every project's work; push branches to their remotes (the yes covers this push); write `~/.flow3/move-list.md`.
3. On the new computer (a chat there): clone each project, install flow (`python3 <plugin>/install.py`), restore the project list, start the board; open each project on the board and run it.
4. Tell the owner the new board address and 2–5 things to try.
