---
name: tidy
description: Merges and compresses records that grew long (the owner's decisions, lessons, a task's progress) without losing anything, showing the owner a before → after table. Open this when decisions pass ~30 items, lessons ~60 lines, a task's progress gets long, or the owner says the records are too long or messy (too long, messy, tidy up; 太长了、太乱了、整理一下).
---

# Tidy

Rules that pile up stop being read, and the same lesson written five ways is followed in none of them. The owner must still be able to read everything in force quickly. Nothing may be dropped silently, and decisions change only on the owner's yes.

## How
1. Read the whole file.
2. Merge items that say the same thing into one about the root; drop items marked superseded or overridden by later ones (each listed in step 3's table, so nothing goes silently); keep the owner's words as short quotes and keep `[module]` tags; move means (how things are built) from decisions to `flow/how-we-build.md`.
3. Show the owner a before → after table: which merged into which, what moved, what was dropped and why.
4. Decisions: write only after the owner's yes, quoting the owner's words. Lessons and how-we-build: apply, commit, and tell the owner in one line.
