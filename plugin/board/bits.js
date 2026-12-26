/* small drawn pieces every page uses: a message, a yes/no, a pill, a progress bar, a segment control, a ring, the clipboard */
import {$, esc} from "./core.js";
import {STATE, tr} from "./words.js";

export function toast(t){const e=$("#toast");e.textContent=t;e.classList.add("show");clearTimeout(e._t);e._t=setTimeout(()=>e.classList.remove("show"),2200)}
/* yes/no drawn like an iOS alert (the browser's own box shows the board's address on top); resolves true on the right button */
export function ask(text,ok,danger){return new Promise(res=>{const bg=document.createElement("div");bg.className="alert-bg";
  bg.innerHTML=`<div class="alert" role="alertdialog"><div class="am">${esc(text)}</div><div class="ab"><button data-a="0">${tr("取消")}</button><button data-a="1" class="${danger?"red":"bold"}">${esc(ok||tr("好"))}</button></div></div>`;
  document.body.append(bg);requestAnimationFrame(()=>bg.classList.add("show"));
  bg.addEventListener("click",e=>{e.stopPropagation();const b=e.target.closest("[data-a]");if(!b)return;bg.classList.remove("show");setTimeout(()=>bg.remove(),200);res(b.dataset.a==="1")})})}
export function pill(state,map=STATE){const [t,c]=map[state]||[state||"—","p-gray"];return `<span class="pill ${c}">${esc(t)}</span>`}
export function bar(k){if(!k.total)return"";const p=Math.round(100*Math.min(k.done,k.total)/k.total);return `<div class="bar" aria-label="${p}%"><i style="width:${p}%"></i></div><div class="s" style="font-size:12px;margin-top:4px">${tr("第 {a} / {b} 步",{a:k.done,b:k.total})}</div>`}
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
export function ring(pct,size,width,label="",col="var(--blue)",font=size*.25){const m=size/2,r=m-width/2-3.5*(size>40),c=2*Math.PI*r,v=pct==null?0:Math.max(0,Math.min(100,pct));
  return `<svg width="${size}" height="${size}" viewBox="0 0 ${size} ${size}" aria-hidden="true"><circle cx="${m}" cy="${m}" r="${r}" fill="none" stroke="var(--line)" stroke-width="${width}"/><circle cx="${m}" cy="${m}" r="${r}" fill="none" stroke="${pct==null?"var(--gray)":col}" stroke-width="${width}" stroke-linecap="round" stroke-dasharray="${c*v/100} ${c}" transform="rotate(-90 ${m} ${m})"/>${label?`<text x="${m}" y="${m+font*.36}" text-anchor="middle" font-size="${font}" fill="currentColor">${label}</text>`:""}</svg>`}
/* one gauge as a line of a list: the ring with its number, what it measures, a line under it */
export const dial=(pct,col,t,sub="")=>`<div class="row dial">${ring(pct,52,5,pct==null?"—":Math.round(pct)+"%",col)}<div class="main"><div class="t">${esc(t)}</div>${sub?`<div class="s">${esc(sub)}</div>`:""}</div></div>`;
/* a ring cut into parts ([how many, colour], in order), with something drawn or written in its middle (an svg piece); null: nothing known, all gray */
export function parts(segments,size,width,middle){const m=size/2,r=m-width/2,c=2*Math.PI*r,all=(segments||[]).filter(([n])=>n>0),sum=all.reduce((a,[n])=>a+n,0),gap=all.length>1?2:0;let at=0;
  const arc=(n,col)=>{const len=c*n/sum,p=`<circle class="part" data-n="${n}" cx="${m}" cy="${m}" r="${r}" fill="none" stroke="${col}" stroke-width="${width}" stroke-dasharray="${Math.max(1.5,len-gap)} ${c}" stroke-dashoffset="${-at}" transform="rotate(-90 ${m} ${m})"/>`;at+=len;return p};
  return `<svg width="${size}" height="${size}" viewBox="0 0 ${size} ${size}" aria-hidden="true">${sum?all.map(([n,col])=>arc(n,col)).join(""):`<circle cx="${m}" cy="${m}" r="${r}" fill="none" stroke="var(--line)" stroke-width="${width}"/>`}${middle}</svg>`}
/* one line of a list of steps, the first is 0; at: the step he is on. sub: a line under it */
export const step=(n,at,t,sub="")=>`<div class="row"><div class="main"><div class="t" style="${n>at?"color:var(--sub)":""}">${n+1}. ${t}</div>${sub?`<div class="s">${sub}</div>`:""}</div><span class="pill ${n<at?"p-green":n===at?"p-blue":"p-gray"}">${n<at?tr("好了"):n===at?tr("现在做"):tr("等一下")}</span></div>`;
