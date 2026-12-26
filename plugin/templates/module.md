# <module-id>
name: <short name in the owner's language>
group: <the group it belongs to, the owner's language, e.g. 给负责人看的前台 / 后台 / AI 读的规矩 / 项目记录>
does: <the one job it is responsible for, one sentence, the owner's language; "does A and also B" means two modules>
inputs: <what comes in, from where; the owner's language>
outputs: <what goes out, to where; the owner's language>
uses: <module ids it calls or reads, each with what flows in brackets, the owner's language, e.g. card（状态卡文字）; comma-separated; no commas inside the brackets; or ->
classes: <class ids its parts derive from, or ->
files: <paths or globs>
fits: <yes | no: skill health>
gap: <if fits is no: the numbers of the principles it breaks, then ：and how, the owner's language, and the plan that will fix it if there is one, e.g. 2：既收请求，又整理数据；等方案 module-split; something the owner agreed to or a plan settled this way is fits: yes, said here in a few words, no number first; in plain words, no file or function names: the owner reads it; else ->
harm: <how that ends, comma-separated: lost (the owner's things) | money (is spent) | leak (a secret) | locked (the owner is locked out) | guard (is taken away) | silent (something breaks and nothing tells of it); none of these: ->
waits: <only when a fault needs the owner to decide first: what they must decide, one sentence, the owner's language; else - : the fault is an AI's to repair>
state: <ok | broken: a check or a fix found it wrong, until fixed | stale: the card no longer matches the code> (whether a task is changing it the board counts from git)
