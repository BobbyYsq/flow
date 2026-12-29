/* a chat's details: how long it is, every chat of this project, changing to another one, handing over to a new one */
import {api, esc, S} from "./core.js";
import {effortName, modelName, said, tr, withName} from "./words.js";
import {ask, look, mark, taskRow, toast} from "./bits.js";
import {loadChat, loadProject} from "./data.js";
import {closeSheet, sheet, whenRead} from "./sheet.js";
import {workNow, workShare} from "./nav.js";
import {lengthMark} from "./status.js";
import {askChat, sayWhy} from "./say.js";

/* 「交接」: the old chat ends and a new one continues from the project files at once (rules: Changing chats) */
export async function handOver(){
  if(!await ask(tr("交接给一个新对话？它会先读项目文件，接着做没做完的任务；这个对话的内容都留着。"),tr("交接")))return;
  try{const r=await askChat("/api/handover",{},{yes:tr("交接"),open:tr("这个对话正在你的终端里开着。交接会把终端里的它关掉（内容都在）。要交接吗？"),background:tr("它在后台还有事在跑。交接会先停掉这些事。要交接吗？")});
    if(r.result==="declined")return;
    if(r.result==="unsent"){closeSheet();await loadChat(true)}
    if(r.result!=="ok")return toast(sayWhy(r.result));
    closeSheet();await loadChat(true);toast(tr("已交接，新对话正在接手"))}catch(e){toast(e.message)}}
/* how long this chat is: first how often it was compacted and what that means, then how full it is now; and when it is
   time to change, why, with the button beside it (scripts/chatlength.py; a chat
   project has no handover: a new chat is the 「＋」 of its page) */
function lengthLook(L,to){if(!L)return look({art:mark("length",lengthMark(L)),line:tr("还不知道这个对话有多长。"),to});
  const wan=n=>Math.round(n/1e4),change=L.level==="switch",chatP=S.proj.kind==="chat";
  const size=!L.known?said(L.why):L.share==null?tr("装了 {now} 万",{now:wan(L.now)}):tr("装了 {now} 万，约 {full} 万就满",{now:wan(L.now),full:wan(L.full)});
  const line=!L.known?size:L.compactions?tr("压缩过 {n} 次",{n:L.compactions}):tr("还没压缩过");
  const sub=!L.known?"":[size,L.days>=1?tr("开了 {d} 天",{d:Math.floor(L.days)}):tr("开了 {h} 小时",{h:Math.floor(L.days*24)})].join(" · ");
  return look({art:mark("length",lengthMark(L)),line:esc(line),sub:esc(sub),to,
    body:(L.known?`<div class="explain" style="margin-top:0">${L.level==="fine"?`<div style="color:var(--text);margin-bottom:4px">${esc(said(L.why))}</div>`:""}${chatP?tr("圈画的是这一轮装了多满，满了就压缩一次：前面的话缩成一段摘要。次数越多，早先的细节越少。"):tr("圈画的是这一轮装了多满，满了就压缩一次：前面的话缩成一段摘要。次数越多，早先的细节越少。项目的记录在文件里，不会丢。")}</div>`:"")+(change?`<div class="group"><div class="row"><div class="main"><div class="s" style="color:var(--text);display:block;overflow:visible">${esc(said(L.why))}${chatP?" "+esc(tr("回到这个项目的首页，点「＋」开一个新对话。")):""}</div></div>${chatP?"":`<button class="btn plain" style="width:auto;flex:none;margin:0;padding:6px 12px" data-act="handover">${tr("交接")}</button>`}</div></div>`:"")})}
/* the small panel of the length ring (from): how long it is, and the way to every chat of this project */
export const openLength=from=>sheet(tr("对话长度"),lengthLook(S.proj?.length,[tr("对话详情和其他对话"),'data-act="chatinfo"']),null,{small:from});
/* the small panel of the task ring: the one being built and its step, then every task not done yet, those that need him last */
export function openTasks(from){const {at,doing,waiting,his}=workNow(),part=(t,a)=>a.length?`<div class="sec">${t}</div><div class="group">${a.map(taskRow).join("")}</div>`:"";
  return sheet(tr("任务进度"),look({art:mark("tasks",workShare()),line:at?tr("做完 {a} / {b} 步",{a:at.done,b:at.total}):workShare().says,sub:at||!his.length&&doing.length?esc((at||doing[0]).title):"",
    body:part(tr("正在做"),doing)+part(tr("排队中"),waiting)+part(tr("等你"),his),to:[tr("去概览看全部"),'data-tab="overview"']}),null,{small:from})}
/* the chat's details: its length, who the board talks to and this chat's name, the terminal command, then every chat in this
   project's folder (every AI's, his own from a terminal or SSH too) grouped by AI as a chat app's history: one group
   per entry (subscription or which key), newest used first, 5 shown and 「再看 N 个」 for the rest, each with 「换成它」;
   and what 「交接」 is */
export const openChatInfo=()=>whenRead(()=>api("/api/chats?p="+encodeURIComponent(S.pid)).then(r=>r.chats||[],()=>[]),open);
function open(C){const W=S.with||{},ai=(S.proj.ais||{})[S.proj.ai]||S.proj.ai;
  const when=t=>t?new Date(t*1000).toLocaleString([], {month:"numeric",day:"numeric",hour:"2-digit",minute:"2-digit"}):"";
  const stName=x=>({working:tr("在做事"),open:tr("终端里开着"),background:tr("后台还有事"),asks:tr("等你回答"),idle:tr("空闲"),off:tr("已停")})[x]||"";
  const now=(C.find(c=>c.board)||{}).name||W.name,A=S.proj.ais||{},G=[];
  C.filter(c=>!c.board).forEach(c=>{let g=G.find(x=>x.ai===c.ai);if(!g)G.push(g={ai:c.ai,rows:[]});g.rows.push(c)});
  const gName=g=>!A[g.ai]?tr("那把密钥已经删掉了"):g.rows[0].paid?A[g.ai]:tr("{ai} · 订阅",{ai:A[g.ai]});
  const chatRow=(c,i)=>`<div class="row"${i>=5?" data-later hidden":""}><div class="main"><div class="t" style="overflow-wrap:anywhere">${esc(c.name)}</div><div class="s">${esc([c.paid?c.model:c.model&&modelName(c.model),stName(c.state),c.compactions?tr("压缩 {n} 次",{n:c.compactions}):"",when(c.last)?tr("{t} 用过",{t:when(c.last)}):"",c.parked?tr("换回原来的 AI 时接着用"):""].filter(Boolean).join(" · "))}</div></div>${!A[c.ai]?"":`<button class="btn plain" style="width:auto;flex:none;margin:0;padding:6px 10px" data-adopt="${esc(c.id)}" data-name="${esc(c.name)}" data-ai="${esc(c.ai)}">${tr("换成它")}</button>`}</div>`;
  sheet(tr("对话详情"),(S.proj.length?`<div style="padding-top:10px">${lengthLook(S.proj.length)}</div>`:"")+`<div class="group"${S.proj.length?' style="margin-top:12px"':""}><div class="row"><div class="main"><div class="t">${esc(withName(W.ai||ai,W.model))}</div><div class="s">${W.model&&modelName(W.model)!==W.model?esc(W.model)+" · ":""}${W.takes_effort?tr("强度：{e}",{e:W.effort?effortName(W.effort):tr("它自己的默认")}):tr("强度：这家不提供")}</div></div><button class="btn plain" style="width:auto;flex:none;margin:0;padding:6px 12px" data-who="developer">${tr("换")}</button></div>
    <div class="row"><div class="main"><div class="t">${now?tr("对话「{n}」",{n:esc(now)}):tr("这个对话")}</div><div class="s">${W.started?tr("{t} 开始",{t:when(W.started)}):""}</div></div></div></div>`+
    (W.attach?`<div class="sec">${tr("在终端打开同一个对话")}</div><div class="doc"><code style="user-select:all;font-size:14px">${esc(W.attach)}</code></div><div class="explain">${W.sees?tr("两边是同一个对话。终端里开着时，在看板上发话会先问你，同意了就把终端那边关掉（内容都在）。"):tr("两边是同一个对话。看板看不出终端里开没开着它，别在两边同时说话：先关掉一边。")}</div>`:"")+
    (G.length?`<div class="sec">${tr("这个项目里的其他对话")}</div><div class="explain" style="margin-top:0">${tr("按 AI 分组，最近用过的在上，你在终端（或 SSH）里自己开的也在。点「换成它」，看板就跟那个对话说；现在这个不会结束，随时能换回来。")+(S.proj.kind==="chat"?"":tr("想改名、藏起来，跟 AI 说一声。"))}</div>`+
      G.map(g=>`<div class="sec">${esc(gName(g))}</div><div class="group">${g.rows.slice(0,50).map(chatRow).join("")}${g.rows.length>5?`<button class="row more" data-more>${tr("再看 {n} 个",{n:Math.min(g.rows.length,50)-5})}</button>`:""}</div>`).join(""):"")+
    (S.proj.kind==="chat"?"":`<div class="sec">${tr("交接")}</div><div class="explain" style="margin-top:0">${tr("交接就是开一个新对话接着做。对话太长时，AI 会变慢、记不清前面的事；交接后旧对话结束，新对话先读项目里的记录，接着做没做完的事，你不用再说一遍。对话太长时 AI 会建议你一句，换不换由你定：点下面的按钮，或者跟它说一声。")}</div><button class="btn plain" data-act="handover">${tr("现在交接")}</button>`),sh=>{
    sh.querySelectorAll("[data-more]").forEach(b=>b.onclick=()=>{b.parentNode.querySelectorAll("[data-later]").forEach(r=>r.hidden=false);b.remove()});
    sh.querySelectorAll("[data-adopt]").forEach(b=>b.onclick=async()=>{if(await adoptChat(b.dataset.adopt,b.dataset.name)){closeSheet();toast(tr("看板换成了「{n}」",{n:b.dataset.name}))}})})}
/* 「换成它」: a chat of the list becomes the board's chat. The chat the board had is left by the same rule as
   sending: while it answers, not; while held (his terminal, or work still running), only after he says yes. true: done */
export async function adoptChat(id,name){try{const r=await askChat("/api/adopt",{chat:id},{yes:tr("换"),open:tr("现在的对话正在你的终端里开着。换成「{n}」会把终端里的它关掉（内容都在，之后还能换回来）。要换吗？",{n:name}),background:tr("现在的对话在后台还有事在跑。换成「{n}」会先停掉这些事。要换吗？",{n:name})});
    if(r.result==="declined")return false;
    if(r.result!=="ok"){toast(sayWhy(r.result));return false}
    await loadProject();await loadChat(true);return true}catch(e){toast(e.message);return false}}
