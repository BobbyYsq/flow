/* small drawn pieces every page uses: a message, a yes/no, a pill, a progress bar, a segment control, a ring, the clipboard */
import {$, esc, S} from "./core.js";
import {orig, STATE, tr} from "./words.js";

/* over the box he writes in it would hide his words: then it stands just above that */
const clear=e=>{e.style.translate="";const c=document.querySelector(".composer"),d=c?.getClientRects().length?e.getBoundingClientRect().bottom+8-c.getBoundingClientRect().top:0;if(d>0)e.style.translate=`0 ${-Math.round(d)}px`};
export function toast(t){const e=$("#toast");e.textContent=t;e.classList.add("show");clear(e);clearTimeout(e._t);e._t=setTimeout(()=>e.classList.remove("show"),2200)}
/* yes/no drawn like an iOS alert (the browser's own box shows the board's address on top); resolves true on the right button */
export function ask(text,ok,danger,no){return new Promise(res=>{const bg=document.createElement("div");bg.className="alert-bg";
  bg.innerHTML=`<div class="alert" role="alertdialog"><div class="am">${esc(text)}</div><div class="ab"><button data-a="0">${esc(no||tr("取消"))}</button><button data-a="1" class="${danger?"red":"bold"}">${esc(ok||tr("好"))}</button></div></div>`;
  document.body.append(bg);requestAnimationFrame(()=>bg.classList.add("show"));
  bg.addEventListener("click",e=>{e.stopPropagation();const b=e.target.closest("[data-a]");if(!b)return;bg.classList.remove("show");setTimeout(()=>bg.remove(),200);res(b.dataset.a==="1")})})}
export function pill(state,map=STATE){const [t,c]=map[state]||[state||"—","p-gray"];return `<span class="pill ${c}">${esc(t)}</span>`}
export function bar(k){if(!k.total)return"";const p=Math.round(100*Math.min(k.done,k.total)/k.total);return `<div class="bar" aria-label="${p}%"><i style="width:${p}%"></i></div><div class="s" style="font-size:12px;margin-top:4px">${tr("做完 {a} / {b} 步",{a:k.done,b:k.total})}</div>`}
export function seg(items,on,attr,style){const i=Math.max(0,items.findIndex(([k])=>k===on));
  return `<div class="seg" style="--n:${items.length};--i:${i};${style||""}"><span class="thumb"></span>`+items.map(([k,t])=>`<button class="${k===on?"on":""}" ${attr}="${esc(k)}">${esc(t)}</button>`).join("")+`</div>`}
/* text to the clipboard, true when it got there: the browser's clipboard where it allows (https, localhost), else the
   old select-and-copy (the board's plain http address), inside the open sheet when there is one */
export async function copyText(text){
  try{if(navigator.clipboard?.writeText){await navigator.clipboard.writeText(text);return true}}catch(_){}
  const t=document.createElement("textarea");t.value=text;t.setAttribute("readonly","");t.style.cssText="position:fixed;top:0;left:0;opacity:0";
  ([...document.querySelectorAll(".sheet")].pop()||document.body).append(t);t.select();t.setSelectionRange(0,text.length);let ok=false;try{ok=document.execCommand("copy")}catch(_){}t.remove();return ok}
export const copyFailed=()=>toast(tr("没复制上，长按文字自己选吧"));
/* how full something is, as a ring (a quota, the chat's length), with a label in its middle when there is room, in the
   colour and at the letter size (font) whoever draws it gives */
export function ring(pct,size,width,label="",col="var(--blue)",font=size*.25,middle=""){const m=size/2,r=m-width/2-3.5*(size>40),c=2*Math.PI*r,v=pct==null?0:Math.max(0,Math.min(100,pct));
  return `<svg width="${size}" height="${size}" viewBox="0 0 ${size} ${size}" aria-hidden="true"><circle cx="${m}" cy="${m}" r="${r}" fill="none" stroke="var(--line)" stroke-width="${width}"/>${pct==null?"":`<circle cx="${m}" cy="${m}" r="${r}" fill="none" stroke="${col}" stroke-width="${width}" stroke-linecap="round" stroke-dasharray="${c*v/100} ${c}" transform="rotate(-90 ${m} ${m})"/>`}${middle}${label?`<text x="${m}" y="${m+font*.36}" text-anchor="middle" font-size="${font}" fill="currentColor">${label}</text>`:""}</svg>`}
/* a ring cut into parts ([how many, colour], in order), with something drawn or written in its middle (an svg piece); null: nothing known, all gray */
export function parts(segments,size,width,middle){const m=size/2,r=m-width/2,c=2*Math.PI*r,all=(segments||[]).filter(([n])=>n>0),sum=all.reduce((a,[n])=>a+n,0),gap=all.length>1?2:0;let at=0;
  const arc=(n,col)=>{const len=c*n/sum,p=`<circle class="part" data-n="${n}" cx="${m}" cy="${m}" r="${r}" fill="none" stroke="${col}" stroke-width="${width}" stroke-dasharray="${Math.max(1.5,len-gap)} ${c}" stroke-dashoffset="${-at}" transform="rotate(-90 ${m} ${m})"/>`;at+=len;return p};
  return `<svg width="${size}" height="${size}" viewBox="0 0 ${size} ${size}" aria-hidden="true">${sum?all.map(([n,col])=>arc(n,col)).join(""):`<circle cx="${m}" cy="${m}" r="${r}" fill="none" stroke="var(--line)" stroke-width="${width}"/>`}${middle}</svg>`}
/* what a ring is about, drawn in its middle (32 across): the quota, the chat's length, the project's health, its tasks */
const GLYPH={quota:'<path d="M17.2 8.5l-6 8.6h4.3l-.9 6.4 6-8.7h-4.3z" fill="currentColor" stroke="none"/>',
  length:'<path d="M10.2 10.2h11.6a1.8 1.8 0 0 1 1.8 1.8v6a1.8 1.8 0 0 1-1.8 1.8h-6.3l-3.3 2.9v-2.9h-2a1.8 1.8 0 0 1-1.8-1.8v-6a1.8 1.8 0 0 1 1.8-1.8zM12 13.7h8M12 16.5h5"/>',
  health:'<path d="M8.5 16.5h3.5l2-4.5 3.5 9 2-4.5h4"/>',tasks:'<path d="M9.3 11.6l1.4 1.4 2.4-2.7M9.3 18.6l1.4 1.4 2.4-2.7M16 12h6.5M16 19h6.5"/>'};
/* a small number at a ring's upper right corner, as on an app's icon: how many times; ink: the letters' colour, to be read on col; without a
   number a dot: there is something for him here */
const corner=({n,col,ink})=>{if(n==null)return `<g class="corner"><circle cx="28" cy="4" r="5" fill="${col}" stroke="var(--card)" stroke-width="1.5"/></g>`;const t=n>99?"99+":String(n),w=6.5+6*t.length;
  return `<g class="corner"><rect x="${35-w}" y="-3" width="${w}" height="13" rx="6.5" fill="${col}" stroke="var(--card)" stroke-width="1.5"/><text x="${35-w/2}" y="7.1" text-anchor="middle" font-size="10" font-weight="700" fill="${ink}">${t}</text></g>`};
/* one such ring: how much of it is full (share, null: nothing to say) in its colour, or cut into parts; num: a number that matters more than the
   picture; badge: a number beside it (corner), which leaves the ring itself as it is.
   The same drawing stands under the box he writes in and, larger, at the top of its panel (look) */
export function mark(name,{share=null,col="",segments,num,badge}){const mid=(num?`<text x="16" y="20" text-anchor="middle" font-size="11" font-weight="700" fill="var(--red)">${num}</text>`:
    `<g fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"${col&&share!=null?` style="color:${col}"`:""}>${GLYPH[name]}</g>`)+(badge?corner(badge):"");
  return segments===undefined?ring(share,32,3,"",col,0,mid):parts(segments,32,3,mid)}
/* what every small panel is made of (sheet.js small), so they all look alike: on top the ring he tapped (art, or none) with one sentence and
   a line under it; then its own (body); last one button to the whole page (to: its words, what it carries) */
export const look=({art="",line,sub="",body="",to})=>`<div class="look">${art}<div class="main"><div class="lk-t">${line}</div>${sub?`<div class="s">${sub}</div>`:""}</div></div>${body}${to?`<button class="btn plain" ${to[1]}>${to[0]} ›</button>`:""}`;
/* one line of a page of settings: its picture (a name in ICON), its name, how it stands now, and a tap opens its page (act: events.js ACTS). setNow
   writes how it stands, also later, when it is known: only that word changes, softly; warn: it asks something of him */
const ICON={ai:["purple",'<circle cx="12" cy="8.4" r="3.4"/><path d="M5.6 19.4c.6-3.7 3.2-5.6 6.4-5.6s5.8 1.9 6.4 5.6"/>'],bell:["red",'<path d="M6 16.4V11a6 6 0 0 1 12 0v5.4zM4.6 16.4h14.8M10.4 19.6h3.2"/>'],
  phone:["green",'<rect x="7.4" y="3.6" width="9.2" height="16.8" rx="2.2"/><path d="M11 17.4h2"/>'],globe:["blue",'<circle cx="12" cy="12" r="8.2"/><path d="M3.8 12h16.4M12 3.8c-5 5-5 11.4 0 16.4M12 3.8c5 5 5 11.4 0 16.4"/>'],
  learn:["orange",'<path d="M12 5.6L3.4 9.8 12 14l8.6-4.2zM6.8 11.6v4.6c3 2.4 7.4 2.4 10.4 0v-4.6"/>'],talk:["teal",'<path d="M4.8 5.4h14.4v10.4h-7.6l-3.8 3.4v-3.4h-3z"/>'],
  version:["gray",'<path d="M12 4.4v10M7.8 10.4l4.2 4.2 4.2-4.2M5 19.4h14"/>'],computer:["gray",'<rect x="3.8" y="5" width="16.4" height="11.4" rx="1.8"/><path d="M8.6 19.8h6.8M12 16.4v3.4"/>']};
export const setRow=({act,icon,name,sub="",danger})=>`<button class="row" data-act="${act}">${ICON[icon]?`<span class="si" style="background:var(--${ICON[icon][0]})"><svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#fff" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${ICON[icon][1]}</svg></span>`:""}<div class="main"><div class="t"${danger?' style="color:var(--red)"':""}>${name}</div>${sub?`<div class="s">${sub}</div>`:""}</div><span class="now"></span><span class="chev">›</span></button>`;
export function setNow(page,act,text,warn){const e=page.querySelector(`[data-act="${act}"] .now`);if(!e||e.dataset.is===text+!!warn)return;e.dataset.is=text+!!warn;
  e.innerHTML=!text?"":warn?`<span class="pill p-orange">${esc(text)}</span>`:`<span>${esc(text)}</span>`;if(text&&!matchMedia("(prefers-reduced-motion:reduce)").matches)e.animate([{opacity:0},{opacity:1}],{duration:250,easing:"ease-out"})}
/* one task as a line of a list: its name, where it stands, how far it got; a tap opens it */
export const taskRow=t=>`<button class="row" data-task="${esc(t.id)}"><div class="main"><div class="t">${orig(t)}${esc(t.title)}</div><div class="s">${esc(t.line)}</div>${bar(t)}</div>${pill(t.state)}<span class="chev">›</span></button>`;
/* flow's skills as the board lists them (skills.json), and one's short name for him */
export const allSkills=()=>(S.proj?.skills||[]).flatMap(g=>g.skills);
export const skillName=n=>{const k=allSkills().find(x=>x.id===n);return k?tr(k.name):n};
/* under a step its skill: the one the plan names ("[do] …") until flow saw the step being done; then the one in use now (the last
   opened), or all that were opened (t.used: steps.py), and the plan's when it was not */
function skillLine(t,n,plan){const say=k=>k+tr("（{x}）",{x:skillName(k)}),used=t.used?.[n],on=t.building&&n===t.now;
  if(!used||!used.length&&!t.finished.includes(n))return plan?tr("要用：{x}",{x:say(plan)}):"";
  if(on)return tr("正在用：{x}",{x:say(used.at(-1))});
  return [used.length?tr("用了：{x}",{x:used.map(say).join(tr("、"))}):"",plan&&!used.includes(plan)&&t.finished.includes(n)?tr("没打开 {x}",{x:say(plan)}):""].filter(Boolean).join(tr("，"))}
/* a task's steps, each by itself (flowfiles.step): done ticked, the one being done lit, one passed over waits for a result; each with its skill */
export const stepList=t=>(t.steps||[]).length?`<div class="steps">`+t.steps.map((s,i)=>{const n=i+1,ok=t.finished.includes(n),[,plan,name]=s.match(/^(?:\[([\w-]+)\]\s*)?(.*)$/),k=skillLine(t,n,plan);
  return `<div class="stp ${ok?"done":t.started&&n===t.now&&!t.waits.includes(n)?"cur":""}"><span class="n">${ok?"✓":n}</span><div class="main"><div>${esc(name)}${t.waits.includes(n)?`<span class="s"> · ${tr("在等结果")}</span>`:""}</div>${k?`<div class="s sk">${esc(k)}</div>`:""}</div></div>`}).join("")+`</div>`:"";
/* what most need not read (a long why, another way): its name, a tap shows it; open: " open" when it starts open */
export const fold=(t,inner,open="")=>`<details class="more"${open}><summary><div class="sec"><span>${t}</span><span class="chev">›</span></div></summary>${inner}</details>`;
/* the return key of a box does what the button under it does: on a phone the keyboard may cover that button */
export const goes=(box,btn)=>{box.enterKeyHint="go";box.addEventListener("keydown",e=>{if(e.key==="Enter"&&!e.isComposing&&e.keyCode!==229){e.preventDefault();btn.click()}})};
/* one line of a list of steps, the first is 0; at: the step he is on. sub: a line under it */
export const step=(n,at,t,sub="")=>`<div class="row"><div class="main"><div class="t" style="${n>at?"color:var(--sub)":""}">${n+1}. ${t}</div>${sub?`<div class="s">${sub}</div>`:""}</div><span class="pill ${n<at?"p-green":n===at?"p-blue":"p-gray"}">${n<at?tr("好了"):n===at?tr("现在做"):tr("等一下")}</span></div>`;
