---
name: do
description: How a step of an approved plan is built. Open this before the first change of every step marked [do], also when nobody has spoken and you are working on from the step before, and again after the chat was compacted, once skill next has been followed (what comes back by itself may be cut or out of date). From memory the same things go wrong: several steps built in one go and the progress line left out, code changed before the places that use it were read, cards left behind. Also open it right after the owner starts a plan with the start word (开工, Start building: the board's button, or a message that is only that word; no other yes starts a plan), and whenever you resume an approved plan that is not paused (a paused one resumes only when the owner plainly says to go on).
---

# Do

Once the owner has started a plan, the owner should not have to watch. Two things go wrong without care: work cut off halfway that no other chat could pick up, and work that drifted from what was approved. So build exactly the approved 设计, and leave the files so any AI can continue from the last step.

## How

1. **Check it is in the plan.** What you are about to build must be in the last numbered list of `## 设计` (the board shows the owner those steps, nothing else). Something approved but shown only in the chat → skill `plan` first, to write it there.
2. **Record the start**: `wishes:` must be 0 (else skill `plan` first). Date and the owner's words in `## 进度`. Several plans approved at once: in each, header `state: queued` and `queue:` its place in the owner's order, `needs-him: -`; then start the first (rules: tasks are built one at a time, in turn). Header of the one you start: `state: in-progress`, `ai:` you, `chat:` the status card's "This chat" value (and your name if you have one): the board shows the owner on the task who is doing it, with a way to the chat to talk to you.
3. **Re-read** the task file, `flow/decisions.md`, and the lessons tagged with the modules in `## 设计`. If the plan would break a decision, stop and tell the owner.
4. **Work on a branch named after the task.** For each step of `## 设计` not done yet (after the first `<steps done>` of `step:`), open the skill it names first, again after a compaction:
   - Read every file of the module you change, and every place that uses it, in full before changing it. Most breakage comes from changing a function without reading its callers. Name what you read in 进度.
   - Build it, keeping the engineering principles below. Before committing run `python3 ~/.flow3/plugin/scripts/health.py <project> --base <branch the task started from>`: every "worse" line is yours to settle now: in the code; in the card when the plan says the new call is right; a file already past the size line that grew: as the note under the principles' table says. Files it lists as not measured (a language it cannot read) you read yourself. The progress line says what it showed.
   - Update the module cards (`flow/map/`) and class cards (`flow/classes/`) in the same commit, so the cards never describe code that is gone (a card marked `broken` that this step fixes goes back to `ok`). A module you changed shows "changed, to be checked again" until an AI that did not build it has looked (skill `health`, a later task of its own: leave it so); you only write `fits: no` with its `gap` when you know it breaks a principle, and take it back when you repaired that.
   - Read the whole diff top to bottom: nothing deleted or changed that you did not mean to.
   - Walk what the owner will really do with it, with the real AI (`flow/how-we-build.md`; never fake AIs: a fake AI can pass while the real one fails).
   - Commit, the message starting with the task's id (`<task> 3: …`: the health page lists changes that name no task), and write one line in `## 进度`: date, step n, done, next, anything half-done; keep header `step:` and `line:` true. This line is what the next chat starts from.
   - When `## 进度` passes ~20 lines, rewrite `## 总结` (decided, built, open) so a new AI can read 总结 plus the last 5 lines.
5. **Do the whole task in this chat** (to change chats, see "Changing chats" in the rules). Helpers may read or search; they never build, because two builders change the same things their own way.

## What the product needs
**Keys for its own program.** When the product you build calls a paid API, its code reads the key itself from `~/.flow3/keys/<project id>.env` (lines `NAME=key`; the board writes it when the owner switches a key on in project settings → Advanced, and shows each key's name there), whenever it runs: run by you or opened by the owner. Ask the owner to switch on a key it lacks there; never ask for a key in the chat. Never copy a key into the project (a `.env` in the project folder makes Claude Code log in with it and spend the owner's money), never print it, never put it in the environment of a shell where an AI program runs. Write the code so a missing key stops with a sentence saying which name to switch on.

**A web page on the owner's phone.** When the product is a web page, the board can open it on the owner's phone: project settings → Advanced → Web product takes the port it runs on, and the overview then shows "Open on phone" at an https address of its own (only the owner's own devices, or a browser signed in to the board, can open it). flow then opens that address once itself; when the product does not answer there, the owner can hand you the reason with one tap. For it to work the product must accept requests addressed to that name: a development server that checks the host (Vite's `server.allowedHosts`, Django's `ALLOWED_HOSTS`, Next.js `allowedDevOrigins`) must list it, or the page answers "blocked host". Set this when you build the web server, and tell the owner the port to enter.

**A web page that is live the moment you change it** (a site people already use, served by this computer or by your own upload). Never change the live files first: make the change in a copy, serve the copy beside the live site on a port of its own (made-up data wherever the real data could be changed), and give the owner its address with "Open on phone" above; note the port that was set there and put it back afterwards. The owner tries it and says it may go public; only then change the live one and stop the copy. The same for a small change made with skill `quick`.

## Engineering principles
<!-- principles --> The 12 engineering principles: the rules page (`~/.flow3/plugin/RULES.md`), section "Engineering principles".

## Next
Something you built in this task is wrong → skill `fix`, then continue. Something outside what the plan covers is wrong → skill `fix` up to its cause, then a plan; go on with this task meanwhile. The plan itself is wrong, or the owner says that is all after wishes were noted → skill `plan` (the owner sees the whole new plan); a single wish is only noted (rules' table). Need the owner for one of the five kinds → header `state: stuck`, `needs-him:` in plain words, tell the owner, wait. All steps done → skill `check` when the rules' table, the row of skill `check`, calls for one, then skill `done`.
