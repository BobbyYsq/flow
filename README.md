English · [中文](README.zh.md)

# flow

**AI takes care of your prompt. flow takes care of your software.**

Ask an AI for one change after another and it does just what you asked: it patches instead of finding the cause, and the code grows longer and more tangled. The screen looks fine, until one day a small change breaks everything around it. flow makes the AI look at the whole software before it starts. It lets someone who doesn't write code work with several AIs to build and maintain a software project over the long run, properly: the project can always be picked up again, its structure doesn't rot, and you understand it and can make the decisions.

## What it is

- **At heart, a set of prompts**: one page of rules (every AI reads it when a chat opens) and a set of skills (plan, build to the plan, test, check, hand back, fix, quick change, progress… the AI opens the right one when the situation comes up).
- **Plus a web page, called the board**: on your phone or computer you see how far each piece of work has got, talk to the AI, and choose which AI to use.
- **The project's memory lives in the project's `flow/` folder**: your decisions, how-we-build, lessons, and a record of every task. Switch AI, switch chat, switch computer: work continues from these files, not from chat history.

## What you need

- A Mac, Linux or Windows 10/11 computer. Git and Python are installed for you if they are missing.
- A subscription to at least one AI: Claude, ChatGPT (Codex), Google Gemini (Antigravity), GitHub Copilot, Grok, or a coding plan (in China: Zhipu GLM, MiniMax, Volcengine Ark, Alibaba Cloud Bailian, Tencent Cloud; elsewhere: Z.ai, MiniMax international). The page marks the ones nobody has tried with a real account yet. The board's "AI accounts" page installs it, signs you in or takes the key, and asks it one real question to make sure it works. This uses your subscription, at no extra cost. You can also add pay-as-you-go API keys (these cost money, with a daily limit).
- To use it on your phone: a Tailscale account. Tailscale is another company's product that joins your computer and phone into a network only you can enter; it is free for personal, non-commercial use. If you earn money with it or use it for a company, see its [paid plans](https://tailscale.com/pricing). The board walks you through it.

## Getting started (about 10 minutes)

(New to terminals? The [download page](https://bobbyysq.github.io/flow/download/) takes you through it step by step. Tutorials, a demo film and common questions are on the [website](https://bobbyysq.github.io/flow/) too.)

1. Open a terminal (Mac: ⌘ Space, type "Terminal"; Windows: search the Start menu for "PowerShell"), paste one line and press Enter:
   - Mac, Linux: `curl -fsSL https://raw.githubusercontent.com/BobbyYsq/flow/main/install.sh | bash`
   - Windows: `irm https://raw.githubusercontent.com/BobbyYsq/flow/main/install.ps1 | iex`
2. When it is done the board opens in your browser, and a flow icon is on your desktop: click it from then on. A Mac may first show a window asking to install Apple's developer tools; click Install.
   To use it on your phone: on the board's home page open settings (top right) → "Use on your phone", follow the steps, and at the end scan the code with your phone's camera.
3. The first time flow opens, choose "No, start fresh"; three steps follow: connect your AI, name the project, say what you want to make.
   Changing computers? Choose "Yes, move from my old computer". With both computers on the same Wi-Fi, type the code it shows into the old one (Board settings → "Move to another computer" → "Move to a new computer"): your projects, conversations and settings come straight across, and you go on where you were.
4. If you already have a project: click "I already have a project" and enter the folder location → the AI first reads the whole project, writes the records (your decisions, how-we-build, modules and classes), and gives you a one-screen summary.
5. From then on just say what you want, e.g. "add an export button" → the AI gives you a complete plan (what, how, who builds it, how long, whether it costs money); say what you want changed bit by bit, it notes each, and rewrites the plan once when you say that's all; you press "Start building" (or send just those words), it builds it to the end, and when done gives you a few steps to try yourself; you say "accept", and it is recorded as a version.

## On a rented server (optional)

If you don't want your computer on all the time, flow can live on a Linux server you rent, opened at a web address; the phone needs nothing installed. You need a server and a web address (domain) of your own.

1. At the domain, add an A record with the server's IP address; in your cloud company's firewall, let in ports 80 and 443. To open web pages you make on your phone later, also let in "that page's port + 10000", e.g. 18787 for 8787.
2. On the server, as an ordinary user, run the install line above, then `python3 ~/.flow3/plugin/install.py public your-address`.
3. It prints an address and a password → open the address on your phone, enter the password: your board. Without working https or a password, this door does not open.

Signing in to an AI subscription on a server: pick a server in a region that AI supports, keep one fixed IP address, one person per account. We found no official statement that this gets accounts banned, users report different things, and we cannot promise; if that worries you, use a coding plan or an API key.

Your project files are then on that server. If you don't want them on someone else's machine, install flow on your own computer and use "Use on your phone".

## Things you'll use

- **Choosing AIs and models**: in project settings, choose one AI for building and one for checking, and which model each uses (leave blank for that provider's default). Checking is best done by a different provider from building.
- **Progress**: the overview page has a progress bar and every step for each task; you can also just ask "progress".
- **Rolling back**: say "undo that last change" or "roll back to 3.6.0", and the AI reverses the changes since then, adds a line to the version history; the rollback itself can be rolled back too.
- **Backup** (optional): "Backup" in the project's settings takes a folder (a portable drive, say) or a private repository at GitHub, GitLab or Gitee, and each time the AI finishes a part and merges it into the main line, one more copy is saved there. Nothing is pushed to a public repository.
- **Quota**: the rings on the board show how much of each provider you've used; when one gets close to the limit, the AI stops and tells you, and you decide whether to switch.
- **Feedback**: "Report a problem" in the board's settings sends a line to flow's maker; you can also email flow.feedback@outlook.com. Problems of flow itself are sent automatically only if you said yes: only about flow, never your code or chats; you see every note before and after it goes, and can turn it off any time.

## For people who want to change flow

- The plugin itself: `plugin/` (rules page `plugin/RULES.md`, skills `plugin/skills/`, board `plugin/board/`, AI list `plugin/ais.json`).
- Every program and skill says at its top what it is for and why it is that way; to add an AI tool, see `plugin/scripts/tools/base.py`.
- License: Apache-2.0 (`LICENSE`); other people's work it uses is listed in `NOTICE`.
- Uninstall: board settings → "Uninstall flow". When the board does not open, run `python3 ~/.flow3/plugin/install.py remove` (Windows PowerShell: `python3 "$HOME\.flow3\plugin\install.py" remove`), which keeps your settings and keys; add ` all` at the end to delete those too. Projects are never touched.
