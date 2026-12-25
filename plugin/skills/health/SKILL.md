---
name: health
description: How an AI that did not build them, the checker the owner chose, is asked where the next AI would go wrong in a project's modules and classes, and what you then do with every fault it lists. Open this by yourself before handing back any task that changed code, before a step marked [health], before an official release, and again after the chat was compacted and skill next has been followed. From memory you go by the limits and labels of an older version. Also when the owner asks whether the project is healthy (查健康、健康检查、这个项目健康吗), or wants a messy project tidied so it can keep growing (接手乱项目、整理项目、一改就坏、重构). Not for whether a change does what its plan says, that is skill check.
---

# Health

An AI builds for the request in front of it, and finds what it built healthy: asked of its own 39 modules it said yes 39 times; the same model, not having built them, found 21 that were not. So one question is asked, always of an AI that did not build the thing: **the next AI adds a feature here; where does it go wrong, or break what works now?** It finds faults well and weighs them badly (of 7 heavy ones known beforehand it listed 6 and called 3 heavy; the same code read twice changed its verdict 5 times in 12; of 8 modules it called heavy, 5 held harm that could really be brought about). So its list is noted, for whoever changes that part next, and **only harm somebody really brought about, step by step, is red**. A **heavy** harm: the owner's things lost, money spent, a secret leaked, the owner locked out, a guard taken away, or something that works silently broken. Every look finds more, so waiting for none goes round forever. Plain bugs are listed apart (rules, "Three kinds of looking"). Whether a task did what its plan says is skill `check`'s.

## How
1. **Which modules and classes.** `python3 ~/.flow3/plugin/scripts/health.py <project> --to-check` lists those no checker has seen as they are now, with their letters (about 3 to a token); a class is written `class:<id>`.
   - Before a task is handed back: add `--base <branch the task started from>`. Not the repair task: How it ends, below.
   - Before an official release, or when the owner asks: all of them.
   - How often: the rules' "Fresh eyes" row. At most 3 modules to one checker (about 150,000 tokens), at most 3 checkers at a time; near the quota line (about 95% of the week) stop, and what was not looked at stays "not looked at".
   - Too much → first what guards keys, money and things that cannot be got back, then what changed most; name what was left out.
2. **Commit, then ask**: `python3 ~/.flow3/plugin/scripts/health.py <project> --look <id> [<id> …]`, run in the background (it takes minutes). Before a handback add to the first of them `--task <task id> --base <branch the task started from>`: the checker is then asked too whether the task broke something that worked, and the program writes its answer in the task's header (`broke: yes`, `no` or `unsure`; you never write it). It starts the checker the owner chose, keeps its report word for word in `flow/health/` and copies what it said onto the cards. You never write, change, move or delete a report.
3. **Go through the whole list**, whatever weight each was given, in the modules and classes the task changed: open the code at each piece of evidence, and write in `## 进度` one line for each: true or not and why, repaired or left. A fault is never made to go away by loosening what found it.
4. **Heavy harm, called so or not: bring it about.** In a copy that is thrown away, with made-up keys and data and no way to the owner's files, do the steps and see what comes out. It happens →
   - in what the task changed: repair it (skill `fix`), and do the same steps again to see it is gone: that, not a second look, is the proof;
   - elsewhere, or too big for this task: one line in `flow/health/proven.md` (Proven faults, below); tell the owner at once and put it in the repair task.
   Could not be brought about: `not-seen`, with what was tried; it stays noted. Repaired what a card's `gap` tells of → `fits: yes`, `gap: -`; the module then shows "changed, not checked yet": that is true, leave it. The report's bugs go the same way; the light ones → `flow/overview.md`, found problems.
5. Commit the report and the cards; header `health-checks:` one up; one line in `## 进度`: who looked, at what, what was found, repaired, left.
6. **It could not look** (quota, cut off, unsure): say "not checked" and go on. Never "looked at", never several checkers to get round it.

## Taking over a messy project: keep what it does, make it easy to change
Walked once on a real app made with an AI builder (`setup` and `map` done first). One round tidies what matters most; a big project takes several, each its own task.
1. **Run it** in a copy. Code you did not write runs without the internet and without the owner's files; keys and the real data stay out.
2. **List what it does now**, page by page, in the owner's words, and ask what is missing from the list: only what is on it can be protected.
3. **Look** (above) at all of it, the biggest first. Nothing is changed before every module and class was looked at and the plan approved: changing in between brings new faults and makes the reports out of date.
4. **One plan** (skill `plan`): what is split, joined or removed, in what order, how long, how much quota; and apart from it, the wrong results found. Tidying changes no result, wrong ones included: each of those is the owner's to decide. The owner says yes once.
5. **Protect before touching**: on the old code, record what every function answers, errors too, and what every screen shows; time and chance held still, so that two recordings of the same code are equal. Then break the code on purpose in a few places: a break nobody notices is a hole, and gets its own small test (sample data rarely holds every case). The recordings guard the tidying only: they hold the wrong results too, so take them out when the round is accepted and keep the small tests.
6. **One piece at a time**: the most changed and most tangled first; the door others use stays the same. Replay everything after each piece: equal → commit; not equal → repair it or take that piece back. Before removing something "unused", search for what it exports, not only for its file name.
7. **Look once more** at all of it, the last time. Go through the list and repair as above, no third look. The same one still there after three repairs → its design is wrong: one new plan (step 4). Then skill `done`: before and after in numbers, the list for the owner to try, what is still red or orange and which round it belongs to, the wrong results left as they were.

## Proven faults and the repair task
`flow/health/proven.md` is the one place red comes from, a line for each fault:
`PROVEN | <module id, or class:<id>> | <state> | <what happens to the owner, one sentence in the owner's language> | <file with the steps and what came out>`
- `open`: happens today → red. `if-changed`: happens only once a feature is added as the notes say → not red, goes into the repair task. `not-seen`: tried, did not happen. `fixed`: an AI that did not repair it did the same steps again and it did not happen; the last field names that record. A line whose file is not there proves nothing: it makes nothing red, and a `fixed` without one stays red.
- **The repair task.** Something is `open` and no open task says `repairs: health` in its header → write one, at once and without being asked (skill `plan`): all of them in one task, `state: awaiting-approval`; the owner only reads it and says yes. Never a second one beside it: what is proven later is added to it, or waits until it is handed back. For each: the one cause, where else the same cause is, and what goes; no patch beside it. The same one still happens after three repairs → stop, a plan with another design.
- **How it ends.** No new look: an AI that did not repair them does the first steps of each again (no other fault is looked for), and the walks of what was changed are run again. All gone → `fixed`, hand back; `health-checks:` stays 0. Another fault seen by chance → one line in `flow/overview.md`, found problems, and tell the owner; no new round begins from it. What was changed shows "not looked at" until the next look, before a release at the latest: say so when handing back. (A look before this handback repaired 7 and found 4 more; it would have gone on.)

## Labels
The ruler gives each module and class one, mechanically (`label` in `scripts/health.py`: that and this list are changed together); every screen shows these words with the reasons:
- **repair first** (red): an `open` line in `proven.md`, or its card marked `broken`.
- **look at it** (orange), counted by the program. Module: a call its card does not name, a module on its card's `uses:` that does not exist, a file past 500 lines or 30,000 letters (a Chinese one counts as three), calling round with another module, code repeated in 3 places, code it cannot read, a card whose `classes:` are not those of its files. Class: abstract / concrete misused, a root new since the last version tag, an instance in no module.
- **not looked at** (grey): none of these, and no AI that did not build it has looked at it as it is now. A class is its card, the rules of the classes above it and which files are of it, so work inside a file does not make it "changed"; flow's own records (`flow/`) are no module's code.
- **looked at** (green): none of these, and one has. No promise that nothing is there: what it listed is noted beside it (`fits: no`, `gap`, the report), gives no colour, and is read before that part is changed.

The first sentence (`scripts/health_verdict.py`; the health page, the overview, your status card): how many proven faults are to be repaired ("no telling" while most modules were never looked at), and of the last 10 tasks how many broke something that worked. Say it in these words and never add "safe to go on": on a project known to be messy the same trial broke nothing in 14 changes, so neither number can promise it.

## Next
Before handing back → skill `done`. Before a release → repair every `open` one that loses files, spends money or leaks a secret; tell the owner. The owner asked → one screen: the first sentence, what each proven fault means for the owner, how many of each label.
