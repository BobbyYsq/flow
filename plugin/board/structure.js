/* the structure tab (module map, class tree, health) and the documents tab */
import {listPage, loadOthers, others, outRow, outputs} from "./files.js";
import {$, HC, HM, MSTATE, S, STATE, api, cells, docName, esc, hpill, hwarn, md, myLang, orig, pill, said, seg, toast, tr} from "./core.js";
import {OPEN, focusTask} from "./overview.js";
import {SH, closeSheet, sheet} from "./sheets.js";
import {gestures} from "./gestures.js";
import {loadHome} from "./page.js";

/* ---------- structure: the module map and the class tree ---------- */
export function structureView(){
  return seg([["mods",tr("模块图")],["classes",tr("类图")],["health",tr("健康")]],S.sview,"data-sv")+(S.sview==="classes"?classesView():S.sview==="health"?healthView():modsView())}
const all=o=>o.ok+o.unjudged+o.warn+o.problem,counts=o=>[[o.problem,tr("有问题")],[o.warn,tr("注意")],[o.unjudged,tr("还没查")],[o.ok,tr("健康")]].filter(([n])=>n).map(([n,w])=>w+" "+n).join(tr("、"));
/* one sentence on the whole project's health, the same on the overview, the map and the health page */
export function hsum(){const H=S.proj.health;if(!H?.now)return "";const n=H.now,f=counts;
  const home=n.unmapped+n.twice+n.noclass;
  return tr("模块 {n} 个：{m}；类 {k} 个：{c}",{n:all(n.modules),m:f(n.modules),k:all(n.classes),c:f(n.classes)})+(home?tr("；没有归属的文件 {n} 个",{n:home}):"")+(H.measuring?tr("（正在量）"):"")}
/* the health page, three layers: one verdict and what to do now; the principles as tiles, each opening why it exists;
   every module with its six cells (one job, coupling, repeats, size, card, other principles). All of it is what health.py measured and
   what the AI wrote on the cards; this page only shows it. */
const RANK={problem:0,warn:1,unjudged:2,ok:3};
/* one sentence per number the ruler keeps; which principle each measures comes with the data (health.RULERS) */
const MEASURE={extra:n=>tr("卡上没写的调用 {a}",{a:n.extra}),cycles:n=>tr("互相调用 {b} 组",{b:n.cycles}),dups:n=>tr("出现 3 处以上的代码 {a} 段",{a:n.dups}),roots:n=>tr("根类 {a} 个",{a:n.roots}),oversize:n=>tr("太大的文件 {a} 个（超过 {m} 行或 {l} 字）",{a:n.oversize,m:S.proj.health.limits.lines,l:S.proj.health.limits.letters})};
/* how a principle stands in this project: who breaks it (the cards), what the ruler found, else how many modules nobody independent has looked at */
export function pstate(p){const n=(p.modules||[]).length+(p.classes||[]).length+p.found;
  return n?{c:"hc-bad",t:tr("{n} 处",{n})}:p.unjudged?{c:"hc-none",t:tr("{n} 个没查",{n:p.unjudged})}:{c:"hc-ok",t:"✓"}}
/* the open tasks a module's gap waits for (it names their ids, as whole words): what to do now */
function waiting(ids){const T=S.proj.tasks.filter(t=>OPEN(t)),by=Object.fromEntries((S.proj.modules||[]).map(m=>[m.id,m]));
  const names=(gap,id)=>new RegExp(`(^|[^\\w-])${id.replace(/[.*+?^${}()|[\]\\]/g,"\\$&")}([^\\w-]|$)`).test(gap||"");
  return T.filter(t=>ids.some(id=>names(by[id]?.gap,t.id)))}
function bar(o,kind){const seg=(k,c)=>o[k]?`<button class="hseg ${c}${S.hfilter===kind+":"+k?" on":""}" style="flex:${o[k]}" data-hf="${kind}:${k}" aria-label="${o[k]}"></button>`:"";
  return `<div class="hbar">${seg("problem","hc-bad")}${seg("warn","hc-warn")}${seg("unjudged","hc-none")}${seg("ok","hc-ok")}</div>`}
/* the ruler was changed on this computer: nothing below can be believed until flow is put in again (module update) */
function changedRuler(H){return (H?.tampered||[]).length?`<div class="needs"><b>${tr("检查程序被改过，下面的结果不能信")}</b><div class="s" style="overflow-wrap:anywhere">${tr("这台电脑上的它和发布的不一样：{f}。按「换回原样」会把 flow 重装一遍，看板断开一会儿再回来；你的项目和对话不动。",{f:esc(H.tampered.join("、"))})}</div><button class="btn" data-act="rulerback">${tr("换回原样")}</button></div>`:""}
/* since the last version: faults no longer there and how they went (health_watch.gone), and changes that name no task */
const HOW={code:()=>tr("改了代码"),card:()=>tr("只改了说明，代码没动"),judged:()=>tr("改了代码，独立 AI 查过"),claimed:()=>tr("改了代码，还没独立查过"),left:()=>tr("这一块已经没有了")};
function since(H,names){const rows=(a,f)=>`<div class="group">`+a.map(f).join("")+`</div>`,row=(t,s)=>`<div class="row"><div class="main"><div class="t" style="overflow-wrap:anywhere">${t}</div><div class="s">${s}</div></div></div>`;
  const U=H.unplanned||{},g=[...(H.gone||[])].sort((a,b)=>(a.how!=="card")-(b.how!=="card"));
  return (g.length?`<div class="sec">${tr("{v} 以来消失的毛病",{v:esc(H.since)})}</div><div class="explain" style="margin-top:0">${tr("「只改了说明」不一定错，但值得问一句为什么。")}</div>`+rows(g,x=>row(`${esc(names[x.kind][x.id]?.name||x.id)}：${esc(tr(x.reason))}`,x.how==="card"?`<b>${HOW.card()}</b>`:HOW[x.how]())):"")+
    (U.count?`<div class="sec">${tr("{v} 以来没写属于哪件任务的改动：{n} 次",{v:esc(H.since),n:U.count})}</div><div class="explain" style="margin-top:0">${tr("可能没经过方案。不认得的，问 AI「这次改动是什么，为什么没出方案」。")}</div>`+rows(U.newest.slice(0,5),c=>row(esc(c.what),esc(c.date+" · "+c.id))):"")}
function healthView(){const P=S.proj,H=P.health;
  let h=changedRuler(H)+`<button class="linkbtn hintro" data-act="hintro">${tr("这些原则是什么、为什么这样选？")}</button>`;
  if(!H?.now)return h+`<div class="empty">${H?.cannot?tr("体检没量成：{e}",{e:esc(H.cannot.join("；"))}):H?.measuring?tr("正在量，几秒后出来。"):tr("还没量出来。项目要有模块卡（flow/map），并且是 git 管着的。")}</div>`;
  const n=H.now,by=Object.fromEntries(P.modules.map(m=>[m.id,m])),C=Object.fromEntries((P.classes||[]).map(c=>[c.id,c]));
  const warn=n.modules.warn+n.classes.warn,unseen=n.modules.unjudged,lost=n.unmapped;  /* a file of no module is measured by nobody */
  /* every problem has someone who settles it (health.who): the AI repairs it, or a card says what waits for his decision */
  const faults=[...Object.entries(H.modules).map(([id,x])=>({id,x,c:by[id],k:"mod"})),...Object.entries(H.classes).map(([id,x])=>({id,x,c:C[id],k:"cls"}))];
  const his=faults.filter(f=>f.x.who==="owner"),ais=faults.filter(f=>f.x.who==="ai");
  const head=his.length||ais.length?[ais.length?tr("AI 来修 {n} 处",{n:ais.length}):"",his.length?tr("等你定 {n} 处",{n:his.length}):""].filter(Boolean).join(tr("，")):warn+lost?tr("{n} 处要留意",{n:warn+lost}):unseen?tr("没发现毛病，{n} 个模块还没查",{n:unseen}):tr("模块全部健康");
  const tone=his.length||ais.length?"hc-bad":warn+lost?"hc-warn":unseen?"":"hc-ok";
  /* the button says what the task is waiting for, as its state is: only a plan not yet approved waits for him */
  const todo=waiting(ais.filter(f=>f.k==="mod").map(f=>f.id)).map(t=>`<button class="hdo" data-task="${esc(t.id)}">${t.state==="awaiting-approval"?tr("等你批方案：{t}",{t:esc(t.title)}):tr("要等这件做完：{t}（{s}）",{t:esc(t.title),s:(STATE[t.state]||[t.state])[0]})} ›</button>`).join("");
  const faultRows=(title,why,a,says)=>a.length?`<div class="sec">${title}</div><div class="explain" style="margin-top:0">${why}</div><div class="group">`+a.map(f=>`<button class="row" data-${f.k}="${esc(f.id)}"><div class="main"><div class="t">${esc(f.c?.name||f.id)}</div><div class="hwhy">${esc(says(f))}</div></div><span class="chev">›</span></button>`).join("")+`</div>`:"";
  h+=`<div class="card hverdict"><div class="hv-t ${tone}">${head}</div>${todo?`<div class="hv-do">${todo}</div>`:""}
    <div class="hv-l">${tr("模块 {n} 个",{n:all(n.modules)})}<span>${counts(n.modules)}</span></div>${bar(n.modules,"mod")}
    <div class="hv-l">${tr("类 {n} 个",{n:all(n.classes)})}<span>${counts(n.classes)}</span></div>${bar(n.classes,"cls")}
    ${H.measuring?`<div class="s" style="margin-top:8px">${tr("正在量（刚有改动，或旧版本的数字还没量完），几秒后自动更新；类是不是新加的根，量完才知道。")}</div>`:""}</div>`;
  if(!S.hfilter)h+=faultRows(tr("等你定"),tr("这几处要你先拿主意，AI 才能修。在对话里说一声就行。"),his,f=>f.c?.waits||f.x.waits)+
    faultRows(tr("AI 来修"),tr("任务动到的，交回前修好；别处的，AI 手上没有任务时写成一份小方案给你，你说「做」再一起修。"),ais,f=>f.c?.gap&&f.c.gap!=="-"?f.c.gap:f.x.reasons.map(x=>tr(x)).join("、"));
  if(!S.hfilter)h+=since(H,{modules:by,classes:C});
  if(!S.hfilter&&(H.principles||[]).length)h+=`<div class="sec">${tr("12 条原则 · 点开看为什么")}</div><div class="pgrid">`+H.principles.map(p=>{const st=pstate(p);
    return `<button class="ptile" data-pr="${p.n}"><span class="pn">${p.n}</span><span class="pname">${esc(p.name)}</span><span class="pfoot"><span class="hc ${st.c}">${st.t}</span><span class="pby">${(H.rulers||{})[p.n]?tr("尺子 + AI"):tr("AI 判")}</span></span></button>`}).join("")+`</div>`;
  const [fk,fl]=(S.hfilter||":").split(":");
  const keep=(kind,x)=>!S.hfilter||(fk===kind&&x.label===fl);
  const order=(o,name)=>Object.entries(o).sort((a,b)=>RANK[a[1].label]-RANK[b[1].label]||name(a[0]).localeCompare(name(b[0])));
  const clear=S.hfilter?`<button class="linkbtn" data-hf="">${tr("显示全部")}</button>`:"";
  const mods=order(H.modules,id=>by[id]?.name||id).filter(([,x])=>keep("mod",x));
  if(!S.hfilter||fk==="mod")h+=`<div class="sec">${tr("模块")}${clear}</div><div class="group hmods">`+mods.map(([id,x])=>{const g=x.fits==="no"&&by[id]?.gap&&by[id].gap!=="-"?by[id].gap:"";
    return `<button class="row hrow" data-mod="${esc(id)}"><div class="main"><div class="t">${esc(by[id]?.name||id)}</div>${cells(x)}<div class="s">${esc(g||x.reasons.map(r=>tr(r)).join(" · ")||(x.unjudged?tr(x.unjudged):tr("独立 AI 查过，没查出毛病")))}</div></div>${hpill(x)}<span class="chev">›</span></button>`}).join("")+`</div>`;
  const cls=order(H.classes,id=>C[id]?.name||id).filter(([,x])=>keep("cls",x));
  if(!S.hfilter||fk==="cls")h+=`<div class="sec">${tr("类")}${clear}</div><div class="group">`+cls.map(([id,x])=>
    `<button class="row" data-cls="${esc(id)}"><div class="main"><div class="t">${esc(C[id]?.name||id)}</div><div class="s">${[...x.reasons.map(r=>esc(tr(r))),...(x.label==="unjudged"?[tr(x.unjudged)]:[]),x.root?tr("根，{k}",{k:x.kind==="abstract"?tr("抽象"):tr("具体")}):tr("从「{p}」派生",{p:esc(C[x.parent]?.name||x.parent)}),tr("{n} 个实例",{n:x.instances})].join(" · ")}</div></div>${hpill(x)}<span class="chev">›</span></button>`).join("")+`</div>`;
  if(S.hfilter)return h;
  const list=(title,a,f)=>a.length?`<div class="sec">${title}</div><div class="group">`+a.map(x=>`<div class="row"><div class="main">${f(x)}</div></div>`).join("")+`</div>`:"";
  const HL2=H.homeless||{};const homeless=[...(HL2.unmapped||[]).map(f=>[f,tr("不归任何模块")]),...Object.entries(HL2.twice||{}).map(([f,m])=>[f,tr("同时归 {m}",{m:m.map(x=>esc(by[x]?.name||x)).join("、")})]),...(HL2.noclass||[]).map(f=>[f,tr("不归任何类")])];
  h+=list(tr("没有归属的文件"),homeless,([f,why])=>`<div class="t" style="overflow-wrap:anywhere">${esc(f)}</div><div class="s">${why}</div>`);
  h+=list(tr("互相调用的模块"),H.cycles,c=>`<div class="t">${c.modules.map(m=>esc(by[m]?.name||m)).join(" ⇄ ")}</div><div class="s" style="overflow-wrap:anywhere">${esc(c.where.join("；"))}</div>`);
  h+=list(tr("重复的代码"),H.dups,d=>`<div class="t">${tr("同样的 {n} 行代码出现在 {k} 处",{n:d.lines,k:d.at.length})}</div><div class="s" style="overflow-wrap:anywhere">${esc(d.at.join("、"))}</div>`);
  /* each version in one line: only the numbers that moved since the version before it */
  const hist=[{tag:tr("现在"),numbers:H.now},...(H.history||[])];
  const NAMES=[["extra",tr("卡外调用")],["oversize",tr("大文件")],["cycles",tr("互相调用")],["dups",tr("重复")],["roots",tr("根类")],["bad",tr("不健康的模块")]];
  const val=(x,k)=>k==="bad"?x.modules.warn+x.modules.problem:x[k];
  h+=`<div class="sec">${tr("变化")}</div><div class="group">`+hist.map((r,i)=>{const a=r.numbers,b=hist[i+1]?.numbers;
    const what=!a?tr("这个版本量不出：{e}",{e:esc((r.cannot||[]).join("；"))}):!b?NAMES.map(([k,w])=>`${w} ${val(a,k)}`).join(" · "):
      (NAMES.filter(([k])=>val(a,k)!==val(b,k)).map(([k,w])=>`${w} ${val(b,k)} → ${val(a,k)}`).join(" · ")||tr("和上一版一样"));
    return `<div class="row"><div class="main"><div class="t">${esc(r.tag)}</div><div class="s">${what}</div></div></div>`}).join("")+`</div>`;
  return h}
/* a principle's page: the line from the rules page, why it exists (principles.md), how it stands in this project */
export function openPrinciple(no){const H=S.proj.health,p=(H?.principles||[]).find(x=>x.n===no);if(!p)return;
  const by=Object.fromEntries(S.proj.modules.map(m=>[m.id,m])),C=Object.fromEntries((S.proj.classes||[]).map(c=>[c.id,c]));
  const st=pstate(p),ck=H.check;
  const who=[...(p.modules||[]).map(id=>`<button class="row" data-mod="${esc(id)}"><div class="main"><div class="t">${esc(by[id]?.name||id)}</div><div class="s">${esc(by[id]?.gap||"")}</div></div><span class="chev">›</span></button>`),
    ...(p.classes||[]).map(id=>`<button class="row" data-cls="${esc(id)}"><div class="main"><div class="t">${esc(C[id]?.name||id)}</div><div class="s">${esc(C[id]?.gap||"")}</div></div><span class="chev">›</span></button>`)];
  const meas=(H.rulers||{})[no]?H.rulers[no].map(k=>MEASURE[k](H.now)).join(tr("，")):"";
  const W=H.as_written||[],ow=d=>W.includes(d)?orig({src:"original"}):"";
  const b=`<div class="card"><div class="t"><span class="hc ${st.c}">${st.t}</span> ${ow("flow-rules")}${esc(p.name)}</div>${p.says?`<div class="s" style="color:var(--text)">${esc(p.says)}</div>`:""}<div class="s">${tr("谁来查：{w}",{w:esc(p.by)})}</div>${meas?`<div class="s">${tr("尺子量到：{m}",{m:meas})}</div>`:""}<div class="s">${p.unjudged?tr("{n} 个模块还没有独立 AI 查过，这一条对它们作不了准",{n:p.unjudged}):""}</div><div class="s">${ck?tr("最近一次检查{v} · {d}",{v:ck.verdict==="PASS"?tr("通过"):ck.verdict==="FAIL"?tr("不通过"):tr("（报告开头没写通过还是不通过）"),d:esc(ck.date)}):tr("还没有检查记录")}</div></div>
    ${who.length?`<div class="sec">${tr("这个项目里违反它的")}</div><div class="group">${who.join("")}</div>`:""}
    ${p.why?`<div class="sec">${tr("为什么")}</div><div class="doc md">${ow("flow-principles")}${md(p.why)}</div>`:`<div class="explain">${tr("这条还没有解释。")}</div>`}`;
  sheet(`${p.n}. ${p.name}`,b)}
/* why these principles at all, and the twelve to open */
export function openPrinciples(){const H=S.proj.health,E=H?.explain||{};
  const b=`${E.intro?`<div class="doc md">${(H.as_written||[]).includes("flow-principles")?orig({src:"original"}):""}${md(E.intro)}</div>`:""}<div class="sec">${tr("12 条原则")}</div><div class="group">`+(H?.principles||[]).map(p=>{const st=pstate(p);
    return `<button class="row" data-pr="${p.n}"><div class="main"><div class="t">${p.n}. ${esc(p.name)}</div></div><span class="hc ${st.c}">${st.t}</span><span class="chev">›</span></button>`}).join("")+`</div>`;
  sheet(E.title||tr("这些原则是什么、为什么这样选？"),b)}
/* the filter the map shows: everything, one open task's modules, or one module and its connections; read from the
   project each time, so a task's states are always current */
function mapFilter(kind){const P=S.proj;if(kind==="full")return S.full?mapFilter(S.full):null;
  if(kind==="overview"){const F=focusTask();return F&&F.modules?.length?{task:F}:null}
  const f=S.sfilter;if(f?.task){const t=P.tasks.find(x=>x.id===f.task&&OPEN(x)&&x.modules?.length);return t?{task:t}:null}
  if(f?.mod&&P.modules.some(m=>m.id===f.mod))return {mod:f.mod};return null}
function modsView(){
  const M=S.proj.modules;
  let h=`<div class="explain">${tr("项目由哪些模块组成。灰色大框是一组，框里每个方块是一个模块，颜色是它现在的状态；箭头从用的一方指向被用的一方。点一个模块，看它负责什么、用别的模块做什么。两指放大，看每个模块由哪些类组成。")}</div>`;
  if(!M.length)return h+`<div class="empty">${tr("还没有模块说明。到「对话」里说「整理一下模块」，AI 会读代码写出来。")}</div>`;
  const F=mapFilter("structure");const tasks=S.proj.tasks.filter(t=>OPEN(t)&&t.modules?.length);
  h+=`<div class="filters">`+`<button class="fchip${!F?" on":""}" data-sf="">${tr("全部")}</button>`+
    tasks.map(t=>`<button class="fchip${F?.task?.id===t.id?" on":""}" data-sf="task:${esc(t.id)}">${tr("任务：{t}",{t:esc(t.title)})}</button>`).join("")+
    (F?.mod?`<button class="fchip on" data-sf="">${tr("只看：{m}",{m:esc((M.find(m=>m.id===F.mod)||{}).name||F.mod)})} ✕</button>`:"")+`</div>`;
  const cnt=s=>M.filter(m=>(m.state||"ok")===s).length;
  h+=mapLegend(!!F?.task);
  if(F?.task)h+=`<div class="legend">${taskLegend(F.task)} ${tr("别的模块变淡。")}</div>`;
  else h+=`<div class="legend">${tr("共 {n} 个：有问题 {c}，过时 {d}",{n:M.length,c:cnt("broken"),d:cnt("stale")})}</div>`;
  if(S.proj.health?.now)h+=`<div class="legend">${tr("体检：")}${hsum()} <button class="linkbtn" data-sv="health">${tr("看健康页")} ›</button></div>`;
  h+=`<div style="height:8px"></div><div class="graph" data-graph="structure" data-keep id="g-structure" style="min-height:${S.gh.structure||0}px"><div class="empty">${tr("正在排版…")}</div></div><div class="sec">${tr("全部模块")}</div>`;
  const groups={};M.forEach(m=>{(groups[m.group||tr("其他")]??=[]).push(m)});
  for(const [gn,ms] of Object.entries(groups))h+=`<div class="sec" style="margin-top:14px">${esc(gn)}</div><div class="group">`+ms.map(m=>`<button class="row" data-mod="${esc(m.id)}" title="${esc(m.does)}"><div class="main"><div class="t">${orig(m)}${esc(m.name||m.id)}</div><div class="s">${esc(m.does)}</div></div>${hwarn(m.id).length?hpill(HM(m.id)):""}${pill(m.state||"ok",MSTATE)}<span class="chev">›</span></button>`).join("")+`</div>`;
  return h}
let ELK_P=null;
function loadElk(){return ELK_P??=new Promise((ok,no)=>{const sc=document.createElement("script");sc.src="/elk.js?v=0.9.3";sc.onload=()=>ok(new ELK());sc.onerror=()=>{ELK_P=null;no(new Error("elk"))};document.head.append(sc)})}
/* past this scale each module shows the classes it is made of (semantic zoom); below it, how many. Fixed in advance:
   crossing it only flips one class on the map, so nothing is drawn again while zooming */
const NEAR=.9;
/* the module map, one drawing for three places: the overview (inside the page), 「结构」 and full screen. Drawn into
   a container render() never touches (data-keep), and drawn again only when what it shows changed. */
export async function drawGraph(g){
  const kind=g.dataset.graph,P=S.proj,M=P.modules,C=P.classes||[];if(!M.length)return;
  const flt=mapFilter(kind);const T=flt?.task?Object.fromEntries(flt.task.modules.map(x=>[x.id,x.st])):null;
  const TC=flt?.task?Object.fromEntries((flt.task.classes||[]).map(x=>[x.id,x.st])):{};const F0=flt?.mod||null;
  /* outside a task's map, a module some open task is changing right now says so */
  const live={};if(!T)P.tasks.filter(OPEN).forEach(t=>(t.modules||[]).forEach(x=>{if(x.st==="在改")live[x.id]=1}));
  const narrow=g.clientWidth<640,W=narrow?120:140,H=46;
  const cname=Object.fromEntries(C.map(c=>[c.id,c.name||c.id]));
  const key=JSON.stringify([kind,narrow,F0,T,TC,live,M.map(m=>[m.id,m.name,m.group,m.state,m.uses,m.does,m.classes.map(c=>cname[c]),hwarn(m.id)])]);
  if(g._key===key)return;g._key=key;const run=g._run=(g._run||0)+1;
  let elk;try{elk=await loadElk()}catch(e){g.innerHTML=`<div class="empty">${tr("排版用的程序没载入，刷新一下再试。下面的列表照样能用。")}</div>`;g._key=null;return}
  const around=ids=>new Set([...ids,...M.filter(m=>ids.includes(m.id)).flatMap(m=>m.uses),...M.filter(m=>m.uses.some(u=>ids.includes(u))).map(m=>m.id)]);
  const keep=F0?around([F0]):null;
  const MM=keep?M.filter(m=>keep.has(m.id)):M;
  const ids=new Set(MM.map(m=>m.id));const groups={};MM.forEach(m=>{(groups[m.group||tr("其他")]??=[]).push(m)});
  const lw=(x,f=1)=>8+[...x].reduce((a,c)=>a+(c.charCodeAt(0)>255?11:6.2),0)*f;
  /* each module's class chips are placed now, rows inside the module's box, so the box is tall enough for them */
  const chips={};for(const m of MM){let x=6,y=0,row=[];const out=[];
    for(const c of m.classes){const nm=cname[c]||c;const cw=Math.min(W-12,lw(nm,.82)+4);if(x+cw>W-6&&x>6){x=6;y+=18}out.push({id:c,nm,x,y,w:cw});x+=cw+4}
    chips[m.id]={list:out,h:out.length?y+18+8:0}}
  const graph={id:"root",layoutOptions:{"elk.algorithm":"layered","elk.direction":"DOWN","elk.hierarchyHandling":"INCLUDE_CHILDREN",
      "elk.edgeRouting":"ORTHOGONAL",
      "elk.layered.spacing.nodeNodeBetweenLayers":"34","elk.spacing.nodeNode":"14","elk.spacing.edgeNode":"10","elk.spacing.edgeEdge":"8",
      "elk.spacing.edgeLabel":"3","elk.layered.spacing.edgeNodeBetweenLayers":"12","elk.spacing.componentComponent":"20"},
    children:Object.entries(groups).map(([gn,ms],i)=>({id:"g"+i,name:gn,layoutOptions:{"elk.padding":"[top=30,left=10,bottom=10,right=10]"},
      children:ms.map(m=>({id:m.id,width:W,height:H+chips[m.id].h}))})),
    edges:MM.flatMap(m=>m.uses.filter(u=>ids.has(u)&&u!==m.id&&(!F0||m.id===F0||u===F0)).map(u=>({id:m.id+"→"+u,sources:[m.id],targets:[u]})))};
  let r;try{r=await elk.layout(graph)}catch(e){g.innerHTML=`<div class="empty">${tr("模块图排不出来：")}${esc(e.message||e)}</div>`;return}
  if(run!==g._run||!document.body.contains(g))return;
  const by=Object.fromEntries(M.map(m=>[m.id,m]));const F=F0;const near=new Set();
  if(F){near.add(F);M.forEach(m=>{if(m.id===F)m.uses.forEach(u=>near.add(u));if(m.uses.includes(F))near.add(m.id)})}
  const w=Math.ceil(r.width)+4,h=Math.ceil(r.height)+4;
  let sv=`<svg viewBox="-2 -2 ${w} ${h}" width="${w}" height="${h}" role="img" aria-label="${tr("模块图")}"><defs><marker id="arr-${kind}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0,0L10,5L0,10z" fill="var(--gray)"/></marker><marker id="arrh-${kind}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0,0L10,5L0,10z" fill="var(--blue)"/></marker></defs>`;
  for(const gr of r.children)sv+=`<g class="grp"><rect x="${gr.x}" y="${gr.y}" width="${gr.width}" height="${gr.height}" rx="12"/><text x="${gr.x+12}" y="${gr.y+20}">${esc(gr.name)}</text></g>`;
  const home={};r.children.forEach(gr=>gr.children.forEach(c=>home[c.id]=gr));
  for(const e of r.edges||[]){const [a,b]=e.id.split("→");const hi=F&&(a===F||b===F);const dim=F&&!hi||T&&!(T[a]||T[b]);
    /* ELK gives an edge's points relative to the smallest box holding both ends: its group when both ends share one */
    const box=home[a]===home[b]?home[a]:{x:0,y:0};
    for(const sc of e.sections||[]){const pts=[sc.startPoint,...(sc.bendPoints||[]),sc.endPoint];
      sv+=`<path class="edge${hi?" hi":""}${dim?" dim":""}" marker-end="url(#${hi?"arrh":"arr"}-${kind})" d="M${pts.map(p=>(box.x+p.x)+","+(box.y+p.y)).join(" L")}"/>`}}
  const ST={"在改":"changing","改完":"done","还没动":"todo","有问题":"broken","新建":"new","读不到":"unread"};
  for(const gr of r.children)for(const c of gr.children){const n={...c,x:gr.x+c.x,y:gr.y+c.y};const m=by[n.id];const ts=T?T[n.id]:null;
    /* the whole box is filled with its state and says it in words: a task's map shows how far this task got with
       each of its modules (counted from git); elsewhere a module some task is changing, a broken or a stale card */
    const st=m.state==="broken"?"broken":T?(ts?ST[ts]||"todo":"base"):live[n.id]?"changing":m.state==="stale"?"stale":"base";
    const hw=hwarn(n.id).join("、");
    const label=[st==="base"?"":st==="stale"?(MSTATE.stale||[tr("过时")])[0]:tr({changing:"在改",done:"改完",todo:"还没动",broken:"有问题",unread:"读不到"}[st]),hw].filter(Boolean).join(" · ");
    const nm=m.name||m.id;const max=narrow?8:10;const short=[...nm].length>max?[...nm].slice(0,max-1).join("")+"…":nm;
    const ch=chips[n.id];const y0=n.y+H-4;
    let cs="";if(ch.list.length){cs=`<text class="csum" x="${n.x+n.width/2}" y="${y0+ch.h/2+2}" text-anchor="middle">${tr("{n} 个类",{n:ch.list.length})}</text><g class="cls">`+
      ch.list.map(k=>{const s=TC[k.id];return `<g class="kc${s?" c-"+(ST[s]||"todo"):""}" data-cls="${esc(k.id)}"><rect x="${n.x+k.x}" y="${y0+k.y}" width="${k.w}" height="15" rx="7.5"/><text x="${n.x+k.x+k.w/2}" y="${y0+k.y+11}" text-anchor="middle">${esc(k.nm)}</text></g>`}).join("")+`</g>`}
    sv+=`<g class="node ${st}${hw?" warn":""}${F&&!near.has(n.id)||T&&!ts&&m.state!=="broken"?" dim":""}" data-mod="${esc(n.id)}" tabindex="0"><title>${esc(nm+"："+(m.does||""))}</title><rect class="box" x="${n.x}" y="${n.y}" width="${n.width}" height="${n.height}" rx="9"/><text class="nm" x="${n.x+n.width/2}" y="${n.y+20}" text-anchor="middle">${esc(short)}</text>${label?`<text class="st" x="${n.x+n.width/2}" y="${n.y+36}" text-anchor="middle">${esc(label)}</text>`:""}${cs}</g>`}
  sv+="</svg>";
  const full=kind==="full",coop=kind==="overview";
  g.innerHTML=`<div class="zoom"><button data-z="out" aria-label="${tr("缩小")}">－</button><button data-z="fit">${tr("适合屏幕")}</button><button data-z="in" aria-label="${tr("放大")}">＋</button>${full?"":`<button data-z="full">${tr("全屏")}</button>`}</div><div class="pzview${coop?" coop":""}"><div class="pzin">`+sv+"</div></div>";
  const view=g.querySelector(".pzview"),inner=g.querySelector(".pzin"),vw=view.clientWidth;
  if(full)view.style.height=Math.max(200,g.clientHeight-44)+"px";
  else view.style.height=Math.round(Math.min(window.innerHeight*(coop?.6:.72),Math.max(200,h*Math.min(1,(vw-8)/w)+16)))+"px";
  const vh=view.clientHeight,fit=Math.min(1,(vw-8)/w,full?(vh-8)/h:9);S.gh[kind]=g.offsetHeight;
  const fitT=()=>({x:(vw-w*fit)/2,y:Math.max(4,(vh-h*fit)/2*(full?1:0)+4),k:fit});
  const pkey=S.pid+"/"+kind+"/"+JSON.stringify([F0,flt?.task?.id||""]);
  const nearNow=t=>view.classList.toggle("near",t.k>=NEAR);
  const gz=gestures(view,inner,{t:S.pz?.[pkey]||fitT(),coop,min:Math.min(.15,fit),max:3,onT:nearNow,onEnd:t=>{(S.pz??={})[pkey]=t}});
  g.querySelectorAll("[data-z]").forEach(b=>b.onclick=()=>{const z=b.dataset.z;if(z==="full")return openFull(kind);
    if(z==="fit"){delete (S.pz||{})[pkey];return gz.set(fitT())}const t=gz.get();gz.zoomAt(vw/2,vh/2,t.k*(z==="in"?1.4:1/1.4));(S.pz??={})[pkey]=gz.get()})
}
/* what the colours of the map mean, drawn the same way as the map draws them, in words too */
export function mapLegend(task){const it=(c,t)=>`<span><i class="${c}"></i>${t}</span>`;
  return `<div class="mleg">`+(task?it("changing",tr("在改"))+it("done",tr("改完"))+it("todo",tr("还没动"))+it("broken",tr("有问题"))+it("dim",tr("这件任务不碰"))+it("warn",tr("体检：注意 / 有问题")):
    it("changing",tr("有任务在改"))+it("broken",tr("有问题"))+it("stale",tr("过时"))+it("",tr("其他"))+it("warn",tr("体检：注意 / 有问题"))) +`</div>`}
/* full screen: only the map, over everything; 「完成」 or going back closes it. A module or class opens its page above. */
function openFull(from){if(SH.stack.length||$("#g-full"))return;S.full=from;const d=document.createElement("div");d.className="gfull";
  d.innerHTML=`<div class="nav"><div class="side"></div><h1><span class="ttl" style="opacity:1">${tr("模块图")}</span></h1><div class="side r"><button class="navbtn" data-act="closefull" style="font-weight:600">${tr("完成")}</button></div></div><div class="graph" data-graph="full" id="g-full"></div>`;
  document.body.append(d);history.pushState({sd:0,full:1,n:history.state?.n||0},"");requestAnimationFrame(()=>{d.classList.add("show");drawGraph(d.querySelector(".graph"))})}
export function dropFull(){const d=$(".gfull");S.full=null;if(FULL.done){FULL.done();FULL.done=null}if(!d)return;d.classList.remove("show");setTimeout(()=>d.remove(),250)}
/* full screen is a layer over the tab page, like a sheet: going anywhere else first closes it, through its history entry */
const FULL={done:null};
export function closeFull(){if(!S.full)return Promise.resolve();if(FULL.done)return FULL.wait;
  FULL.wait=new Promise(res=>FULL.done=res);history.back();
  setTimeout(()=>{if(S.full)dropFull()},600);  /* waits for history.back's popstate, as closeSheet does: none in 600 ms means the entry was not the page's (reloaded in full screen) */
  return FULL.wait}
export function linkText(l,C){const m=l.match(/^([\w-]+)\s*[（(](.*)[)）]\s*$/);const id=m?m[1]:l.trim();const o=C.find(x=>x.id===id);const how=m?m[2].split(/[：:]/)[0]:"";return (how?how+"：":"")+(o?.name||id)}
/* how far a task got with each module and class it means to change (counted by the board from git, not written by
   hand), as rows that open the module or class */
/* how far a task got, in one sentence; a history that could not be read is said, with the reason, never shown as "not begun" */
export const taskLegend=t=>{const c=k=>t.modules.filter(x=>x.st===k).length;
  return t.unread?`<b style="color:var(--red)">${tr("读不到这个项目的版本历史，所以不知道每个模块改到哪了：{w}",{w:esc(t.unread)})}</b>`:
    tr("这件任务要动 {n} 个模块：在改 {a}，改完 {b}，还没动 {c}，有问题 {d}。",{n:t.modules.length,a:c("在改"),b:c("改完"),c:c("还没动"),d:c("有问题")})};
const WST={"在改":"p-blue","改完":"p-green","还没动":"p-gray","有问题":"p-red","新建":"p-orange","读不到":"p-gray"};
const wpill=st=>`<span class="pill ${WST[st]||"p-gray"}">${tr(st)}</span>`;
function workRows(list,kind){const P=S.proj,src=kind==="mod"?P.modules:P.classes||[];
  return `<div class="group">`+list.map(x=>{const o=src.find(y=>y.id===x.id);return `<button class="row" data-${kind}="${esc(x.id)}"><div class="main"><div class="t">${esc(o?.name||x.id)}</div>${o?`<div class="s">${esc(kind==="mod"?o.does:o.is)}</div>`:""}</div>${wpill(x.st)}<span class="chev">›</span></button>`}).join("")+`</div>`}
export function workList(t,only){let h="";
  if(!only&&(t.modules||[]).length)h+=`<div class="sec">${tr("要动的模块")}</div>`+workRows(t.modules,"mod");
  if((t.classes||[]).length)h+=`<div class="sec">${tr("要动的类")}</div>`+workRows(t.classes,"cls");
  return h}
function classesView(){
  const C=S.proj.classes;
  let h=`<div class="explain">${tr("项目里最基本的几种「东西」（母类），以及从它们派生出来的东西：点 ▸ 展开它的子类，左边的竖线连着同一个母类。派生的东西保留母类的全部规矩，只能再加，不能删。「抽象」的类只是一份定义，自己不装东西，下面至少派生一个具体的；「具体」的类下面是项目里真有的东西。蓝色的 ↔ 是另一种关系：不是「是一种」，而是「由谁来当」「用到谁」。绿色：都守规矩；橙色：有东西还没守规矩，点开看差在哪（改要你批）。")}</div>`;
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
    return `<div class="row crow" style="${TC&&!TC[c.id]?"opacity:.35;":""}${hc?.reasons.length?`box-shadow:inset 3px 0 var(--${hc.label==="problem"?"red":"orange"})`:""}">${k.length?`<button class="cft" data-cf="${esc(c.id)}" aria-expanded="${o}" aria-label="${o?tr("收起"):tr("展开")}">${o?"▾":"▸"}</button>`:`<span class="cft"></span>`}<button class="cmain" data-cls="${esc(c.id)}" title="${esc(c.is)}"><div class="main"><div class="t" style="${lv?"":"font-weight:600"}">${orig(c)}${esc(c.name||c.id)}</div><div class="s">${esc(c.is)}</div>${hc?.reasons.length?`<div class="s" style="color:var(--orange)">${hc.reasons.map(r=>esc(tr(r))).join("、")}</div>`:""}${(c.links||[]).map(l=>`<div class="s" style="color:var(--blue)">↔ ${esc(linkText(l,C))}</div>`).join("")}${k.length?`<div class="s">${tr("{n} 个子类",{n:k.length})}</div>`:""}</div><span class="pill ${c.kind==="abstract"?"p-blue":"p-gray"}">${c.kind==="abstract"?tr("抽象"):tr("具体")}</span>${hc?hpill(hc):c.fits!=="yes"?`<span class="pill p-orange">${c.fits?tr("不符合"):tr("没写符不符合")}</span>`:`<span class="pill p-green">${tr("符合")}</span>`}${TC&&TC[c.id]?wpill(TC[c.id]):""}<span class="chev">›</span></button></div>`+(k.length&&o?`<div class="csub">${tree(c.id,lv+1)}</div>`:"")}).join("");
  const parents=C.filter(c=>kids[c.id]).map(c=>c.id),all=parents.every(x=>open.has(x));
  const roots=(kids["-"]||[]).length,bad=C.filter(c=>c.fits!=="yes").length;
  /* the same task filter as the module map: the task's classes say how far it got, the others fade */
  h+=tasks.length?`<div class="filters"><button class="fchip${!f?" on":""}" data-sf="">${tr("全部")}</button>`+tasks.map(t=>`<button class="fchip${f?.id===t.id?" on":""}" data-sf="task:${esc(t.id)}">${tr("任务：{t}",{t:esc(t.title)})}</button>`).join("")+`</div>`:"";
  const tr2=tree("-",0);
  return h+`<div class="legend">${TC?tr("这件任务要动 {n} 个类：{s}。别的类变淡。",{n:f.classes.length,s:Object.entries(f.classes.reduce((a,x)=>(a[x.st]=(a[x.st]||0)+1,a),{})).map(([k,v])=>tr(k)+" "+v).join("，")}):tr("母类 {a} 个，派生 {b} 个，不符合 {c} 个",{a:roots,b:C.length-roots,c:bad})+(S.proj.health?.now?` <button class="linkbtn" data-sv="health">${tr("看健康页")} ›</button>`:"")}</div>${parents.length?`<div class="legend"><button class="linkbtn" data-cfall="${all?"":"1"}">${all?tr("全部收起"):tr("全部展开")}</button></div>`:""}<div style="height:8px"></div><div class="group tree">${tr2}</div>`}
export async function openPaid(vendor,back){
  /* the vendors and their names come from the vendor table (ais.PRESETS), the one place a vendor is described; the
     home data carries it, not yet loaded when the board was opened straight on a project */
  if(!S.home)await loadHome();
  const P=S.home?.presets||{};const V=k=>said((P[k]||{}).name)||k;
  if(!vendor){sheet(tr("加一个 API 密钥"),`<div class="explain" style="margin-top:0">${tr("选是哪一家的接口。选好只要贴密钥、写每天上限；用哪个模型到项目设置里从它列出的里面选。")}</div><div class="group">`+Object.keys(P).filter(k=>!P[k].plan).map(k=>`<button class="row" data-v="${k}"><div class="main"><div class="t">${esc(V(k))}</div></div><span class="chev">›</span></button>`).join("")+`</div>`,sh=>sh.querySelectorAll("[data-v]").forEach(b=>b.onclick=()=>openPaid(b.dataset.v,back)));return}
  const pre=P[vendor]||{};const other=vendor==="other";
  const f=(id,label,val,ph,type)=>`<div class="sec">${label}</div><div class="group"><div class="row"><input class="field" id="${id}" type="${type||"text"}" value="${esc(val||"")}" placeholder="${esc(ph||"")}" autocomplete="off"></div></div>`;
  sheet(V(vendor),(other?f("pname",tr("名字"),"",tr("例如 Kimi")):"")+
    (other?f("purl",tr("地址"),"","https://…"):"")+
    (other?`<div class="sec">${tr("它和哪家的格式一样")}</div><div class="group">${["anthropic","openai"].map(x=>`<label class="row"><input type="radio" name="pfmt" value="${x}" ${x==="openai"?"checked":""}><div class="main"><div class="t">${x==="anthropic"?tr("和 Anthropic 一样（由 Claude Code 来跑）"):tr("和 OpenAI 一样（由 Codex 来跑）")}</div></div></label>`).join("")}</div>`:"")+
    f("pkey",tr("密钥"),"","sk-…","password")+(other?f("pmodel",tr("模型（不填就用默认）"),"",""):"")+f("pcap",tr("每天最多用多少字（token）"),"",tr("不填：新加的每天 1000000；已经有的照原样"),"number")+
    `<div class="explain">${tr("密钥只存在这台电脑上一个只有你这个电脑用户能读的文件里，页面上只显示最后四位，不发到别处；看板开的 AI 不会自动拿到它，但 AI 也是用你这个用户在跑，它若故意去读这个文件是挡不住的。到了每天上限就不再开始新的一轮，第二天恢复；正在做的那一轮会做完，所以可能超过上限，超多少要看那一轮做了多少。花了多少钱以这家网站上的账单为准。")}</div><button class="btn" id="psave">${tr("保存")}</button>`,sh=>{
    $("#psave",sh).onclick=async()=>{const v=x=>($("#"+x,sh)||{}).value||"";const fmt=other?(sh.querySelector("[name=pfmt]:checked")||{}).value:"";
      try{await api("/api/apikey",{vendor,name:other?v("pname"):"",url:v("purl"),format:fmt,key:v("pkey"),model:v("pmodel"),...(v("pcap").trim()?{daily_tokens:v("pcap")}:{})});await loadHome();if(back)await back();else closeSheet();toast(tr("已保存。在项目设置里就能选它。"))}catch(e){toast(e.message)}}})}
/* the documents page: five drawers of the one list (files.js), each says in one line what it holds; every file opens in
   the one viewer */
const drawers=()=>{const D=(S.proj.docs||[]).filter(d=>!d.of),of=g=>D.filter(d=>d.group===g);  /* a picture a document carries is seen inside it, not on its own */
  return [{id:"history",name:tr("项目版本"),why:tr("整个项目每一版改了什么。"),items:of("history")},
    {id:"output",name:tr("输出文件"),why:tr("AI 为你做的图、文档、报告。左滑（电脑上鼠标移上去）可以删，删了能找回。"),items:outputs(),row:outRow},
    {id:"agreed",name:tr("约定"),why:tr("AI 每次干活前都会读。要改，跟 AI 说一声。"),items:of("agreed")},
    {id:"outward",name:tr("对外文档"),why:tr("给别人看的说明、计划、手册。一份文档用到的图片在它里面。"),items:of("outward"),empty:tr("还没有。放在项目的 docs 文件夹里的文档会出现在这里。")},
    {id:"rest",name:tr("项目里的其他文档"),why:tr("项目里别的文档、表格、幻灯片，按所在的文件夹分。"),items:others(),folders:true}]};
export function docsView(){if(!(S.proj.docs||[]).length)return `<div class="empty">${tr("还没有。项目接入 flow 后会出现在这里。")}</div>`;
  loadOthers();return listPage("docs",drawers)}
