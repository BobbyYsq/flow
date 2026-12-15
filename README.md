English · [中文](README.zh.md)

# flow

Lets someone who doesn't write code work with several AIs to build and maintain a software project over the long run, properly: the project can always be picked up again, its structure doesn't rot, and you understand it and can make the decisions.

## What it is

- **At heart, a set of prompts**: one page of rules (every AI reads it when a chat opens) and 14 skills (plan, build to the plan, check, hand back, fix, quick change, status… the AI opens the right one when the situation comes up).
- **Plus a web page, called the board**: on your phone or computer you see how far each piece of work has got, talk to the AI, and choose which AI to use.
- **The project's memory lives in the project's `flow/` folder**: your decisions, how-we-build, lessons, and a record of every task. Switch AI, switch chat, switch computer: work continues from these files, not from chat history.

## What you need

- A Mac, Linux or Windows 10/11 computer. Git and Python are installed for you if they are missing.
- A subscription to at least one AI, logged in once in a terminal: Claude Code (`claude`), Codex (`codex login`), Gemini's Antigravity (`agy`). This uses your subscription quota and costs nothing extra. You can also enter a pay-as-you-go API key on the board (this costs money, with a daily limit).
- To view on your phone: install the same Tailscale (a free private network) on computer and phone; the board address will include its address.

## Getting started (about 10 minutes)

1. Open a terminal (Mac: ⌘ Space, type "Terminal"; Windows: search the Start menu for "PowerShell"), paste one line and press Enter:
   - Mac, Linux: `curl -fsSL https://raw.githubusercontent.com/BobbyYsq/flow/main/install.sh | bash`
   - Windows: `irm https://raw.githubusercontent.com/BobbyYsq/flow/main/install.ps1 | iex`
2. When it is done the board opens in your browser, and a flow icon is on your desktop: click it from then on. A Mac may first show a window asking to install Apple's developer tools; click Install.
   To view on your phone: run `python3 ~/.flow3/plugin/install.py url` and open the address it prints in your phone's browser (it holds a passcode; don't share it).
3. On the board's home page click "Add project", choose "Existing project" and enter the folder location, or "New project" and enter a name → the project appears in the list.
4. After adding, the AI first reads the whole project, writes the records (your decisions, how-we-build, modules and classes), and gives you a one-screen summary.
5. From then on just say what you want, e.g. "add an export button" → the AI gives you a complete plan (what, how, who builds it, how long, whether it costs money); you say "do it", it builds it to the end, and when done gives you a few steps to try yourself; you say "accept", and it is recorded as a version.

## Things you'll use

- **Choosing AIs and models**: in project settings, choose one AI for building and one for checking, and which model each uses (leave blank for that provider's default). Checking is best done by a different provider from building.
- **Progress**: the overview page has a progress bar and every step for each task; you can also just ask "progress".
- **Rolling back**: say "undo that last change" or "roll back to 3.6.0", and the AI reverses the changes since then, adds a line to the version history; the rollback itself can be rolled back too.
- **Backup**: when the project's remote repository is private, the AI pushes the development line automatically after each save; for a public repository it asks you first. Releases and version tags are pushed only with your OK.
- **Quota**: the rings on the board show how much of each provider you've used; when one gets close to the limit, the AI stops and tells you, and you decide whether to switch.

## For people who want to change flow

- The plugin itself: `plugin/` (rules page `plugin/RULES.md`, skills `plugin/skills/`, board `plugin/board/`, AI list `plugin/ais.json`).
- Every program and skill says at its top what it is for and why it is that way; to add an AI tool, see `plugin/scripts/tools/base.py`.
- License: Apache-2.0 (`LICENSE`); other people's work it uses is listed in `NOTICE`.
- Uninstall: `python3 ~/.flow3/plugin/install.py remove` (projects and the data in `~/.flow3` are kept).
