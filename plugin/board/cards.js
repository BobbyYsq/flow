/* the pages of one module and one class, and the list of those a task changes */
import {$, esc, S} from "./core.js";
import {MSTATE, tr} from "./words.js";
import {pill, toast} from "./bits.js";
import {HC, clsPill, healthKv, lookedAt} from "./health.js";
import {closeSheet, sheet} from "./sheet.js";
import {OPEN, showStructure} from "./nav.js";

export function openMod(id){
  const M=S.proj.modules;const m=M.find(x=>x.id===id);if(!m)return;
  const usedBy=M.filter(x=>x.uses.includes(id));const by=Object.fromEntries(M.map(x=>[x.id,x]));
  /* each connection with what it is used for (the card's words in brackets after the id): the map's lines carry none */
  const chips=(a,what)=>a.length?`<div class="links col">`+a.map(x=>{const w=what(x);return `<button data-mod="${esc(x)}">${esc(by[x]?.name||x)}${w?`<span class="lp"> — ${esc(w)}</span>`:""}</button>`}).join("")+`</div>`:"—";
  const cls=Object.fromEntries((S.proj.classes||[]).map(c=>[c.id,c]));
  const tasks=S.proj.tasks.filter(t=>OPEN(t)&&(t.modules||[]).some(x=>x.id===id));
  const b=`<div class="doc">${m.src==="original"?`<div class="explain" style="margin-top:0">${tr("还没有译文，下面是原文。")}</div>`:""}<div class="kv"><span class="k">${tr("状态")}</span><span>${pill(m.state||"ok",MSTATE)}</span>${tasks.length?`<span class="k">${tr("在改它的")}</span><span><div class="links">${tasks.map(t=>`<button data-task="${esc(t.id)}">${esc(t.title)} · ${tr(t.modules.find(x=>x.id===id).st)}</button>`).join("")}</div></span>`:""}<span class="k">${tr("健康")}</span><span>${healthKv(id)}</span><span class="k">${tr("负责")}</span><span>${esc(m.does)}</span><span class="k">${tr("输入")}</span><span>${esc(m.inputs||"—")}</span><span class="k">${tr("输出")}</span><span>${esc(m.outputs||"—")}</span><span class="k">${tr("用到")}</span><span>${chips(m.uses,x=>(m.labels||{})[x])}</span><span class="k">${tr("被谁用")}</span><span>${chips(usedBy.map(x=>x.id),x=>(by[x].labels||{})[id])}</span><span class="k">${tr("由哪些类")}</span><span>${m.classes.length?`<div class="links">`+m.classes.map(c=>`<button data-cls="${esc(c)}">${esc(cls[c]?.name||c)}</button>`).join("")+`</div>`:"—"}</span><span class="k">${tr("文件")}</span><span style="font-size:13px;color:var(--sub);overflow-wrap:anywhere">${esc(m.files||"—")}</span></div></div>
  <button class="btn plain" id="mfocus">${tr("在图上只看它和它的连接")}</button>`;
  sheet(m.name||id,b,sh=>{$("#mfocus",sh).onclick=()=>{closeSheet();showStructure({mod:id})}})}
export function openCls(id){
  const C=S.proj.classes;const c=C.find(x=>x.id===id);if(!c)return toast(tr("没有这个类的说明"));
  const kids=C.filter(x=>x.parent===id);const parent=C.find(x=>x.id===c.parent);
  const used=S.proj.modules.filter(m=>m.classes.includes(id));
  /* where it sits: every ancestor from the root down, each one tappable */
  const up=[];for(let p=parent;p&&!up.includes(p);p=C.find(x=>x.id===p.parent))up.unshift(p);
  const path=up.length?`<div class="cpath">${up.map(p=>`<button data-cls="${esc(p.id)}">${esc(p.name||p.id)}</button>`).join(" › ")} › <b>${esc(c.name||id)}</b></div>`:"";
  const b=`${path}<div class="doc">${c.src==="original"?`<div class="explain" style="margin-top:0">${tr("还没有译文，下面是原文。")}</div>`:""}<div class="kv"><span class="k">${tr("是什么")}</span><span>${esc(c.is)}</span><span class="k">${tr("规矩")}</span><span>${esc(c.rules||"—")}</span><span class="k">${tr("哪种")}</span><span>${c.kind==="abstract"?tr("抽象：只是一份定义，自己不装东西，用的是从它派生的具体类"):tr("具体：项目里真有的东西是它的实例")}</span>${(c.links||[]).length?`<span class="k">${tr("和谁有关")}</span><span>${c.links.map(l=>esc(linkText(l,C))).join("；")}</span>`:""}<span class="k">${tr("母类")}</span><span>${parent?`<div class="links"><button data-cls="${esc(parent.id)}">${esc(parent.name||parent.id)}</button></div>`:tr("（它自己就是母类）")}</span><span class="k">${tr("派生出")}</span><span>${kids.length?`<div class="links">`+kids.map(k=>`<button data-cls="${esc(k.id)}">${esc(k.name||k.id)}</button>`).join("")+`</div>`:"—"}</span><span class="k">${tr("实例")}</span><span>${c.instances&&c.instances.length?esc(c.instances.join("、")):"—"}</span><span class="k">${tr("健康")}</span><span>${clsPill(c)} ${(HC(id)?.reasons||[]).map(r=>esc(tr(r))).join("、")}${HC(id)?lookedAt(HC(id)):""}${(HC(id)||c).fits!=="yes"&&(HC(id)||c).gap&&(HC(id)||c).gap!=="-"?`<div style="margin-top:6px">${esc((HC(id)||c).gap)}</div>`:""}${HC(id)?.unowned.length?`<div style="font-size:13px;color:var(--sub);overflow-wrap:anywhere">${tr("不归任何模块的文件：{f}",{f:esc(HC(id).unowned.join("、"))})}</div>`:""}</span><span class="k">${tr("用在")}</span><span>${used.length?`<div class="links">`+used.map(m=>`<button data-mod="${esc(m.id)}">${esc(m.name||m.id)}</button>`).join("")+`</div>`:"—"}</span></div></div>`;
  sheet(c.name||id,b)}
export function linkText(l,C){const m=l.match(/^([\w-]+)\s*[（(](.*)[)）]\s*$/);const id=m?m[1]:l.trim();const o=C.find(x=>x.id===id);const how=m?m[2].split(/[：:]/)[0]:"";return (how?how+"：":"")+(o?.name||id)}
/* how far a task got with a module or class: the words come from the program (flowfiles.py TODO, CHANGING…), here is how each
   looks, in a list (pill), on the map and in its legend (at: the class in map.css; rare: named only when a task has one). A new one: a line here, its look in map.css */
export const WORK={"在改":{at:"changing",pill:"p-blue"},"改完":{at:"done",pill:"p-green"},"还没动":{at:"todo",pill:"p-gray"},"有问题":{at:"broken",pill:"p-red"},"新建":{at:"new",pill:"p-orange",rare:true},"读不到":{at:"unread",pill:"p-gray",rare:true}};  /* not shown to him: what the server calls it */
export const wpill=st=>`<span class="pill ${WORK[st]?.pill||"p-gray"}">${tr(st)}</span>`;
function workRows(list,kind){const P=S.proj,src=kind==="mod"?P.modules:P.classes||[];
  return `<div class="group">`+list.map(x=>{const o=src.find(y=>y.id===x.id);return `<button class="row" data-${kind}="${esc(x.id)}"><div class="main"><div class="t">${esc(o?.name||x.id)}</div>${o?`<div class="s">${esc(kind==="mod"?o.does:o.is)}</div>`:""}</div>${wpill(x.st)}<span class="chev">›</span></button>`}).join("")+`</div>`}
export function workList(t,only){let h="";
  if(!only&&(t.modules||[]).length)h+=`<div class="sec">${tr("要动的模块")}</div>`+workRows(t.modules,"mod");
  if((t.classes||[]).length)h+=`<div class="sec">${tr("要动的类")}</div>`+workRows(t.classes,"cls");
  return h}
