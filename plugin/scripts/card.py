"""Hook output for Claude Code (and anything else that wants it). It only prints; it never blocks.

  card.py start   (SessionStart)      the status card, then the rules page (in a chat project: the chat rules, his
                                      instructions and what the AI remembers, never the rules page)
  card.py turn    (UserPromptSubmit)  the short status card, every turn
  card.py step    (PostToolUse)       after every tool call (Claude, Codex): his language, the rules page until it was
                                      read, and the step this chat is on with its skill (steps.py)
  card.py compacted (PostCompact)     Codex only (Claude says it at SessionStart): prints nothing; its skills are to be
                                      opened again
"""
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "board"))
import ais  # noqa: E402
import ais_models  # noqa: E402
import cardtext  # noqa: E402
import chatlength  # noqa: E402
import flowfiles  # noqa: E402
import flowtexts  # noqa: E402
import health_board  # noqa: E402
import projectlist  # noqa: E402
import home  # noqa: E402
import sessions  # noqa: E402
import steps  # noqa: E402
import store  # noqa: E402
from language import chosen_language  # noqa: E402
import words  # noqa: E402


def word(key, **values):
    """A sentence of the card in his language; English until he picks one on the board (the board's own first
    language is Chinese, but an AI told nothing should not be pulled toward Chinese)."""
    return words.word(key, _in=chosen_language() or "English", **values)

PLUGIN = Path(__file__).resolve().parents[1]
SKILLS = PLUGIN / "skills"  # one folder per skill (module skills): the status card names them from here


def project_root():
    """The project this chat works in: a folder with flow's records, or a chat project on the board (it has none)."""
    d = Path(os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd()).resolve()
    for p in (d, *d.parents):
        if (p / "flow").is_dir() and ((p / "flow" / "decisions.md").exists() or (p / "flow" / "tasks").is_dir()):
            return p
        if is_chat(p):
            return p
    return None


def is_chat(root):
    """A chat project (his decision 38): its AI follows the chat rules, not flow's process."""
    return projectlist.kind(projectlist.project_at(root)) == "chat"


CHAT_READ = tuple(projectlist.CHAT_DOCS[k] for k in ("instructions", "memory", "about"))  # what a chat project's AI reads first (plugin/CHAT.md)


def chat_card(root, chat=""):
    """A chat project's card: his language, this chat, who answers, and what to read. No skills line, no tasks: none
    of flow's process runs here."""
    dev = home.choice_at(root, "developer")
    model, effort = ais_models.pick(dev["ai"], dev["model"], dev["effort"], listed=False)
    lines = [word("你作为 {ai} 回答", ai=", ".join(x for x in (dev["ai"], model, effort) if x))]
    if chat:
        lines.append(word("这个对话：{chat}", chat=chat))
        lines.append(length_line(root, chat))
    lines.append(language_line())
    lines.append(word("这是聊天项目：照聊天规矩（{rules}）做，不照 flow 的规则页；没有技能、任务、方案和交接。每个对话第一次回答前，先读这个文件夹里的 {files}；负责人在那里写的指令优先。",
                      rules=PLUGIN / "CHAT.md", files=", ".join(CHAT_READ)))
    return cardtext.write(lines)


def chat_start(root):
    """At a chat project's chat start: the chat rules, then his instructions, what is remembered and the about text
    as they are now (each said to be in the folder, where the AI keeps memory up to date)."""
    out = [f"[flow: {PLUGIN / 'CHAT.md'}]", (PLUGIN / "CHAT.md").read_text(encoding="utf-8")]
    for rel in CHAT_READ:
        try:
            text = (Path(root) / rel).read_text(encoding="utf-8").strip() or word("（空的）")
        except FileNotFoundError:
            text = word("（空的）")
        except (OSError, UnicodeDecodeError):  # never taken for empty: it would be written anew
            text = word("（这个文件读不出来，不是空的：先告诉负责人，别重写它）")
        out.append(f"[{rel}]\n" + text)
    return "\n\n".join(out)


def language_line():
    """His language as a value; what it covers is written once, in the rules (Talking to the owner) and the chat rules. The card
    itself is in his language (the board's word lists), like the rules page and skills an AI is given (translations.render)."""
    chosen = chosen_language()
    return word("负责人的语言：{lang}（负责人读到的一切都用它，工具之间的短句也算）", lang=chosen) if chosen \
        else word("负责人的语言：还没在看板上选，用负责人写字的语言（负责人读到的一切都用它，工具之间的短句也算）")


def step_line(root, chat, event=None):
    """The rules page, while it is not in the chat; then the step this chat is on and the skill it belongs to: to be opened,
    or (its text is in the chat) only named. No task of this chat being built: skill plan before anything is changed, until
    it was opened. Then a task of this chat that says it waits for him (stuck: 2026-12-26, one was built for an hour under that word), and a plan of this chat that waits for his yes, beside a task being built too: he may say yes to it at any time. event: what the AI's tool told the hook just now (steps.given); None: the board puts the card before an
    AI's words, and flow may never see what that AI reads (Gemini; Codex until he trusts flow's hooks), so it is not told "not read yet"."""
    try:
        p = projectlist.project_at(root)
        sess = sessions.session(p["id"]) if p else {}
        chat = ais.chat_of(chat, sess) or chat
        got = steps.given(event or {})
        has = steps.opened(chat, got)
        s = steps.now(root, chat, sess)
        if p and s and event is not None:
            steps.note(p["id"], s, got, has)
        asked, stuck = steps.waiting(root, chat, sess), "" if s else steps.waiting(root, chat, sess, "stuck")
    except store.Broken as e:
        return word("现在哪一步：读不出来（{file} 坏了）", file=e.path)
    page = "" if set(steps.RULES) <= set(has) else word("flow 更新了，规则变了：先把 {path} 重新整页读一遍，照新的做，再接着手上的事" if steps.outdated(chat) else "规则页还没读全：先整页读 {path}" if event is not None else "规则页在这个对话里还没整页读过（压缩后也算没读过），就先读 {path}", path=flowtexts.plugin() / "RULES.md") + "\n"
    return page + "\n".join(x for x in ("" if stuck else _step(s, has), stuck and word("{task} 的文件头还写着 stuck（负责人看到「等你处理」）。负责人已经答复，或者你正在为它做事：先把文件头改成 state: in-progress、needs-him: -，再动手。还没答复、你只是在回答：别动它", task=stuck), asked and word("{task} 的方案还在等负责人批：别动手做它。只有点「开工」、或整句话只有「开工」才算同意；「好」「可以」「做」都不算。负责人要改这份方案（加要求、说哪里不对）：只记进「他要的」，wishes 加一，先不重写，等负责人说「说完了」。负责人提的是另一件事：不记进这份方案，照规则表走（一处的小改 quick，做好的东西坏了 fix，其余打开 plan，马上单独写它的完整方案）。开工了，就先打开技能 do，把它的文件头改成 in-progress（前面有任务在做就是 queued），再动手", task=asked)) if x)


def _step(s, has):
    if not s:
        return "" if {"plan", "quick"} & set(has) else word("这个对话没有正在做的任务：要改项目里的东西，先打开技能 plan 写方案（只有一处的小改用 quick）")
    # what the board shows, told each time: a header left as it was told the AI the wrong step too, so nobody saw it (2026-12-28)
    each = lambda ns: "、".join(map(str, ns)) or word("无")
    shown = word("。看板上写着：做完的步骤：{done}；在等结果的：{waits}。和实际不一样，就先改文件头的 step:", done=each(s["finished"]), waits=each(s["waits"]))
    if not s["skill"]:  # a task written before steps named their skill
        return word("现在：{task} 第 {n} 步「{name}」，没写归哪个技能：照规则表挑，先打开它", task=s["task"], n=s["n"], name=s["name"]) + shown
    if s["skill"] in has:
        return word("现在：{task} 第 {n} 步，照技能 {skill} 做", task=s["task"], n=s["n"], skill=s["skill"]) + shown
    return word("现在：{task} 第 {n} 步「{name}」，归技能 {skill}：先打开它，再动手", task=s["task"], n=s["n"], name=s["name"], skill=s["skill"]) + shown


def length_line(root, chat):
    """This chat's length and the advice (module chat-length). A stored file that cannot be read is said on the line,
    and the rest of the card still prints."""
    p = projectlist.project_at(root)
    try:
        return chatlength.card_line(chatlength.of_chat(chat, sessions.session(p["id"]) if p else {}), word)
    except store.Broken as e:
        return word("这个对话的长度：读不出来（{file} 坏了）", file=e.path)


def status_card(root, chat="", event=None):
    """chat: which chat this card goes to (a Claude chat's id from its hook, or the board's chat for an AI the board
    runs); the chat writes it as the task's `chat:` when it takes the task, so the board shows who is doing it.
    A chat project gets its own card (chat_card): every way an AI gets the card (Claude's hook, the card the board puts
    before an AI's turn) goes through here."""
    if is_chat(root):
        return chat_card(root, chat)
    lines = []
    checker = home.choice_at(root, "checker")
    try:
        ro = ais_models.readonly(checker["ai"], checker["model"], checker["effort"], listed=False)  # every turn: no AI's command is run for it
        ro = ro and ais_models.without_keys(checker["ai"], home.choice_at(root, "developer")["ai"]) + ro
    except (OSError, ValueError):
        ro = ""

    def named(c):  # what runs, his choice or the AI's default (ais_models.pick: the same names the board shows him)
        model, effort = ais_models.pick(c["ai"], c["model"], c["effort"], listed=False)
        how = ", ".join(x for x in ((word("模型 {m}", m=model) if model else word("它默认的模型")), (word("强度 {e}", e=effort) if effort else ""),
                                   ("" if c["model"] or not model else word("它的默认"))) if x)
        return f"{c['ai']} ({how})"
    lines.append(word("负责人选的角色：开发 = {dev}；检查 = {chk}", dev=named(home.choice_at(root, "developer")), chk=named(checker))
                 + (word("（只读运行：{cmd}）", cmd=ro) if ro else ""))
    if chat:
        lines.append(word("这个对话：{chat}（接任务时把它写进任务表头的 `chat:`）", chat=chat))
        lines.append(length_line(root, chat))
    lines.append(language_line())
    skills = word("、").join(sorted(d.name for d in SKILLS.iterdir() if (d / "SKILL.md").is_file()))  # the skills folder is the list: a copy typed here once went two days without `health`
    lines.append(word("负责人的话对上规则表里的某种情况（{skills}）→ 先打开那个技能；自己接着做 → 先打开「现在」那一步的技能。做到一半、压缩之后也一样；第一句写「我用 <技能> 来 <做什么>」，让负责人看到用的是哪个。", skills=skills))  # these lines before the task list: a long list must never push them past what a cut-short output shows
    lines += [x for x in (step_line(root, chat, event),) if x]
    v = health_board.first(root)  # the same first sentence as on the health page
    lines.append(word("健康：") + word("；").join(word(m["key"], **m["vars"]) for m in v["line"])
                 + (word("（用技能 plan 写一个，任务头写 `repairs: health`；同时只有一个）") if v["todo"] and not v["repair"] else "")
                 + (word("（该查了：交回任务时用一句话告诉负责人，说过一次就不再提；要查就用技能 health 单独开一件任务）") if v["due"] and not v["check"] else ""))
    open_tasks = [t for t in flowfiles.tasks(root) if t["open"]]
    if not open_tasks:
        lines.append(word("没做完的任务：没有"))
    for t in open_tasks:  # in the order they are worked on: the one being built, then those queued in his order
        bar = " " + word("做完 {a} / {b} 步", a=t["done"], b=t["total"]) if t["total"] else ""
        turn = word("（排第 {n}）", n=t["turn"]) if t["state"] == "queued" else ""
        checked = word(" | 已查 {n} 次（还能不能查：规则表里技能 check 那一行）", n=t["checks"]) if t["checks"] else ""
        looked = word(" | 画面走过 {n} 次", n=t["looks"]) if t["looks"] else ""
        noted = word(" | 记下了 {n} 条，还没写进方案（负责人说「说完了」再一起写）", n=t["wishes"]) if t["wishes"] else ""
        needs = word(" | 要负责人做：{x}", x=t["needs"]) if t["needs"] not in ("", "-") else ""
        hold = word(" | 负责人暂停了它：负责人明说接着做之前，这件任务什么都不改（规则表：负责人说停）") if t["state"] == "paused" else ""
        lines.append(f"- {t['id']}: {t['state']}{turn}{bar} | {t['line']}{checked}{looked}{noted}{needs}{hold}")
        if t["problem"]:  # every turn: a long conversation stays on the problem the task exists to solve
            p = t["problem"]
            lines.append("  " + word("要解决的问题：{p}", p=p[:80] + ("…" if len(p) > 80 else "")))
    return cardtext.write(lines)


def main(mode):
    """The status card first, then (at start) the rules page: Claude Code shows an AI only the first ~2KB of a long hook
    output and keeps the rest in a file (measured 2026-12-12: 16.7KB at a compaction, the card at line 128 never seen,
    the chat went on in English). The card is short and is what this chat must know now (his language, roles, tasks);
    the rules say themselves to read the whole page, and where it is."""
    try:  # the AI's tool says on stdin which chat this is and (Codex) which folder it works in
        given = {} if sys.stdin.isatty() else json.loads(sys.stdin.read() or "{}")
    except (ValueError, OSError):
        given = {}
    chat = str(given.get("session_id") or "")
    if given.get("cwd") and not os.environ.get("CLAUDE_PROJECT_DIR"):
        os.environ["CLAUDE_PROJECT_DIR"] = str(given["cwd"])
    root = project_root()
    if mode == "step":
        # Measured 2026-12-21 (process-slips): a new chat's notes between tool calls were 17 of 17 in English, each
        # written right after a tool's English output; his language was only at the chat's start and in his turns.
        # The same lines as the card's, put next to each result (the context Claude and Codex add after a tool): his
        # language, and the step's skill, which was lost the same way (steps.py).
        if root:
            helper = given.get("agent_id")  # a helper this chat started (Claude): it builds nothing, and what it reads is not in the chat
            lines = [language_line(), "" if helper or is_chat(root) else step_line(root, chat, given).strip()]
            print(json.dumps({"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": "\n".join(x for x in lines if x)}}, ensure_ascii=False))
        return 0
    if mode == "compacted" or given.get("source") == "compact":
        steps.forget(chat)
    if mode == "compacted":
        return 0
    if root:
        try:
            print(status_card(root, chat, given))
        except store.Broken:
            raise
        except Exception as e:  # what comes after it (the rules page) must come all the same, and that it is missing is said
            print("[flow] " + word("状态卡没出来：{why}。先告诉负责人；动手前先看 flow/tasks/ 里每件任务的头，写着 paused 的什么都不改。", why=f"{type(e).__name__}: {e}"))
    elif mode == "start":
        print("[flow] " + word("这个文件夹还不是 flow 项目。负责人要用 flow 管它，就用 setup 技能。"))
    if mode == "start" and root and is_chat(root):
        print("\n" + chat_start(root))
    elif mode == "start":
        print("\n[flow] " + word("规则页全文在 {path}；这里显示不全就去那里读。", path=flowtexts.plugin() / "RULES.md") + "\n")
        print((flowtexts.plugin() / "RULES.md").read_text(encoding="utf-8"))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "turn"))
    except store.Broken as e:
        print("[flow] " + word("flow 存东西的一个文件坏了，读不出来：{file}。先告诉负责人；负责人同意了再修它。", file=e.path))
