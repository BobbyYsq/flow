---
name: look
description: How a fresh AI that took no part uses the changed pages for the owner, on the screen only: it taps, types and looks at pictures of a phone or a computer, and reports where a person would be blocked, misled or stuck. Open this when the last building step is done and the task changed something people see or tap on a web page, before it is handed back; before a step marked [look]; again after the chat was compacted and skill next has been followed; and whenever the owner asks for it (go through the screens for me, try the page like a user; 验收画面、替我点一遍、看看界面有没有问题). From memory you look at two pictures of your own and find them fine. A task that changed only code nobody sees does not need it: that is skill check, which reads code and never looks at a screen. How often: the rules' table, the row of skill `look`.
---

# Look

Whoever built a page knows where to tap, so everything seems to work. The owner then finds what is covered, what jumps away and what does not answer, one thing after another. So before the owner tries it, an AI that knows nothing of the work goes through it as a person does: on the screen, without the code, and without being told what you did or what you are unsure of.

It finds what blocks or misleads. Whether it feels good and looks good stays the owner's to say. And it misses things: on a page with four faults the owner had found himself, nine runs on 2026-12-28 found a frame that jumps away 9 times, a box lying on the bar at the bottom 5 times, a card in the middle of the page and a page gone too dark once each. So "it found nothing" is never "there is nothing": say so when you hand back, and the owner still tries it.

## How
0. **May it run?** Header `looks:` and the rules' table, the row of skill `look`. No more allowed → skill `done`. Not a web page (a phone app, a mini program, a window of the computer): this cannot look at it; write "not run" in 交付 and look at it yourself as well as you can.
1. **Give it something it cannot break**: the version you just built, at an address on this computer, with made-up data and already signed in; never the live one, never real data, nothing that sends, pays or starts a real AI. The pictures go to a new temporary folder outside every project (`mktemp -d`), so that whoever runs there reads nothing of this one.
2. **Open it and go through it once yourself**, with the same tool; what you see is wrong you fix first. `python3 ~/.flow3/plugin/scripts/screen.py <folder> open <address>` is a phone, with the keyboard and the bar at the bottom an iPhone has; the same file without a command lists the others. People use the page on a computer too: a second folder, opened with `computer`. Then open it anew, at the page where the owner would begin.
3. **Start an AI that took no part**, of the vendor the owner chose as checker (status card). The card's read-only command lets it read and not tap; run that command in the temporary folder with one thing changed: Claude, instead of `--permission-mode plan`: `--allowedTools Read "Bash(python3 ~/.flow3/plugin/scripts/screen.py:*)" --`; Codex, instead of its `--sandbox read-only`: `--sandbox workspace-write -c sandbox_workspace_write.network_access=true`. Another vendor was not tried: take Claude or Codex, whichever the owner has. Its request is the text under "What you say to it", with the places in <…> filled in and **nothing added**: not what changed, not what you worry about, not what is right.
4. **Do again what it reports**, each row, with the same taps. It happens → it is true, also when you meant it so: people meet it. It does not → write "did not happen again" beside it. True and it blocks or misleads → skill `fix`, for what this task made; what was there before → one line in `flow/overview.md`, "Found problems", for a plan. Small things: fix the cheap ones, list the rest in 交付.
5. **Keep it**: its report word for word as `flow/tasks/<task>.walks/look.md`, under it what became of each row; beside it, in `look/`, only the pictures the report names for what is true. Close the page (`close`). Header `looks:` one up, one line in `## 进度`: who looked, PASS or FAIL, how many true. When you hand back: what it tapped and what came of it, and the one or two pictures that say most, also put in `output/` so the owner can open them.

## What you say to it
> You are using this for the first time, with a <phone | computer> in your hand. You see no code: only the screen, and you tap on it. You try it for the owner first: where would a person be blocked, see something badly, tap and get nothing, or not get on?
>
> The screen: `python3 ~/.flow3/plugin/scripts/screen.py <folder> <command>`; run it once without a command to see what there is. Each command gives the path of a picture: open it, look, then decide on the next. One thing at a time.
>
> **From where to where**: <1–3 things a person wants to get done here, in the words of the page, each with where it begins and how one knows it is done>
>
> **How**
> - Follow what the page says, and also do what a person does on the way: tap into a box and see, tap what looks as if it can be tapped, and come back.
> - Each time the page tells you to do something, do exactly that, and see whether it answers.
> - Look at every picture twice, a large one, not only the small ones of a film. First the whole: what has become dark, what covers a large part, can you still tell which page this is? Then beside the picture before it, along all four edges: what is gone, what has moved, what now lies against an edge or on something else? Report it also when it is small.
> - A card, a hint or a box comes up: what does it lie on, and can one still read and tap that?
> - Something moves: use `film` and see how.
> - You cannot get on: write it down, find another way, go on. About 15 minutes; then report what you have and write "not run" beside the rest.
> - Only this command, and opening its pictures. Look for no other files and read none.
>
> **What counts**: something covered or lying on something else; something that jumps to where it does not belong; what cannot be read; a tap without an answer; the same thing working differently in two places; not knowing what to tap next; not getting on. It counts also when it looks meant that way: a person meets it all the same. **What does not**: whether it is pretty and whether you like the words; list those last, apart. What you did not see in a picture yourself you do not write.
>
> **Your report**, in <the owner's language>, is your last answer. First line only PASS or FAIL: FAIL when something would block a person, mislead them or keep them from getting on. Then one row for each thing: what you did → what you saw → what it does to a person → which picture; begin each with "stuck", "serious" or "small". Last: where you did not get to; what is only your taste.

## Next
What it found is fixed or written down → the rules' row of skill `check`, if that calls for one too (it reads the code; neither replaces the other), then skill `done`. It is not looked at a second time.
