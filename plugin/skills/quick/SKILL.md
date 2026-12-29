---
name: quick
description: Makes a small change the owner asked for in one place (a typo, a label, a color, one value, an undo) at the speed of using an AI directly, and tells the owner how to see it. The only way to change a project without a plan, so never for a bug, for something you noticed yourself, or for a test or a check. Open this when the owner asks for such a change (fix a word, change this number, a typo, a color; 改个字、这个数改成、拼错了、改一下颜色), so small things stay fast and still leave a trace.
---

# Quick

The few changes that need no plan should feel like using an AI directly. They still leave a commit, so the change can be found and undone. Undoing is one of these small things: the owner says to undo a change or go back to a version, and must then see in the version history that something was undone.

## How
1. Read `flow/decisions.md` and the module card and lessons of the module you touch: even a label can be one of the owner's decisions.
2. **All three true, or it is a plan** (skill `plan`): the owner asked for exactly this; it is one place: a wrong word, a label, a colour, one value, or an undo; it touches nothing that finds faults (the ruler, a test, a check). A bug is not quick: its cause is not known yet (skill `fix`). Something you noticed yourself is not quick: nobody asked. Not sure: plan. **Count the places before you answer**: search for every place the change touches; more than one is a plan, however small each is. If it grows on the way, stop and tell the owner why you change over ("quick does not fit, because …; I am using plan"), then use skill `plan`; a "quick" change that spreads is how unreviewed redesigns happen.
3. A page of a web site people already use: not the live files, a trial copy first (skill `do`, "What a product needs"). Anything else: change it; update the module card if what the module does changed; run what it touches. An undo: see below.
4. Add one line under `## 零散小改动（会并进下一个版本）` (small changes, taken into the next version) in `CHANGELOG.md` (an undo too, after the revert, even when the revert took out the undone change's own line: "undone: <what>", in the owner's language) (no such heading: put it above the first version; an old `## 还没收进版本的` there: rename it to this one; the next accepted task's version takes the lines in and the heading goes; no file yet: create it from `templates/changelog.md` (two folders up) with that section only, and the next skill `done` writes the history), then commit with a message starting `quick:` and push as the rules' Backup says.
5. Tell the owner: what changed, how to see it (do X → see Y), what you ran.

## Undoing
The owner says it in plain words ("undo that", "go back to 3.6.0"); there is no button. Never rewrite history:
- **Before any command below**: commit whatever is not committed under `flow/` and in `CHANGELOG.md` (`git add -A -- flow CHANGELOG.md`), and any other file with work not saved: the restores below put those files back as last committed, and what was never committed cannot be got back.
- One change: `git revert <commit>` (a merge commit: `git revert -m 1 <commit>`). A task turned down, undone in a later one: write the undo's commit into the turned-down task's 进度; git counts its work as merged and taken out again, so when it comes back this undo must be undone first (skill `done`, where the owner accepts).
- Back to a version: make the product what it was in that version's commit, whatever was merged since and in which order: `git restore --source=<commit> --staged --worktree -- . ':!flow' ':!CHANGELOG.md'`, then the same with `-- flow/map flow/classes` (the cards describe the code, so they go back with it); then commit once. The version's commit is its tag (`v<version>`, or as written with a prefix); a version without a tag: the Git hash in its section of CHANGELOG (`存档：` or `Git：`).
- Only the product goes back, never the records of what was decided and learned since: undoing a whole task, revert with `--no-commit` and before the commit run `git restore --source=HEAD --staged --worktree -- flow CHANGELOG.md ':!flow/map' ':!flow/classes'` (the cards go back with the code). Documents the owner put or had made there stay too, whichever of the two you undo: leave them out by name (`':!<path>'`).
- Before undoing, say in one line what else goes with it (later changes that depend on it; in a project with several lines kept apart by a prefix, the other line's changes since then).
- The undo itself is a change and always leaves its own CHANGELOG line after the revert (e.g. "undone: the subtraction fix"), even when the revert took out the undone change's line: the history must show that something was undone. It can be undone the same way.
