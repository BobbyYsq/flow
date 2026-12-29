---
name: test
description: How to find out whether something really works, and first whether it needs a real test at all (most things do not). Open this before you write a test, an exam or a trial to prove that a feature, skill or approach works, before a step marked [test], again after the chat was compacted and skill next has been followed, and when the owner asks to test or try something (测试一下、先试试、证明它有用). From memory the test comes out wrong: other conditions than where the problem happened, a pass line so loose that a bad thing passes, the builder judging itself. Not for small changes: those are looked at or walked through once before handing back. Something built that is wrong is skill fix.
---

# Test

Most work needs no test of its own: a small thing is walked through once, how it looks and feels is the owner's to say, and whether a flow helps shows in real use (note what it got right and wrong the next few times). A skill is proven before it is kept: skill `make-skill`. A wrong test does more harm than none: right work is changed to please it. This way of testing is not proven to work better; it is what went wrong before, written down.

## When it is worth it
The result decides something that cannot simply be tried and taken back, or the owner wants to show others that it works. Then it is a plan first (skill `plan`): what it costs and what each result leads to. Otherwise: do not test, say so.

## How
1. **Ask the owner's question, by the owner's standard.** Copy the standard word for word as it was last put to the owner and agreed (where and when), and hold what will be asked and counted against it, word by word: a condition more or less → do not run it. Then: if this passes, is the owner's problem solved? If the work is right, could it still fail? "Not quite" or "yes" → another test.
2. **Same conditions as where it went wrong**: the data and its size, how long the chat, which AI, what it was given to read. One that matters differs → do not run it; write "not tested", and why.
3. **Test the test**: something known to be right must pass, something known to be wrong must be caught. Else its results are void, the good ones too.
4. **Written and committed before the run**, in `flow/tasks/<task>.test.md`, one line for each: the standard beside what is asked (1), the conditions (2), what is known to be right and to be wrong and what they showed (3), what counts as passed, how many times and why that many, the most it may use, what each result leads to, who judges (5). A line missing → do not run. An AI answers differently each time: one run proves little.
5. **Who judges**: a program only what can be counted; meaning, an AI that took no part and does not know which answer is hoped for; never the one that built it.
6. **Not passed**: find out whether the work, the test, the standard or chance was wrong, and write down the evidence, before telling the owner why and before changing anything. The same question not passed twice → stop and tell the owner.
7. **Report**: is the problem solved, yes, no or not yet; who judged and where the raw record is; what this cannot show.

## Next
The work is wrong → skill `fix`. Otherwise back to where you came from.
