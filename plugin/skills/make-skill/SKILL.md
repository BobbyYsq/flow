---
name: make-skill
description: How to write a new skill, or change what an existing skill tells an AI to do, and prove that it helps before it is kept. Open this when the owner asks to save something as a skill (存成技能、写个技能), before an approved plan's step writes a skill or changes how one works (改技能的做法: that request itself is skill plan), and again after the chat was compacted and skill next has been followed; also when a skill-creator is at hand. From memory the skill gets written straight away and called proven because it reads well; nobody saw what an AI does without it. Not for a typo or a wording that changes nothing an AI does (skill quick), and never unasked.
---

# Make a skill

A skill is a page an AI reads before it does something. A page that reads well may still change nothing: the AI may already do it right, not open the page, or do worse with it. So a skill is kept only for a difference that was seen. (After obra/superpowers `writing-skills`, MIT, and Anthropic's skill-creator.)

"A fresh AI" below is one that has not seen this chat: a helper, or your vendor's command that runs one prompt. Each works in its own copy of the project, in a temporary folder, and is given only what the owner would say: not the mistake you look for, nor that it is a test.

## How
1. **Is it worth a skill?** Name the mistake that really happened: where, when. An existing skill about the same thing → change that one.
2. **Tasks, before any wording**: 3 that the mistake would show up in, put as the owner would put them, and 2 that look alike but where the skill must stay closed. Beside each, what a right result has. Write them in `flow/tasks/<task>.test.md` (no task: `<skill>.test.md`); how a test is made honest: skill `test`, How 1–4.
3. **Without it first.** A fresh AI does each of the 3 tasks 3 times, without the skill (changing one: with the old version). Keep what they made. All right → **stop: write nothing**, and tell the owner that it is not needed, with what they made as proof; also when the owner asked for it by name. Only if the owner then still wants it, write it.
4. **Write it**, only what cures the mistakes just seen, as short as it can be: what goes wrong and why, then the steps. The `description:` says when to open it, in words the owner would use, and what goes wrong from memory; not what the steps are, or the AI follows the summary and never opens the page.
5. **With it.** Fresh AIs, the same 3 tasks 3 times, told only that the skill is there; and the 2 others once each. Then another fresh AI judges: it gets the results of both sides mixed, without being told which is which, and what a right result has. Never you. Kept only when more are right with it than without, no task got worse, and it stayed closed for the 2.
6. **Not better** → change it from what was seen and do 5 again, twice at most. Then remove it (a changed skill goes back to the old version) and say so.

A skill for every project is installed in the vendor's own folder of skills only after it passed, and only when the owner wants it everywhere.

## Report
To the owner, on one screen: what an AI got wrong without it; right without → right with, for each task, out of how many; who judged; kept or not; what this does not show. The same goes in the test file, with the vendor and model it was tried on: another model may no longer need it. The next 3 real uses each get a line there: did it help?

## Next
Back to where you came from: the task's next step (skill `do`), or nothing. A kept skill that goes wrong later → skill `fix`.
