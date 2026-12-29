/* the structure tab: the module map and the class tree */
import {render} from "./data.js";
import {esc, S} from "./core.js";
import {orig, tr} from "./words.js";
import {pill, seg} from "./bits.js";
import {followable, followed} from "./nav.js";
import {linkText, wpill} from "./cards.js";
import {clsPill, edge, HC, healthView, modPill} from "./health.js";
import {longView} from "./longrun.js";
import {lit, mapFilter, mapTags, unread} from "./map.js";

/* ---------- structure: the module map and the class tree ---------- */
export function structureView(){
  return seg(Object.entries(SVIEWS).map(([k,v])=>[k,v.name()]),S.sview,"data-sv")+SVIEWS[S.sview].view()}
/* its pages, by the name the address calls each (page.js route); the first is where he starts */
export const SVIEWS={mods:{name:()=>tr("模块图"),view:modsView},classes:{name:()=>tr("类图"),view:classesView},health:{name:()=>tr("健康"),view:healthView},long:{name:()=>tr("长期"),view:longView}};
/* over a map or the tree: what it is narrowed to, with the way back to all of it, and the way to one task */
function filters(only){const t=followed(),now=only||(t?esc(t.title):"");
  return `<div class="filters fit">${now?`<button class="fchip" data-sf="">‹ ${tr("看全部")}</button><button class="fchip on" data-sf="">${now}</button>`:""}${followable().length?`<button class="fchip" data-pick="sf">${tr("看某件任务")} ▾</button>`:""}</div>`}
function modsView(){
  const M=S.proj.modules;
  let h="";
  if(!M.length)return h+`<div class="empty">${tr("还没有模块说明。到「对话」里说「整理一下模块」，AI 会读代码写出来。")}</div>`;
  const F=mapFilter("structure"),L=lit("structure"),ts=Object.fromEntries((F?.task?.modules||[]).map(x=>[x.id,x.st]));
  h+=filters(F?.mod?tr("只看：{m}",{m:esc((M.find(m=>m.id===F.mod)||{}).name||F.mod)}):"")+mapTags("structure");
  h+=unread(F?.task);
  h+=`<div style="height:8px"></div><div class="graph" data-graph="structure" data-keep id="g-structure" style="min-height:${S.gh.structure||Math.round(innerHeight*.72)}px"><div class="empty">${tr("正在排版…")}</div></div><div class="sec">${L.on?`${L.w} ${L.n}`:`${tr("全部模块")} ${M.length}`}</div>`;
  const groups={};M.filter(m=>L.has(m.id)).forEach(m=>{(groups[m.group||tr("其他")]??=[]).push(m)});
  for(const [gn,ms] of Object.entries(groups))h+=`<div class="sec" style="margin-top:14px">${esc(gn)}</div><div class="group">`+ms.map(m=>`<button class="row" data-mod="${esc(m.id)}" title="${esc(m.does)}"><div class="main"><div class="t">${orig(m)}${esc(m.name||m.id)}</div><div class="s">${esc(m.does)}</div></div>${ts[m.id]?wpill(ts[m.id]):""}${modPill(m)}<span class="chev">›</span></button>`).join("")+`</div>`;
  return h}
/* a branch of the class tree opens or folds; all of them */
export function foldClass(id){const o=S.cfold.open;o.has(id)?o.delete(id):o.add(id);render()}
export function foldClasses(shut){S.cfold.open=new Set(shut?[]:(S.proj.classes||[]).map(c=>c.id));render()}
function classesView(){
  const C=S.proj.classes;
  let h="";
  if(!C.length)return h+`<div class="empty">${tr("还没有类说明。到「对话」里说「整理一下模块和类」。")}</div>`;
  const kids={};C.forEach(c=>{const p=(c.parent||"-").trim();(kids[p&&p!=="-"&&C.some(x=>x.id===p)?p:"-"]??=[]).push(c)});
  const f=followed(true),L=lit("classes");
  const TC=f?Object.fromEntries(f.classes.map(x=>[x.id,x.st])):null;
  /* a tree that folds, as a file browser: ▸ opens a class's children, the name opens its page; S.cfold holds the open
     ones in this project (at first the roots). A task's filter opens the branches that hold its classes. Each level hangs off a line
     under its parent, so who derives from whom is seen without counting indents. */
  const pid=c=>{const p=(c.parent||"-").trim();return p&&p!=="-"&&C.some(x=>x.id===p)?p:null};
  if(S.cfold?.pid!==S.pid)S.cfold={pid:S.pid,open:new Set((kids["-"]||[]).map(c=>c.id))};
  const open=new Set(S.cfold.open);if(TC||L.on)for(const c of C)if((!TC||TC[c.id])&&L.has(c.id))for(let p=pid(c),was=new Set();p&&!was.has(p);p=pid(C.find(x=>x.id===p))){was.add(p);open.add(p)}
  const kept=c=>L.has(c.id)||(kids[c.id]||[]).some(kept);  /* a tag chosen: only its classes, and what they hang from */
  const tree=(id,lv)=>(kids[id]||[]).filter(kept).map(c=>{const k=kids[c.id]||[],o=open.has(c.id),hc=HC(c.id);
    return `<div class="row crow" style="${TC&&!TC[c.id]||!L.has(c.id)?"opacity:.35;":""}${edge(hc)?`box-shadow:inset 3px 0 var(--${edge(hc)})`:""}">${k.length?`<button class="cft" data-cf="${esc(c.id)}" aria-expanded="${o}" aria-label="${o?tr("收起"):tr("展开")}">${o?"▾":"▸"}</button>`:`<span class="cft"></span>`}<button class="cmain" data-cls="${esc(c.id)}" title="${esc(c.is)}"><div class="main"><div class="t" style="${lv?"":"font-weight:600"}">${orig(c)}${esc(c.name||c.id)}</div><div class="s">${esc(c.is)}</div>${hc?.reasons.length?`<div class="s" style="color:var(--${edge(hc)||"sub"})">${hc.reasons.map(r=>esc(tr(r))).join("、")}</div>`:""}${(c.links||[]).map(l=>`<div class="s" style="color:var(--blue)">↔ ${esc(linkText(l,C))}</div>`).join("")}${k.length?`<div class="s">${tr("{n} 个子类",{n:k.length})}</div>`:""}</div><span class="pill ${c.kind==="abstract"?"p-blue":"p-gray"}">${c.kind==="abstract"?tr("抽象"):tr("具体")}</span>${clsPill(c)}${TC&&TC[c.id]?wpill(TC[c.id]):""}<span class="chev">›</span></button></div>`+(k.length&&o?`<div class="csub">${tree(c.id,lv+1)}</div>`:"")}).join("");
  const parents=C.filter(c=>kids[c.id]).map(c=>c.id),all=parents.every(x=>open.has(x));
  h+=filters("")+mapTags("classes");
  const tr2=tree("-",0);
  return h+`${parents.length?`<div class="legend"><button class="linkbtn" data-cfall="${all?"":"1"}">${all?tr("全部收起"):tr("全部展开")}</button></div>`:""}<div style="height:8px"></div><div class="group tree">${tr2}</div>`}
