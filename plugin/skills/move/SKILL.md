---
name: move
description: Moves the owner's projects and flow to another computer: the board does it, straight from one computer to the other; this says what to check before, what the board does not take, and how to go on there. Open this when the owner is moving to a new computer or asks how to move (new computer, move, migrate; 换电脑、搬过去、迁移、新电脑).
---

# Move

The board moves everything itself: the projects with what is not saved yet, the chats, the AI's memory, the owner's rules and flow's settings go over the same Wi-Fi, are checked file by file, and nothing on the old computer is changed. So never copy these by hand: a hand copy is how things were lost before. What is left for you is what a program cannot know.

## How
1. **Before**: look at what the board does not take, in the projects that move, and tell the owner on one screen what that means for them:
   - what starts by itself from outside a project's folder (sign-in items, crontab): put it in again there; turn it off here first, or it runs twice;
   - working copies outside the folder (`git worktree list`): get their work into the project's own folder first;
   - programs and data the project uses that lie elsewhere on this computer (a database, a file named by its full path): search the code for such paths;
   - lines the owner put into an AI's own settings file, or into the shell's (`~/.zshrc`): name the ones they will miss.
   Commit every project's work (never a file that holds a key): what was never saved to Git, pictures attached in chats too, stays behind unless the owner turns on its switch; the page says how many each project has.
2. **The owner does it on the board**: on the new computer install flow (its README, https://github.com/BobbyYsq/flow) and choose "Yes, move from my old computer" the first time it opens; on the old one, Board settings → Move to another computer → Move to a new computer, tick the projects, type the code. The two cannot reach each other (a guest or company Wi-Fi): the same page types an address, or saves a file for a portable drive. No such page on the old computer: its flow is too old; update it first (Board settings → flow's version).
   Keys, and files never saved to Git (a password may be in any of them), go only when the owner turns on the switch of each: that is their yes, never turn one on or copy a key for them. A login to an AI account cannot be moved.
3. **On the new computer**: the owner signs in to their AI and taps "Go on" beside a project. The first message names what did not come. Then:
   - put back what can be downloaded again (`node_modules`, a virtual environment), with the project's own commands;
   - files never saved to Git that stayed: say which of them the project needs, and whether to copy it over or where to enter the key again; never ask for a key in the chat;
   - run the project, and see that `git status` is what it was;
   - from Windows to a Mac or the other way: look for commands and paths in the project that only the old system knows.
4. Tell the owner what works, what they must put in again, and 2–5 things to try. Until all of it works the old computer stays as it is, and no project is worked on at both.
