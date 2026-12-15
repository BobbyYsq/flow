/* the board's lists of files, used by both kinds of project (how-we-build: kinds both): what an AI made for him
   (output/, shown as 「输出文件」) as rows wherever a page lists files and as tiles under the answer that names it. Every
   file opens in the one viewer (viewer.js). */
import {S, ago, api, ask, docName, esc, toast, tr} from "./core.js";
import {docUrl, kindOf} from "./viewer.js";
import {openFile} from "./docview.js";
import {loadProject, render} from "./page.js";

const base=f=>(f||"").split("/").pop();
export const outputs=()=>S.proj?.outputs||[];
const outName=d=>d.title||base(d.id);
/* every row of a document looks the same: its name; under it what kind it is, when it changed, the languages it has
   when it has more than one, and how many pictures it carries */
const KIND_WORD={image:()=>tr("图片"),pdf:()=>"PDF",table:()=>tr("表格"),word:()=>"Word",page:()=>tr("网页"),md:()=>tr("文档"),plain:()=>tr("文字"),audio:()=>tr("录音"),video:()=>tr("视频"),other:()=>tr("文件")};
export function docSub(d){const langs=d.text?[d.own,...Object.keys(d.langs||{}).filter(x=>x!==d.own)]:[];
  const lang=langs.length>1?langs.join("、"):"";  /* the languages it has; nothing about the ones it lacks */
  return [KIND_WORD[kindOf(d.path||d.id)](),d.t?ago(d.t):"",lang,d.pics?.length?tr("{n} 张图",{n:d.pics.length}):""].filter(Boolean).join(" · ")}
/* rows of his documents (any group but 输出文件, which can be swiped away: outputRows) */
export function docRows(list){return `<div class="group">`+list.map(d=>`<button class="row" data-file="${esc(d.id)}"><div class="main"><div class="t">${esc(docName(d))}</div><div class="s">${esc(docSub(d))}</div></div><span class="chev">›</span></button>`).join("")+`</div>`}
/* rows of a file list: [{name, sub, attr}] → a group; attr is what a tap carries (data-file: one of his documents) */
export function fileRows(items){return `<div class="group">`+items.map(x=>`<button class="row" ${x.attr}><div class="main"><div class="t" style="overflow-wrap:anywhere">${esc(x.name)}</div><div class="s">${esc(x.sub||"")}</div></div><span class="chev">›</span></button>`).join("")+`</div>`}
/* what AIs made for him, newest first: the newest FOLD, the rest behind 「再看 N 个」, folded again by 「收起」 (as the
   chat list does). A row
   swiped left shows a red 删除 behind it, as Mail and Files do (on a computer: shown while the pointer is on the row);
   no button stands there otherwise. Removed means committed away: the version history still has it. */
const FOLD=5;
export function outputRows(){const O=outputs(),all=S.outAll===S.pid||O.length<=FOLD+1,shown=all?O:O.slice(0,FOLD);
  return `<div class="group outs">`+shown.map(d=>`<div class="swrow"><button class="swdel" data-outrm="${esc(d.id)}">${tr("删除")}</button><button class="row" data-file="${esc(d.id)}"><div class="main"><div class="t" style="overflow-wrap:anywhere">${esc(outName(d))}</div><div class="s">${esc(docSub(d))}</div></div><span class="chev">›</span></button></div>`).join("")+
    (O.length<=FOLD+1?"":all?`<button class="row more" data-outless>${tr("收起")}</button>`:`<button class="row more" data-outmore>${tr("再看 {n} 个",{n:O.length-FOLD})}</button>`)+`</div>`}
const outsAgain=()=>document.querySelectorAll(".group.outs").forEach(g=>g.outerHTML=outputRows());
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
async function removeOutput(id,el){
  if(!await ask(tr("删掉「{f}」？删掉以后要找回，跟 AI 说一声。",{f:base(id)}),tr("删除"),true)){shut();return}
  try{const r=await api("/api/output/remove",{p:S.pid,f:id});
    if(r.result==="failed")return toast(tr("没删成：项目里有别的事正在进行，过一会儿再试"));
    if(r.result!=="ok")toast(tr("那个文件已经不在了"))}catch(e){return toast(e.message)}
  open=null;el.style.height=el.offsetHeight+"px";requestAnimationFrame(()=>{el.classList.add("gone");el.style.height="0px"});
  setTimeout(async()=>{await loadProject();outsAgain();render()},260)}
/* the outputs an answer names (output/<name>, also inside a longer path), as tiles under it */
export function outputTiles(text){const O=outputs();if(!O.length||!/output\//.test(text||""))return "";
  const named=O.filter(d=>text.includes(d.id));if(!named.length)return "";
  return `<div class="msg ai-files"><div class="atts">`+named.map(d=>`<span class="att">${kindOf(d.id)==="image"?`<a data-file="${esc(d.id)}"><img src="${docUrl(d.id)}" alt="${esc(outName(d))}" loading="lazy"></a>`
    :`<a class="afile" data-file="${esc(d.id)}"><b>${esc(((d.id.match(/\.([^.]+)$/)||[])[1]||"?").toUpperCase().slice(0,4))}</b><span>${esc(outName(d))}</span></a>`}</span>`).join("")+`</div></div>`}
document.addEventListener("click",e=>{const rm=e.target.closest("[data-outrm]");if(rm)return removeOutput(rm.dataset.outrm,rm.parentNode);
  if(e.target.closest("[data-outmore]")){S.outAll=S.pid;return outsAgain()}
  if(e.target.closest("[data-outless]")){S.outAll=null;return outsAgain()}
  const el=e.target.closest("[data-file]");if(!el)return;if(el._swiped||el.parentNode.classList.contains("open")){e.preventDefault();e.stopPropagation();return shut()}openFile(el.dataset.file)},true);
