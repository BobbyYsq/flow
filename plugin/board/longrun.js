/* 「长期」 in the structure tab (module page-longrun): how the project's development goes. On top the six that matter most, below them
   every vital sign in its group. Nothing is worked out here: the numbers, the tags and what they say come from scripts/longrun.py; here
   they are written the way he reads them. While the page is open it asks again every few seconds, and only what changed is drawn. */
import {api, esc, S} from "./core.js";
import {render, shows} from "./data.js";
import {ago, said, tr} from "./words.js";
import {taskRow} from "./bits.js";
import {isTop, sheet} from "./sheet.js";

const EVERY=5000,GOT={};  /* GOT: the last answer, by project */
let asking=false;
const on=()=>S.view==="project"&&shows("structure")&&S.sview==="long"&&!document.hidden;
async function ask(){if(asking||!S.pid)return;asking=true;const pid=S.pid;
  try{const r=await api(`/api/longrun?p=${encodeURIComponent(pid)}&at=${GOT[pid]?.at||0}`);
    if(r.key||!GOT[pid]||!r.watched){GOT[pid]=r;if(on()&&S.pid===pid){render();again()}}}
  catch(e){}  /* the page's own heartbeat says when the board cannot be reached */
  finally{asking=false}}
setInterval(()=>{if(on())ask()},EVERY);

/* ---------- a number the way he reads it ---------- */
const num=n=>Math.abs(n)>=1e5?new Intl.NumberFormat(document.documentElement.lang,{notation:"compact",maximumFractionDigits:1}).format(n):(+n.toFixed(Math.abs(n)<10?1:0)).toLocaleString();
const span=s=>s<60?tr("{n} 秒",{n:Math.round(s)}):s<3600?tr("{n} 分钟",{n:Math.round(s/60)}):s<172800?tr("{n} 小时",{n:+(s/3600).toFixed(1)}):tr("{n} 天",{n:+(s/86400).toFixed(1)});
const WEEK=()=>[tr("周一"),tr("周二"),tr("周三"),tr("周四"),tr("周五"),tr("周六"),tr("周日")];
const pct=n=>(n>0&&n<.01?(n*100).toFixed(1):Math.round(n*100))+"%";
const AS={n:num,tok:num,pct,secs:span,ms:n=>tr("{n} 毫秒",{n:Math.round(n)}),days:n=>tr("{n} 天",{n:num(n)}),hour:n=>tr("{n} 点",{n}),wday:n=>WEEK()[n],date:d=>String(d),
  time:ago,bytes:n=>n>=1e9?(n/1e9).toFixed(1)+" GB":Math.max(1,Math.round(n/1e6))+" MB",share:a=>a.map(([k,v])=>`${k} ${Math.round(v)}%`).join(tr("、"))||"0",list:a=>a.length?String(a[0][0]):"0",files:a=>a.length?String(a[0][0]):"0"};
const show=(unit,v)=>v==null?tr("没有记录"):AS[unit](v);
const LISTS={list:num,files:ago};  /* a number that is a list: how each line's second half is written */

/* ---------- how it went, day by day ---------- */
/* the days from the first to the last one known; a day without a number is 0 only for what is counted (gap: vitals_list.py) */
function daily(x){const d=x.days||{},k=Object.keys(d).filter(a=>typeof d[a]==="number").sort();if(k.length<2)return [];
  const out=[],end=new Date(k.at(-1)+"T12:00"),all=k[0];for(const t=new Date(all+"T12:00");t<=end;t.setDate(t.getDate()+1)){const n=`${t.getFullYear()}-${String(t.getMonth()+1).padStart(2,"0")}-${String(t.getDate()).padStart(2,"0")}`;
    if(n in d)out.push([n,d[n]]);else if(x.gap==="zero")out.push([n,0])}
  return out}
function path(a,w,h,pad){const top=Math.max(...a.map(p=>p[1]),0)||1,low=Math.min(...a.map(p=>p[1]),0),t0=Date.parse(a[0][0]),t1=Date.parse(a.at(-1)[0])||1;
  const at=([d,v])=>[pad+(w-2*pad)*(Date.parse(d)-t0)/(t1-t0||1),h-pad-(h-2*pad)*(v-low)/(top-low||1)];return {pts:a.map(at),top,low}}
const line=p=>p.map(([x,y],i)=>(i?"L":"M")+x.toFixed(1)+" "+y.toFixed(1)).join("");
/* small, beside the number: the last four weeks, for the eye only */
function spark(x){const a=daily(x).slice(-28);if(a.length<3)return "";const {pts}=path(a,56,22,3),e=pts.at(-1);
  return `<svg class="lr-sp" width="56" height="22" viewBox="0 0 56 22" aria-hidden="true"><path d="${line(pts)}"/><circle cx="${e[0].toFixed(1)}" cy="${e[1].toFixed(1)}" r="2.5"/></svg>`}
/* large, on the number's own page: every day known; a finger or the mouse on it reads one day (reading) */
const W=320,H=130;
function chart(x){const a=daily(x);if(a.length<2)return "";const {pts,top,low}=path(a,W,H,8);
  return `<div class="card lr-ch"><div class="lr-read s" aria-live="polite">${tr("手指放上去，看那一天")}</div><svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(tr("每天的变化，下面的表里有每一天的数"))}"><line class="ax" x1="8" x2="${W-8}" y1="${H-8}" y2="${H-8}"/><path d="${line(pts)}"/><line class="cur" y1="8" y2="${H-8}" hidden/><circle class="dot" r="4" hidden/></svg><div class="lr-ax s"><span>${a[0][0].slice(5)}</span><span>${tr("最高 {n}",{n:show(x.unit,top)})}${when(a,top)}${low<0?" · "+tr("最低 {n}",{n:show(x.unit,low)}):""}</span><span>${a.at(-1)[0].slice(5)}</span></div></div>`}
/* the day of the highest: one, or how many days reached it */
const when=(a,top)=>{const d=a.filter(p=>p[1]===top);return d.length===1?tr("（{x}）",{x:d[0][0].slice(5)}):tr("（有 {n} 天）",{n:d.length})};
function reading(el,x){const box=el.querySelector(".lr-ch");if(!box)return;const svg=box.querySelector("svg"),a=daily(x),{pts}=path(a,W,H,8),cur=svg.querySelector(".cur"),dot=svg.querySelector(".dot"),say=box.querySelector(".lr-read");
  const at=e=>{const r=svg.getBoundingClientRect(),px=(e.clientX-r.left)*W/r.width;let i=0;pts.forEach((p,k)=>{if(Math.abs(p[0]-px)<Math.abs(pts[i][0]-px))i=k});
    for(const [n,v] of [["x1",pts[i][0]],["x2",pts[i][0]]])cur.setAttribute(n,v);dot.setAttribute("cx",pts[i][0]);dot.setAttribute("cy",pts[i][1]);cur.removeAttribute("hidden");dot.removeAttribute("hidden");say.innerHTML=`<b>${a[i][0].slice(5)}</b> ${esc(show(x.unit,a[i][1]))}`};
  svg.addEventListener("pointerdown",at);svg.addEventListener("pointermove",at)}

/* ---------- the page ---------- */
const TONE={good:"hc-ok",bad:"hc-warn",same:"hc-none",few:"hc-none"};
const OF={moving:n=>tr("{n} 件",{n:num(n)}),right:n=>tr("{p} 做坏了",{p:pct(n)}),speed:span,safe:n=>tr("{p} 弄坏过",{p:pct(n)}),clearing:n=>tr("{n} 处没修",{n:num(n)}),tiring:n=>tr("{n} 句",{n:num(n)})};
const all=r=>r.groups.flatMap(g=>g.rows);
const by=(r,id)=>all(r).find(x=>x.id===id);
const USUAL={high:()=>tr("比平时高"),low:()=>tr("比平时低"),as:()=>tr("平时水平")};
/* beside the whole number: it speaks of yesterday only, so it says so */
const LATELY={high:()=>tr("昨天比平时高"),low:()=>tr("昨天比平时低")};
const vrow=x=>`<button class="row lr-row" data-lr="${x.id}"><div class="main"><div class="t">${tr(x.name)}</div><div class="s">${esc(show(x.unit,x.value))}${x.sure||x.value==null?"":` · ${tr("大概")}`}${LATELY[x.usual?.tag]?` · ${LATELY[x.usual.tag]()}`:""}${x.each?` · ${tr("按全部 {n} 件算",{n:Object.keys(x.each).length})}`:""}</div></div>${spark(x)}<span class="chev">›</span></button>`;
const kbody=k=>`<span class="lr-top"><span class="lr-n">${said(k.name)}</span><span class="hc ${TONE[k.tone]}">${said(k.tag)}</span></span>${k.value==null?"":`<b class="lr-v">${esc(OF[k.id](k.value))}</b>`}<span class="s">${said(k.say)}${k.was!=null?" "+tr("再往前是 {t}。",{t:span(k.was)}):""}</span>${k.notes.map(n=>`<span class="s">${said(n)}</span>`).join("")}`;
const kcard=k=>`<button class="card lr-k lr-go" data-lrk="${k.id}">${kbody(k)}<span class="chev">›</span></button>`;
export function longView(){const r=GOT[S.pid];if(!r||!r.at||!r.key){if(!r)ask();
    return `<div class="empty">${r&&!r.watched?tr("这个项目不数这些。"):tr("正在数，几秒后出来。")}</div>`}
  return `<div class="explain">${tr("这个项目长期开发得怎么样。最上面 6 个最要紧；下面是全部指标，都从记录里数出来，开着这一页时一直在更新。点一个看它的意思和变化。")} ${tr("上次数：{t}",{t:ago(r.at)})}${r.untold.length?`<br>${tr("{a} 的对话数不出来（这家不提供），下面关于对话的数里没有它。",{a:esc(r.untold.map(a=>(S.proj.ais||{})[a]||a).join(tr("、")))})}`:""}${r.cannot?`<br>${tr("有一部分这次没数出来，下次再试。")}`:""}</div>
    <div class="lr-keys">${r.key.map(kcard).join("")}</div><div class="sec">${tr("全部指标")}</div>
    <div class="group folds">${r.groups.map(g=>`<details class="more" id="lr-${g.id}"><summary><div class="sec"><span>${tr(g.name)}</span><span class="lr-c">${tr("{n} 项",{n:g.rows.length})}<span class="chev">›</span></span></div></summary>${g.rows.map(vrow).join("")}</details>`).join("")}</div>`}

/* ---------- one of them, by itself ---------- */
/* each: what every one of them took; then the longest first, with its time */
const tasksOf=(ids,each)=>{const T=Object.fromEntries((S.proj.tasks||[]).map(t=>[t.id,t]));return ids?.length?`<div class="sec">${each?tr("是哪几件任务，用得最久的在前"):tr("是哪几件任务")}</div><div class="group">${ids.slice().sort((a,b)=>each?each[b]-each[a]:(T[b]?.updated||"").localeCompare(T[a]?.updated||"")).map(i=>T[i]?taskRow(each?{...T[i],line:tr("用了 {t}",{t:span(each[i])})}:T[i]):`<div class="row"><div class="main"><div class="t">${esc(i)}</div></div></div>`).join("")}</div>`:""};
let seen=null;  /* the page of one that is open: drawn anew only when what it shows changed, so the day he reads stays under his finger */
function again(){if(seen&&isTop(seen.el))seen.open(seen.id,seen.el)}
const put=(open,id,title,body,bind,over)=>{if(over&&seen.body===body)return;const more=over?.querySelector("details")?.open,el=sheet(title,body,bind,{over});if(more)el.querySelector("details")?.setAttribute("open","");seen={el,id,open,body}};
export function openKey(id,over){const r=GOT[S.pid],k=r?.key?.find(x=>x.id===id);if(!k)return;
  put(openKey,id,said(k.name),`<div class="explain">${said(k.asks)}</div><div class="lr-one"><div class="card lr-k">${kbody(k)}</div></div>
    <div class="sec">${tr("它从这些数来")}</div><div class="group">${k.more.map(i=>by(r,i)).filter(Boolean).map(vrow).join("")}</div>${tasksOf(k.of,k.each)}`,null,over)}
export function openVital(id,over){const r=GOT[S.pid],x=r?.groups&&by(r,id);if(!x)return;const a=daily(x),u=x.usual,L=LISTS[x.unit];
  put(openVital,id,tr(x.name),`<div class="card lr-k"><b class="lr-v">${esc(L&&x.value?.length?tr("{n} 项",{n:x.value.length}):show(x.unit,x.value))}</b><span class="s">${tr(x.says)}</span>${x.over?`<span class="s">${tr("从 {a} 到 {b}，一共这么多。",{a:x.over[0],b:x.over[1]})}</span>`:""}${u?`<span class="s">${tr("{t}：昨天（{d}）是 {n}，再往前 4 周多半在 {a} 到 {b} 之间。",{t:USUAL[u.tag](),d:u.day.slice(5),n:show(x.unit,u.at),a:show(x.unit,u.low),b:show(x.unit,u.high)})}</span>`:""}</div>
    ${chart(x)}${L&&x.value?.length?`<div class="group">${x.value.map(([k,v])=>`<div class="row"><div class="main"><div class="t lr-w">${esc(k)}</div></div><span class="s">${esc(L(v))}</span></div>`).join("")}</div>`:""}${tasksOf(x.of,x.each)}
    <div class="sec">${tr("这个数怎么来的")}</div><div class="group"><div class="row"><div class="main"><div class="t">${tr("从哪里数")}</div><div class="s">${tr(x.source)}</div></div></div><div class="row"><div class="main"><div class="t">${tr("准不准")}</div><div class="s">${x.sure?tr("准的"):tr("大概")}</div></div></div><div class="row"><div class="main"><div class="t">${tr("多久更新")}</div><div class="s">${tr("开着这一页时几秒一次，平时 10 分钟一次。")}</div></div></div></div>
    ${a.length>1?`<details class="more"><summary><div class="sec"><span>${tr("每天的数")}</span><span class="chev">›</span></div></summary><div class="group">${a.slice().reverse().slice(0,60).map(([d,v])=>`<div class="row"><div class="main"><div class="t">${d}</div></div><span class="s">${esc(show(x.unit,v))}</span></div>`).join("")}</div></details>`:""}`,el=>reading(el,x),over)}
