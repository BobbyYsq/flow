---
name: status
description: Shows the owner where every task stands on one screen with progress bars, what is stuck and what the owner must do, read from the task files and commits. Open this whenever the owner asks where things stand (progress, how far, what's stuck; 进度、做到哪了、进度条、现在什么情况、卡住了吗、卡在哪), even in the middle of other work and even if you think you remember.
---

# Status

The owner asks for progress because a chat cannot be seen into. An answer from memory drifts from what the files and commits say. So read the files every time, even mid-task.

## How
1. Run `python3 ~/.flow3/plugin/scripts/tasknote.py <project> list`: every task that is not finished, those that wait for the owner first, each with its bar and steps. Then, for the task being built, read the last lines of its `## 进度` and its branch's `git log`; and what changed since the newest version in `CHANGELOG.md` (`git log <its tag, else its Git hash>..develop`), told in plain words. In the flow plugin's own project, also count the lines of `~/.flow3/plugin-issues.md` not yet marked fixed. And whatever this project's `flow/how-we-build.md` says to count in a progress answer.
2. Answer on one screen: one line (done / working on X / stuck on Y and what the owner must do); **everything that waits for the owner, one by one with what to do, none left out or put together as "and some others"**; every other open task with its bar, as the list gives them; a small table of the steps of the one being built (done / in progress / paused / not started / stuck, and why); problems met and how each was handled (root fixed or not yet), honestly.
3. A header that disagrees with the commits: say so and correct the header. Change nothing else: the owner asked a question, not for work.
