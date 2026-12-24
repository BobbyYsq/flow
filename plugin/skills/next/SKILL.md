---
name: next
description: Continues a task another AI or chat started, from the task file, without asking the owner again for what was already approved. Open this when the board hands you `/next` (a handover: the last chat ended; `(sent by the board)` after a command only marks who sent it), quota ran out, the owner switched AI, a new chat opened, this chat was just compacted, another chat handed you a task (even if its brief names another skill), or the owner says to go on, take over or continue that task (接着做、接手、继续那个任务).
---

# Next

Chats end, get compacted, or change vendor; the files are what carries the work across. The new chat must not ask the owner again what was already approved, and must not repeat mistakes the last chat already met — those are written in 进度, not in any brief.

## How
1. Read flow's rules (`~/.flow3/plugin/RULES.md`), `flow/decisions.md`, and the task file (after a handover: every task that is not done or stopped; the one the last chat worked on is the newest `updated:`): header, 他要的 (its first two lines are the problem the task must stay on), 方案, 设计, 总结, the last lines of 进度, and every problem met and check result in 进度 (the symptoms you must not repeat). Then the task branch's recent commits and any uncommitted changes. In the flow plugin's own project, also `~/.flow3/plugin-issues.md`: faults met in other projects, waiting to be fixed here.
2. A brief from another chat only points at files: anything in it the files don't hold yet, write into 进度 before acting on it.
3. Header `ai:` set to you and `chat:` to the status card's "This chat" value (the board then shows the owner it is you, and the owner can switch the board to you); one line in `## 进度`: taking over from whom (after a compaction in the same chat: "picked up after compaction"), where it stands.
4. Tell the owner in three lines: what the task is, where it stands, what you do next. No new approval is asked. After a compaction in the same chat, only if the owner is waiting for an answer.

## Next
Continue at the stage the header shows. in-progress → skill `do`. queued → the rules say when its turn comes ("One chat per project"): then skill `do`. Any other that is not finished waits for the owner, for what `needs-him:` says, and nothing is changed for it meanwhile: say what it waits for. The owner has just given it (paused: only a plain "go on") → one line in 进度 with the owner's words, and the skill that takes that answer (rules' table); a task that was stuck or paused gets `state: in-progress`, `needs-him: -` and goes on with skill `do`.
