---
name: quick
description: Makes a small change the owner asked for in one place (a typo, a label, a color, one value, an undo) at the speed of using an AI directly, and tells the owner how to see it. The only way to change a project without a plan, so never for a bug, for something you noticed yourself, or for a test or a check. Open this when the owner asks for such a change (fix a word, change this number, a typo, a color; 改个字、这个数改成、拼错了、改一下颜色), so small things stay fast and still leave a trace.
---

# Quick

The few changes that need no plan should feel like using an AI directly. They still leave a commit, so the change can be found and undone. Undoing is one of these small things: the owner says to undo a change or go back to a version, and must then see in the version history that something was undone.

## How
1. Read `flow/decisions.md` and the module card and lessons of the module you touch: even a label can be one of the owner's decisions.
2. **All three true, or it is a plan** (skill `plan`): the owner asked for exactly this; it is one place: a wrong word, a label, a colour, one value, or an undo; it touches nothing that finds faults (the ruler, a test, a check). A bug is not quick: its cause is not known yet (skill `fix`). Something you noticed yourself is not quick: nobody asked. Not sure: plan. If it grows on the way, stop and use skill `plan`; a "quick" change that spreads is how unreviewed redesigns happen.
3. Change it; update the module card if what the module does changed; run what it touches. An undo: do it as the rules' Undo section says (`git revert`, never rewriting history; first say in one line what else goes with it).
4. Add one line under `## 还没收进版本的` (not yet in a version) in `CHANGELOG.md` (an undo too, after the revert, even when the revert took out the undone change's own line: "undone: <what>", in the owner's language) (the next accepted task's version takes it in; no file yet: create it from `templates/changelog.md` (two folders up) with that section only, and the next skill `done` writes the history), then commit with a message starting `quick:` and push as the rules' Backup says.
5. Tell the owner: what changed, how to see it (do X → see Y), what you ran.
