---
name: fix
description: Finds the root of a problem in something already built and removes it by deleting, changing in place, or redesigning the related modules together, never by adding a patch beside it. Open this whenever built work misbehaves, at any stage and however small or obvious it looks: a bug, an error, a wrong number, a failing command or test, a check of built work that did not pass, going in circles, or the owner says something finished is wrong (this is wrong, an error, broken, miscounted, again; 这里不对、出错了、坏了、算错了、不对劲、又出问题了). A plan that is wrong goes to skill plan instead, and so does anything the owner says after trying a handed-back task (plan writes it as a fix step, then this skill's method builds that step).
---

# Fix

A fix can break another thing, round after round, until a project cannot move. That happens when the visible symptom is changed and the thing producing it is left alone. This skill exists so a problem is removed at the place that produces it. (Approach adapted from obra/superpowers `systematic-debugging`, MIT.)

The way to avoid patching is to refactor. So a fix is one of three: **delete** what produces the problem, **change it in place**, or **redesign the related modules together**. Adding a rule, a check, a special case or a mechanism next to the problem is a patch, because it leaves the cause in place to show up somewhere else.

## How

1. **Write it down first, however small the fix looks** — the module's card `state: broken` (back to `ok` when fixed: the owner sees on the map what is broken); one line in the task's `## 进度` (no task, or the task is done: `flow/tasks/fixes.md`): what happened, the evidence, the owner's words verbatim. The chat gets compacted and the next chat reads only files; a problem and its root that live only in the chat are lost, and the same mistake comes back. This line, and the root line in step 8, are what this skill leaves behind even for a one-line fix.
2. **Reproduce it and read what it says.** Run what the owner ran; read the whole error. If you cannot make it happen, gather more evidence before guessing.
3. **Read widely before deciding.** The whole project if it fits in your context with room to work (skip `flow/archive/`, vendored code, images, generated results); otherwise every module involved and every module its card says uses it. Also the task's earlier problems and `flow/lessons.md`. Bugs usually sit one or two layers away from where they show, and earlier fixes in the same area are often patches you now have to remove.
4. **Trace back to the source.** Where does the bad value or behaviour start? Follow it upstream until you reach the place that produces it. Look for working code that does the same thing and list how the broken path differs.
5. **Several symptoms at once?** Ask whether they share one source before fixing any of them. Two symptoms with one root get one fix; fixing them separately leaves two patches.
6. **Decide where the fix goes by where the cause is, never by which way is faster.** The cause is inside what was reported (this page, this function, this file): fix it there. The cause is somewhere else (another module, the way the product handles a whole kind of thing): the fix goes there, and when that changes what the owner sees it is a plan (skill `plan`) and the owner decides. Never shape the reported thing around a cause that lives elsewhere: making one page work around a limit of the board, special-casing one input, adding a rule or a lesson that tells everyone to work around it. That leaves the cause in place for every other case, and it is the quickest way out, which is exactly why it is tempting. A report that asks the product to behave differently (keep data somewhere else, handle a new kind of input, add a feature) is not a bug either, even when a checker lists it: it goes to skill `plan`. A sign you have crossed over: the fix adds a new mechanism (a converter, a merge step, a fallback, an instruction to work around something) instead of deleting or correcting something.
7. **Look for earlier patches** on the path: a special case for one input, a branch that corrects a result after the fact, a retry or a fallback that hides a failure. A patch found there is part of the problem: remove it as part of the fix.
8. **Write the root in one sentence** in the same file as step 1, then **list every other place the same cause shows up**, each with its evidence (a file, a page, a kind of input you tried or read). This list is the test: if it names only the thing that was reported, ask whether you looked or only assumed; if it names places your change does not reach, you are at a symptom: go one level deeper, or (step 6) to where the cause is. A lesson in step 12 records this root, never a workaround.
9. **Make the one change**: delete, change in place, or redesign. A redesign (a module doing two jobs, a wrong interface, a dependency the wrong way round, one fact kept in two places) goes to skill `plan`: cards first, then every module on both sides; if what the owner sees changes, the owner sees the whole new plan.
10. **Outside a task**, the fix also adds one line under `## 还没收进版本的` in `CHANGELOG.md` (rules: nothing changes without a trace). **A fault of flow itself** met while working in another project: one line in `~/.flow3/plugin-issues.md` (as the rules' files table says: only about flow, nothing of the project) instead of fixing flow from here; the flow project picks it up.
11. **Read the whole diff** top to bottom, then **walk** what the owner really does with the real AI, and re-run everything the change touches.
12. **One lesson line** in `flow/lessons.md`, tagged `[module]`, about the root, not the symptom; mark an older lesson it replaces as superseded.

If three fixes in a row did not hold, stop fixing: the design is what is wrong. Go to skill `plan`.

Wait for the owner only for the five kinds (money, an external release or promise, irreversible actions, keys or permissions, the owner's decisions); a technical choice is yours.

## Next
A redesign → skill `plan`. A problem the owner met trying a handed-back task is a fix step that skill `plan` wrote (the rules' table): continue with that task's next step. Otherwise continue where you were. A fix of what a check found is not checked again (rules' table, row "Fresh eyes").
