/* the board's one list of files (search, order, fold), used by both kinds of project (how-we-build: kinds both), and
   what an AI made for him (output/) as tiles under the answer that names it. Every file opens in the one viewer
   (viewer.js). */
import {api, esc, S} from "./core.js";
import {ago, docName, tr} from "./words.js";
import {ask, toast} from "./bits.js";
import {loadProject, render} from "./data.js";
import {kindName, kindOf} from "./kinds.js";
import {docUrl} from "./viewer.js";

const base=f=>(f||"").split("/").pop();
export const outputs=()=>S.proj?.outputs||[];
/* any of his files by its id, whichever list of the page has it: a chat project has only outputs, a software project all three */
export const fileOf=id=>[...(S.proj?.docs||[]),...outputs(),...others()].find(x=>x.id===id);
/* one document each: what is part of another (of: module documents) is seen inside it, never on its own */
export const wholes=items=>items.filter(x=>!x.of);
const outName=d=>d.title||base(d.id);
/* every row of a document looks the same: its name; under it what kind it is, when it changed, the languages it has
   when it has more than one, and how many appendices and pictures it carries */
const appendices=d=>(d.parts||[]).filter(id=>fileOf(id)&&!fileOf(id).copy).length;
function docSub(d){const langs=d.text?[d.own,...Object.keys(d.langs||{}).filter(x=>x!==d.own)]:[];
  const lang=langs.length>1?langs.join("、"):"",whole=d.parts||d.copy?null:fileOf(d.of?.[0]);  /* the languages it has; nothing about the ones it lacks */
  return [whole?tr("「{t}」的附录",{t:docName(whole)}):"",kindName(d.path||d.id),d.t?ago(d.t):"",lang,appendices(d)?tr("{n} 份附录",{n:appendices(d)}):"",d.pics?.length?tr("{n} 张图",{n:d.pics.length}):""].filter(Boolean).join(" · ")}
/* ---------- the one list ----------
   Every drawer of documents is drawn here, in both kinds of project, and behaves the same: a tap on its name folds it;
   open it shows the FOLD newest, the rest behind 「再看 N 个」; above all drawers one search box and one order for all.
   A page with such drawers puts listPage(page, what) where they go; what() gives its drawers, asked again at each redraw.
   A drawer: {id, name, why, items, row (how one is drawn, default docRow), folders (one fold per top folder), empty
   (what it says with nothing in it; without it the drawer is not shown), shut (folded until he opens it)}. An item: one
   of his documents, or {id, path, title, t}.
   Searching looks at each one's name and the folders it is in; drawers with no match are not shown. */
const lists={};  /* page: what */
const FOLD=5,STEP=50;
const L=()=>S.lists?.pid===S.pid?S.lists:S.lists={pid:S.pid,q:"",sort:"new",fold:{},more:{}};
const nameOf=d=>docName(d),where=d=>(d.path||"").split("/").slice(0,-1).join("/");
const docRow=d=>`<button class="row" data-file="${esc(d.id)}"><div class="main"><div class="t">${esc(nameOf(d))}</div><div class="s">${esc([docSub(d),d.group==="rest"||L().q?where(d):""].filter(Boolean).join(" · "))}</div></div><span class="chev">›</span></button>`;
/* what an AI made for him: swiped left it shows a red 删除 behind it, as Mail and Files do (on a computer: shown while
   the pointer is on the row). Removed means committed away: the version history still has it. */
export const outRow=d=>`<div class="swrow"><button class="swdel" data-outrm="${esc(d.id)}">${tr("删除")}</button>${docRow(d)}</div>`;
const inOrder=a=>[...a].sort(L().sort==="name"?(x,y)=>nameOf(x).localeCompare(nameOf(y),"zh"):(x,y)=>(y.t||0)-(x.t||0));
const words=()=>L().q.toLowerCase().split(/\s+/).filter(Boolean);
const said=x=>{const t=(nameOf(x)+" "+(x.path||"")).toLowerCase();return words().every(w=>t.includes(w))};
const hit=(d,all)=>{const t=[d,...all.filter(x=>x.of?.includes(d.id))].map(x=>nameOf(x)+" "+(x.path||"")).join(" ").toLowerCase();return words().every(w=>t.includes(w))};  /* an appendix or a picture is found too: by the document it is in */
const named=d=>{const t=(nameOf(d)+" "+base(d.path)).toLowerCase();return words().every(w=>t.includes(w))};  /* the words are in its own name, not only its folder's: listed first */
function rows(id,items,row){const n=L().more[id]||FOLD,o=inOrder(items),a=L().q?[...o.filter(named),...o.filter(d=>!named(d))]:o,shown=a.length<=n+1?a:a.slice(0,n),left=a.length-shown.length;
  return `<div class="group">`+shown.map(row||docRow).join("")+(left?`<button class="row more" data-lmore="${esc(id)}">${tr("再看 {n} 个",{n:Math.min(left,STEP)})}</button>`:"")+(n>FOLD&&a.length>FOLD+1?`<button class="row more" data-lless="${esc(id)}">${tr("收起")}</button>`:"")+`</div>`}
const isShut=(id,shut)=>!L().q&&(L().fold[id]??!!shut);
const head=(id,name,n,shut)=>`<button class="lhead" data-lfold="${esc(id)}" aria-expanded="${!shut}"><span class="chev">›</span><span class="ln">${esc(name)}</span><span class="lc">${n}</span></button>`;
/* while he searches: the row is what he looked for. The document's own name does not say it but its appendix's does: that appendix, opened straight away */
const found=(d,all)=>said(d)?d:all.find(x=>d.parts?.includes(x.id)&&!x.copy&&said(x))||d;
function drawer(d){const whole=wholes(d.items),items=L().q?whole.filter(x=>hit(x,d.items)).map(x=>found(x,d.items)):whole;if(!items.length&&(L().q||!d.empty))return "";
  const shut=isShut(d.id,d.shut);let h=head(d.id,d.name,items.length,shut);if(shut)return h;
  if(!L().q&&d.why)h+=`<div class="explain" style="margin-top:0">${d.why}</div>`;
  if(!items.length)return h+`<div class="empty">${d.empty}</div>`;
  if(!d.folders||L().q)return h+rows(d.id,items,d.row);
  const by={};for(const x of items)(by[x.path.includes("/")?x.path.split("/")[0]:""]??=[]).push(x);
  return h+(by[""]?rows(d.id,by[""],d.row):"")+Object.keys(by).filter(Boolean).sort((a,b)=>a.localeCompare(b,"zh")).map(f=>{const id=d.id+"/"+f,s=isShut(id,true);
    return `<div class="lsub">${head(id,f,by[f].length,s)}${s?"":rows(id,by[f],d.row)}</div>`}).join("")}
const drawers=page=>{const h=lists[page]().map(drawer).join("");return h||`<div class="empty">${L().q&&page==="docs"&&!S.files?.ready?tr("正在读文件清单…"):L().q?tr("没有找到。换个词试试：找的是名字和所在文件夹，不找正文。"):tr("还没有文件。")}</div>`};
export function listPage(page,what){lists[page]=what;const on=L().sort;
  return `<div class="ltools"><input class="lq" type="search" data-lq="${page}" value="${esc(L().q)}" placeholder="${tr("找文件：名字或文件夹")}" autocomplete="off" aria-label="${tr("找文件：名字或文件夹")}"><div class="filters"><button class="fchip${on==="new"?" on":""}" data-lsort="new">${tr("最新的在上")}</button><button class="fchip${on==="name"?" on":""}" data-lsort="name">${tr("按名字")}</button></div></div><div data-lists="${page}">${drawers(page)}</div>`}
const listsAgain=()=>document.querySelectorAll("[data-lists]").forEach(el=>{el.innerHTML=drawers(el.dataset.lists)});

/* ---------- every other document of the project ----------
   A big project has over a thousand, so they do not come with every refresh: asked for when he opens 「文档」, and again
   when the project changed meanwhile (at most every 15 s while an AI works). */
export const others=()=>S.files?.pid===S.pid?S.files.list:[];
export async function loadOthers(now){const f=S.files?.pid===S.pid?S.files:S.files={pid:S.pid,list:[],t:0};
  if(f.asking||!now&&(f.proj===S.proj||Date.now()-f.t<15000))return;f.asking=true;const proj=S.proj;
  try{const r=await api(`/api/files?p=${encodeURIComponent(S.pid)}`);f.list=r.files;f.proj=proj}catch(_){}
  f.asking=false;f.t=Date.now();f.ready=true;if(S.files===f)listsAgain()}
/* the swipe: horizontal drags that start on a row move it, up to the delete's width; past half it stays open. A tap
   anywhere else closes an open one. Vertical drags stay the list's scrolling. */
let open=null;
const shut=()=>{if(open){open.style.transform="";open.parentNode.classList.remove("open");open=null}};
document.addEventListener("pointerdown",e=>{const row=e.target.closest(".swrow > .row");if(!row){if(!e.target.closest(".swdel"))shut();return}
  if(e.pointerType==="mouse")return;if(open&&open!==row)shut();
  const x0=e.clientX,y0=e.clientY,start=open===row?-80:0;let dx=0,going=null;row.style.transition="none";
  const move=ev=>{const mx=ev.clientX-x0,my=ev.clientY-y0;if(going===null&&Math.hypot(mx,my)>8)going=Math.abs(mx)>Math.abs(my);
    if(!going)return;ev.preventDefault();dx=Math.max(-96,Math.min(0,start+mx));row.style.transform=`translateX(${dx}px)`};
  const up=()=>{removeEventListener("pointermove",move);removeEventListener("pointerup",up);removeEventListener("pointercancel",up);row.style.transition="";
    if(!going){row.style.transform=start?"translateX(-80px)":"";return}
    row._swiped=true;setTimeout(()=>row._swiped=false,50);
    if(dx<-40){row.style.transform="translateX(-80px)";row.parentNode.classList.add("open");open=row}else{row.style.transform="";row.parentNode.classList.remove("open");if(open===row)open=null}};
  addEventListener("pointermove",move,{passive:false});addEventListener("pointerup",up);addEventListener("pointercancel",up)});
async function removeOutput(id,el){const too=outputs().filter(x=>x.copy===id).map(x=>base(x.id)).join("、");
  if(!await ask(too?tr("删掉「{f}」？同一份的「{o}」也一起删。删掉以后要找回，跟 AI 说一声。",{f:base(id),o:too}):tr("删掉「{f}」？删掉以后要找回，跟 AI 说一声。",{f:base(id)}),tr("删除"),true)){shut();return}
  try{const r=await api("/api/output/remove",{p:S.pid,f:id});
    if(r.result==="failed")return toast(tr("没删成：项目里有别的事正在进行，过一会儿再试"));
    if(r.result!=="ok")toast(tr("那个文件已经不在了"))}catch(e){return toast(e.message)}
  open=null;el.style.height=el.offsetHeight+"px";requestAnimationFrame(()=>{el.classList.add("gone");el.style.height="0px"});
  setTimeout(async()=>{await loadProject();listsAgain();render()},260)}
/* the outputs an answer names (output/<name>, also inside a longer path), as tiles under it */
export function outputTiles(text){const O=outputs();if(!O.length||!/output\//.test(text||""))return "";
  const named=O.filter(d=>text.includes(d.id));if(!named.length)return "";
  return `<div class="msg ai-files"><div class="atts">`+named.map(d=>`<span class="att">${kindOf(d.id)==="image"?`<a data-file="${esc(d.id)}"><img src="${docUrl(d.id)}" alt="${esc(outName(d))}" loading="lazy"></a>`
    :`<a class="afile" data-file="${esc(d.id)}"><b>${esc(((d.id.match(/\.([^.]+)$/)||[])[1]||"?").toUpperCase().slice(0,4))}</b><span>${esc(outName(d))}</span></a>`}</span>`).join("")+`</div></div>`}
document.addEventListener("click",e=>{const rm=e.target.closest("[data-outrm]");if(rm)return removeOutput(rm.dataset.outrm,rm.parentNode);
  const at=e.target.closest("[data-lfold],[data-lmore],[data-lless],[data-lsort]"),d=at?.dataset;
  if(d){if(d.lsort){L().sort=d.lsort;document.querySelectorAll("[data-lsort]").forEach(b=>b.classList.toggle("on",b.dataset.lsort===d.lsort))}
    else if(d.lmore)L().more[d.lmore]=(L().more[d.lmore]||FOLD)+STEP;
    else if(d.lless)delete L().more[d.lless];
    else L().fold[d.lfold]=at.getAttribute("aria-expanded")==="true";
    return listsAgain()}
  const el=e.target.closest("[data-file]");if(el&&(el._swiped||el.parentNode.classList.contains("open"))){e.preventDefault();e.stopPropagation();shut()}},true);  /* a tap that only ends a swipe; any other opens the file (events.js) */
document.addEventListener("input",e=>{const q=e.target.closest("[data-lq]");if(q){L().q=q.value.trim();L().more={};listsAgain()}});
