/* the overview tab and the chat: the whole state of development on one page, his words and the AI's */
import {outputTiles} from "./files.js";
import {$, S, STATE, WIDE, api, ask, bar, effortName, esc, md, modelName, orig, pending, pill, said, toast, tr} from "./core.js";
import {hsum, mapLegend, workList} from "./structure.js";
import {closeSheet, sheet, withName} from "./sheets.js";
import {KINDS, attsHTML, chipHTML, tiles} from "./events.js";
import {loadChat, loadHome, loadProject, render} from "./page.js";
import {lengthBar} from "./length.js";

/* ---------- overview: the whole state of development on one page ---------- */
/* each finished AI turn's whole text (its answers joined), for its copy button: filled at every render of the chat */
export const TURNS=[];
export const COPY_ICON='<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="9" y="9" width="12" height="12" rx="2"/><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/></svg>';
export const OPEN=t=>!["done","stopped"].includes(t.state);
/* the task the overview follows: the one he picked on the row of task buttons (S.ofocus, kept in the address as
   #overview@<task>), else the first open one; the board lists tasks in the order they are worked on (flowfiles.tasks),
   so the first is the one being built */
export function focusTask(){const T=(S.proj?.tasks||[]).filter(OPEN);return T.find(t=>t.id===S.ofocus)||T[0]||null}
/* the address of the page shown: the tab, the structure tab's page (#structure:health) and the task the overview
   follows (#overview@<task>) */
export function addr(){return `#${S.tab}${S.tab==="structure"&&S.sview!=="mods"?":"+S.sview:""}${S.tab==="overview"&&S.ofocus?"@"+encodeURIComponent(S.ofocus):""}`}
/* one task button: its turn (1 is being built, then those queued in his order), its state, its name */
function taskChip(t,on){return `<button class="fchip${on?" on":""}" data-of="${esc(t.id)}">${t.turn?tr("第 {n} 个",{n:t.turn})+" · ":""}${esc(STATE[t.state]?.[0]||t.state)} · ${orig(t)}${esc(t.title)}</button>`}
export function overviewView(){
  const P=S.proj,T=P.tasks||[],F=focusTask(),W=T.find(OPEN);const ai=(P.ais||{})[P.ai]||P.ai;  /* W: the task being worked on (first in work order); F: the one he follows */
  const dev=(S.usage||[]).findIndex(u=>u.ai===P.ai);const u=dev>=0?S.usage[dev]:null;
  /* ① what the AI is doing now */
  const now=P.running?tr("{ai} 正在做事",{ai:esc(ai)}):P.needs.length?tr("{ai} 在等你",{ai:esc(ai)}):tr("{ai} 空闲",{ai:esc(ai)});
  const nowSub=P.running&&W?esc(W.line):P.needs.length?esc(P.needs[0].needs):W?esc(W.line):tr("没有进行中的任务");
  let h=`<div class="card status" ${WIDE.matches?"":'data-tab="chat"'}><div class="main"><div class="t">${P.running?`<span class="dots" style="margin-right:6px"><i></i><i></i><i></i></span>`:""}${now}</div><div class="s">${nowSub}</div></div>${u?ringOf(u,dev):""}</div>`;
  /* the version he has now: the first version heading of the project's version history */
  if(P.release)h+=`<div class="group" style="margin-top:12px"><button class="row" data-doc="CHANGELOG.md"><div class="main"><div class="t">${tr("版本 {v}",{v:esc(P.release.version)})}</div><div class="s">${esc(P.release.date)}${P.release.status?" · "+esc(tr(P.release.status)):""} · ${tr("看版本历史")}</div></div><span class="chev">›</span></button></div>`;
  /* the project's own web product on his phone (产品网页, set in project settings): one tap opens it */
  if(P.web?.url)h+=`<div class="group" style="margin-top:12px"><a class="row" href="${esc(P.web.url)}" target="_blank" rel="noopener"><div class="main"><div class="t">${tr("在手机上打开")}</div><div class="s" style="overflow-wrap:anywhere">${tr("这个项目的网页 · 只有你自己的设备能打开")}</div></div><span class="chev">›</span></a></div>`;
  /* ② what needs him */
  if(P.needs.length)h+=`<div class="sec">${tr("待你处理")}</div>`+P.needs.map(k=>`<button class="needs" style="display:block;width:calc(100% - 32px);text-align:left" data-task="${esc(k.id)}"><b>${orig(k)}${esc(k.title)}</b><div class="s">${esc(k.needs)}</div></button>`).join("");
  if(!T.length)return h+`<div class="empty">${tr("还没有任务。到「对话」里说你要做什么，AI 会写一份方案。")}</div>`;
  /* ③ the task being followed: bar, its steps with the current one lit, who is doing it */
  if(F){const cur=["in-progress","paused","stuck"].includes(F.state)?F.done:-1;const O=T.filter(OPEN);
    h+=`<div class="sec">${cur>=0?tr("正在做的任务"):tr("选中的任务")}</div>`+(O.length>1?`<div class="filters">${O.map(t=>taskChip(t,t===F)).join("")}</div>`:"")+`<button class="card" data-task="${esc(F.id)}"><div style="display:flex;gap:8px;align-items:flex-start"><div class="t" style="flex:1">${orig(F)}${esc(F.title)}</div>${pill(F.state)}</div>${bar(F)}`+
      ((F.steps||[]).length?`<div class="steps">`+F.steps.map((s,i)=>`<div class="stp ${i<F.done?"done":i===cur?"cur":""}"><span class="n">${i<F.done?"✓":i+1}</span><span>${esc(s)}</span></div>`).join("")+`</div>`:"")+
      `<div class="s" style="margin-top:8px">${esc(F.line)}</div>${whoLine(F)}</button>`}
  /* ④ the map: what this task changes, lit on the project's module map */
  if((P.modules||[]).length){
    const mods=F?.modules||[];const c=k=>mods.filter(x=>x.st===k).length;const bad=P.modules.filter(m=>m.state==="broken").length;
    h+=`<div class="sec"><span>${tr("架构图")}</span><button data-act="tostructure">${tr("在「结构」里看")} ›</button></div>`+
      `<div class="graph" data-graph="overview" data-keep id="g-overview" style="min-height:${S.gh.overview||0}px"><div class="empty">${tr("正在排版…")}</div></div>`+
      mapLegend(!!mods.length)+`<div class="legend">${mods.length?tr("这件任务要动 {n} 个模块：在改 {a}，改完 {b}，还没动 {c}，有问题 {d}。",{n:mods.length,a:c("在改"),b:c("改完"),c:c("还没动"),d:c("有问题")})+"<br>":""}${tr("两指拖动、放大：灰色大框是一组，放大看每个模块由哪些类组成；点一个模块，看它用别的模块做什么。")}${bad?" "+tr("有问题的模块 {n} 个。",{n:bad}):""}</div>`}
  if(P.health?.now)h+=`<div class="group" style="margin-top:12px"><button class="row" data-act="tohealth"><div class="main"><div class="t">${tr("健康")}</div><div class="s">${hsum()}</div></div><span class="chev">›</span></button></div>`;
  if(F&&(F.classes||[]).length)h+=workList(F,true);
  /* ⑤ what changed lately (the task's last lines of progress) */
  if(F&&(F.recent||[]).length)h+=`<div class="sec">${tr("最近改了什么")}</div><div class="group">`+F.recent.map(x=>`<div class="recent">${esc(x)}</div>`).join("")+`</div>`;
  /* ⑥ the other tasks, folded */
  const others=T.filter(t=>t!==F);
  if(others.length){const open=others.filter(OPEN),closed=others.filter(t=>!OPEN(t));
    const list=a=>`<div class="group">`+a.map(t=>`<button class="row" data-task="${esc(t.id)}"><div class="main"><div class="t">${orig(t)}${esc(t.title)}</div><div class="s">${esc(t.line)}</div>${bar(t)}</div>${pill(t.state)}<span class="chev">›</span></button>`).join("")+`</div>`;
    if(open.length)h+=`<div class="sec">${tr("其他进行中的任务")}</div>`+list(open);
    if(closed.length)h+=`<details class="more" id="more-done"><summary><div class="sec"><span>${tr("做完的 {n} 件",{n:closed.length})}</span><span class="chev">›</span></div></summary>${list(closed)}</details>`}
  return h}
/* how long it has been at it, so a long wait does not look like a standstill */
export const took=()=>{const s=Math.max(0,Math.round((Date.now()-(S.began||Date.now()))/1000));return s<60?tr("已经 {n} 秒",{n:s}):tr("已经 {n} 分钟",{n:Math.floor(s/60)})};
export function chatView(){
  const ai=(S.proj.ais||{})[S.proj.ai]||S.proj.ai;
  /* the bar on top: who the board talks to (tap: the chat's details) and that AI's quota ring (tap: its quota) */
  const W=S.with,qi=(S.usage||[]).findIndex(u=>u.ai===S.proj.ai),q=qi>=0?S.usage[qi]:null,qw=q?tightest(q):[null,""],qp=qw[0]?.used;
  let h=`<div class="chat">`+(W?`<div class="withbar"><button class="wtxt" data-act="chatinfo"><span>${esc(withName(W.ai||ai,W.model))}${W.effort?" · "+effortName(W.effort):""}</span><span class="chev" style="flex:none">›</span></button>${q?`<button class="wring" data-quota="${qi}" aria-label="${esc(tr("{ai} 的额度",{ai:q.name}))}">${miniRing(qp)}<span>${qp==null?"—":Math.round(qp)+"%"}${qw[1]?" · "+esc(qw[1]):""}</span></button>`:""}</div>`:"")+lengthBar(S.proj.length,S.proj.kind==="chat")+`<div class="msgs" id="msgs">`;
  const chatP=S.proj.kind==="chat";  /* a chat project (his decision 38): only chatting, no skills, no handover */
  if(!S.chat.length)h+=`<div class="msg note">${chatP?tr("在这里直接和 {ai} 聊。它会先读这个项目的指令和记忆；花钱、对外发送、删不回来的事会先问你。",{ai}):tr("在这里直接对 {ai} 说你要做什么。它会自己出方案、做、做代码审查，遇到问题自己找根本原因去修；只有花钱、对外发布、删不回来的事才会问你。",{ai})}</div>`;
  let tools=[],n=0,turn=[];TURNS.length=0;
  /* the end of one AI turn (his next words, or the end while it is not answering): one small copy button under it, like a chat app */
  const endTurn=()=>{if(turn.length){TURNS.push(turn.join("\n\n"));h+=`<div class="copyrow"><button class="copy" data-copy="${TURNS.length-1}" aria-label="${tr("复制")}">${COPY_ICON}</button></div>`;turn=[]}};
  const flush=()=>{if(tools.length){h+=`<details class="tools" id="tl-${n}"><summary>› ${tr("做了 {n} 个操作：",{n:tools.length})}${esc(tools[tools.length-1])}</summary>${tools.map(t=>`<div>${esc(t)}</div>`).join("")}</details>`;tools=[]}};
  for(const e of S.chat){n++;
    if(e.who==="tool"){tools.push(said(e));continue}
    flush();
    if(e.who==="him")endTurn();
    if(e.who==="ai"&&e.text)turn.push(e.text);
    if(e.who==="him")h+=(e.text?`<div class="msg him">${esc(e.text)}</div>`:"")+(e.files?.length?`<div class="msg him-files">${tiles(e.files.map(f=>({f})))}</div>`:"");
    else if(e.who==="ai")h+=`<div class="msg ai md">${md(e.text)}</div>`+outputTiles(e.text);
    else if(e.who==="error")h+=`<div class="msg err">${esc(said(e))}${e.fix?.cap?`<button class="btn plain" style="margin:8px 0 0" data-cap="${esc(e.fix.cap)}">${tr("改上限")}</button>`:""}</div>`;
    else if(e.who==="note")h+=`<div class="msg note">${esc(said(e))}</div>`;
  }
  flush();if(!S.running)endTurn();
  const p=pending.get();if(p)h+=`<div style="opacity:.55">${p.text?`<div class="msg him">${esc(p.text)}</div>`:""}${p.att?.length?`<div class="msg him-files">${tiles(p.att)}</div>`:""}</div><div class="msg note" style="text-align:right">${tr("发送中…")}</div>`;
  /* thinking (dots, stop button) only while it is really answering; held in his terminal or with work still running in
     the background, it is done answering: send stays, and sending asks first (like "use here" in a messaging app) */
  if(S.running)h+=`<div class="working"><span class="dots"><i></i><i></i><i></i></span>${tr("{ai} 正在做，你可以离开，做完回来看。",{ai})} <span id="took">${took()}</span></div>`;
  else if(S.open==="open")h+=`<div class="msg note">${S.handover?tr("AI 想把这个项目交接给新对话：等你在终端里退出这个对话就交接；或在上面的对话详情里点「交接」现在就交。"):tr("这个对话也在你的终端里开着。可以在终端里接着说，也可以在这里发。")}</div>`;
  else if(S.open==="background")h+=`<div class="msg note">${S.handover?tr("AI 想把这个项目交接给新对话：等它后台的事跑完就交接；或在上面的对话详情里点「交接」现在就交。"):tr("回答完了；它在后台还有事在跑。")}</div>`;
  /* what he sent while it was answering: kept by the board, handed over together when this round ends */
  if(S.queue.length)h+=`<div class="queue">`+S.queue.map((q,i)=>`${q.text?`<div class="msg him">${esc(q.text)}</div>`:""}${q.files?.length?`<div class="msg him-files">${tiles(q.files.map(f=>({f})))}</div>`:""}<div class="qline"><span>${tr("排队中，这一轮做完就发")}</span><button data-unq="${esc(q.id)}">${tr("撤回")}</button></div>`).join("")+
    (S.running?`<button class="qnow" data-act="now">${tr("停下，先听这句")}</button>`:S.open?`<div class="msg note">${tr("这个对话在你的终端里开着（或后台还有事在跑），排队的话等它空出来再发；也可以点「撤回」，再在这里重新发。")}</div>`:"")+`</div>`;
  h+=`</div><div class="tobottom"><button data-act="bottom" aria-label="${tr("回到最底部")}"><svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 5v14M6 13l6 6 6-6"/></svg></button></div><div class="slash" id="slash" hidden></div>
  <div class="composer"><div class="box"><div id="catts">${attsHTML()}</div><textarea id="say" rows="1" placeholder="${S.running?((S.with||{}).interject?tr("说点什么，它这一轮就读到"):tr("说点什么，这一轮做完就交给它")):tr("对 {ai} 说…",{ai})}" aria-label="${tr("输入要说的话")}"></textarea>
  <div class="acts"><button class="plus" data-act="plus" aria-label="${tr("添加照片或文件")}"><svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"><path d="M12 5v14M5 12h14"/></svg></button>${chatP?"":`<button class="plus${S.slashAll?" on":""}" data-act="slash" aria-label="${tr("技能")}"><svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"><path d="M15 4 9 20"/></svg></button>`}<span class="grow" id="cchip">${chipHTML()}</span>
  ${S.running?`<button class="send stop" data-act="stop" aria-label="${tr("停下")}"><svg width="12" height="12" viewBox="0 0 14 14"><rect width="14" height="14" rx="2" fill="#fff"/></svg></button>`:""}
  <button class="send" data-act="send" aria-label="${S.running?((S.with||{}).interject?tr("插话"):tr("排队发送")):tr("发送")}"><svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="#fff" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"><path d="M12 19V5M5 12l7-7 7 7"/></svg></button></div></div></div></div>`;
  return h}
/* the chat's details: who the board talks to and this chat's name, the terminal command, then every chat in this
   project's folder (every AI's, his own from a terminal or SSH too) grouped by AI as a chat app's history: one group
   per entry (subscription or which key), newest used first, 5 shown and 「再看 N 个」 for the rest, each with 「换成它」;
   and what 「交接」 is */
export async function openChatInfo(){const W=S.with||{};const ai=(S.proj.ais||{})[S.proj.ai]||S.proj.ai;
  let C=[];try{C=(await api("/api/chats?p="+encodeURIComponent(S.pid))).chats||[]}catch(e){}
  const when=t=>t?new Date(t*1000).toLocaleString([], {month:"numeric",day:"numeric",hour:"2-digit",minute:"2-digit"}):"";
  const stName=x=>({working:tr("在做事"),open:tr("终端里开着"),background:tr("后台还有事"),idle:tr("空闲"),off:tr("已停")})[x]||"";
  const now=(C.find(c=>c.board)||{}).name||W.name,A=S.proj.ais||{},G=[];
  C.filter(c=>!c.board).forEach(c=>{let g=G.find(x=>x.ai===c.ai);if(!g)G.push(g={ai:c.ai,rows:[]});g.rows.push(c)});
  const gName=g=>!A[g.ai]?tr("那把密钥已经删掉了"):g.rows[0].paid?A[g.ai]:tr("{ai} · 订阅",{ai:A[g.ai]});
  const chatRow=(c,i)=>`<div class="row"${i>=5?" data-later hidden":""}><div class="main"><div class="t" style="overflow-wrap:anywhere">${esc(c.name)}</div><div class="s">${esc([c.paid?c.model:c.model&&modelName(c.model),stName(c.state),c.compactions?tr("压缩 {n} 次",{n:c.compactions}):"",when(c.last)?tr("{t} 用过",{t:when(c.last)}):"",c.parked?tr("换回原来的 AI 时接着用"):""].filter(Boolean).join(" · "))}</div></div>${!A[c.ai]?"":`<button class="btn plain" style="width:auto;flex:none;margin:0;padding:6px 10px" data-adopt="${esc(c.id)}" data-name="${esc(c.name)}" data-ai="${esc(c.ai)}">${tr("换成它")}</button>`}</div>`;
  sheet(tr("对话详情"),`<div class="group"><div class="row"><div class="main"><div class="t">${esc(withName(W.ai||ai,W.model))}</div><div class="s">${W.model&&modelName(W.model)!==W.model?esc(W.model)+" · ":""}${W.takes_effort?tr("强度：{e}",{e:W.effort?effortName(W.effort):tr("它自己的默认")}):tr("强度：这家不提供")}</div></div><button class="btn plain" style="width:auto;flex:none;margin:0;padding:6px 12px" data-act="psettings">${tr("换")}</button></div>
    <div class="row"><div class="main"><div class="t">${now?tr("对话「{n}」",{n:esc(now)}):tr("这个对话")}</div><div class="s">${W.started?tr("{t} 开始",{t:when(W.started)}):""}</div></div></div></div>`+
    (W.attach?`<div class="sec">${tr("在终端打开同一个对话")}</div><div class="doc"><code style="user-select:all;font-size:14px">${esc(W.attach)}</code></div><div class="explain">${W.sees?tr("两边是同一个对话。终端里开着时，在看板上发话会先问你，同意了就把终端那边关掉（内容都在）。"):tr("两边是同一个对话。看板看不出终端里开没开着它，别在两边同时说话：先关掉一边。")}</div>`:"")+
    (G.length?`<div class="sec">${tr("这个项目里的其他对话")}</div><div class="explain" style="margin-top:0">${tr("按 AI 分组，最近用过的在上，你在终端（或 SSH）里自己开的也在。点「换成它」，看板就跟那个对话说；现在这个不会结束，随时能换回来。")+(S.proj.kind==="chat"?"":tr("想改名、藏起来，跟 AI 说一声。"))}</div>`+
      G.map(g=>`<div class="sec">${esc(gName(g))}</div><div class="group">${g.rows.slice(0,50).map(chatRow).join("")}${g.rows.length>5?`<button class="row more" data-more>${tr("再看 {n} 个",{n:Math.min(g.rows.length,50)-5})}</button>`:""}</div>`).join(""):"")+
    (S.proj.kind==="chat"?"":`<div class="sec">${tr("交接")}</div><div class="explain" style="margin-top:0">${tr("交接就是开一个新对话接着做。对话太长时，AI 会变慢、记不清前面的事；交接后旧对话结束，新对话先读项目里的记录，接着做没做完的事，你不用再说一遍。AI 觉得对话太长了也会自己交接。平时不用点。")}</div><button class="btn plain" data-act="handover">${tr("现在交接")}</button>`),sh=>{
    sh.querySelectorAll("[data-more]").forEach(b=>b.onclick=()=>{b.parentNode.querySelectorAll("[data-later]").forEach(r=>r.hidden=false);b.remove()});
    sh.querySelectorAll("[data-adopt]").forEach(b=>b.onclick=async()=>{if(await adoptChat(b.dataset.adopt,b.dataset.name)){closeSheet();toast(tr("看板换成了「{n}」",{n:b.dataset.name}))}})})}
/* 「换成它」: a chat of the list becomes the board's chat. The chat the board had is left by the same rule as
   sending: while it answers, not; while held (his terminal, or work still running), only after he says yes. true: done */
export async function adoptChat(id,name){try{let r=await api("/api/adopt",{p:S.pid,chat:id});
    if(r.result==="open"||r.result==="background"){if(!await ask(r.result==="open"?tr("现在的对话正在你的终端里开着。换成「{n}」会把终端里的它关掉（内容都在，之后还能换回来）。要换吗？",{n:name}):tr("现在的对话在后台还有事在跑。换成「{n}」会先停掉这些事。要换吗？",{n:name}),tr("换")))return false;
      r=await api("/api/adopt",{p:S.pid,chat:id,take:true})}
    if(r.result!=="ok"){toast(r.result==="busy"?tr("现在的对话正在做事，等它做完或先停下"):r.result==="gone"?tr("那个对话已经不在了"):r.result==="open"||r.result==="background"?tr("没停下来，还在占着：在终端里关掉它，或等后台的事做完"):r.result);return false}
    await loadProject();await loadChat(true);return true}catch(e){toast(e.message);return false}}
/* 「功能对照表」: for each AI, each feature the board has, from /api/ais "can" (ais_models.can: counted from its entry) */
export function canTable(){const A=S.aiStates||{};const ks=Object.keys(A);if(!ks.length)return `<div class="explain">${tr("正在读…")}</div>`;
  const F={chat:tr("在看板上对话"),keep:tr("换 AI 时对话留着，换回来接着说"),quota:tr("额度圈"),model:tr("选模型"),effort:tr("选强度"),
    list:tr("列出你在终端开的对话，能「换成它」"),open:tr("在终端打开同一个对话"),interject:tr("它做事时插话")};
  const V={yes:tr("已有"),part:tr("部分有（没实测）"),no:tr("这家不提供"),todo:tr("还没做")};
  const C={yes:"var(--green)",part:"var(--orange)",no:"var(--gray)",todo:"var(--gray)"};
  /* what it sees of an attachment (ais.json reads), said as the kinds themselves; the rest reaches it only as a path */
  /* what can be attached for it (ais.json reads, named from KINDS); the rest cannot be picked */
  const canAttach=k=>{const r=A[k].reads||["text"];
    return `<div class="row"><div class="main"><div class="t" style="font-size:15px">${tr("能发的附件")}</div><div class="s">${tr("别的在选文件时是灰的，选不了")}</div></div><span style="flex:none;font-size:14px;color:var(--sub)">${r.map(x=>(KINDS()[x]||{}).name||x).join(tr("、"))}</span></div>`};
  return `<div class="explain" style="margin-top:0">${tr("每家 AI 在看板上能用哪些功能。「没实测」是接上了但这台电脑上没真跑过（例如还没登录；接口接入的，在上面点一次「检测」就算跑过）；「这家不提供」是那家自己没有；「还没做」是看板还没接上。")}</div>`+
    ks.map(k=>`<div class="sec">${esc(A[k].name)}</div><div class="group">`+Object.keys(F).map(f=>`<div class="row"><div class="main"><div class="t" style="font-size:15px">${F[f]}</div>${(A[k].why_not||{})[f]?`<div class="s">${esc(tr(A[k].why_not[f]))}</div>`:""}</div><span style="color:${C[(A[k].can||{})[f]]||"var(--gray)"};flex:none;font-size:14px">${V[(A[k].can||{})[f]]||"—"}</span></div>`).join("")+canAttach(k)+`</div>`).join("")}
/* quota rings: one per AI, like Claude Code's; each shows the window closest to running out (a paid API: today against his limit) */
function ring(pct,label){const r=16,c=2*Math.PI*r,v=pct==null?0:Math.max(0,Math.min(100,pct));const col=pct==null?"var(--gray)":v>=90?"var(--red)":v>=70?"var(--orange)":"var(--blue)";
  return `<svg width="44" height="44" viewBox="0 0 44 44" aria-hidden="true"><circle cx="22" cy="22" r="${r}" fill="none" stroke="var(--line)" stroke-width="5"/><circle cx="22" cy="22" r="${r}" fill="none" stroke="${col}" stroke-width="5" stroke-linecap="round" stroke-dasharray="${c*v/100} ${c}" transform="rotate(-90 22 22)"/><text x="22" y="26" text-anchor="middle" font-size="11" fill="currentColor">${label}</text></svg>`}
function tightest(u){if(u.today)return [u.today,tr("今天")];const w=[[u.five_hour,tr("5 小时")],[u.seven_day,tr("周")],[u.limit,tr("最紧")]].filter(x=>x[0]&&x[0].used!=null);
  return w.sort((a,b)=>b[0].used-a[0].used)[0]||[null,""]}
function miniRing(pct){const r=7,c=2*Math.PI*r,v=pct==null?0:Math.max(0,Math.min(100,pct));const col=pct==null?"var(--gray)":v>=90?"var(--red)":v>=70?"var(--orange)":"var(--blue)";
  return `<svg width="18" height="18" viewBox="0 0 18 18" aria-hidden="true"><circle cx="9" cy="9" r="${r}" fill="none" stroke="var(--line)" stroke-width="3"/><circle cx="9" cy="9" r="${r}" fill="none" stroke="${col}" stroke-width="3" stroke-linecap="round" stroke-dasharray="${c*v/100} ${c}" transform="rotate(-90 9 9)"/></svg>`}
function ringOf(u,i){const [w,name]=tightest(u);const p=w?.used;
  return `<button class="qring" data-quota="${i}" aria-label="${esc(u.name)}">${ring(p,p==null?"—":Math.round(p)+"%")}<span>${esc(u.today?u.name:u.name.replace(/[（(].*/,"").trim())}${u.today?" · API":""}</span><span>${esc(name)}</span></button>`}
export function quotaStrip(){const U=S.usage;if(!U)return "";return `<div class="quota">`+U.map(ringOf).join("")+`</div>`}
export function openQuota(i){const u=S.usage[i];const ago=t=>{if(!t)return "";const m=Math.round((Date.now()/1000-t)/60);return m<1?tr("刚刚"):m<60?tr("{n} 分钟前",{n:m}):tr("{n} 小时前",{n:Math.round(m/60)})};
  const when=t=>t?new Date((typeof t==="number"?t*1000:Date.parse(t))).toLocaleString([], {month:"numeric",day:"numeric",hour:"2-digit",minute:"2-digit"}):"";
  const row=(name,w)=>w?`<div class="row"><div class="main"><div class="t">${tr("{a}：{b}",{a:name,b:tr("用了 {p}%",{p:Math.round(w.used)})})}</div>${w.resets_at?`<div class="s">${tr("{t} 恢复",{t:when(w.resets_at)})}</div>`:""}</div></div>`:"";
  sheet(u.name,`<div class="group">`+(u.today?`<div class="row"><div class="main"><div class="t">${tr("今天用了 {u} 字，上限 {c}",{u:u.today.tokens,c:u.today.cap||tr("没设")})}</div><div class="s">${tr("到上限就不再开始新的一轮，明天恢复；正在做的那一轮会做完，可能超过上限，超多少看那一轮做了多少。花了多少钱以这家网站上的账单为准。")}</div></div></div><button class="btn plain" data-cap="${esc(u.ai.slice(4))}">${tr("改上限")}</button>`:
    row(tr("5 小时"),u.five_hour)+row(tr("一周"),u.seven_day)+row(tr("用得最多的一项"),u.limit))+`</div>`+(u.today?"":`<div class="explain">${tr("圈上显示用得最多的那一格。")}</div>`)+(u.note?`<div class="explain">${esc(said(u.note))}</div>`:"")+(u.at?`<div class="explain">${tr("数字是 {t} 读到的。",{t:ago(u.at)})}</div>`:""))}
/* his daily limit for one paid entry: one sheet, reached from the API key list, a paid quota ring and a refusal in the chat */
export async function openCap(id){await loadHome();const e=(S.home?.paid||[]).find(x=>x.id===id);  /* read fresh: the project page has no home data, and today's use moves */if(!e)return toast(tr("这条 API 密钥已经不在了"));
  sheet(tr("{n} 的每天上限",{n:e.name}),`<div class="sec">${esc(e.name)}</div><div class="group"><div class="row"><div class="main"><div class="t">${tr("今天用了 {u} 字，上限 {c}",{u:e.used_today,c:e.daily_tokens||tr("没设")})}</div>${e.turns?`<div class="s">${tr("按这台电脑最近的用量，这个上限每天大约够 {n} 句话",{n:e.turns})}</div>`:""}</div></div></div>
    <div class="sec">${tr("每天最多用多少字（token）")}</div><div class="group"><div class="row"><input class="field" id="capv" type="number" min="1" inputmode="numeric" value="${esc(e.daily_tokens||"")}" autocomplete="off"></div></div>
    <div class="explain">${tr("单位是字（token）：AI 新读的、写的都算；它重复读的缓存不算（价钱约百分之一）。存了马上生效：用量低于新上限就能接着用。花了多少钱以这家网站上的账单为准。")}</div><button class="btn" id="capsave">${tr("保存")}</button><button class="btn plain" id="capdel" style="color:var(--red)">${tr("删除这条 API 密钥")}</button>`,sh=>{
    $("#capdel",sh).onclick=async()=>{if(!await ask(tr("删除这条 API 密钥？保存的密钥也一起删掉。"),tr("删除"),true))return;try{await api("/api/apikey",{delete:id});await loadHome();loadUsage();closeSheet()}catch(err){toast(err.message)}};
    $("#capsave",sh).onclick=async()=>{try{await api("/api/cap",{id,daily_tokens:$("#capv",sh).value});await loadHome();loadUsage();closeSheet();toast(tr("上限改好了"))}catch(err){toast(err.message)}}})}
export async function loadUsage(){try{const rows=(await api("/api/usage")).rows;if(JSON.stringify(rows)!==JSON.stringify(S.usage)){S.usage=rows;render()}}catch(e){}}
function whoLine(t){const w=t.who;if(!w)return "";return `<div class="s" style="color:var(--sub);font-size:12px;margin-top:4px">${tr("谁在做：{n}",{n:esc(w.board?tr("看板上的这个对话"):w.name)})}${!w.board&&w.id?" · "+tr("不是看板上的对话"):""}</div>`}
