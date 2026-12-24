/* the health page: how the modules stand, what to do now, the principles */
import {esc, S} from "./core.js";
import {orig, STATE, tr} from "./words.js";
import {md} from "./md.js";
import {sheet} from "./sheet.js";
import {OPEN} from "./nav.js";

/* the words and colours of the ruler's four labels, and of a module's six cells */
const HL=()=>({ok:[tr("看过"),"p-gray"],unjudged:[tr("还没查"),"p-gray"],warn:[tr("注意"),"p-orange"],problem:[tr("有问题"),"p-red"]});
const CELLS=()=>[["one_job",tr("一件事")],["coupling",tr("牵连")],["dups",tr("重复")],["size",tr("大小")],["card",tr("卡对上")],["other",tr("其他")]];
/* the ruler's label for a module or a class (health.py, his decision 37): looked at (never "healthy": an AI cannot promise that) / look at it / a problem, always
   with its reasons in words, never colour alone */
export const HM=id=>S.proj?.health?.modules?.[id],HC=id=>S.proj?.health?.classes?.[id];
export function hpill(h){return h?`<span class="pill ${HL()[h.label][1]}">${h.label==="ok"&&h.judged?.listed!=null?tr("看过，列出 {n} 条",{n:h.judged.listed}):HL()[h.label][0]}</span>`:""}
/* how a class stands, one answer everywhere: the ruler's label, or what its card says while the project was not measured yet */
export const clsPill=c=>HC(c.id)?hpill(HC(c.id)):c.fits==="yes"?`<span class="pill p-gray">${tr("符合")}</span>`:`<span class="pill p-orange">${c.fits?tr("不符合"):tr("没写符不符合")}</span>`;
export const clsBad=c=>HC(c.id)?["warn","problem"].includes(HC(c.id).label):c.fits!=="yes";
export function hwarn(id){const h=HM(id);return h&&h.label!=="ok"&&h.label!=="unjudged"?h.reasons.map(r=>tr(r)):[]}
/* a module's six cells on the health page and in its details: one job, coupling, repeats, size, card, other principles */
const CELLC={ok:"hc-ok",warn:"hc-warn",problem:"hc-bad",seen:"hc-none",unknown:"hc-none"};
export function cells(x){return `<span class="hcells">`+CELLS().map(([k,w])=>`<span class="hc ${CELLC[x.checks?.[k]||"unknown"]}">${w}</span>`).join("")+`</span>`}
/* who looked at a module or class and what was said, with the way to the report */
export function lookedAt(h){const J=h.judged,fit=(h.fits==="no"?tr("AI 判：有重毛病"):!h.unjudged?tr("没参与的 AI 看过，没说有重毛病；这不等于没有，它列的都在报告里"):tr(h.unjudged)+tr("：做它的 AI 自己说的不算数，要没参与开发的 AI 查过才算"))+(J?tr("（{w} 在 {d} 查过{o}）",{w:esc(J.by),d:esc(J.day),o:J.holds?"":tr("，后来又改过")}):"");
  return `<div>${fit}</div>`+(J&&J.report?`<button class="btn plain" data-file="${esc(J.report)}">${tr("看检查报告原文")}</button>`:"")}
export function healthKv(id){const h=HM(id);if(!h)return "—";const by=Object.fromEntries((S.proj.modules||[]).map(x=>[x.id,x]));const H=S.proj.health;
  const sub=t=>`<div style="font-size:13px;color:var(--sub);overflow-wrap:anywhere">${t}</div>`;const nm=k=>esc(by[k]?.name||k);
  const m=by[id]||{};
  /* each cell names its principle (from the health data) and who checks it as the rules table says: no copy here */
  const P=Object.fromEntries((H.principles||[]).map(p=>[p.n,p]));
  const who=CELLS().map(([k,w])=>{const n=(H.cells||{})[k];return n?(P[n]?.by?tr("{c}：原则 {n}，{b}",{c:w,n,b:esc(P[n].by.replace(/`/g,""))}):tr("{c}：原则 {n}",{c:w,n})):tr("{c}：别的原则，各条谁来查见原则页",{c:w})}).join("；");
  return `<div>${hpill(h)} ${h.reasons.map(r=>esc(tr(r))).join("、")}</div><div style="margin:4px 0">${cells(h)}</div>`+sub(who)+lookedAt(h)+(h.fits==="no"&&m.gap&&m.gap!=="-"?sub(esc(m.gap)):"")+`<div>${tr("用到 {n} 个模块",{n:h.uses})}</div><div>${tr("代码 {n} 行，{f} 个文件",{n:h.lines,f:h.files})}</div>`+
    h.oversize.map(o=>`<div>${tr("{f}：{n} 行、{k} 字，超过 {m} 行或 {l} 字",{f:esc(o.file),n:o.lines,k:o.letters,m:H.limits.lines,l:H.limits.letters})}</div>`).join("")+
    (h.ghosts||[]).map(g=>`<div>${tr("卡上写了「{m}」，没有这个模块",{m:esc(g)})}</div>`).join("")+(h.misclassed||[]).map(w=>`<div>${tr("卡上的类和文件对不上")}</div>`+sub(esc(w))).join("")+
    (h.matches===null?`<div>${tr("没法全量")}</div>`+sub(tr("这些文件的调用读不出来（看不懂的语言，或读坏了）：{f}",{f:esc(h.unread.join("、"))})):
     h.matches?`<div>${tr("卡和代码对得上")}</div>`:`<div>${tr("卡和代码对不上")}</div>`+
      Object.entries(h.extra).map(([k,w])=>`<div>${tr("卡上没写，代码却用到「{m}」",{m:nm(k)})}</div>`+sub(esc(w.join("、")))).join(""))+
    H.cycles.filter(c=>c.modules.includes(id)).map(c=>`<div>${tr("和「{m}」互相调用",{m:c.modules.filter(x=>x!==id).map(nm).join("、")})}</div>`+sub(esc(c.where.join("；")))).join("")+
    H.dups.filter(d=>d.modules.includes(id)).map(d=>`<div>${tr("同样的 {n} 行代码出现在 {k} 处",{n:d.lines,k:d.at.length})}</div>`+sub(esc(d.at.join("、")))).join("")}
const all=o=>o.ok+o.unjudged+o.warn+o.problem,counts=o=>[[o.problem,tr("有问题")],[o.warn,tr("注意")],[o.unjudged,tr("还没查")],[o.ok,tr("看过")]].filter(([n])=>n).map(([n,w])=>w+" "+n).join(tr("、"));
/* one sentence on the whole project's health, the same on the overview, the map and the health page */
export function hsum(){const H=S.proj.health;if(!H?.now)return "";const n=H.now,f=counts;
  const home=n.unmapped+n.twice+n.noclass;
  return tr("模块 {n} 个：{m}；类 {k} 个：{c}",{n:all(n.modules),m:f(n.modules),k:all(n.classes),c:f(n.classes)})+(home?tr("；没有归属的文件 {n} 个",{n:home}):"")+(H.measuring?tr("（正在量）"):"")}
/* the health page, three layers: one verdict and what to do now; the principles as tiles, each opening why it exists;
   every module with its cells (one job, coupling, repeats, size, card, other principles). All of it is what health.py measured and
   what the AI wrote on the cards; this page only shows it. */
const RANK={problem:0,warn:1,unjudged:2,ok:3};
/* the numbers the ruler keeps: [its name in the list of versions, one sentence of it now]. Which principle each measures comes
   with the data (health.py RULERS); one the page has no words for yet is shown by its own name, never an error */
const NUMBERS={extra:[()=>tr("卡外调用"),n=>tr("卡上没写的调用 {a}",{a:n.extra})],oversize:[()=>tr("大文件"),n=>tr("太大的文件 {a} 个（超过 {m} 行或 {l} 字）",{a:n.oversize,m:S.proj.health.limits.lines,l:S.proj.health.limits.letters})],
  cycles:[()=>tr("互相调用"),n=>tr("互相调用 {b} 组",{b:n.cycles})],dups:[()=>tr("重复"),n=>tr("出现 3 处以上的代码 {a} 段",{a:n.dups})],roots:[()=>tr("根类"),n=>tr("根类 {a} 个",{a:n.roots})],
  unmapped:[()=>tr("不归任何模块")],twice:[()=>tr("归了两个模块")],noclass:[()=>tr("不归任何类")],unread:[()=>tr("读不出的文件")]};
const measured=(k,n)=>NUMBERS[k]?.[1]?NUMBERS[k][1](n):`${k} ${n[k]}`;
/* how a principle stands in this project: who breaks it (the cards), what the ruler found, else how many modules nobody independent has looked at */
function pstate(p){const n=(p.modules||[]).length+(p.classes||[]).length+p.found;
  return n?{c:"hc-bad",t:tr("{n} 处",{n})}:p.unjudged?{c:"hc-none",t:tr("{n} 个没查",{n:p.unjudged})}:{c:"hc-none",t:tr("没说有重的")}}
/* the open tasks a module's gap waits for (it names their ids, as whole words): what to do now */
function waiting(ids){const T=S.proj.tasks.filter(t=>OPEN(t)),by=Object.fromEntries((S.proj.modules||[]).map(m=>[m.id,m]));
  const names=(gap,id)=>new RegExp(`(^|[^\\w-])${id.replace(/[.*+?^${}()|[\]\\]/g,"\\$&")}([^\\w-]|$)`).test(gap||"");
  return T.filter(t=>ids.some(id=>names(by[id]?.gap,t.id)))}
function bar(o,kind){const seg=(k,c)=>o[k]?`<button class="hseg ${c}${S.hfilter===kind+":"+k?" on":""}" style="flex:${o[k]}" data-hf="${kind}:${k}" aria-label="${o[k]}"></button>`:"";
  return `<div class="hbar">${seg("problem","hc-bad")}${seg("warn","hc-warn")}${seg("unjudged","hc-none")}${seg("ok","hc-none")}</div>`}
/* the ruler was changed on this computer: nothing below can be believed until flow is put in again (module update) */
function changedRuler(H){return (H?.tampered||[]).length?`<div class="needs"><b>${tr("检查程序被改过，下面的结果不能信")}</b><div class="s" style="overflow-wrap:anywhere">${tr("这台电脑上的它和发布的不一样：{f}。按「换回原样」会把 flow 重装一遍，看板断开一会儿再回来；你的项目和对话不动。",{f:esc(H.tampered.join("、"))})}</div><button class="btn" data-act="rulerback">${tr("换回原样")}</button></div>`:""}
/* since the last version: faults no longer there and how they went (health_watch.gone), and changes that name no task */
const HOW={code:()=>tr("改了代码"),card:()=>tr("只改了说明，代码没动"),judged:()=>tr("改了代码，独立 AI 查过"),claimed:()=>tr("改了代码，还没独立查过"),left:()=>tr("这一块已经没有了")};
function since(H,names){const rows=(a,f)=>`<div class="group">`+a.map(f).join("")+`</div>`,row=(t,s)=>`<div class="row"><div class="main"><div class="t" style="overflow-wrap:anywhere">${t}</div><div class="s">${s}</div></div></div>`;
  const U=H.unplanned||{},g=[...(H.gone||[])].sort((a,b)=>(a.how!=="card")-(b.how!=="card"));
  return (H.untold?`<div class="sec">${tr("上一版以来变了什么")}</div><div class="explain" style="margin-top:0;overflow-wrap:anywhere">${tr("没量成，所以不知道有没有毛病悄悄消失、有没有没经过方案的改动：{e}",{e:esc(H.untold)})}</div>`:"")+(g.length?`<div class="sec">${tr("{v} 以来消失的毛病",{v:esc(H.since)})}</div><div class="explain" style="margin-top:0">${tr("「只改了说明」不一定错，但值得问一句为什么。")}</div>`+rows(g,x=>row(`${esc(names[x.kind][x.id]?.name||x.id)}：${esc(tr(x.reason))}`,x.how==="card"?`<b>${HOW.card()}</b>`:HOW[x.how]())):"")+
    (U.count?`<div class="sec">${tr("{v} 以来没写属于哪件任务的改动：{n} 次",{v:esc(H.since),n:U.count})}</div><div class="explain" style="margin-top:0">${tr("可能没经过方案。不认得的，问 AI「这次改动是什么，为什么没出方案」。")}</div>`+rows(U.newest.slice(0,5),c=>row(esc(c.what),esc(c.date+" · "+c.id))):"")}
export function healthView(){const P=S.proj,H=P.health;
  let h=changedRuler(H)+`<button class="linkbtn hintro" data-act="hintro">${tr("这些原则是什么、为什么这样选？")}</button>`;
  if(!H?.now)return h+`<div class="empty">${H?.cannot?tr("体检没量成：{e}",{e:esc(H.cannot.join("；"))}):H?.measuring?tr("正在量，几秒后出来。"):tr("还没量出来。项目要有模块卡（flow/map），并且是 git 管着的。")}</div>`;
  const n=H.now,by=Object.fromEntries(P.modules.map(m=>[m.id,m])),C=Object.fromEntries((P.classes||[]).map(c=>[c.id,c]));
  const warn=n.modules.warn+n.classes.warn,unseen=n.modules.unjudged,lost=n.unmapped;  /* a file of no module is measured by nobody */
  /* every problem has someone who settles it (health.who): the AI repairs it, or a card says what waits for his decision */
  const faults=[...Object.entries(H.modules).map(([id,x])=>({id,x,c:by[id],k:"mod"})),...Object.entries(H.classes).map(([id,x])=>({id,x,c:C[id],k:"cls"}))];
  const his=faults.filter(f=>f.x.who==="owner"),ais=faults.filter(f=>f.x.who==="ai");
  const head=his.length||ais.length?[ais.length?tr("AI 来修 {n} 处",{n:ais.length}):"",his.length?tr("等你定 {n} 处",{n:his.length}):""].filter(Boolean).join(tr("，")):warn+lost?tr("{n} 处要留意",{n:warn+lost}):unseen?tr("没发现毛病，{n} 个模块还没查",{n:unseen}):tr("都看过了，没有要修的");
  const tone=his.length||ais.length?"hc-bad":warn+lost?"hc-warn":"";
  /* the button says what the task is waiting for, as its state is: only a plan not yet approved waits for him */
  const todo=waiting(ais.filter(f=>f.k==="mod").map(f=>f.id)).map(t=>`<button class="hdo" data-task="${esc(t.id)}">${t.state==="awaiting-approval"?tr("等你批方案：{t}",{t:esc(t.title)}):tr("要等这件做完：{t}（{s}）",{t:esc(t.title),s:(STATE[t.state]||[t.state])[0]})} ›</button>`).join("");
  const faultRows=(title,why,a,says)=>a.length?`<div class="sec">${title}</div><div class="explain" style="margin-top:0">${why}</div><div class="group">`+a.map(f=>`<button class="row" data-${f.k}="${esc(f.id)}"><div class="main"><div class="t">${esc(f.c?.name||f.id)}</div><div class="hwhy">${esc(says(f))}</div></div><span class="chev">›</span></button>`).join("")+`</div>`:"";
  h+=`<div class="card hverdict"><div class="hv-t ${tone}">${head}</div>${todo?`<div class="hv-do">${todo}</div>`:""}
    <div class="hv-l">${tr("模块 {n} 个",{n:all(n.modules)})}<span>${counts(n.modules)}</span></div>${bar(n.modules,"mod")}
    <div class="hv-l">${tr("类 {n} 个",{n:all(n.classes)})}<span>${counts(n.classes)}</span></div>${bar(n.classes,"cls")}
    ${H.measuring?`<div class="s" style="margin-top:8px">${tr("正在量（刚有改动，或旧版本的数字还没量完），几秒后自动更新；类是不是新加的根，量完才知道。")}</div>`:""}</div>`;
  if(!S.hfilter)h+=faultRows(tr("等你定"),tr("这几处要你先拿主意，AI 才能修。在对话里说一声就行。"),his,f=>f.c?.waits||f.x.waits)+
    faultRows(tr("AI 来修"),tr("任务动到的，交回前修好；别处的先列着，以后改到那块时一起修。想现在就修，说一声。"),ais,f=>f.c?.gap&&f.c.gap!=="-"?f.c.gap:f.x.reasons.map(x=>tr(x)).join("、"));
  if(!S.hfilter)h+=since(H,{modules:by,classes:C});
  if(!S.hfilter&&(H.principles||[]).length)h+=`<div class="sec">${tr("{n} 条原则 · 点开看为什么",{n:H.principles.length})}</div><div class="pgrid">`+H.principles.map(p=>{const st=pstate(p);
    return `<button class="ptile" data-pr="${p.n}"><span class="pn">${p.n}</span><span class="pname">${esc(p.name)}</span><span class="pfoot"><span class="hc ${st.c}">${st.t}</span><span class="pby">${(H.rulers||{})[p.n]?tr("尺子 + AI"):tr("AI 判")}</span></span></button>`}).join("")+`</div>`;
  const [fk,fl]=(S.hfilter||":").split(":");
  const keep=(kind,x)=>!S.hfilter||(fk===kind&&x.label===fl);
  const order=(o,name)=>Object.entries(o).sort((a,b)=>RANK[a[1].label]-RANK[b[1].label]||name(a[0]).localeCompare(name(b[0])));
  const clear=S.hfilter?`<button class="linkbtn" data-hf="">${tr("显示全部")}</button>`:"";
  const mods=order(H.modules,id=>by[id]?.name||id).filter(([,x])=>keep("mod",x));
  if(!S.hfilter||fk==="mod")h+=`<div class="sec">${tr("模块")}${clear}</div><div class="group hmods">`+mods.map(([id,x])=>{const g=x.fits==="no"&&by[id]?.gap&&by[id].gap!=="-"?by[id].gap:"";
    return `<button class="row hrow" data-mod="${esc(id)}"><div class="main"><div class="t">${esc(by[id]?.name||id)}</div>${cells(x)}<div class="s">${esc(g||x.reasons.map(r=>tr(r)).join(" · ")||(x.unjudged?tr(x.unjudged):tr("没参与的 AI 看过，没说有重毛病；这不等于没有，它列的都在报告里")))}</div></div>${hpill(x)}<span class="chev">›</span></button>`}).join("")+`</div>`;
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
  const keys=[...new Set([...Object.keys(NUMBERS),...hist.flatMap(r=>Object.keys(r.numbers||{}))])].filter(k=>k!=="modules"&&k!=="classes");  /* every number the ruler keeps; the labels of the modules are the last line, the classes' are on the page above */
  const NAMES=[...keys.map(k=>[k,NUMBERS[k]?NUMBERS[k][0]():k]),["bad",tr("要留意的模块")]];
  const val=(x,k)=>k==="bad"?x.modules.warn+x.modules.problem:x[k];
  h+=`<div class="sec">${tr("变化")}</div><div class="group">`+hist.map((r,i)=>{const a=r.numbers,b=hist[i+1]?.numbers;
    const what=!a?tr("这个版本量不出：{e}",{e:esc((r.cannot||[]).join("；"))}):!b?NAMES.filter(([k])=>val(a,k)!=null).map(([k,w])=>`${w} ${val(a,k)}`).join(" · "):
      (NAMES.filter(([k])=>val(a,k)!=null&&val(b,k)!=null&&val(a,k)!==val(b,k)).map(([k,w])=>`${w} ${val(b,k)} → ${val(a,k)}`).join(" · ")||tr("和上一版一样"));
    return `<div class="row"><div class="main"><div class="t">${esc(r.tag)}</div><div class="s">${what}</div></div></div>`}).join("")+`</div>`;
  return h}
/* a principle's page: the line from the rules page, why it exists (principles.md), how it stands in this project */
export function openPrinciple(no){const H=S.proj.health,p=(H?.principles||[]).find(x=>x.n===no);if(!p)return;
  const by=Object.fromEntries(S.proj.modules.map(m=>[m.id,m])),C=Object.fromEntries((S.proj.classes||[]).map(c=>[c.id,c]));
  const st=pstate(p),ck=H.check;
  const who=[...(p.modules||[]).map(id=>`<button class="row" data-mod="${esc(id)}"><div class="main"><div class="t">${esc(by[id]?.name||id)}</div><div class="s">${esc(by[id]?.gap||"")}</div></div><span class="chev">›</span></button>`),
    ...(p.classes||[]).map(id=>`<button class="row" data-cls="${esc(id)}"><div class="main"><div class="t">${esc(C[id]?.name||id)}</div><div class="s">${esc(C[id]?.gap||"")}</div></div><span class="chev">›</span></button>`)];
  const meas=(H.rulers||{})[no]?H.rulers[no].map(k=>measured(k,H.now)).join(tr("，")):"";
  const W=H.as_written||[],ow=d=>W.includes(d)?orig({src:"original"}):"";
  const b=`<div class="card"><div class="t"><span class="hc ${st.c}">${st.t}</span> ${ow("flow-rules")}${esc(p.name)}</div>${p.says?`<div class="s" style="color:var(--text)">${esc(p.says)}</div>`:""}<div class="s">${tr("谁来查：{w}",{w:esc(p.by)})}</div>${meas?`<div class="s">${tr("尺子量到：{m}",{m:meas})}</div>`:""}<div class="s">${p.unjudged?tr("{n} 个模块还没有独立 AI 查过，这一条对它们作不了准",{n:p.unjudged}):""}</div><div class="s">${ck?tr("最近一次检查{v} · {d}",{v:ck.verdict==="PASS"?tr("通过"):ck.verdict==="FAIL"?tr("不通过"):tr("（报告开头没写通过还是不通过）"),d:esc(ck.date)}):tr("还没有检查记录")}</div></div>
    ${who.length?`<div class="sec">${tr("这个项目里违反它的")}</div><div class="group">${who.join("")}</div>`:""}
    ${p.why?`<div class="sec">${tr("为什么")}</div><div class="doc md">${ow("flow-principles")}${md(p.why)}</div>`:`<div class="explain">${tr("这条还没有解释。")}</div>`}`;
  sheet(`${p.n}. ${p.name}`,b)}
/* why these principles at all, and all of them to open */
export function openPrinciples(){const H=S.proj.health,E=H?.explain||{};
  const b=`${E.intro?`<div class="doc md">${(H.as_written||[]).includes("flow-principles")?orig({src:"original"}):""}${md(E.intro)}</div>`:""}<div class="sec">${tr("{n} 条原则",{n:(H?.principles||[]).length})}</div><div class="group">`+(H?.principles||[]).map(p=>{const st=pstate(p);
    return `<button class="row" data-pr="${p.n}"><div class="main"><div class="t">${p.n}. ${esc(p.name)}</div></div><span class="hc ${st.c}">${st.t}</span><span class="chev">›</span></button>`}).join("")+`</div>`;
  sheet(E.title||tr("这些原则是什么、为什么这样选？"),b)}
