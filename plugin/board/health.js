/* the health page: how the modules stand, what to do now, the principles */
import {healthAsk} from "./guide.js";
import {esc, S} from "./core.js";
import {MSTATE, orig, tr} from "./words.js";
import {look, mark, pill} from "./bits.js";
import {md} from "./md.js";
import {sheet} from "./sheet.js";

/* the one table of how a module or class stands (health.py SHOWN, the same names in the same order): its word, its colour, the
   line of the health page it is counted on, what that line means. Every page and the ring in the chat take word and colour from here;
   always the word beside the colour. tests/labels_walk.py fails when this and the ruler part */
const LABELS={problem:{w:()=>tr("要先修"),col:"red",line:"red"},warn:{w:()=>tr("不急着修"),col:"orange",line:"orange"},
  changed:{w:()=>tr("改过，还没复查"),col:"gray",line:"gray"},unseen:{w:()=>tr("从没查过"),col:"gray",line:"gray"},ok:{w:()=>tr("没发现问题"),col:"green",line:"green"}};
const ORDER=Object.keys(LABELS);
const LINES={red:[LABELS.problem.w,()=>tr("真的出过事：有 AI 照步骤做出来过，或做任务时碰上了。还没修好，或修好了还没人确认")],orange:[LABELS.warn.w,()=>tr("违反了原则，但还没影响开发。不用清零：AI 改到那里会先处理")],
  gray:[()=>tr("还没细看"),()=>tr("改过还没复查，或从没查过")],green:[LABELS.ok.w,()=>tr("没参与的 AI 看过现在的样子，没发现问题")]};
/* a word of the ruler this page does not know yet is shown as it is, never an error: one would stop the whole page */
const labelOf=k=>LABELS[k]||{w:()=>tr(k),col:"orange",line:"orange"};
export const HM=id=>S.proj?.health?.modules?.[id],HC=id=>S.proj?.health?.classes?.[id];
export function hpill(h){if(!h)return "";const L=labelOf(h.label);return `<span class="pill p-${L.col}">${L.w()}</span>`}
/* how a class stands, one answer everywhere: the ruler's label, or what its card says while the project was not measured yet */
export const clsPill=c=>HC(c.id)?hpill(HC(c.id)):c.fits==="yes"?`<span class="pill p-gray">${tr("符合")}</span>`:`<span class="pill p-gray">${c.fits?tr("不符合"):tr("没写符不符合")}</span>`;
/* a module in one word, the same everywhere: what health says of it; its card's own state only while the project was not measured yet */
export const modPill=m=>HM(m.id)?hpill(HM(m.id))+(m.state==="stale"||m.state==="broken"?pill(m.state,MSTATE):""):pill(m.state||"ok",MSTATE);
export const isRed=id=>HM(id)?.label==="problem";
const marked=h=>h.label==="warn"||h.label==="problem";
export const clsBad=c=>HC(c.id)?marked(HC(c.id)):c.fits!=="yes";
/* how the module map paints a module: the colour and word it has on the health page; nothing while the project was not measured */
export const hbox=id=>{const h=HM(id);if(!h)return null;const L=labelOf(h.label);return {col:L.col,w:L.w()}};
/* which of the four a module or class is under; "" while the project was not measured */
export const lineOf=h=>h?labelOf(h.label).line:"";
/* the four colours with their words, in the order of the health page: also the legend of the map */
export const COLOURS=()=>Object.entries(LINES).map(([l,[w]])=>({col:l,w:w()}));
/* the colour of the line beside a class in the tree: only what is known of it */
export const edge=h=>h&&marked(h)?labelOf(h.label).col:"";
/* 「健康」 of a module or class, the same four lines whatever its colour: which principles it breaks, what is wrong, how it can end, what he
   has to do; everything else (who looked, reports, sizes, calls) is folded below. Its faults come in one form from health.py problems() */
/* how a fault can end: health_cards.HARMS, the same six words in the same order (tests/labels_walk.py) */
const HARM={lost:()=>tr("丢东西"),money:()=>tr("花钱"),leak:()=>tr("泄露密钥"),locked:()=>tr("你被锁在外面"),guard:()=>tr("少了一道保护"),silent:()=>tr("能用的坏了没人知道")};
const STATES={open:()=>tr("真的做出来过，还没修"),repaired:()=>tr("修好了，等没参与的 AI 照原来的步骤确认"),"if-changed":()=>tr("现在没事，照说明加新功能才会坏"),fixed:()=>tr("修好了，照原来的步骤再做一遍没再坏"),"not-seen":()=>tr("试过，没做出来")};
/* what the ruler counted, in a sentence; by its reason in health.py. One without a sentence yet is shown by its own word */
const COUNTED={"卡上没写的调用":()=>tr("代码用到了说明卡上没写的模块"),"卡上写了不存在的模块":()=>tr("说明卡上写的模块已经没有了"),"互相调用":()=>tr("和别的模块互相调用，改一个会牵动另一个"),"重复的代码":()=>tr("同样的代码写在好几处，改一处容易漏掉别处"),"太大":()=>tr("有文件太大，AI 一次看不全"),"没法全量":()=>tr("有的代码程序读不出来，量不全"),"有文件不归任何模块":()=>tr("有文件不归任何模块"),"卡上的类和文件对不上":()=>tr("说明卡上写的类和文件对不上"),"种类用错":()=>tr("抽象和具体用错了"),"新加的根类":()=>tr("多了一个新的根类")};  /* not shown to him: the keys are the server's words */
const report=(f,t)=>f?`<button class="linkbtn" style="padding:4px 0" data-file="${esc(f)}">${t} ›</button>`:"";
const isTold=p=>p.state==="open"||p.state==="repaired";
/* the faults of one module or class, for every place that shows them: a sentence that is its card's is read from the card as he sees it
   (S.proj: translated), without the numbers in front, which have their own line */
const faultsOf=(h,c)=>(h?.problems||[]).map(p=>p.words==="card"&&p.what&&c?.gap?{...p,what:c.gap.replace(/^[^\d：:]*[\d\s,，、]+[：:]\s*/,"")}:p);
const whatOf=p=>p.state==="counted"?COUNTED[p.what]?.()??tr(p.what):p.what||tr("没写清楚");
const harmOf=p=>(p.harm||[]).map(k=>HARM[k]?.()??k);
/* the faults of one thing in a few words, for a row of a list: 违反 3、4 · 花钱 */
const inShort=(h,c)=>{const ps=faultsOf(h,c),ns=[...new Set(ps.flatMap(p=>p.principles||[]))].sort((a,b)=>a-b),ends=[...new Set(ps.flatMap(harmOf))];
  return [ns.length?tr("违反 {n}",{n:ns.join(tr("、"))}):ps.length?whatOf(ps[0]):"",ends.join(tr("、"))].filter(Boolean)};
const hrow=(k,v)=>`<div class="hb-k">${k}</div><div class="hb-v">${v}</div>`;
function breaksOf(p){const P=S.proj.health.principles||[];
  if(p.principles?.length)return `<div class="links">${p.principles.map(n=>`<button data-pr="${n}">${n}. ${esc(P.find(x=>x.n===n)?.name||"")}</button>`).join("")}</div>`;
  return p.state==="counted"?tr("不违反哪一条，是说明和程序对不上"):p.principles?tr("不违反哪一条，是做错了"):tr("没写违反哪条")}
const endsOf=p=>{const e=harmOf(p);return e.length?`<div class="links">${e.map(w=>`<span class="htag">${esc(w)}</span>`).join("")}</div>`:p.state==="counted"||p.harm&&p.principles?tr("改的时候容易出错"):tr("没写会导致什么")};
/* what he has to do, one answer for the whole module or class */
const hisPart=(h,ps)=>h.waits&&h.waits!=="-"?`<b>${tr("等你定：{w}",{w:esc(h.waits)})}</b>`:ps.some(p=>p.state==="open")?tr("不用你动手。AI 会先写修复方案，你点「开工」才修"):ps.some(p=>p.state==="repaired")?tr("不用做，等没参与的 AI 确认"):ps.length?tr("不用做。AI 改到这里会先处理；真惹了事会变红，写好方案给你"):tr("不用做");
function healthBox(h,c,more){const ps=faultsOf(h,c),gray=h.label==="changed"||h.label==="unseen";
  const none=h.label==="unseen"?tr("还没请 AI 细看"):gray?tr("没有发现（改过，还没复查）"):tr("没有发现");
  const one=(p,i)=>`<div class="hb${ps.length>1?" many":""}">${ps.length>1||isTold(p)?`<div class="hb-n">${ps.length>1?tr("第 {i} 处",{i:i+1}):""}${isTold(p)?(ps.length>1?" · ":"")+STATES[p.state]():""}</div>`:""}`+
    hrow(tr("违反的原则"),breaksOf(p))+hrow(tr("问题在哪"),esc(whatOf(p))+(p.state==="if-changed"?tr("（现在没事，照说明加新功能才会坏）"):""))+hrow(tr("会导致什么"),endsOf(p))+`</div>`;
  return `<div>${hpill(h)}</div>`+(ps.length?ps.map(one).join(""):`<div class="hb">${hrow(tr("违反的原则"),none)+hrow(tr("问题在哪"),none)+hrow(tr("会导致什么"),none)}</div>`)+
    `<div class="hb">${hrow(tr("要你做什么"),hisPart(h,ps))}</div><details class="hmore"><summary>${tr("检查详情")}</summary>${lookedAt(h)}${more}</details>`}
/* who looked and when, the steps and reports behind each fault, those that are over too */
function lookedAt(h){const J=h.judged;
  return `<div>${h.unjudged?tr(h.unjudged):tr("没参与的 AI 看过现在的样子")}${J?tr("（{w}，{d}）",{w:esc(J.by),d:esc(J.day)}):""}${J?.listed?tr("，报告里列了 {n} 条",{n:J.listed}):""}</div>`+report(J?.report,tr("看检查报告原文"))+
    (h.proven||[]).map(p=>`<div style="margin:6px 0"><b>${STATES[p.state]?.()??esc(p.state)}</b><div>${esc(p.what)}</div>${report(p.proof,tr("看步骤和结果"))}</div>`).join("")}
const sub=t=>`<div style="font-size:13px;color:var(--sub);overflow-wrap:anywhere">${t}</div>`;
export function healthKv(id){const h=HM(id);if(!h)return "—";const by=Object.fromEntries((S.proj.modules||[]).map(x=>[x.id,x]));const H=S.proj.health;
  const nm=k=>esc(by[k]?.name||k);
  return healthBox({...h,waits:by[id]?.waits||h.waits},by[id],`<div>${tr("用到 {n} 个模块",{n:h.uses})}</div><div>${tr("代码 {n} 行，{f} 个文件",{n:h.lines,f:h.files})}</div>`+
    h.oversize.map(o=>`<div>${tr("{f}：{n} 行、{k} 字，超过 {m} 行或 {l} 字",{f:esc(o.file),n:o.lines,k:o.letters,m:H.limits.lines,l:H.limits.letters})}</div>`).join("")+
    (h.ghosts||[]).map(g=>`<div>${tr("卡上写了「{m}」，没有这个模块",{m:esc(g)})}</div>`).join("")+(h.misclassed||[]).map(w=>`<div>${tr("卡上的类和文件对不上")}</div>`+sub(esc(w))).join("")+
    (h.matches===null?`<div>${tr("没法全量")}</div>`+sub(tr("这些文件的调用读不出来（看不懂的语言，或读坏了）：{f}",{f:esc(h.unread.join("、"))})):
     h.matches?`<div>${tr("卡和代码对得上")}</div>`:`<div>${tr("卡和代码对不上")}</div>`+
      Object.entries(h.extra).map(([k,w])=>`<div>${tr("卡上没写，代码却用到「{m}」",{m:nm(k)})}</div>`+sub(esc(w.join("、")))).join(""))+
    H.cycles.filter(c=>c.modules.includes(id)).map(c=>`<div>${tr("和「{m}」互相调用",{m:c.modules.filter(x=>x!==id).map(nm).join("、")})}</div>`+sub(esc(c.where.join("；")))).join("")+
    H.dups.filter(d=>d.modules.includes(id)).map(d=>`<div>${tr("同样的 {n} 行代码出现在 {k} 处",{n:d.lines,k:d.at.length})}</div>`+sub(esc(d.at.join("、")))).join(""))}
export function classHealth(c){const h=HC(c.id);if(!h)return clsPill(c)+(c.fits!=="yes"&&c.gap&&c.gap!=="-"?`<div style="margin-top:6px">${esc(c.gap)}</div>`:"");
  return healthBox({...h,waits:c.waits||h.waits},c,h.unowned.length?sub(tr("不归任何模块的文件：{f}",{f:esc(h.unowned.join("、"))})):"")}
const counts=o=>ORDER.filter(k=>o[k]).map(k=>LABELS[k].w()+" "+o[k]).join(tr("、"));
const onLine=(o,l)=>ORDER.reduce((n,k)=>n+(LABELS[k].line===l?o[k]||0:0),0);
/* the first sentence (health_verdict.py works it out), and how the modules stand: the same words on the overview, the map and the health page */
const say=m=>m?tr(m.key,m.vars):"";
/* the colour of the one big sentence: how the whole project stands, by its red faults alone */
const stands=V=>({red:"hc-bad",ok:"hc-ok",unknown:"hc-none"})[V.stands]||"";
/* nobody looked closely yet: that is how it begins, nothing he left undone */
const calm=V=>V.stands==="unknown"&&!V.unread?.length&&!S.proj.health.cannot?`<div class="hv-n">${V.fresh?tr("新项目都这样，不影响开发，不用你做什么。"):tr("不影响开发，不用你做什么。")}</div>`:"";
const first=(V,counted)=>(V?.line||[]).filter(m=>!counted||m.key!==V.noted?.key||m.vars.k).map(say).join(tr("；"));
export function hsum(){const H=S.proj.health;if(!H?.verdict)return "";  /* the sentence needs no measuring: it is there also when that failed */
  return `${first(H.verdict,H.now)}${H.now?tr("；模块：{m}",{m:counts(H.now.modules)}):""}${H.measuring?tr("（正在量）"):""}`}
/* the health page, from the top: the first sentence and the repair task; what is to be repaired; the principles; every module and
   class. All of it is what health.py measured and what checkers and cards say; this page only shows it. */
/* the numbers the ruler keeps: [its name in the list of versions, one sentence of it now]. Which principle each measures comes
   with the data (health.py RULERS); one the page has no words for yet is shown by its own name, never an error */
const NUMBERS={extra:[()=>tr("卡外调用"),n=>tr("卡上没写的调用 {a}",{a:n.extra})],oversize:[()=>tr("大文件"),n=>tr("太大的文件 {a} 个（超过 {m} 行或 {l} 字）",{a:n.oversize,m:S.proj.health.limits.lines,l:S.proj.health.limits.letters})],
  cycles:[()=>tr("互相调用"),n=>tr("互相调用 {b} 组",{b:n.cycles})],dups:[()=>tr("重复"),n=>tr("出现 3 处以上的代码 {a} 段",{a:n.dups})],roots:[()=>tr("根类"),n=>tr("根类 {a} 个",{a:n.roots})],
  unmapped:[()=>tr("不归任何模块")],twice:[()=>tr("归了两个模块")],noclass:[()=>tr("不归任何类")],unread:[()=>tr("读不出的文件")]};
const measured=(k,n)=>NUMBERS[k]?.[1]?NUMBERS[k][1](n):`${k} ${n[k]}`;
/* how a principle stands in this project: who breaks it, the red ones first (health_board.py), what the ruler found outside any module, else how many modules nobody independent has looked at */
function pstate(p){const r=(p.red||[]).length,n=(p.orange||[]).length;
  return [r&&{c:"hc-bad",t:tr("要先修 {n} 处",{n:r})},n?{c:"hc-warn",t:tr("不急着修 {n} 处",{n})}:p.found&&!r&&{c:"hc-warn",t:tr("量到 {n} 处",{n:p.found})},!r&&!n&&!p.found&&(p.unjudged?{c:"hc-none",t:tr("{n} 个没查",{n:p.unjudged})}:{c:"hc-ok",t:tr("没查出")})].filter(Boolean).map(x=>`<span class="hc ${x.c}">${x.t}</span>`).join(" ")}
/* the four lines on top: colour, word, how many modules (and classes), what it means; a tap shows only those below */
function lines(n){const late=Object.values(S.proj.health.modules).filter(x=>x.label==="warn"&&x.unjudged).length;
  const mixed=[n.modules.changed&&tr("改过 {n}",{n:n.modules.changed}),n.modules.unseen&&tr("从没查过 {n}",{n:n.modules.unseen})].filter(Boolean).join(tr("、"));
  return `<div class="hlines">${Object.entries(LINES).map(([l,[w,why]])=>`<button class="hline${S.hfilter===l?" on":""}" data-hf="${l}" aria-pressed="${S.hfilter===l}"><i class="hdot" style="background:var(--${l})"></i><span class="hlm"><b>${w()}</b><span class="s">${why()}${l==="gray"&&mixed?tr("（模块：{m}）",{m:mixed}):""}${l==="orange"&&late?tr("（模块：其中 {n} 个改过，也还没复查）",{n:late}):""}</span></span><span class="hln"><b>${onLine(n.modules,l)}</b><span class="s">${tr("类 {n}",{n:onLine(n.classes,l)})}</span></span></button>`).join("")}</div>`}
/* the small ring in the chat (status.js draws it): how the modules stand, in the four colours, and how many faults are red.
   null: no health in this kind of project; segments null: not measured */
export function hring(){const H=S.proj?.health;if(!H)return null;const n=Object.values(H.now?.modules||{}).some(Boolean)?H.now.modules:null,red=(H.verdict?.faults||[]).length;
  if(!n)return {segments:null,red,says:tr("还没量出来")};
  return {segments:Object.keys(LINES).map(l=>[onLine(n,l),`var(--${l})`]),red,says:Object.entries(LINES).map(([l,[w]])=>w()+" "+onLine(n,l)).join(tr("、"))}}
/* the small panel of the health ring (from): the one conclusion, how many modules in each colour, and the way to the page itself */
export function openHealth(from){const H=S.proj.health,V=H.verdict||{},n=H.now?.modules;
  sheet(tr("项目健康"),look({art:mark("health",{segments:null,...hring(),num:hring()?.red}),line:`<span class="hv-t ${stands(V)}">${say(V.say)||tr("还没量出来")}</span>`,sub:calm(V)+(V.waits?`<div>${say(V.waits)}</div>`:""),
    body:n?`<div class="card hcells">${Object.entries(LINES).map(([l,[w]])=>`<div><b><i class="hdot" style="background:var(--${l})"></i>${onLine(n,l)}</b><span>${w()}</span></div>`).join("")}</div>`:"",to:[tr("看是哪些模块"),'data-act="tohealth"']}),null,{small:from})}
/* the ruler was changed on this computer: nothing below can be believed until flow is put in again (module update) */
function changedRuler(H){return (H?.tampered||[]).length?`<div class="needs"><b>${tr("检查程序被改过，下面的结果不能信")}</b><div class="s" style="overflow-wrap:anywhere">${tr("这台电脑上的它和发布的不一样：{f}。按「换回原样」会把 flow 重装一遍，看板断开一会儿再回来；你的项目和对话不动。",{f:esc(H.tampered.join("、"))})}</div><button class="btn" data-act="rulerback">${tr("换回原样")}</button></div>`:""}
/* since the last version: faults no longer there and how they went (health_watch.gone), and changes that name no task */
const HOW={code:()=>tr("改了代码"),card:()=>tr("只改了说明，代码没动"),judged:()=>tr("改了代码，独立 AI 查过"),claimed:()=>tr("改了代码，还没独立查过"),left:()=>tr("这一块已经没有了")};
function since(H,names){const rows=(a,f)=>`<div class="group">`+a.map(f).join("")+`</div>`,row=(t,s)=>`<div class="row"><div class="main"><div class="t" style="overflow-wrap:anywhere">${t}</div><div class="s">${s}</div></div></div>`;
  const U=H.unplanned||{},g=[...(H.gone||[])].sort((a,b)=>(a.how!=="card")-(b.how!=="card"));
  return (H.untold?`<div class="sec">${tr("上一版以来变了什么")}</div><div class="explain" style="margin-top:0;overflow-wrap:anywhere">${tr("没量成，所以不知道有没有毛病悄悄消失、有没有没经过方案的改动：{e}",{e:esc(H.untold)})}</div>`:"")+(g.length?`<div class="sec">${tr("{v} 以来消失的毛病",{v:esc(H.since)})}</div><div class="explain" style="margin-top:0">${tr("「只改了说明」不一定错，但值得问一句为什么。")}</div>`+rows(g,x=>row(`${esc(names[x.kind][x.id]?.name||x.id)}：${esc(tr(x.reason))}`,x.how==="card"?`<b>${HOW.card()}</b>`:HOW[x.how]?.()??esc(x.how))):"")+
    (U.count?`<div class="sec">${tr("{v} 以来没写属于哪件任务的改动：{n} 次",{v:esc(H.since),n:U.count})}</div><div class="explain" style="margin-top:0">${tr("可能没经过方案。不认得的，问 AI「这次改动是什么，为什么没出方案」。")}</div>`+rows(U.newest.slice(0,5),c=>row(esc(c.what),esc(c.date+" · "+c.id))):"")}
export function healthView(){const P=S.proj,H=P.health;
  let h=changedRuler(H)+`<button class="linkbtn hintro" data-act="hintro">${tr("这些原则是什么、为什么这样选？")}</button>`;
  if(!H?.now)return h+(H?.verdict?`<div class="card hverdict"><div class="hv-t ${stands(H.verdict)}">${say(H.verdict.say)}</div>${calm(H.verdict)}<div class="s">${say(H.verdict.record)}</div></div>`:"")+`<div class="empty">${H?.cannot?tr("体检没量成：{e}",{e:esc(H.cannot.join("；"))}):H?.measuring?tr("正在量，几秒后出来。"):tr("还没量出来。项目要有模块卡（flow/map），并且是 git 管着的。")}</div>`;
  const n=H.now,by=Object.fromEntries(P.modules.map(m=>[m.id,m])),C=Object.fromEntries((P.classes||[]).map(c=>[c.id,c]));
  const faulty=P.modules.filter(m=>m.state==="broken");  /* a plain fault: named, never counted as health */
  const V=H.verdict||{},name=id=>id.startsWith("class:")?C[id.slice(6)]?.name||id.slice(6):by[id]?.name||id;
  const his=[...Object.entries(H.modules).map(([id,x])=>({id,x,c:by[id],k:"mod"})),...Object.entries(H.classes).map(([id,x])=>({id,x,c:C[id],k:"cls"}))].filter(f=>f.x.who==="owner");
  h+=`<div class="card hverdict"><div class="hv-t ${stands(V)}">${say(V.say)}</div>${calm(V)}${V.waits?`<div class="hv-n">${say(V.waits)}</div>`:""}${V.repair?`<div class="hv-do"><button class="hdo" data-task="${esc(V.repair.id)}">${esc(V.repair.title)} ›</button></div>`:""}
    <div class="s">${[V.noted,V.record].filter(Boolean).map(say).join(" · ")}</div>${faulty.length?`<div class="s hbugs">${tr("另有 {n} 块有毛病：",{n:faulty.length})}${faulty.map(m=>`<button class="linkbtn" data-mod="${esc(m.id)}">${esc(m.name||m.id)}</button>`).join(tr("、"))}${tr("。这是普通的错，不算健康。")}</div>`:""}${V.unread?.length?`<div class="s" style="overflow-wrap:anywhere">${tr("这些说明卡读不出来，没算进去，让 AI 修好：{f}",{f:esc(V.unread.join("、"))})}</div>`:""}
    <div class="hv-l"><b>${tr("模块 {n} 个，类 {k} 个",{n:Object.values(n.modules).reduce((a,b)=>a+b,0),k:Object.values(n.classes).reduce((a,b)=>a+b,0)})}</b></div>${lines(n)}
    ${H.measuring?`<div class="s" style="margin-top:8px">${tr("正在量，几秒后自动更新。")}</div>`:""}</div>`+(S.hfilter?"":healthAsk());
  if(!S.hfilter&&his.length)h+=`<div class="sec">${tr("等你定")}</div><div class="group">`+his.map(f=>`<button class="row" data-${f.k}="${esc(f.id)}"><div class="main"><div class="t">${esc(f.c?.name||f.id)}</div><div class="hwhy">${esc(f.c?.waits||f.x.waits)}</div></div><span class="chev">›</span></button>`).join("")+`</div>`;
  if(!S.hfilter&&V.faults?.length)h+=`<div class="sec">${tr("要先修")}</div><div class="group">`+V.faults.map(f=>`<button class="row" ${f.id.startsWith("class:")?`data-cls="${esc(f.id.slice(6))}"`:`data-mod="${esc(f.id)}"`}><div class="main"><div class="t">${esc(name(f.id))}</div><div class="hwhy">${f.state==="repaired"?`<b>${tr("修好了，等确认")}</b> · `:""}${esc(f.what)}</div></div><span class="chev">›</span></button>`).join("")+`</div>`;
  if(!S.hfilter&&(H.unproven||[]).length)h+=`<div class="explain" style="overflow-wrap:anywhere">${tr("「证实过的毛病」名单里有 {n} 行不算数，让 AI 改好：{e}",{n:H.unproven.length,e:esc(H.unproven.join("；"))})}</div>`;
  if(!S.hfilter)h+=since(H,{modules:by,classes:C});
  if(!S.hfilter&&(H.principles||[]).length)h+=`<div class="sec">${tr("{n} 条原则 · 点开看为什么",{n:H.principles.length})}</div><div class="pgrid">`+H.principles.map(p=>`<button class="ptile" data-pr="${p.n}"><span class="pn">${p.n}</span><span class="pname">${esc(p.name)}</span><span class="pfoot"><span class="hcs">${pstate(p)}</span><span class="pby">${(H.rulers||{})[p.n]?tr("尺子 + AI"):tr("AI 判")}</span></span></button>`).join("")+`</div>`;
  const keep=x=>!S.hfilter||labelOf(x.label).line===S.hfilter;
  const order=(o,name)=>Object.entries(o).sort((a,b)=>ORDER.indexOf(a[1].label)-ORDER.indexOf(b[1].label)||name(a[0]).localeCompare(name(b[0])));
  const clear=S.hfilter?`<button class="linkbtn" data-hf="">${tr("显示全部")}</button>`:"";
  const mods=order(H.modules,id=>by[id]?.name||id).filter(([,x])=>keep(x));
  const under=(x,c)=>[...inShort(x,c),x.unjudged&&tr(x.unjudged)!==labelOf(x.label).w()?tr(x.unjudged):""].filter(Boolean).join(" · ");
  if(mods.length)h+=`<div class="sec">${tr("模块")}${clear}</div><div class="group hmods">`+mods.map(([id,x])=>`<button class="row hrow" data-mod="${esc(id)}"><div class="main"><div class="t">${esc(by[id]?.name||id)}</div><div class="s">${esc(under(x,by[id]))}</div></div>${hpill(x)}<span class="chev">›</span></button>`).join("")+`</div>`;
  const cls=order(H.classes,id=>C[id]?.name||id).filter(([,x])=>keep(x));
  if(cls.length)h+=`<div class="sec">${tr("类")}${clear}</div><div class="group">`+cls.map(([id,x])=>
    `<button class="row" data-cls="${esc(id)}"><div class="main"><div class="t">${esc(C[id]?.name||id)}</div><div class="s">${[...[esc(under(x,C[id]))].filter(Boolean),x.root?tr("根，{k}",{k:x.kind==="abstract"?tr("抽象"):tr("具体")}):tr("从「{p}」派生",{p:esc(C[x.parent]?.name||x.parent)}),tr("{n} 个实例",{n:x.instances})].join(" · ")}</div></div>${hpill(x)}<span class="chev">›</span></button>`).join("")+`</div>`;
  if(S.hfilter)return h+(mods.length+cls.length?"":`<div class="empty">${tr("没有这一种")} ${clear}</div>`);
  const list=(title,a,f)=>a.length?`<div class="sec">${title}</div><div class="group">`+a.map(x=>`<div class="row"><div class="main">${f(x)}</div></div>`).join("")+`</div>`:"";
  const HL2=H.homeless||{};const homeless=[...(HL2.unmapped||[]).map(f=>[f,tr("不归任何模块")]),...Object.entries(HL2.twice||{}).map(([f,m])=>[f,tr("同时归 {m}",{m:m.map(x=>esc(by[x]?.name||x)).join("、")})]),...(HL2.noclass||[]).map(f=>[f,tr("不归任何类")])];
  h+=list(tr("没有归属的文件"),homeless,([f,why])=>`<div class="t" style="overflow-wrap:anywhere">${esc(f)}</div><div class="s">${why}</div>`);
  h+=list(tr("互相调用的模块"),H.cycles,c=>`<div class="t">${c.modules.map(m=>esc(by[m]?.name||m)).join(" ⇄ ")}</div><div class="s" style="overflow-wrap:anywhere">${esc(c.where.join("；"))}</div>`);
  h+=list(tr("重复的代码"),H.dups,d=>`<div class="t">${tr("同样的 {n} 行代码出现在 {k} 处",{n:d.lines,k:d.at.length})}</div><div class="s" style="overflow-wrap:anywhere">${esc(d.at.join("、"))}</div>`);
  /* each version in one line: only the numbers that moved since the version before it */
  const hist=[{tag:tr("现在"),numbers:H.now},...(H.history||[])];
  const keys=[...new Set([...Object.keys(NUMBERS),...hist.flatMap(r=>Object.keys(r.numbers||{}))])].filter(k=>k!=="modules"&&k!=="classes");  /* every number the ruler keeps; the labels of the modules are the last line, the classes' are on the page above */
  const NAMES=[...keys.map(k=>[k,NUMBERS[k]?NUMBERS[k][0]():k]),["bad",tr("要先修或不急着修的模块")]];
  const val=(x,k)=>k==="bad"?x.modules.warn+x.modules.problem:x[k];
  h+=`<div class="sec">${tr("变化")}</div><div class="group">`+hist.map((r,i)=>{const a=r.numbers,b=hist[i+1]?.numbers;
    const what=!a?tr("这个版本量不出：{e}",{e:esc((r.cannot||[]).join("；"))}):!b?NAMES.filter(([k])=>val(a,k)!=null).map(([k,w])=>`${w} ${val(a,k)}`).join(" · "):
      (NAMES.filter(([k])=>val(a,k)!=null&&val(b,k)!=null&&val(a,k)!==val(b,k)).map(([k,w])=>`${w} ${val(b,k)} → ${val(a,k)}`).join(" · ")||tr("和上一版一样"));
    return `<div class="row"><div class="main"><div class="t">${esc(r.tag)}</div><div class="s">${what}</div></div></div>`}).join("")+`</div>`;
  return h}
/* a principle's page: the line from the rules page, why it exists (principles.md), how it stands in this project */
export function openPrinciple(no){const H=S.proj.health,p=(H?.principles||[]).find(x=>x.n===no);if(!p)return;
  const by=Object.fromEntries(S.proj.modules.map(m=>[m.id,m])),C=Object.fromEntries((S.proj.classes||[]).map(c=>[c.id,c]));
  const ck=H.check;
  /* who breaks it: what each of them says of this principle, not everything known of it */
  const who=(ids,red)=>ids.map(i=>{const cls=i.startsWith("class:"),id=cls?i.slice(6):i,x=(cls?HC(id):HM(id))||{};
    const ps=faultsOf(x,cls?C[id]:by[id]).filter(q=>(q.principles||[]).includes(no)&&(!red||isTold(q))),ends=[...new Set(ps.flatMap(harmOf))].join(tr("、"));
    return `<button class="row" data-${cls?"cls":"mod"}="${esc(id)}"><div class="main"><div class="t">${esc((cls?C[id]:by[id])?.name||id)}</div><div class="s">${esc([...new Set(ps.map(whatOf))].join(tr("；")))}</div>${ends?`<div class="s">${tr("会导致：{e}",{e:esc(ends)})}</div>`:""}</div><span class="chev">›</span></button>`}).join("");
  const group=(ids,t,red)=>ids?.length?`<div class="sec">${t}</div><div class="group">${who(ids,red)}</div>`:"";
  const meas=(H.rulers||{})[no]?H.rulers[no].map(k=>measured(k,H.now)).join(tr("，")):"";
  const W=H.as_written||[],ow=d=>W.includes(d)?orig({src:"original"}):"";
  const b=`<div class="card"><div class="t">${pstate(p)} ${ow("flow-rules")}${esc(p.name)}</div>${p.says?`<div class="s" style="color:var(--text)">${esc(p.says)}</div>`:""}<div class="s">${tr("谁来查：{w}",{w:esc(p.by)})}</div>${meas?`<div class="s">${tr("尺子量到：{m}",{m:meas})}</div>`:""}<div class="s">${p.unjudged?tr("{n} 个模块和类现在的样子还没有独立 AI 查过（灰的，加上改过还没复查的红和黄），这一条对它们作不了准",{n:p.unjudged}):""}</div><div class="s">${ck?tr("最近一次检查{v} · {d}",{v:ck.verdict==="PASS"?tr("通过"):ck.verdict==="FAIL"?tr("不通过"):tr("（报告开头没写通过还是不通过）"),d:esc(ck.date)}):tr("还没有检查记录")}</div></div>
    ${group(p.red,LABELS.problem.w(),true)}${group(p.orange,LABELS.warn.w())}
    ${p.why?`<div class="sec">${tr("为什么")}</div><div class="doc md">${ow("flow-principles")}${md(p.why)}</div>`:`<div class="explain">${tr("这条还没有解释。")}</div>`}`;
  sheet(`${p.n}. ${p.name}`,b)}
/* why these principles at all, and all of them to open */
export function openPrinciples(){const H=S.proj.health,E=H?.explain||{};
  const b=`${E.intro?`<div class="doc md">${(H.as_written||[]).includes("flow-principles")?orig({src:"original"}):""}${md(E.intro)}</div>`:""}<div class="sec">${tr("{n} 条原则",{n:(H?.principles||[]).length})}</div><div class="group">`+(H?.principles||[]).map(p=>`<button class="row" data-pr="${p.n}"><div class="main"><div class="t">${p.n}. ${esc(p.name)}</div></div><span class="hcs">${pstate(p)}</span><span class="chev">›</span></button>`).join("")+`</div>`;
  sheet(E.title||tr("这些原则是什么、为什么这样选？"),b)}
