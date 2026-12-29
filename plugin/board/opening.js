/* from the project list into a project and back (another page load): the finger is answered at once with the outline of the page to come,
   and that page shows the same outline (early.js, then page.js) until it has its data */
import {$, esc, ICON, S, WIDE} from "./core.js";
import {TABS, tr} from "./words.js";

export const tabbar=on=>`<nav class="tabbar">`+TABS.map(([k,t])=>`<button class="${on===k?"on":""}" data-tab="${k}" aria-label="${t}">${ICON[k]}<span>${t}</span></button>`).join("")+`</nav>`;
export const BONES=`<div class="group bones">${`<div class="row"><div class="main"><i></i><i></i></div></div>`.repeat(4)}</div>`;
export const chatBones=`<div class="bones talk">${"<i></i><i></i><i></i><b></b>".repeat(3)}</div>`;
/* what a tab changes, under the bar and above the tabs: one box, so it can move as a whole while what is in it is drawn (nav.js arrive) */
export const page=html=>`<div class="page" id="page">${html}</div>`;
/* a page before its data: a project (its name; kind: one without tabs), or the list of projects when no tab is said */
export function outline({name="",tab,kind}={}){const chat=tab==="chat",big=!tab?tr("项目"):tab==="overview"?name:TABS.find(t=>t[0]===tab)?.[1]||name;
  return `<div class="nav${chat?" solid":""}"><div class="side">${tab?`<button class="navbtn" data-act="home" aria-label="${tr("返回项目列表")}">‹ ${tr("项目")}</button>`:""}</div><h1><span class="ttl">${esc(chat?name:big)}</span></h1><div class="side r"></div></div>`+page(`<div class="scroll" id="sc-wait" aria-busy="true"><div class="pad">${chat?chatBones:`<div class="large">${esc(big)}</div>${BONES}`}</div></div>`)+(tab&&!kind?tabbar(tab):"")}
/* what the page before said of this one (its name is not known yet here) */
const KEY="flow3-opening";
export function opened(){const o=JSON.parse(sessionStorage.getItem(KEY)||"null");return o&&o.pid===S.pid?{name:o.name,kind:o.kind}:{}}

let going=false;
function stay(){going=false;$(".app.next")?.remove();$("#app").classList.remove("gone")}
addEventListener("pageshow",e=>{if(e.persisted)stay()});  /* Safari's own swipe back brings this page as it was left: mid-way */
export function openPage(pid,tab="overview",task){
  const to=pid?`/p/${encodeURIComponent(pid)}#${tab}${task?"/"+encodeURIComponent(task):""}`:"/";
  if(new URL(to,location).pathname===location.pathname)return location.assign(to);  /* the page he is on: only its address changes */
  if(going)return;going=true;setTimeout(stay,8000);  /* tapped twice: once is enough; still here after 8 s: the board did not answer */
  if(WIDE.matches){document.querySelectorAll(".dleft .row[data-open]").forEach(r=>r.classList.toggle("sel",r.dataset.open===pid));return location.assign(to)}
  const p=S.home?.projects?.find(x=>x.id===pid),o={pid:pid||null,name:p?.name,kind:p?.kind},app=$("#app"),next=document.createElement("div");
  next.className="app next";next.innerHTML=outline(pid?{...o,tab}:{});
  sessionStorage.setItem(KEY,JSON.stringify({...o,path:new URL(to,location).pathname,html:next.innerHTML}));
  /* in: the new page comes over this one from the right. Back: this one leaves to the right, from where his finger left it, and the list is under it */
  if(pid){next.classList.add("in");document.body.append(next);next.offsetWidth;next.classList.remove("in")}
  else{app.before(next);app.style.transition=app.style.transform="";app.classList.add("gone")}
  setTimeout(()=>location.assign(to),240)}
