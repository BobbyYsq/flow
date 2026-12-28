---
name: chats
description: Lists a project's chats (every AI's, including those the owner opened in a terminal) and renames, hides or brings one back, through flow's script, never by writing an AI's own record files; and hands this chat over to a new one after the owner's yes. Open this when the owner agreed to a new chat or told you to switch the developing AI (换新对话、可以交接), or asks which chats there are, or to rename, hide, clean up or bring back a chat (which chats, rename, hide, clean up, bring back; 有哪些对话、改名、藏起来、清理对话、放回来).
---

# Chats

The board lists every chat working in a project's folder, read from each AI's own records (Claude's, Codex's), so the owner can switch to one or open it in a terminal. The owner manages that list by telling you, not with buttons: saying it is enough. The records belong to the AI programs: written by hand, a program can misread or overwrite them, and a Codex chat has no title to write. So what the owner says changes only the board's notes, through one script.

## The list
1. `python3 ~/.flow3/plugin/scripts/chats.py list <project folder>` (add `--hidden` for the hidden ones): each chat's id, when last used, which AI and model, its name, and the command that opens it in a terminal.
2. Pick the chat the owner means from that list (by its name, AI or time); unsure between two, ask with both names.
3. `python3 ~/.flow3/plugin/scripts/chats.py rename <project folder> <id> <name>`, or `hide <project folder> <id>`, or `show <project folder> <id>`. Hiding never deletes anything; the board's current chat cannot be hidden. A name with nothing after it returns the chat to its own name.
4. Tell the owner in one line what changed and that the board's chat details show it now.

## Handing over
Only after the owner said so (the rules, Changing chats). Finish the step in hand, write 进度, answer everything the owner asked in this turn (the new chat starts with an empty screen), then run
`python3 ~/.flow3/plugin/scripts/handover.py request <project folder> <this chat's id, the status card's "This chat"> --he-said "<the owner's words>"`
and, when the owner told you to switch the developer to another AI or model, add `--to <AI id in ais.json> [model]`. When this turn is over the board ends this chat, starts a new one that opens skill `next` at once, and shows those words in it. Only the board's chat can ask (the board ends the chat it runs); the script says so if you are not it, and when the card shows no chat id, ask the owner to press Handover (or, to switch the developer, to pick it in the project's settings).
