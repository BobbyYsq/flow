/* the island: the one small bar on top of the chat (module board-page), a black capsule that floats over it. Folded: who
   answers, a ring for that AI's quota and one for how full the chat is. A tap lets the whole shape grow into the details;
   another tap, one beside it or Esc folds it. When something needs him (the chat is long enough to change, the quota is
   nearly gone) that ring turns orange and it unfolds by itself, once per chat and reason. The numbers come in ready: the
   chat's length and advice from scripts/chatlength.py, the quota rows from overview.js. */
import {$, S, esc, ring, said, tr} from "./core.js";
import {render} from "./page.js";

const KEY="flow3-island",QUOTA_LINE=90;  /* the same 90% at which a quota ring turns red */
let open=false;

/* The shape. Both layouts are always in the page; the one shown gives the frame its size, and the frame is moved from the
   size it has now to that one on a spring: width, height and corners together. Every value is computed from the spring
   itself, so a tap in the middle of a move goes on from where it is, at the speed it has. The layouts only fade (island.css). */
let move=null;  /* the move under way: {began, from, to, speed, zeta} for [width, height, corner] */
const W0=2*Math.PI/.42,still=matchMedia("(prefers-reduced-motion:reduce)");
function spot(m,i,t){const wd=W0*Math.sqrt(1-m.zeta**2),x0=m.from[i]-m.to[i],a=m.zeta*W0,b=(m.speed[i]+a*x0)/wd,e=Math.exp(-a*t),C=Math.cos(wd*t),N=Math.sin(wd*t);
  return [m.to[i]+e*(x0*C+b*N),e*((b*wd-a*x0)*C-(x0*wd+a*b)*N)]}  /* where it is after t seconds, and how fast */
const shape=el=>[el.offsetWidth,el.offsetHeight,parseFloat(getComputedStyle(el).borderTopLeftRadius)];
function setOpen(v){
  const el=$(".island");if(v===open||!el){open=v;return}
  const t=move?(performance.now()-move.began)/1000:0,now=move?[0,1,2].map(i=>spot(move,i,t)):null;
  el.getAnimations().forEach(a=>a.cancel());
  const from=now?now.map(x=>x[0]):shape(el),speed=now?now.map(x=>x[1]):[0,0,0];
  open=v;render();move=null;
  if(still.matches)return;
  const m=move={began:performance.now(),from,to:shape(el),speed,zeta:v?.74:.86},end=.7,n=42;
  const run=el.animate(Array.from({length:n+1},(_,k)=>{const [w,h,r]=[0,1,2].map(i=>spot(m,i,k/n*end)[0]);return {width:w+"px",height:Math.max(0,h)+"px",borderRadius:Math.max(0,r)+"px"}}),{duration:end*1000});
  run.onfinish=()=>{if(move===m)move=null}}
export function toggleIsland(){setOpen(!open)}
document.addEventListener("pointerdown",e=>{if(open&&!e.target.closest(".island"))setOpen(false)});
document.addEventListener("keydown",e=>{if(open&&e.key==="Escape")setOpen(false)});

/* unfolds by itself once for each new reason (a full quota window is known by the hour it comes back: the seconds
   differ from one reading to the next); what was already shown is remembered on this device (the last 60) */
function tell(reasons){
  let seen=[];try{seen=JSON.parse(localStorage.getItem(KEY))?.seen||[]}catch(e){}
  const fresh=reasons.filter(r=>!seen.includes(r));if(!fresh.length)return;
  try{localStorage.setItem(KEY,JSON.stringify({seen:[...seen,...fresh].slice(-60)}))}catch(e){}
  setTimeout(()=>setOpen(true),700)}  /* folded first, so he sees where it comes from */

const wan=n=>Math.round(n/1e4);
const ms=t=>typeof t==="number"?t*1000:Date.parse(t),when=t=>new Date(ms(t)).toLocaleString([], {month:"numeric",day:"numeric",hour:"2-digit",minute:"2-digit"});
const pc=n=>n==null?"—":Math.round(n)+"%";

/* who: the name shown and the chat's own start; quota: null or {i, name, pct, rows:[[window, used, resets_at]]};
   L: the chat's length (null when there is none); chatP: a chat project has no handover, a new chat is its 「＋」 */
export function island({name,started,quota:q,L,chatP}){
  const full=L?.known&&L.share!=null?Math.round(L.share*100):null,change=L?.level==="switch",low=q?.pct>=QUOTA_LINE;
  tell([...(change?[[S.pid,started||"","length"].join("@")]:[]),...(low?q.rows.filter(r=>r[1]>=QUOTA_LINE).map(([w,,back])=>[S.pid,q.name,w,back?Math.round(ms(back)/36e5):""].join("@")):[])]);
  const lengthCol=change?"var(--orange)":"var(--blue)";  /* a full chat is summed up and goes on: only the advice to change is a warning */
  const small=`<button class="small" data-act="island" aria-expanded="${open}" aria-label="${esc([tr("模型、额度和对话长度"),change?tr("建议换对话"):"",low?tr("额度快用完"):""].filter(Boolean).join(" · "))}"${open?" inert":""}><span class="who">${esc(name.replace(/^Claude /,""))}</span>`+
    (q?`<span class="bit">${ring(q.pct,18,3)}${pc(q.pct)}</span>`:"")+(full!=null?`<span class="bit">${ring(full,18,3,"",lengthCol)}${full}%</span>`:"")+`</button>`;
  const half=(act,big,title,lines)=>`<button class="half" ${act}>${big}<b>${title}</b>${lines.filter(Boolean).map(x=>`<small>${esc(x)}</small>`).join("")}</button>`;
  const quota=!q?"":half(`data-quota="${q.i}"`,ring(q.pct,72,7,pc(q.pct)),tr("额度"),q.rows.flatMap(([w,used,back])=>[tr("{a}：{b}",{a:w,b:used==null?"—":tr("用了 {p}%",{p:Math.round(used)})}),back?tr("{t} 恢复",{t:when(back)}):""]));
  const size=!L?"":half('data-act="chatinfo"',full!=null?ring(full,72,7,full+"%",lengthCol):`<span class="count">${L.known?tr("{n} 万字",{n:wan(L.now)}):"—"}</span>`,tr("对话长度"),
    !L.known?[said(L.why)]:[full==null?"":tr("{now} 万 / {full} 万",{now:wan(L.now),full:wan(L.full)}),tr("压缩 {n} 次",{n:L.compactions}),L.days>=1?tr("开了 {d} 天",{d:Math.floor(L.days)}):tr("开了 {h} 小时",{h:Math.floor(L.days*24)})]);
  const advice=change?`<div class="advice"><span>${esc(said(L.why))}${chatP?" "+esc(tr("点「＋」开一个新对话。")):""}</span>${chatP?"":`<button data-act="handover">${tr("交接")}</button>`}</div>`:"";
  return `<div class="isle"><div class="island${open?" open":""}">${small}<div class="big"${open?"":" inert"}><button class="who" data-act="model">${esc(name)}<span class="chev">›</span></button><div class="halves">${quota}${size}</div>${advice}<button class="shut" data-act="island" aria-label="${esc(tr("收起"))}"><i></i></button></div></div></div>`}
