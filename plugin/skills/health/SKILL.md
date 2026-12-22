---
name: health
description: Asks an AI that did not build them, the checker the owner chose, where the next AI would go wrong in a project's modules; a program starts it and keeps its report, the only thing that makes a module green on the board. Open this by yourself before handing back any task that changed code (skill done asks for it) and before an official release; and whenever the owner asks whether the project is healthy or to check its health (查健康、健康检查、这个项目健康吗). Not for whether a change does what its plan says, that is skill check.
---

# Health

An AI builds for the request in front of it, and finds what it built healthy: asked of its own 39 modules it said yes 39 times; the same model, not having built them, found 21 that were not. So one question is asked, always of an AI that did not build the thing: **the next AI adds a feature here; where does it go wrong, or break what works now?** Whether a task did what its plan says is skill `check`'s.

## How
1. **Which modules.** `python3 ~/.flow3/plugin/scripts/health.py <project> --to-check` lists those no checker has seen as they are now, with their letters (about 3 to a token).
   - Before a task is handed back: add `--base <branch the task started from>`; about 80,000 tokens, what the checker thinks included. Once per task: header `health-checks: 1` and no new word of the owner → do not look again.
   - Before an official release, or when the owner asks: all of them, about 200,000 tokens.
   - Too much → first what guards keys, money and things that cannot be got back, then what changed most; name what was left out.
2. **Commit, then ask**: `python3 ~/.flow3/plugin/scripts/health.py <project> --look <module> [<module> …]`, run in the background (it takes minutes). It starts the checker the owner chose, asks it, keeps its report word for word in `flow/health/` and copies the verdict onto the cards. Green is read from the newest report alone, and only for the code it was about; you never write, change, move or delete one.
3. **Go and look at each piece of evidence** in the code. You think it is wrong: its word stays, and you write on the card's `waits:`, in one sentence, what the owner is to decide. A fault is never made to go away by loosening what found it.
4. **Repair what is real** (skill `fix`) in the modules the task changed. Repaired → `fits: yes`, `gap: -`; it then shows "changed, not checked yet": that is true, leave it. Too big for this task: leave `fits: no` and name it when you hand back. What could lose the owner's things, leak a key or spend money is repaired before a release.
5. Commit the report and the cards; header `health-checks:` one up; one line in `## 进度`: who looked, at what, what was found, repaired, left.
6. **It could not look** (quota, cut off, unsure): say "not checked" and go on. Never green, never several checkers to get round it.

## Next
Before handing back → skill `done`. Before a release → `flow/overview.md` says how many of the modules changed since the last version do not fit; tell the owner. The owner asked → one screen: how many are healthy, which are not and what that means for the owner, which nobody looked at; repairs beyond the task are one short plan (skill `plan`).
