/* the page itself: draws everything (render), follows the address, reads the board's data and keeps it current; the entry the page loads */
import {$, ICON, S, STATE, TABS, WIDE, ago, api, ask, bar, draft, esc, loadWords, openPage, orig, pending, seg, toast, tr,cut} from "./core.js";
import {addr, chatView, loadUsage, overviewView, quotaStrip, took} from "./overview.js";
import {docsView, drawGraph, structureView} from "./structure.js";
import {SH, openTask} from "./sheets.js";
import {grow, settle, slashMenu} from "./events.js";
import "./events.js";  /* its listeners: loaded with the page even where page.js names none of it */
import {askFeedback} from "./feedback.js";
import {phoneCard} from "./remote.js";
import {updatedCard} from "./update.js";
import {firstLanguage, firstRunView} from "./firstrun.js";

/* a kind of project with its own page (a chat project: chat.js, his decision 38) registers it here: {page() the phone's
   screen, desk() the computer's right-hand column}. This page never imports such a file (chatproj.py puts it on the page), so the
   dependency goes one way. A software project has no entry: the tabs below. */
export const KIND_VIEWS={};
const kindView=()=>KIND_VIEWS[S.proj?.kind];
/* what is on screen: a phone shows one screen; a computer shows the project list, the chat and one right-hand tab together */
const shows=x=>x==="home"?(WIDE.matches||S.view==="home"):x==="chat"?(S.view==="project"&&(WIDE.matches||S.tab==="chat")):(S.view==="project"&&S.tab===x);
WIDE.addEventListener("change",()=>{if(WIDE.matches&&S.tab==="chat")S.tab="overview";render();route()});
const atEnd=m=>!m||m.scrollHeight-m.scrollTop-m.clientHeight<80;
export function render(force){
  const a=$("#app");const m=$("#msgs");
  const stick=atEnd(m);  /* at the end of the chat: stay at the end as lines arrive */
  const off=S.online?"":`<div class="offline">${S.trouble?esc(S.trouble):tr("连不上电脑上的看板服务，正在重试…")}</div>`;
  const html=off+(WIDE.matches?deskView():S.view==="home"?homeView():projectView());
  /* what he types belongs to him, not to the page: the redraw never writes a field's value, focused or not (a field is filled only when it first appears) */
  Idiomorph.morph(a,html,{morphStyle:"innerHTML",callbacks:{
    beforeNodeMorphed:(o)=>!(o.nodeType===1&&o.hasAttribute("data-keep")),
    beforeAttributeUpdated:(attr,el)=>!((attr==="value"||attr==="checked")&&/^(INPUT|TEXTAREA|SELECT)$/.test(el.tagName))&&!(attr==="open"&&el.tagName==="DETAILS")&&!(attr==="style"&&el.id==="say")}});
  a.querySelectorAll(".scroll[id]").forEach(el=>{if(!el._seen){el._seen=1;el.scrollTop=S.sp[el.id]||0}});
  scrolled();
  const t=$("#say");if(t){if(!t._seen){t._seen=1;t.value=draft.get()}grow(t);slashMenu()}
  const mm=$("#msgs");if(mm&&(stick||force||!mm._seen)){mm._seen=1;mm.scrollTop=mm.scrollHeight}
  chatEnd();
  a.querySelectorAll("[data-graph]").forEach(drawGraph);
  const gf=$("#g-full");if(gf)drawGraph(gf);
}
/* away from the end of the chat: the round arrow that brings him back to it shows */
function chatEnd(){$("#app").classList.toggle("up",!atEnd($("#msgs")))}
/* the large title folds into the bar as he scrolls, as in iOS */
function scrolled(){const sc=[...document.querySelectorAll("#app .scroll")].find(x=>x.offsetParent);const a=$("#app");a.classList.toggle("scrolled",!!sc&&sc.scrollTop>40)}
document.addEventListener("scroll",e=>{const el=e.target;if(el.id==="msgs")return chatEnd();if(el.classList&&el.classList.contains("scroll")&&el.id){S.sp[el.id]=el.scrollTop;if(el.closest("#app"))scrolled()}},true);
/* computer: projects | chat | overview, structure, documents side by side, as three panes with a gap like iPad's split
   view. Dragging a line between two panes changes their widths, kept in this browser; a double click puts it back.
   The widths live here while dragging, so a redraw mid-drag draws them where his mouse is. */
const DESK=(()=>{try{return JSON.parse(localStorage.getItem("flow3-desk"))||{}}catch(e){return {}}})();
const desk=(l,m,r)=>`<div class="desk" style="${DESK.l?`--dl:${DESK.l}px;`:""}${DESK.r?`--dr:${DESK.r}px`:""}">${l}<div class="dsplit" data-split="l" title="${tr("拖动改宽窄，双击复原")}"></div>${m}<div class="dsplit" data-split="r" title="${tr("拖动改宽窄，双击复原")}"></div>${r}</div>`;
const keepDesk=()=>{try{localStorage.setItem("flow3-desk",JSON.stringify(DESK))}catch(e){}};
document.addEventListener("pointerdown",e=>{const s=e.target.closest(".dsplit");if(!s||e.button)return;e.preventDefault();
  const side=s.dataset.split,d=s.parentNode,pane=d.querySelector(side==="l"?".dleft":".dright"),other=d.querySelector(side==="l"?".dright":".dleft");
  const x0=e.clientX,w0=pane.getBoundingClientRect().width,room=d.clientWidth-32-320-other.getBoundingClientRect().width,min=side==="l"?200:360;
  s.classList.add("on");s.setPointerCapture(e.pointerId);document.body.style.cursor="col-resize";
  const move=ev=>{const w=Math.round(Math.max(min,Math.min(room,w0+(side==="l"?1:-1)*(ev.clientX-x0))));DESK[side]=w;d.style.setProperty(side==="l"?"--dl":"--dr",w+"px")};
  const up=()=>{s.classList.remove("on");document.body.style.cursor="";s.removeEventListener("pointermove",move);keepDesk()};
  s.addEventListener("pointermove",move);s.addEventListener("pointerup",up,{once:true});s.addEventListener("pointercancel",up,{once:true})});
document.addEventListener("dblclick",e=>{const s=e.target.closest(".dsplit");if(!s)return;delete DESK[s.dataset.split];keepDesk();
  s.parentNode.style.removeProperty(s.dataset.split==="l"?"--dl":"--dr")});
function deskView(){
  const H=S.home,ps=H?H.projects:[];const needs=ps.flatMap(p=>p.needs.map(t=>({p,t})));
  let l=`<aside class="dleft"><div class="nav"><h1 style="text-align:left"><span class="brand"><img src="/logo.svg" alt=""><span class="wm" role="img" aria-label="flow"></span></span></h1><div class="side r"><button class="navbtn" data-act="settings">${tr("看板设置")}</button></div></div><div class="scroll" id="sc-dleft"><div class="pad">`;
  if(ps.length)l+=quotaStrip();
  if(!H)l+=`<div class="empty">${tr("载入中…")}</div>`;
  if(needs.length)l+=`<div class="sec">${tr("待你处理")}</div>`+needs.map(({p,t})=>`<button class="needs" style="display:block;width:calc(100% - 24px);margin:6px 12px;text-align:left" data-open="${esc(p.id)}" data-task="${esc(t.id)}"><b>${orig(t)}${esc(p.name)} · ${esc(t.title)}</b><div class="s">${esc(t.needs)}</div></button>`).join("");
  if(ps.length)l+=notices()+projSec()+groups(ps,false,"margin:0 12px")+`<button class="btn plain" data-act="add" style="width:calc(100% - 24px);margin:12px">＋ ${tr("添加项目")}</button>`;
  l+=`</div></div></aside>`;
  const P=S.proj;
  if(H&&!ps.length)return `<div class="desk">${l}<main class="dmid" style="margin-left:6px"><div class="scroll" id="sc-first"><div class="pad first">${firstHome()}</div></div></main></div>`;
  if(!P)return desk(l,`<main class="dmid"><div class="empty" style="margin:auto">${S.pid?tr("载入中…"):tr("左边选一个项目，或者添加一个。")}</div></main>`,`<section class="dright"></section>`);
  const m=`<main class="dmid"><div class="nav"><div class="side"></div><h1>${esc(P.name)}</h1><div class="side r"><button class="navbtn" data-act="psettings">${tr("项目设置")}</button></div></div>${chatView()}</main>`;
  if(kindView())return desk(l,m,`<section class="dright">${kindView().desk()}</section>`);
  const tabs=TABS.filter(([k])=>k!=="chat");const tab=S.tab==="chat"?"overview":S.tab;
  const r=`<section class="dright"><div class="nav">${seg(tabs,tab,"data-tab","flex:1;margin:0")}</div><div class="scroll" id="sc-r-${tab}${tab==="structure"?"-"+S.sview:""}"><div class="pad">${VIEWS[tab]()}</div></div></section>`;
  return desk(l,m,r)}
/* 「全部项目」 with 编辑 on its right, as in iOS lists: in edit mode each project gets a red minus that takes it off the
   board (the same removal as in its settings: its AI stopped first, no file deleted, asked first) */
function projSec(){return `<div class="sec"><span>${tr("全部项目")}</span>${S.home?.projects?.length?`<button class="secbtn" data-act="editp">${S.editP?tr("完成"):tr("编辑")}</button>`:""}</div>`}
export async function removeProject(id){const p=(S.home?.projects||[]).find(x=>x.id===id);
  if(!await ask(tr("从看板上移除「{p}」？电脑上的文件都不会删，以后能再添加回来。",{p:p?p.name:id}),tr("移除"),true))return false;
  const r=await api("/api/remove",{p:id});if(r.result==="not stopped"){toast(tr("它的 AI 没停下来，先没移除：在终端里关掉它，或过一会儿再试"));return false}
  if(id===S.pid)openPage(null);await loadHome();render();return true}
/* the projects, software ones first, then 「聊天」: the chat projects (his decision 38) */
function groups(ps,chev,style){const st=style?` style="${style}"`:"",dev=ps.filter(p=>p.kind!=="chat"),chat=ps.filter(p=>p.kind==="chat");
  return (dev.length?`<div class="group"${st}>`+dev.map(p=>projectRow(p,chev)).join("")+`</div>`:"")
    +(chat.length?`<div class="sec">${tr("聊天")}</div><div class="group"${st}>`+chat.map(p=>projectRow(p,chev)).join("")+`</div>`:"")}
function projectRow(p,chev){if(S.editP)return `<div class="row prow-edit"><button class="minus" data-rmp="${esc(p.id)}" aria-label="${tr("移除")}"><i></i></button><div class="main"><div class="t">${esc(p.name)}</div><div class="s">${esc(p.path||"")}</div></div></div>`;
  const open=p.tasks.filter(t=>!["done","stopped"].includes(t.state));const cur=open[0];
  const sub=p.kind==="chat"?(p.running?tr("AI 正在回答…"):p.last?`${p.last.name} · ${ago(p.last.last)}`:tr("还没有对话"))
    :!p.flow?(p.gone?tr("找不到它的文件夹：搬走了、改了名，或外接盘没插上"):tr("还没接入 flow")):p.translating?tr("正在翻译…"):p.running?tr("AI 正在做事…"):cur?tr("{a}：{b}",{a:STATE[cur.state]?.[0]||cur.state,b:cur.line}):tr("没有进行中的任务");
  return `<button class="row${!chev&&p.id===S.pid?" sel":""}" data-open="${esc(p.id)}" title="${esc(p.path||"")}"><div class="main"><div class="t">${esc(p.name)}</div><div class="s">${esc(sub)}</div>${cur?bar(cur):""}</div>${p.running?`<span class="pill p-blue">${tr("在做")}</span>`:""}${chev?`<span class="chev">›</span>`:""}</button>`}
/* what the home page says, the same on a phone and a computer: each view only decides where it stands. notices: flow was
   updated, a phone can be used too, may problems be told to its makers; firstHome: no project yet, the three steps */
const notices=()=>updatedCard()+(S.home.projects.length?phoneCard():"")+(S.home.feedback==null?askFeedback():"");
const firstHome=()=>firstRunView()+(S.home.guide?notices():"");  /* one question at a time */
function homeView(){
  const H=S.home;
  const ps=H?H.projects:[];
  const needs=ps.flatMap(p=>p.needs.map(t=>({p,t})));
  let h=`<div class="nav"><div class="side"><span class="brand"><img src="/logo.svg" alt=""><span class="wm" role="img" aria-label="flow"></span></span></div><h1><span class="ttl">${tr("项目")}</span></h1><div class="side r"><button class="navbtn" data-act="settings">${tr("看板设置")}</button></div></div><div class="scroll" id="sc-home"><div class="pad">
  <div class="large">${tr("项目")}</div>`+(ps.length?quotaStrip():"");
  if(!H)h+=`<div class="empty">${tr("载入中…")}</div>`;
  if(needs.length){h+=`<div class="sec">${tr("待你处理")}</div>`;
    h+=needs.map(({p,t})=>`<button class="needs" style="display:block;width:calc(100% - 32px);text-align:left" data-open="${esc(p.id)}" data-task="${esc(t.id)}"><b>${orig(t)}${esc(p.name)} · ${esc(t.title)}</b><div class="s">${esc(t.needs)}</div></button>`).join("")}
  if(H)h+=ps.length?notices()+projSec()+groups(ps,true)+`<button class="btn plain" data-act="add">＋ ${tr("添加项目")}</button><div class="explain">${tr("添加后，AI 会先把整个项目读一遍，整理出约定、模块和类，再告诉你它发现了什么。")}</div>`:firstHome();
  return h+`</div></div>`}
const VIEWS={overview:overviewView,structure:structureView,docs:docsView};
const tabTitle=k=>(TABS.find(t=>t[0]===k)||[,""])[1];
function projectView(){
  if(kindView())return kindView().page();
  const P=S.proj;const name=P?P.name:"";const chat=S.tab==="chat";
  /* the bar's title: the large title once it has scrolled away (the chat has no large title: the project's name) */
  const big=S.tab==="overview"?name:tabTitle(S.tab);
  let h=`<div class="nav${chat?" solid":""}"><div class="side"><button class="navbtn" data-act="home" aria-label="${tr("返回项目列表")}">‹ ${tr("项目")}</button></div><h1><span class="ttl">${esc(chat?name:big)}</span></h1><div class="side r"><button class="navbtn" data-act="psettings" >${tr("项目设置")}</button></div></div>`;
  if(!P)return h+`<div class="scroll" id="sc-wait"><div class="empty">${tr("载入中…")}</div></div>`+tabbar();
  if(chat)h+=chatView();
  else h+=`<div class="scroll" id="sc-${S.tab}${S.tab==="structure"?"-"+S.sview:""}"><div class="pad">${S.tab!=="overview"?`<div class="cap">${esc(name)}</div>`:""}<div class="large">${esc(big)}</div>${VIEWS[S.tab]()}</div></div>`;
  return h+tabbar()}
function tabbar(){return `<nav class="tabbar">`+TABS.map(([k,t])=>`<button class="${S.tab===k?"on":""}" data-tab="${k}" aria-label="${t}">${ICON[k]}<span>${t}</span></button>`).join("")+`</nav>`}
/* ---------- data ---------- */
export async function loadHome(){try{S.home=await api("/api/home");S.online=true;if(!S.home.settings.chosen&&!S.home.projects.length)await firstLanguage()}catch(e){cut(e)}if(shows("home"))render()}
export async function loadProject(){
  try{const p=await api(`/api/project?p=${encodeURIComponent(S.pid)}`);S.proj=p;S.running=p.running;S.online=true}
  catch(e){if(e.message==="no such project"){openPage(null);return}cut(e)}
  await loadChat(true)}
export async function loadChat(reset){
  if(!S.pid)return;if(reset){S.chat=[];S.chatN=0}
  /* two reads can be on their way at once (the heartbeat, opening a chat): an answer counted from a place another one
     already moved past would add the same lines again, so it is dropped */
  try{const since=S.chatN,r=await api(`/api/chat?p=${encodeURIComponent(S.pid)}&since=${since}`);if(!r.reset&&since!==S.chatN)return;
    if(r.reset)S.chat=r.entries;else if(r.entries.length)S.chat=S.chat.concat(r.entries);S.chatN=r.next;const had=pending.get();settle();
    const wch=JSON.stringify(r.with)!==JSON.stringify(S.with)||JSON.stringify(r.queue||[])!==JSON.stringify(S.queue);S.with=r.with;S.queue=r.queue||[];
    const changed=wch||r.reset||r.entries.length||S.running!==r.running||S.open!==r.open||S.handover!==r.handover||had!==null&&!pending.get();S.running=r.running;S.began=Date.now()-r.took*1000;S.open=r.open;S.handover=r.handover;
    if(S.view==="project"&&(reset||changed))render(reset)
  }catch(e){}}
let beat=null;
setInterval(()=>{const t=document.getElementById("took");if(t)t.textContent=took()},1000);
function heartbeat(){clearTimeout(beat);beat=setTimeout(()=>{tick();heartbeat()},document.hidden?8000:(S.running?1000:2000))}
async function tick(){
  if(S.ticking)return;S.ticking=true;/* one tick at a time; reads give up after 15 s, so it always ends */
  try{const pid=S.pid;const r=await api(`/api/version${pid&&!shows("home")?`?p=${encodeURIComponent(pid)}`:""}`);const was=S.online;S.online=true;if(!was)render();
    if(r.page&&S.page&&r.page!==S.page)return location.reload();S.page=r.page;
    if(r.v!==S.ver){S.ver=r.v;/* the first answer counts too: something may have changed between the page's own load and now */
      if(shows("home"))S.home=await api("/api/home").catch(()=>S.home);if(pid)S.proj=await api(`/api/project?p=${encodeURIComponent(pid)}`).catch(()=>S.proj);render();if(pid)await loadChat()}
  }catch(e){const was=S.online+S.trouble;cut(e);if(was!==S.online+S.trouble)render()}
  finally{S.ticking=false}}
document.addEventListener("visibilitychange",()=>{if(!document.hidden)tick();heartbeat()});
/* the address says which project (path) and which tab (hash); only the tab can change inside a page. A tab it does not
   know (an old address) opens the overview. */
async function route(){
  const m=location.hash.match(/^#(\w+)(?::(\w+))?(?:@([^/]+))?(?:\/(.+))?/);  /* #<tab>[:<structure page>][@<task the overview follows>][/<task to open>] */
  if(S.pid){let tab=m?.[1]||"overview";
    if(!TABS.some(t=>t[0]===tab))tab="overview";if(WIDE.matches&&tab==="chat")tab="overview";
    const sv=tab==="structure"?(["mods","classes","health"].includes(m?.[2])?m[2]:"mods"):S.sview;
    const of=m?.[3]?decodeURIComponent(m[3]):S.ofocus;const first=!S.proj;if(S.tab!==tab||S.sview!==sv||S.ofocus!==of||first){S.tab=tab;S.sview=sv;S.ofocus=of;render()}
    if(first)await loadProject();
    if(m?.[4])history.replaceState({sd:SH.stack.length,n:history.state?.n||0},"",addr());
    if(m?.[4])openTask(decodeURIComponent(m[4]))}
  if(shows("home")&&!S.home)await loadHome();
  if(WIDE.matches&&!S.pid&&S.home?.projects?.length){const ps=S.home.projects;openPage((ps.find(p=>p.needs.length)||ps[0]).id,"overview")}}
window.addEventListener("hashchange",route);
(async function start(){
  if(location.search.includes("token="))history.replaceState({sd:0,n:0},"",location.pathname+location.hash);
  await loadWords();await route();heartbeat();loadUsage();setInterval(()=>{if(!document.hidden)loadUsage()},60000)})();
