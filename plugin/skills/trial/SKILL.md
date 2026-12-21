---
name: trial
description: Tries out an approach in a throwaway copy before anything is built into the project, and keeps the trial tied to the task's first problem. Open this when the owner asks to test or try an approach first, or not to build it yet (test it, try it first, see if it works, don't build it; 测试一下、先试试、试一下这个办法、先别装), or when you want to prove an approach works before writing it into a plan. Built work that is wrong is skill `fix`; a plan is skill `plan`.
---

# Trial

A trial answers one question about the first problem: does this approach solve it. Trials go wrong in a fixed way: the pass line is set after the result, a failed trial is followed at once by a new idea instead of the reason, one more round is run and then another, and after a few rounds the work answers a different question than the owner's. Each step below stops one of those.

## How
1. **Approved before trying.** A trial that writes anything new (a program, test papers, a scenario) or uses more than a few minutes of quota is a change: it starts only from a plan the owner said yes to (skill `plan`, `awaiting-approval`, then wait). Writing the plan is not the approval: once a plan for a test was written and the work went straight on, because a test felt like it changed nothing. A quick try of a few minutes that writes nothing needs no plan.
2. **Write before trying**, in the task file: one line in `## 进度` with what part of the task's first problem (the first line of `## 他要的`) this trial answers, what counts as passed (numbers fixed now, never changed after the result), the most it may use (time, tokens, money: money only with the owner's yes), and that a failure is not to be followed by a new approach until its cause is proven. Also which conditions of the real case the trial copies: where the first problem really happened (how long the chat was, how often it was compacted, which data, which project) and that the trial has the same; a trial whose conditions or samples differ from the real case answers another question, so it is not run: say so to the owner and measure in real use instead (once two replays of short chats with no compaction were run to measure drift that really happened after 43 compactions, and measured nothing). Header `trial: running`. Commit.
3. **Only in a copy**: a temp folder, a branch nobody builds on, a test project. The project and the owner's data are not changed by a trial.
4. **Passed** → header `trial: passed`; the result goes back into the plan (skill `plan`): the approach is built only through an approved plan.
5. **Not passed** → header `trial: failed` at once (the status card then tells every turn to find the cause first). For each place it failed, read the raw record of that run (what the program or AI saw, what it did, why), the way skill `fix` steps 2–5 and 8 find a cause; then prove the cause: change that one thing, keep the rest the same, run it again. Proven → header `trial: cause`, the cause in one line in 进度 with its evidence. No new approach is proposed, to the owner or in the task file, while the header says `failed`.
6. **The same question failed twice** (two trials of it, each with its cause proven) → stop. Tell the owner, on one screen: what was tried, the two causes, and your judgement whether the approach can still work (a fixable cause) or the direction is wrong (the cause is in the idea itself), and what you recommend. The owner decides whether to go on.
7. **Report**: the first line answers the task's first problem: is it solved by this approach, yes, no or not yet, and on what evidence. Then what was tried, the numbers against the line fixed in step 2, what it used.

## Next
Passed or the cause proven → skill `plan` (the plan says what the trial showed). Stopped after two failures → wait for the owner.
