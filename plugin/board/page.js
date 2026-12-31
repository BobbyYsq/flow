/* the page itself: draws everything (render), follows the address, reads the board's data and keeps it current; the entry the page loads */
import {$, api, cut, draft, esc, ICON, S, WIDE} from "./core.js";
import {BONES, outline, opened, openPage, page, tabbar} from "./opening.js";
import {ago, loadWords, orig, STATE, TABS, tr} from "./words.js";
import {bar, seg} from "./bits.js";
import {loadHome, loadProject, onPage, refresh, render, shows} from "./data.js";
import {SH} from "./sheet.js";
import {addr, arrive, OPEN} from "./nav.js";
import {docsView} from "./docs.js";
import {grow, settle, slashMenu} from "./compose.js";
import {askFeedback} from "./feedback.js";
import {firstLanguage, firstRunView} from "./firstrun.js";
import {drawGraph} from "./map.js";
import {overviewView} from "./overview.js";
import {loadUsage, quotaStrip} from "./quota.js";
import {phoneCard} from "./remote.js";
import {structureView, SVIEWS} from "./structure.js";
import {chatView, needsList, older, tail, took} from "./talk.js";
import {openTask} from "./task.js";
import {asking, notice} from "./notices.js";
import {tellNews, updatedCard} from "./update.js";
import {helpBtn} from "./guide.js";
import {goOn} from "./lesson.js";
import "./events.js";  /* its listeners: loaded with the page, named by nothing */

/* a kind of project with its own page (a chat project: chat.js, his decision 38) registers it here: {page() the phone's
   screen, desk() the computer's right-hand column}. This page never imports such a file (chatproj.py puts it on the page), so the
   dependency goes one way. A software project has no entry: the tabs below. */
export const KIND_VIEWS={};
const kindView=()=>KIND_VIEWS[S.proj?.kind];
WIDE.addEventListener("change",()=>{if(WIDE.matches&&S.tab==="chat")S.tab="overview";render();route()});
const atEnd=m=>!m||m.scrollHeight-m.scrollTop-m.clientHeight<80;
function draw(force){
  const a=$("#app");const m=$("#msgs");
  const stick=atEnd(m);  /* at the end of the chat: stay at the end as lines arrive */
  if(!m||stick&&m.childElementCount>400)tail();  /* come to the chat, or long at its end: only its last part */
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
  chatEnd();older();
  a.querySelectorAll("[data-graph]").forEach(drawGraph);
  const gf=$("#g-full");if(gf)drawGraph(gf);
}
/* away from the end of the chat: the round arrow that brings him back to it shows */
function chatEnd(){$("#app").classList.toggle("up",!atEnd($("#msgs")))}
/* the large title folds into the bar as he scrolls, as in iOS */
function scrolled(){const sc=[...document.querySelectorAll("#app .scroll")].find(x=>x.offsetParent);const a=$("#app");a.classList.toggle("scrolled",!!sc&&sc.scrollTop>40)}
document.addEventListener("scroll",e=>{const el=e.target;if(el.id==="msgs"){older();return chatEnd()}if(el.classList&&el.classList.contains("scroll")&&el.id){S.sp[el.id]=el.scrollTop;if(el.closest("#app"))scrolled()}},true);
/* computer: projects | chat | overview, structure, documents side by side, as three panes with a gap like iPad's split
   view. Dragging a line between two panes changes their widths, kept in this browser; a double click puts it back.
   The widths live here while dragging, so a redraw mid-drag draws them where his mouse is. */
const DESK=(()=>{try{return JSON.parse(localStorage.getItem("flow3-desk"))||{}}catch(e){return {}}})();
const desk=(l,m,r)=>`<div class="desk" style="${DESK.l?`--dl:${DESK.l}px;`:""}${DESK.r?`--dr:${DESK.r}px`:""}">${l}<div class="dsplit" data-split="l" title="${tr("拖动改宽窄，双击复原")}"></div>${m}<div class="dsplit" data-split="r" title="${tr("拖动改宽窄，双击复原")}"></div>${r}</div>`;
const keepDesk=()=>{try{localStorage.setItem("flow3-desk",JSON.stringify(DESK))}catch(e){}};
document.addEventListener("pointerdown",e=>{const s=e.target.closest(".dsplit");if(!s||e.button)return;e.preventDefault();
  const side=s.dataset.split,d=s.parentNode,pane=d.querySelector(side==="l"?".dleft":".dright"),other=d.querySelector(side==="l"?".dright":".dleft");
  const least=el=>parseFloat(getComputedStyle(el).minWidth),gaps=32;  /* how narrow a pane may be: desk.css says */
  const x0=e.clientX,w0=pane.getBoundingClientRect().width,room=d.clientWidth-gaps-least(d.querySelector(".dmid"))-other.getBoundingClientRect().width,min=least(pane);
  s.classList.add("on");s.setPointerCapture(e.pointerId);document.body.style.cursor="col-resize";
  const move=ev=>{const w=Math.round(Math.max(min,Math.min(room,w0+(side==="l"?1:-1)*(ev.clientX-x0))));DESK[side]=w;d.style.setProperty(side==="l"?"--dl":"--dr",w+"px")};
  const up=()=>{s.classList.remove("on");document.body.style.cursor="";s.removeEventListener("pointermove",move);keepDesk()};
  s.addEventListener("pointermove",move);s.addEventListener("pointerup",up,{once:true});s.addEventListener("pointercancel",up,{once:true})});
document.addEventListener("dblclick",e=>{const s=e.target.closest(".dsplit");if(!s)return;delete DESK[s.dataset.split];keepDesk();
  s.parentNode.style.removeProperty(s.dataset.split==="l"?"--dl":"--dr")});
/* the home page's list, the same on a phone and in the computer's left pane: only the margins differ (m: at each side) */
function homeList(ps,m,chev){let h=ps.length?quotaStrip():"";
  if(!S.home)return h+`<div class="empty">${tr("载入中…")}</div>`;
  const needs=ps.flatMap(p=>p.needs.map(t=>({p,t})));
  if(needs.length)h+=`<div class="sec">${tr("待你处理")}</div>`+needsList(needs,m);
  if(ps.length)h+=notices()+projSec()+groups(ps,chev,m)+`<button class="btn plain" data-act="add" style="width:calc(100% - ${2*m}px);margin:${m}px">＋ ${tr("添加项目")}</button>`;
  return h}
function deskView(){
  const H=S.home,ps=H?H.projects:[];
  const l=`<aside class="dleft"><div class="nav"><h1 style="text-align:left"><span class="brand"><img src="/logo.svg" alt=""><span class="wm" role="img" aria-label="flow"></span></span></h1><div class="side r">${helpBtn()}<button class="navbtn" data-act="settings">${tr("看板设置")}</button></div></div><div class="scroll" id="sc-dleft"><div class="pad">${homeList(ps,12,false)}</div></div></aside>`;
  const P=S.proj;
  if(H&&!ps.length&&!S.pid)return `<div class="desk">${l}<main class="dmid" style="margin-left:6px"><div class="scroll" id="sc-first"><div class="pad first">${firstHome()}</div></div></main></div>`;
  if(!P)return desk(l,`<main class="dmid"><div class="empty" style="margin:auto">${S.pid?tr("载入中…"):tr("左边选一个项目，或者添加一个。")}</div></main>`,`<section class="dright"></section>`);
  const m=`<main class="dmid"><div class="nav"><div class="side"></div><h1>${esc(P.name)}</h1><div class="side r"><button class="navbtn" data-act="psettings">${tr("项目设置")}</button></div></div>${chatView()}</main>`;
  if(kindView())return desk(l,m,`<section class="dright">${kindView().desk()}</section>`);
  const tabs=TABS.filter(([k])=>k!=="chat");const tab=S.tab==="chat"?"overview":S.tab;
  const r=`<section class="dright"><div class="nav">${seg(tabs,tab,"data-tab","flex:1;margin:0")}</div>${page(`<div class="scroll" id="sc-r-${tab}${tab==="structure"?"-"+S.sview:""}"><div class="pad">${S.waits?BONES:VIEWS[tab]()}</div></div>`)}</section>`;
  return desk(l,m,r)}
/* 「全部项目」 with 编辑 on its right, as in iOS lists: in edit mode each project gets a red minus that takes it off the
   board (the same removal as in its settings: its AI stopped first, no file deleted, asked first) */
function projSec(){return `<div class="sec"><span>${tr("全部项目")}</span>${S.home?.projects?.length?`<button class="secbtn" data-act="editp">${S.editP?tr("完成"):tr("编辑")}</button>`:""}</div>`}
/* a kind of project the list shows apart, under its own title and with its own line about what goes on: a chat project
   (his decision 38). A software project has no entry. A new kind: a line here and a page of its own (KIND_VIEWS) */
const HOME_KINDS={chat:{title:()=>tr("聊天"),line:p=>p.running?tr("AI 正在回答…"):p.last?`${p.last.name} · ${ago(p.last.last)}`:tr("还没有对话")}};
function groups(ps,chev,m){const rows=a=>a.length?`<div class="group" style="margin:0 ${m}px">`+a.map(p=>projectRow(p,chev)).join("")+`</div>`:"";
  return rows(ps.filter(p=>!HOME_KINDS[p.kind]))+Object.entries(HOME_KINDS).map(([k,v])=>[v,ps.filter(p=>p.kind===k)]).filter(([,a])=>a.length).map(([v,a])=>`<div class="sec">${v.title()}</div>`+rows(a)).join("")}
function projectRow(p,chev){if(S.editP)return `<div class="row prow-edit"><button class="minus" data-rmp="${esc(p.id)}" aria-label="${tr("移除")}"><i></i></button><div class="main"><div class="t">${esc(p.name)}</div><div class="s">${esc(p.path||"")}</div></div></div>`;
  const open=p.tasks.filter(OPEN);const cur=open[0];
  const sub=HOME_KINDS[p.kind]?HOME_KINDS[p.kind].line(p):!p.flow?(p.gone?tr("找不到它的文件夹：搬走了、改了名，或外接盘没插上"):tr("还没接入 flow")):p.translating?tr("正在翻译…"):p.running?tr("AI 正在做事…"):cur?tr("{a}：{b}",{a:STATE[cur.state]?.[0]||cur.state,b:cur.line}):tr("没有进行中的任务");
  return `<button class="row${!chev&&p.id===S.pid?" sel":""}" data-open="${esc(p.id)}" title="${esc(p.path||"")}"><div class="main"><div class="t">${esc(p.name)}</div><div class="s">${esc(sub)}</div>${cur?bar(cur):""}</div>${p.running?`<span class="pill p-blue">${tr("在做")}</span>`:""}${chev?`<span class="chev">›</span>`:""}</button>`}
/* notices: flow was
   updated, a phone can be used too, may problems be told to its makers; firstHome: no project yet, the three steps */
const notices=()=>updatedCard()+(S.home.projects.length?phoneCard():"")+(S.home.feedback==null?askFeedback():"");
const firstHome=()=>firstRunView()+(S.home.guide?notices():"");  /* one question at a time */
function homeView(){
  const H=S.home,ps=H?H.projects:[];if(!H)return outline();
  return `<div class="nav"><div class="side"><span class="brand"><img src="/logo.svg" alt=""><span class="wm" role="img" aria-label="flow"></span></span></div><h1><span class="ttl">${tr("项目")}</span></h1><div class="side r">${helpBtn()}<button class="navbtn" data-act="settings">${tr("看板设置")}</button></div></div><div class="scroll" id="sc-home"><div class="pad">
  <div class="large">${tr("项目")}</div>`+homeList(ps,16,true)+(ps.length?`<div class="explain">${tr("添加后，AI 会先把整个项目读一遍，整理出约定、模块和类，再告诉你它发现了什么。")}</div>`:firstHome())+`</div></div>`}
const VIEWS={overview:overviewView,structure:structureView,docs:docsView};
const tabTitle=k=>(TABS.find(t=>t[0]===k)||[,""])[1];
function projectView(){
  if(!S.proj)return outline({tab:S.tab,...opened()});
  if(kindView())return kindView().page();
  const name=S.proj.name;const chat=S.tab==="chat";
  /* the bar's title: the large title once it has scrolled away (the chat has no large title: the project's name) */
  const big=S.tab==="overview"?name:tabTitle(S.tab);
  let h=`<div class="nav${chat?" solid":""}"><div class="side"><button class="navbtn" data-act="home" aria-label="${tr("返回项目列表")}">‹ ${tr("项目")}</button></div><h1><span class="ttl">${esc(chat?name:big)}</span></h1><div class="side r">${helpBtn()}<button class="navbtn" data-act="psettings" >${tr("项目设置")}</button></div></div>`;
  h+=page(chat?chatView():`<div class="scroll" id="sc-${S.tab}${S.tab==="structure"?"-"+S.sview:""}"><div class="pad">${S.tab!=="overview"?`<div class="cap">${esc(name)}</div>`:""}<div class="large">${esc(big)}</div>${S.waits?BONES:VIEWS[S.tab]()}</div></div>`);
  return h+tabbar(S.tab)}
onPage({draw,settle,firstLanguage});
let beat=null;
setInterval(()=>{const t=document.getElementById("took");if(t)t.textContent=took()},1000);
function heartbeat(){clearTimeout(beat);beat=setTimeout(()=>{tick();heartbeat()},document.hidden?8000:(S.running?1000:2000))}
/* only what the board answers, or does not, is about the connection (cut); a mistake in drawing is the page's own and
   goes on to feedback.js, which writes it down: it is never told as "the board cannot be reached" */
/* what he has written on a page that is open and not saved: flow's new page waits until he has saved or closed it (what he writes in the chat is kept: draft) */
const halfWritten=()=>[...document.querySelectorAll(".sheet textarea,.sheet input")].some(x=>x.type==="checkbox"||x.type==="radio"?false:x.value!==x.defaultValue);
async function tick(){
  if(S.ticking)return;S.ticking=true;/* one tick at a time; reads give up after 15 s, so it always ends */
  /* the project list on screen: anything new in any of them is asked for; the practice project is on no list, so it is named */
  try{const pid=S.pid,was=S.online+S.trouble;let r;
    try{r=await api(`/api/version?${new URLSearchParams({...(pid&&(!shows("home")||S.proj?.kind==="practice")?{p:pid}:{}),...asking()})}`)}catch(e){cut(e);if(was!==S.online+S.trouble)render();return}
    notice(r.told);if(!S.page)S.page=r.page;else if(r.page&&r.page!==S.page&&!halfWritten())return location.reload();
    /* a version counts as seen only once everything of it was read. The first answer counts too: something may have changed between the page's own load and now */
    if(r.v!==S.ver){if(!await refresh())return;S.ver=r.v}
    if(!S.online){S.online=true;render()}
    tellNews()
  }finally{S.ticking=false}}
document.addEventListener("visibilitychange",()=>{if(!document.hidden)tick();heartbeat()});
/* the address says which project (path) and which tab (hash); only the tab can change inside a page. A tab it does not
   know (an old address) opens the overview. */
async function route(){
  const m=location.hash.match(/^#(\w+)(?::(\w+))?(?:@([^/]+))?(?:\/(.+))?/);  /* #<tab>[:<structure page>][@<task the overview follows>][/<task to open>] */
  if(S.pid){let tab=m?.[1]||"overview";
    if(!TABS.some(t=>t[0]===tab))tab="overview";if(WIDE.matches&&tab==="chat")tab="overview";
    const sv=tab==="structure"?(Object.hasOwn(SVIEWS,m?.[2])?m[2]:"mods"):S.sview;
    const of=m?.[3]?decodeURIComponent(m[3]):S.ofocus;const first=!S.proj;if(S.tab!==tab||S.sview!==sv||S.ofocus!==of||first){S.tab=tab;S.sview=sv;S.ofocus=of;arrive(swiped)}
    if(first)await loadProject();
    if(m?.[4])history.replaceState({sd:SH.stack.length,n:history.state?.n||0},"",addr());
    if(m?.[4])openTask(decodeURIComponent(m[4]))}
  if(shows("home")&&!S.home)await loadHome();
  if(WIDE.matches&&!S.pid&&S.home?.projects?.length){const ps=S.home.projects;openPage((ps.find(p=>p.needs.length)||ps[0]).id,"overview")}}
let swiped=false;window.addEventListener("popstate",e=>{swiped=!!e.hasUAVisualTransition;setTimeout(()=>{swiped=false},100)});  /* the browser showed the way back by itself */
window.addEventListener("hashchange",route);
(async function start(){
  if(location.search.includes("token="))history.replaceState({sd:0,n:0},"",location.pathname+location.hash);
  await loadWords();await route();heartbeat();goOn();loadUsage();setInterval(()=>{if(!document.hidden)loadUsage()},60000)})();
