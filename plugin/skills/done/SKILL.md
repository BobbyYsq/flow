---
name: done
description: Hands a finished task back to the owner on one screen (what changed, how to try it, risks) and waits for acceptance. Open this when all steps of a task are built (and the check passed, if one was worth running), or the owner asks for a finished task (hand it over; 做完了就交给我、交给我吧).
---

# Done

The owner accepts work by trying it, not by reading code. A handback that says "all passed" for checks that never ran the owner's real path leaves the owner to find the problems. So the handback says honestly what ran and what did not, and gives a few things to try.

## How
1. If you ran a check that did not pass, every symptom it named is fixed (skill `fix`) or written in 交付 as not fixed, with why; it is not checked again (rules' table, row "Fresh eyes"). If you judged no check worth it, say why in 交付.
2. Write `## 交付`, whole (a task handed back before gets a new one, the old one replaced): a one-line conclusion; what you decided on the owner's behalf; what was checked, by whom (vendor, model) and how much quota the check used, with results (passed / failed / not run / blocked — never call something passed that did not run on the owner's real path); a check that did not pass: how many things it found, how many were fixed, and that it was not checked again; 2–5 steps the owner can try (do X → see Y); one line on health: what `health.py <project> --base <the task's base>` shows, in plain words (which modules now use something new, which files passed the size line or got back under it; nothing worse: say so), **every module still warn or problem, also those from before this task, and why**, and which checks this task changed (its "check changed" lines; none: say so); risks as consequences.
3. Translations kept current in the owner's current language only (status card): if it has translations (a folder in the project's `flow/translations/`, or in `~/.flow3/translations/` for flow's own documents: the rules page, the principles explained, the chat rules and the skills), run `translations.py todo <project> <language>` and redo what it lists as stale with skill `language`, so what the owner reads is never behind. flow's own documents count too: their translations live outside the project, so a task that changed `plugin/RULES.md` once left them stale for 9 changes. Other languages are not translated now: the board marks them stale, and switching to one asks to translate it then.
4. Header `state: awaiting-acceptance`, `needs-him:` in the owner's language "try it; say accept if it works" (Chinese: 试一下，没问题就说收), `step:` all done (`<n>/<n>`: handing back is the last step).
5. Show it to the owner, one screen.

## Next
Nothing `queued` → the project's other faults: run the ruler on the whole project and do as the rules say under "Who repairs a fault, and when" (one short plan for what you can repair, what waits for the owner named apart; nothing to repair: say nothing).
A task is `queued` → open skill `do` for the one with the lowest `queue:` now, without waiting for acceptance (rules: tasks are built one at a time, in turn); acceptance of this one is handled when it comes.
The owner accepts (accept, yes, fine; 收、好、可以) → merge per `flow/how-we-build.md` and push `develop` as backup (rules, Backup; pushing `main` or tags, or releasing, needs the owner's approval), header `state: done`, update `flow/overview.md`, module cards `state: ok`. Then record a version, so the owner can always see which version is in use and what each one brought:
- `CHANGELOG.md` at the project root (no file yet, or no version section in it yet: write the whole history first, as skill `setup` says). Move the lines under `## 还没收进版本的` into a new section `## <x.y.z> · <date> · 已收` (accepted) on top, with 2–4 lines on what the owner can now do or see, and `任务：<task-id>`.
- The number follows semantic versioning (semver.org) from the last version: something the owner must use differently → first number up; something new → second; only fixes → third. You judge which. A project whose history keeps lines apart by a prefix (`b-v0.2.0`, `a-v0.5.0`: its CHANGELOG says what each prefix means) continues the last version of the line the task belongs to, prefix kept.
- In the flow plugin's own project also set `"version"` in `plugin/.claude-plugin/plugin.json`. Commit these, then tag that commit on this computer only (pushing tags is an external release): `v<x.y.z>`, or the version as written when it has a prefix; the tag then points at a state that already lists its own version.
- Tell the owner in one line: "recorded as x.y.z". When the owner later approves a release to `main`, change that version's `已收` to `已发布` (released). The owner tries it and says something is wrong → skill `plan` (the rules' table, row "The owner tried a handed-back task").
