---
name: setup
description: Brings a project into flow (new or existing, however messy): reads it whole and writes the owner's decisions, how-we-build, lessons, overview, module and class cards, on a branch, then shows the owner one screen. Open this when the owner adds a project to flow (add it, bring it in, manage it with flow; 接入、加进来、用 flow 管这个项目) or you are working in a project that has no flow/ folder.
---

# Setup

An AI starting on a project without knowing what was decided, how it runs and what is broken guesses, and old management records get followed as if they were rules. Setup reads everything once and writes the few files every later AI reads first.

**A new project with no code yet** has nothing to read and nothing to confirm: write the same few files short (steps 2-4; no module cards yet), commit them straight on `main`, make `develop` from it, and go on in the same turn to what the owner wants to make, with skill `plan`. Tell the owner about the setup in one short sentence, without branches, files or checks: someone opening flow for the first time came to have something made. Ask first, in the owner's words, the few things only the owner knows (who uses it, what happens now, what must not go wrong), at most three questions, when the plan would be a guess without the answers; else show the plan.

## How (a project that has code)
1. Read the whole project (helpers may read in parallel for large ones): code, docs, old rule files, notes, git history. Old management records are material to learn from, not rules to follow.
2. `AGENTS.md` and `CLAUDE.md` (create if missing; keep their content; remove only lines pointing AIs at tools or files that no longer exist) get a short block: this project uses flow; first read `~/.flow3/plugin/RULES.md`, then `flow/decisions.md`. Never copy the rules into the project: a copy drifts from the real one.
3. From the templates (two folders up): `flow/decisions.md` (only what the owner really decided, quoting the owner's words; existing ones carried as they are), `flow/how-we-build.md` (how to run, check, branch, merge), `flow/lessons.md` (real past lessons, tagged), `flow/overview.md`.
4. Version history, `CHANGELOG.md` at the project root from `templates/changelog.md`, written whole from the project's own git record (complete on this computer; GitHub is only a copy): `git log --reverse`, `git tag`, merge commits, old release notes and records. A version tag becomes its own section with its own number and date, marked `released`. Stretches with no tag (between tags, after the last, or a project never tagged) are grouped by what was achieved that the owner could notice, each section marked `backfilled`, with the commit it ends at (`Git: <short hash>`); do not tag those afterwards. Say plainly what the record cannot show (work from before the first commit). A CHANGELOG already there in another shape (e.g. `## [1.2.0] - 2024-01-01`) is rewritten into this one, keeping every version it lists; the board only reads this shape. These words too are written in the owner's language (the template says where they come from). No git at all: one section for the project as it is today. How to group and what to write is your judgment; dates and counts come from git.
5. Module and class cards: skill `map`.
6. Problems found (broken commands, stale docs, secrets in the repo) go under found problems in `flow/overview.md`. Fix nothing silently: the owner decides what to do about the project.
7. Commit on branch `flow-setup`; show the owner one screen: what the project is, what you found (classes that don't fit included), what you recommend next (a messy project: skill `health`, "Taking over a messy project").

## A project that is connected to Lovable
You see it by a `LOVABLE` block in `AGENTS.md`, a `.lovable/` folder, `@lovable.dev/…` or `lovable-tagger` in `package.json`, or commits by `gpt-engineer-app[bot]`. The repository does not show what happens at Lovable's end, so an AI tells the owner "it is online" and nothing has changed there. What Lovable's own documentation says (docs.lovable.dev, GitHub integration, read 2026-12-29) goes into `flow/how-we-build.md`, where every later AI reads it:
- **Sending is not publishing.** What arrives on the connected branch (`main`, unless the owner chose another) changes Lovable's editor and preview only. It goes online when the owner presses publish in Lovable. After sending, say exactly that; never say it is online.
- **The database and server functions do not follow.** A new file in `supabase/migrations/` is not run, a changed function in `supabase/functions/` is not deployed. After sending, give the owner one sentence to paste into Lovable's chat that names those files and asks for them to be run or deployed; that comes before publishing.
- Lovable follows this one branch, and puts its own changes there: fetch and merge them in before each piece of work and before sending; work on other branches; send when the owner says so; never rewrite what was sent, never delete the repository or the branch.

## Next
Merging into the project's main branches waits for the owner's yes. The first piece of work → skill `plan`.
