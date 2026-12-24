/* the structure tab: the module map and the class tree */
import {render} from "./data.js";
import {esc, S} from "./core.js";
import {MSTATE, orig, tr} from "./words.js";
import {pill, seg} from "./bits.js";
import {OPEN} from "./nav.js";
import {linkText, wpill} from "./cards.js";
import {clsBad, clsPill, HC, healthView, HM, hpill, hsum, hwarn} from "./health.js";
import {mapFilter, mapLegend, taskLegend} from "./map.js";

/* ---------- structure: the module map and the class tree ---------- */
export function structureView(){
  return seg(Object.entries(SVIEWS).map(([k,v])=>[k,v.name()]),S.sview,"data-sv")+SVIEWS[S.sview].view()}
/* its pages, by the name the address calls each (page.js route); the first is where he starts */
export const SVIEWS={mods:{name:()=>tr("模块图"),view:modsView},classes:{name:()=>tr("类图"),view:classesView},health:{name:()=>tr("健康"),view:healthView}};
function modsView(){
  const M=S.proj.modules;
  let h=`<div class="explain">${tr("项目由哪些模块组成。灰色大框是一组，框里每个方块是一个模块，颜色是它现在的状态；箭头从用的一方指向被用的一方。点一个模块，看它负责什么、用别的模块做什么。两指放大，看每个模块由哪些类组成。")}</div>`;
  if(!M.length)return h+`<div class="empty">${tr("还没有模块说明。到「对话」里说「整理一下模块」，AI 会读代码写出来。")}</div>`;
  const F=mapFilter("structure");const tasks=S.proj.tasks.filter(t=>OPEN(t)&&t.modules?.length);
  h+=`<div class="filters">`+`<button class="fchip${!F?" on":""}" data-sf="">${tr("全部")}</button>`+
    tasks.map(t=>`<button class="fchip${F?.task?.id===t.id?" on":""}" data-sf="task:${esc(t.id)}">${tr("任务：{t}",{t:esc(t.title)})}</button>`).join("")+
    (F?.mod?`<button class="fchip on" data-sf="">${tr("只看：{m}",{m:esc((M.find(m=>m.id===F.mod)||{}).name||F.mod)})} ✕</button>`:"")+`</div>`;
  const cnt=s=>M.filter(m=>(m.state||"ok")===s).length;
  h+=mapLegend(F?.task);
  if(F?.task)h+=`<div class="legend">${taskLegend(F.task)} ${tr("别的模块变淡。")}</div>`;
  else h+=`<div class="legend">${tr("共 {n} 个：有问题 {c}，过时 {d}",{n:M.length,c:cnt("broken"),d:cnt("stale")})}</div>`;
  if(S.proj.health?.now)h+=`<div class="legend">${tr("体检：")}${hsum()} <button class="linkbtn" data-sv="health">${tr("看健康页")} ›</button></div>`;
  h+=`<div style="height:8px"></div><div class="graph" data-graph="structure" data-keep id="g-structure" style="min-height:${S.gh.structure||0}px"><div class="empty">${tr("正在排版…")}</div></div><div class="sec">${tr("全部模块")}</div>`;
  const groups={};M.forEach(m=>{(groups[m.group||tr("其他")]??=[]).push(m)});
  for(const [gn,ms] of Object.entries(groups))h+=`<div class="sec" style="margin-top:14px">${esc(gn)}</div><div class="group">`+ms.map(m=>`<button class="row" data-mod="${esc(m.id)}" title="${esc(m.does)}"><div class="main"><div class="t">${orig(m)}${esc(m.name||m.id)}</div><div class="s">${esc(m.does)}</div></div>${hwarn(m.id).length?hpill(HM(m.id)):""}${pill(m.state||"ok",MSTATE)}<span class="chev">›</span></button>`).join("")+`</div>`;
  return h}
/* a branch of the class tree opens or folds; all of them */
export function foldClass(id){const o=S.cfold.open;o.has(id)?o.delete(id):o.add(id);render()}
export function foldClasses(shut){S.cfold.open=new Set(shut?[]:(S.proj.classes||[]).map(c=>c.id));render()}
function classesView(){
  const C=S.proj.classes;
  let h=`<div class="explain">${tr("项目里最基本的几种「东西」（母类），以及从它们派生出来的东西：点 ▸ 展开它的子类，左边的竖线连着同一个母类。派生的东西保留母类的全部规矩，只能再加，不能删。「抽象」的类只是一份定义，自己不装东西，下面至少派生一个具体的；「具体」的类下面是项目里真有的东西。蓝色的 ↔ 是另一种关系：不是「是一种」，而是「由谁来当」「用到谁」。右边的标签是体检的结果，和「健康」页一样：有问题、注意、还没查、健康；点开看差在哪（改要你批）。")}</div>`;
  if(!C.length)return h+`<div class="empty">${tr("还没有类说明。到「对话」里说「整理一下模块和类」。")}</div>`;
  const kids={};C.forEach(c=>{const p=(c.parent||"-").trim();(kids[p&&p!=="-"&&C.some(x=>x.id===p)?p:"-"]??=[]).push(c)});
  const tasks=S.proj.tasks.filter(t=>OPEN(t)&&t.classes?.length);const f=S.sfilter?.task&&tasks.find(t=>t.id===S.sfilter.task);
  const TC=f?Object.fromEntries(f.classes.map(x=>[x.id,x.st])):null;
  /* a tree that folds, as a file browser: ▸ opens a class's children, the name opens its page; S.cfold holds the open
     ones in this project (at first the roots). A task's filter opens the branches that hold its classes. Each level hangs off a line
     under its parent, so who derives from whom is seen without counting indents. */
  const pid=c=>{const p=(c.parent||"-").trim();return p&&p!=="-"&&C.some(x=>x.id===p)?p:null};
  if(S.cfold?.pid!==S.pid)S.cfold={pid:S.pid,open:new Set((kids["-"]||[]).map(c=>c.id))};
  const open=new Set(S.cfold.open);if(TC)for(const c of C)if(TC[c.id])for(let p=pid(c);p;p=pid(C.find(x=>x.id===p)))open.add(p);
  const tree=(id,lv)=>(kids[id]||[]).map(c=>{const k=kids[c.id]||[],o=open.has(c.id),hc=HC(c.id);
    return `<div class="row crow" style="${TC&&!TC[c.id]?"opacity:.35;":""}${hc?.reasons.length?`box-shadow:inset 3px 0 var(--${hc.label==="problem"?"red":"orange"})`:""}">${k.length?`<button class="cft" data-cf="${esc(c.id)}" aria-expanded="${o}" aria-label="${o?tr("收起"):tr("展开")}">${o?"▾":"▸"}</button>`:`<span class="cft"></span>`}<button class="cmain" data-cls="${esc(c.id)}" title="${esc(c.is)}"><div class="main"><div class="t" style="${lv?"":"font-weight:600"}">${orig(c)}${esc(c.name||c.id)}</div><div class="s">${esc(c.is)}</div>${hc?.reasons.length?`<div class="s" style="color:var(--orange)">${hc.reasons.map(r=>esc(tr(r))).join("、")}</div>`:""}${(c.links||[]).map(l=>`<div class="s" style="color:var(--blue)">↔ ${esc(linkText(l,C))}</div>`).join("")}${k.length?`<div class="s">${tr("{n} 个子类",{n:k.length})}</div>`:""}</div><span class="pill ${c.kind==="abstract"?"p-blue":"p-gray"}">${c.kind==="abstract"?tr("抽象"):tr("具体")}</span>${clsPill(c)}${TC&&TC[c.id]?wpill(TC[c.id]):""}<span class="chev">›</span></button></div>`+(k.length&&o?`<div class="csub">${tree(c.id,lv+1)}</div>`:"")}).join("");
  const parents=C.filter(c=>kids[c.id]).map(c=>c.id),all=parents.every(x=>open.has(x));
  const roots=(kids["-"]||[]).length,bad=C.filter(clsBad).length;
  /* the same task filter as the module map: the task's classes say how far it got, the others fade */
  h+=tasks.length?`<div class="filters"><button class="fchip${!f?" on":""}" data-sf="">${tr("全部")}</button>`+tasks.map(t=>`<button class="fchip${f?.id===t.id?" on":""}" data-sf="task:${esc(t.id)}">${tr("任务：{t}",{t:esc(t.title)})}</button>`).join("")+`</div>`:"";
  const tr2=tree("-",0);
  return h+`<div class="legend">${TC?tr("这件任务要动 {n} 个类：{s}。别的类变淡。",{n:f.classes.length,s:Object.entries(f.classes.reduce((a,x)=>(a[x.st]=(a[x.st]||0)+1,a),{})).map(([k,v])=>tr(k)+" "+v).join("，")}):tr("母类 {a} 个，派生 {b} 个，不符合 {c} 个",{a:roots,b:C.length-roots,c:bad})+(S.proj.health?.now?` <button class="linkbtn" data-sv="health">${tr("看健康页")} ›</button>`:"")}</div>${parents.length?`<div class="legend"><button class="linkbtn" data-cfall="${all?"":"1"}">${all?tr("全部收起"):tr("全部展开")}</button></div>`:""}<div style="height:8px"></div><div class="group tree">${tr2}</div>`}
