/* the pages of one module and one class, and the list of those a task changes */
import {$, esc, S} from "./core.js";
import {MSTATE, orig, tr} from "./words.js";
import {pill, toast} from "./bits.js";
import {classHealth, healthKv} from "./health.js";
import {closeSheet, sheet} from "./sheet.js";
import {followable, OPEN, showStructure} from "./nav.js";

export function openMod(id){
  const M=S.proj.modules;const m=M.find(x=>x.id===id);if(!m)return;
  const usedBy=M.filter(x=>x.uses.includes(id));const by=Object.fromEntries(M.map(x=>[x.id,x]));
  /* each connection with what it is used for (the card's words in brackets after the id): the map's lines carry none */
  const chips=(a,what)=>a.length?`<div class="links col">`+a.map(x=>{const w=what(x);return `<button data-mod="${esc(x)}">${esc(by[x]?.name||x)}${w?`<span class="lp"> — ${esc(w)}</span>`:""}</button>`}).join("")+`</div>`:"—";
  const cls=Object.fromEntries((S.proj.classes||[]).map(c=>[c.id,c]));
  const tasks=S.proj.tasks.filter(t=>OPEN(t)&&(t.modules||[]).some(x=>x.id===id));
  const b=`<div class="doc">${m.src==="original"?`<div class="explain" style="margin-top:0">${tr("还没有译文，下面是原文。")}</div>`:""}<div class="kv"><span class="k">${tr("状态")}</span><span>${pill(m.state||"ok",MSTATE)}${m.state==="broken"?`<div class="s hbug">${tr("一个普通的错，还没修好；不算健康，所以下面的「健康」不写它。想知道是什么错，在「对话」里问。")}</div>`:""}</span>${tasks.length?`<span class="k">${tr("在改它的")}</span><span><div class="links">${tasks.map(t=>`<button data-task="${esc(t.id)}">${esc(t.title)} · ${wword(t.modules.find(x=>x.id===id).st)}</button>`).join("")}</div></span>`:""}<span class="k">${tr("健康")}</span><span>${healthKv(id)}</span><span class="k">${tr("负责")}</span><span>${esc(m.does)}</span><span class="k">${tr("输入")}</span><span>${esc(m.inputs||"—")}</span><span class="k">${tr("输出")}</span><span>${esc(m.outputs||"—")}</span><span class="k">${tr("用到")}</span><span>${chips(m.uses,x=>(m.labels||{})[x])}</span><span class="k">${tr("被谁用")}</span><span>${chips(usedBy.map(x=>x.id),x=>(by[x].labels||{})[id])}</span><span class="k">${tr("由哪些类")}</span><span>${m.classes.length?`<div class="links">`+m.classes.map(c=>`<button data-cls="${esc(c)}">${esc(cls[c]?.name||c)}</button>`).join("")+`</div>`:"—"}</span><span class="k">${tr("文件")}</span><span style="font-size:13px;color:var(--sub);overflow-wrap:anywhere">${esc(m.files||"—")}</span></div></div>
  <button class="btn plain" id="mfocus">${tr("在图上只看它和它的连接")}</button>`;
  sheet(m.name||id,b,sh=>{$("#mfocus",sh).onclick=()=>{closeSheet();showStructure({mod:id})}})}
export function openCls(id){
  const C=S.proj.classes;const c=C.find(x=>x.id===id);if(!c)return toast(tr("没有这个类的说明"));
  const kids=C.filter(x=>x.parent===id);const parent=C.find(x=>x.id===c.parent);
  const used=S.proj.modules.filter(m=>m.classes.includes(id));
  /* where it sits: every ancestor from the root down, each one tappable */
  const up=[];for(let p=parent;p&&!up.includes(p);p=C.find(x=>x.id===p.parent))up.unshift(p);
  const path=up.length?`<div class="cpath">${up.map(p=>`<button data-cls="${esc(p.id)}">${esc(p.name||p.id)}</button>`).join(" › ")} › <b>${esc(c.name||id)}</b></div>`:"";
  const b=`${path}<div class="doc">${c.src==="original"?`<div class="explain" style="margin-top:0">${tr("还没有译文，下面是原文。")}</div>`:""}<div class="kv"><span class="k">${tr("是什么")}</span><span>${esc(c.is)}</span><span class="k">${tr("规矩")}</span><span>${esc(c.rules||"—")}</span><span class="k">${tr("哪种")}</span><span>${c.kind==="abstract"?tr("抽象：只是一份定义，自己不装东西，用的是从它派生的具体类"):tr("具体：项目里真有的东西是它的实例")}</span>${(c.links||[]).length?`<span class="k">${tr("和谁有关")}</span><span>${c.links.map(l=>esc(linkText(l,C))).join("；")}</span>`:""}<span class="k">${tr("母类")}</span><span>${parent?`<div class="links"><button data-cls="${esc(parent.id)}">${esc(parent.name||parent.id)}</button></div>`:tr("（它自己就是母类）")}</span><span class="k">${tr("派生出")}</span><span>${kids.length?`<div class="links">`+kids.map(k=>`<button data-cls="${esc(k.id)}">${esc(k.name||k.id)}</button>`).join("")+`</div>`:"—"}</span><span class="k">${tr("实例")}</span><span>${c.instances&&c.instances.length?esc(c.instances.join("、")):"—"}</span><span class="k">${tr("健康")}</span><span>${classHealth(c)}</span><span class="k">${tr("用在")}</span><span>${used.length?`<div class="links">`+used.map(m=>`<button data-mod="${esc(m.id)}">${esc(m.name||m.id)}</button>`).join("")+`</div>`:"—"}</span></div></div>`;
  sheet(c.name||id,b)}
export function linkText(l,C){const m=l.match(/^([\w-]+)\s*[（(](.*)[)）]\s*$/);const id=m?m[1]:l.trim();const o=C.find(x=>x.id===id);const how=m?m[2].split(/[：:]/)[0]:"";return (how?how+"：":"")+(o?.name||id)}
/* how far a task got with a module or class: the words come from the program (flowfiles.py TODO, CHANGING…), here is how each
   looks (pill: the same in a list and as a tag on the map; w: said in another word; rare: in the legend only when a task has one). Never green or
   orange: those are the colours of health. A new one: a line here */
export const WORK={"在改":{pill:"p-blue"},"改完":{pill:"p-blue"},"还没动":{pill:"p-gray"},"有问题":{pill:"p-purple",w:"有毛病"},"新建":{pill:"p-blue",rare:true},"读不到":{pill:"p-gray",rare:true}};  /* not shown to him: what the server calls it */
export const wword=st=>tr(WORK[st]?.w||st),wlook=st=>WORK[st]?.pill||"p-gray";
/* 「看某件任务」: the open tasks with something to show, one tap from the button (small panel). as: what the tap sets, events.js TAPS */
export const pickTask=(as,from)=>sheet(tr("看某件任务"),`<div class="group">${(as==="of"?S.proj.tasks.filter(OPEN):followable()).map(t=>`<button class="row" data-${as}="${as==="sf"?"task:":""}${esc(t.id)}"><div class="main"><div class="t wrap">${orig(t)}${esc(t.title)}</div><div class="s">${t.turn?tr("第 {n} 个",{n:t.turn})+" · ":""}${esc(t.line)}</div></div>${pill(t.state)}</button>`).join("")}</div>`,null,{small:from});
export const wpill=st=>`<span class="pill ${wlook(st)}">${wword(st)}</span>`;
function workRows(list,kind){const P=S.proj,src=kind==="mod"?P.modules:P.classes||[];
  return `<div class="group">`+list.map(x=>{const o=src.find(y=>y.id===x.id);return `<button class="row" data-${kind}="${esc(x.id)}"><div class="main"><div class="t">${esc(o?.name||x.id)}</div>${o?`<div class="s">${esc(kind==="mod"?o.does:o.is)}</div>`:""}</div>${wpill(x.st)}<span class="chev">›</span></button>`}).join("")+`</div>`}
export function workList(t,only){let h="";
  if(!only&&(t.modules||[]).length)h+=`<div class="sec">${tr("要动的模块")}</div>`+workRows(t.modules,"mod");
  if((t.classes||[]).length)h+=`<div class="sec">${tr("要动的类")}</div>`+workRows(t.classes,"cls");
  return h}
