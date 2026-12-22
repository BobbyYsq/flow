---
name: health
description: Asks an AI that did not build them, the checker the owner chose, where the next AI would go wrong in a project's modules; a program starts it and keeps its report, the only thing that makes a module green on the board. Open this by yourself before handing back any task that changed code (skill done asks for it) and before an official release; and whenever the owner asks whether the project is healthy or to check its health (查健康、健康检查、这个项目健康吗), or wants a messy project tidied so it can keep growing (接手乱项目、整理项目、一改就坏、重构). Not for whether a change does what its plan says, that is skill check.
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

## Taking over a messy project: keep what it does, make it easy to change
Walked once on a real app made with an AI builder (`setup` and `map` done first). One round tidies what matters most; a big project takes several, each its own task.
1. **Run it** in a copy. Code you did not write runs without the internet and without the owner's files; keys and the real data stay out.
2. **List what it does now**, page by page, in the owner's words, and ask what is missing from the list: only what is on it can be protected.
3. **Look** (above) at all of it, the biggest first. Nothing is changed before every module was looked at and the plan approved: changing in between brings new faults and undoes the green.
4. **One plan** (skill `plan`): what is split, joined or removed, in what order, how long, how much quota; and apart from it, the wrong results found. Tidying changes no result, wrong ones included: each of those is the owner's to decide. The owner says yes once.
5. **Protect before touching**: on the old code, record what every function answers, errors too, and what every screen shows; time and chance held still, so that two recordings of the same code are equal. Then break the code on purpose in a few places: a break nobody notices is a hole, and gets its own small test (sample data rarely holds every case). The recordings guard the tidying only: they hold the wrong results too, so take them out when the round is accepted and keep the small tests.
6. **One piece at a time**: the most changed and most tangled first; the door others use stays the same. Replay everything after each piece: equal → commit; not equal → repair it or take that piece back. Before removing something "unused", search for what it exports, not only for its file name.
7. **Look once more** at all of it. Still faults → no piecemeal repair: find what they share, one new plan (step 4). Then skill `done`: before and after in numbers, the list for the owner to try, what is still not healthy and which round it belongs to, the wrong results left as they were.

## Next
Before handing back → skill `done`. Before a release → `flow/overview.md` says how many of the modules changed since the last version do not fit; tell the owner. The owner asked → one screen: how many are healthy, which are not and what that means for the owner, which nobody looked at; repairs beyond the task are one short plan (skill `plan`).
