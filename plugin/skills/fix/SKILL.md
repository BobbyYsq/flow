---
name: fix
description: How the root of a problem in something already built is found and removed, by deleting, changing in place, or redesigning the related modules together. Open this the moment built work misbehaves, before you change anything for it, also in the middle of other work and when the cause looks obvious: an error, a wrong number, a failing command or test, a check of built work that did not pass, going in circles, a step marked [fix]; or the owner says something finished is wrong (this is wrong, broken, again; 这里不对、出错了、坏了、算错了、不对劲、又出问题了). Open it again after the chat was compacted, once skill next has been followed. From memory you repair what is seen and the cause stays: a patch. A plan that is wrong goes to skill plan instead, and so does anything the owner says after trying a handed-back task (plan writes it as a fix step, then this skill's method builds that step).
---

# Fix

A fix can break another thing, round after round, until a project cannot move. That happens when the visible symptom is changed and what produces it is left alone. (Approach adapted from obra/superpowers `systematic-debugging`, MIT.)

So a fix is one of three: **delete** what produces the problem, **change it in place**, or **redesign the related modules together**. A rule, a check, a special case or a fallback added beside it is a patch: the cause stays and shows up elsewhere. Loosening, switching off or going round what reported the problem (the ruler, a test, a check, an error) is the worst patch: nobody is told any more.

**First find, then ask, then change.** Steps 1–8 change nothing but records.

## How
1. **Write it down first, before you change anything, however small it looks**: the module's card `state: broken` (back to `ok` when fixed); one line in the task's `## 进度` (no task, or the task is done: `flow/tasks/fixes.md`) with what happened, the evidence, the owner's words. What lives only in the chat is lost.
2. **Make it happen** and read the whole error. You cannot → gather evidence first; a cause you did not see is written as a guess, never as the reason.
3. **Read** every module involved and every one its card says uses it, the task's earlier problems, `flow/lessons.md`.
4. **Trace it upstream** to the place that produces the bad value or behaviour. Working code that does the same thing shows how the broken path differs.
5. **Several symptoms?** One source gets one fix.
6. **The fix goes where the cause is, never where it is faster.** "The check that reported it is wrong" is nearly always the wrong answer: show first that what it points at is sound, and say it apart in the plan. A sign you are patching: the fix adds something (a converter, a retry, a fallback, a note to work around it) instead of deleting or correcting. The product is asked to behave differently (a new kind of input, a feature) → not a bug: skill `plan`.
7. **Earlier patches on the path** (a special case, a result corrected afterwards, a retry that hides a failure) are part of the problem: take them out with it.
8. **Write the root in one sentence** beside step 1, then **every other place the same cause shows up**, each with its evidence. Only the reported place on the list → did you look, or assume? A place your change does not reach → you are at a symptom: go deeper. The root already stands as "can wait" (`gap` or `harm` of a card, an `if-changed` line) → one line in `flow/health/proven.md` (skill `health`, Proven faults), `open`, or `repaired` once it is.
9. **Get the yes.** Covered by a plan the owner started (a step of it, or your own work in that task) → you have it: go on, never ask twice. Not covered → a short plan (skill `plan`: what is wrong, why, what will be changed, what the owner will see, what the owner will no longer have or "nothing", how it will be tried), header `awaiting-approval`, show it, and stop until the owner's start word. Several repairs waiting: one plan.
10. **Make the one change**, at every place on the list of step 8. A redesign → skill `plan`: cards first, then every module on both sides.
11. **Try it**: the steps of step 2 again, everything the change touches, and what the owner really does, with the real AI. Read the whole diff and ask what the change itself can break: what was there before and is gone, what happens when it stops halfway.
12. **One lesson line** in `flow/lessons.md`, tagged `[module]`: the root, never a workaround; an older lesson it replaces is marked superseded. Outside a task also one line under `## Small changes (they go into the next version)` (in the owner's language) in `CHANGELOG.md` (skill `quick`, step 4).

Three fixes in a row did not hold → the design is wrong: skill `plan`.
A fault of flow itself, met in another project: one line in `~/.flow3/plugin-issues.md` (only about flow, nothing of the project); do not fix flow from there.

## Engineering principles
<!-- principles --> The 12 engineering principles: the rules page (`~/.flow3/plugin/RULES.md`), section "Engineering principles".

## Next
A redesign → skill `plan`. A problem the owner met trying a handed-back task is a fix step that skill `plan` wrote (the rules' table): continue with that task's next step. Otherwise continue where you were.
