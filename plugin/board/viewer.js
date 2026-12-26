/* the one viewer: whatever file he opens anywhere on the board (one of his documents, something an AI made for him, an
   attachment in a chat, a file in a chat project) is drawn as one page. A picture is laid on the module map's canvas
   (gestures.js): one finger drags, two pinch, a double tap zooms in there and back. Everything else is read as any web page is
   (reading.js): it scrolls, and its words can be selected and copied. －/适合屏幕/＋ and 全屏 are the same for all. How the
   page is drawn depends on the kind: a PDF page by page (pdf.js, pdfpages.js), a spreadsheet or CSV as a table (SheetJS), Word as
   words folded to the window (docx-preview), a web page or markdown at reading width, plain text, a picture. Sound and video
   play in the phone's own player. A kind nothing here can draw says so; it can still be kept.
   The icon at the top right keeps a file as it is; one of his documents opens a box there instead, to keep it in any
   version, language and format (docview.js). The parts that draw a kind are loaded only when such a file is opened. */
import {esc, lib, S} from "./core.js";
import {tr} from "./words.js";
import {toast} from "./bits.js";
import {md} from "./md.js";
import {kindOf} from "./kinds.js";
import {EDGE, SH, sheet, STANDALONE} from "./sheet.js";
import {clean} from "./clean.js";
import {gestures} from "./gestures.js";
import {reading} from "./reading.js";
import {pdfPages} from "./pdfpages.js";

const base=f=>(f||"").split("/").pop();
export const docUrl=id=>`/api/doc-file?p=${encodeURIComponent(S.pid)}&f=${encodeURIComponent(id)}`;
const fileUrl=(kind,f)=>`/api/${kind}?p=${encodeURIComponent(S.pid)}&f=${encodeURIComponent(f)}`;

/* ---------- opening ---------- */
/* a file by what the page calls it (file: an attachment he sent; chat-file: a file in a chat project; doc-file: one of
   his documents, which open through docview.js); name: what to call it */
export function viewFile(kind,f,name){const url=fileUrl(kind,f);
  show({title:name,kind:kindOf(f),file:f,url,keep:()=>fetchFile(url,base(name)||base(f))})}
const fetchFile=(url,name)=>fetch(url).then(r=>r.ok?r.blob():Promise.reject(new Error(r.status))).then(b=>new File([b],name,{type:b.type}));

/* ---------- the viewer ---------- */
const ICON=`<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3.5v11M8.2 7.3 12 3.5l3.8 3.8"/><path d="M8.5 10.5H7a1.5 1.5 0 0 0-1.5 1.5v7A1.5 1.5 0 0 0 7 20.5h10a1.5 1.5 0 0 0 1.5-1.5v-7a1.5 1.5 0 0 0-1.5-1.5h-1.5"/></svg>`;
/* asked for as the viewer opens: his language is read after this file is loaded (page.js), a sentence taken here at once would stay Chinese */
const ZOOM=()=>`<button data-z="out" aria-label="${tr("缩小")}">－</button><button data-z="fit">${tr("适合屏幕")}</button><button data-z="in" aria-label="${tr("放大")}">＋</button><button data-z="full">${tr("全屏")}</button>`;
/* o: {title, kind, url | text, top (html above the canvas), pics (picture ids under it), keep (→ File) or onKeep(sh)
   (the icon opens something of the caller's), bind, replace} */
export function show(o){const media=o.kind==="audio"||o.kind==="video";
  const body=(o.top||"")+(media?`<${o.kind} src="${esc(o.url)}" controls playsinline preload="metadata" style="width:100%;max-height:70vh;border-radius:10px;background:#000"></${o.kind}>`
    :`<div class="vtabs"></div><div class="zoom">${ZOOM()}</div><div class="pzview vview"><div class="pzin"><div class="vwait">${tr("正在打开…")}</div></div></div>`)+
    (o.pics?.length?`<div class="vpics">`+o.pics.map(p=>`<button data-vpic="${esc(p)}" aria-label="${esc(base(p))}"><img src="${docUrl(p)}" alt="" loading="lazy"></button>`).join("")+`</div>`:"");
  sheet(o.title,body,sh=>{if(o.onKeep)sh.querySelector("[data-keep]").onclick=()=>o.onKeep(sh);else bindKeep(sh,o.keep);o.bind&&o.bind(sh);
    sh.querySelectorAll("[data-vpic]").forEach(b=>b.onclick=()=>viewFile("doc-file",b.dataset.vpic,base(b.dataset.vpic)));
    if(!media)canvas(sh,o)},{over:o.over,act:`<button class="navbtn" data-keep aria-label="${tr("存下来")}" title="${tr("存下来")}" style="padding:0 10px">${ICON}</button>`})}

/* the window: the page drawn for the file, read or (a picture) on the canvas; the buttons above it ask whichever it is */
async function canvas(sh,o){const view=sh.querySelector(".vview"),inner=view.firstChild;let page;
  try{page=await draw(o,sh);if(!page)throw 0}
  catch(e){view.outerHTML=`<div class="explain">${e&&e.message?tr("打不开：")+esc(e.message):tr("这种文件在这里看不了；点右上角的图标存下来，用手机或电脑上的 App 打开。")}</div>`;sh.querySelector(".zoom")?.remove();return}
  inner.replaceChildren(page);
  /* as tall as what is left of the page under what stands above it */
  const tall=()=>{const pg=sh.getBoundingClientRect(),strip=sh.querySelector(".vpics")?.offsetHeight||0;
    view.style.height=Math.max(160,Math.floor(pg.bottom-view.getBoundingClientRect().top-strip-(strip?20:12)))+"px"};
  tall();const at=(o.kind==="image"?picture:reading)(view,page,inner);
  const layout=()=>{if(!view.isConnected)return removeEventListener("resize",layout);tall();at.layout?.()};addEventListener("resize",layout);
  sh.querySelectorAll("[data-z]").forEach(b=>b.onclick=()=>{const z=b.dataset.z;
    if(z==="full"){const on=!sh.dataset.full;if(on)sh.dataset.full="1";else delete sh.dataset.full;SH.root.classList.toggle("vfull",on);
      b.textContent=on?tr("退出全屏"):tr("全屏");return setTimeout(()=>dispatchEvent(new Event("resize")),320)}
    if(z==="fit")at.fit();else at.step(z==="in")})}
/* a picture on the canvas: fitted to the width (a short one: whole), dragged and zoomed as the map is */
function picture(view,page,inner){let box,gz;
  const fitT=()=>{const vw=view.clientWidth,vh=view.clientHeight,{w,h}=box,k=Math.min(vw/w,h*vw/w>vh*1.2?9:vh/h,9);
    return {x:Math.max(0,(vw-w*k)/2),y:h*k>vh?0:(vh-h*k)/2,k}};
  /* never dragged off: smaller than the window, it stays in the middle; larger, its edges stay outside the window */
  const clamp=t=>{const vw=view.clientWidth,vh=view.clientHeight,cw=box.w*t.k,ch=box.h*t.k;
    return {k:t.k,x:cw<=vw?(vw-cw)/2:Math.min(0,Math.max(vw-cw,t.x)),y:ch<=vh?(vh-ch)/2:Math.min(0,Math.max(vh-ch,t.y))}};
  const layout=()=>{box={w:page.offsetWidth||1,h:page.offsetHeight||1};const f=fitT();
    if(!gz)gz=gestures(view,inner,{t:f,min:Math.min(f.k,view.clientHeight/box.h)*.9,max:Math.max(4,f.k*6),clamp,wheel:"pan"});else gz.set(f)};
  layout();
  const flip=(x,y)=>gz.get().k>fitT().k*1.3?gz.set(fitT()):gz.zoomAt(x,y,fitT().k*2.5);
  const at=c=>{const r=view.getBoundingClientRect();return [c.clientX-r.left,c.clientY-r.top]};
  let tap=0;view.addEventListener("touchend",e=>{if(e.touches.length||e.changedTouches.length!==1)return;const now=Date.now();
    if(now-tap<300){tap=0;flip(...at(e.changedTouches[0]))}else tap=now});
  view.addEventListener("dblclick",e=>flip(...at(e)));
  return {layout,fit:()=>gz.set(fitT()),step:up=>gz.zoomAt(view.clientWidth/2,view.clientHeight/2,gz.get().k*(up?1.4:1/1.4))}}

/* ---------- drawing each kind as one page ---------- */
const loaded={};
export const script=src=>loaded[src]??=new Promise((ok,no)=>{const s=document.createElement("script");s.src=src;s.onload=ok;s.onerror=()=>no(new Error(tr("看这种文件的部件没载入")));document.head.append(s)});
export const bytes=url=>fetch(url).then(r=>r.ok?r.arrayBuffer():Promise.reject(new Error(r.status===404?tr("那个文件已经不在了"):"HTTP "+r.status)));
/* written html as an element: read where nothing runs and cleaned before it is any page's, so a kind may wait (for a picture) before it hands it over */
const el=(html,cls)=>{const d=document.createElement("div");d.className="vpage "+(cls||"");d.append(...clean(new DOMParser().parseFromString(html,"text/html").body).childNodes);return d};
const textOf=async o=>o.text??new TextDecoder().decode(await bytes(o.url));  /* a document's text came with it; an attachment's is fetched */
/* one sheet as a table: only the table, its words and its links to web pages come out of it */
const CELL=new Set("TABLE THEAD TBODY TR TD TH A BR SPAN B I U S SUB SUP".split(" ")),KEEP=new Set("colspan rowspan style href".split(" "));
export function sheetHtml(ws){const d=new DOMParser().parseFromString(XLSX.utils.sheet_to_html(ws,{header:"",footer:""}),"text/html").body;clean(d);
  for(const e of d.querySelectorAll("*")){if(!CELL.has(e.tagName)){e.remove();continue}
    for(const a of [...e.attributes])if(!KEEP.has(a.name)||a.name==="href"&&!/^\s*(https?|mailto):/i.test(a.value))e.removeAttribute(a.name)}
  return d.innerHTML}
/* a spreadsheet read, to be drawn or kept; file: its name (a CSV holds words, not a workbook), never told from the address */
export async function workbook(url,file){await script(lib("xlsx.js"));const buf=await bytes(url);
  return /\.(csv|tsv)$/i.test(file)?XLSX.read(new TextDecoder().decode(buf),{type:"string"}):XLSX.read(buf,{type:"array"})}
/* a file as one page, the only place where what a file holds is put on the board: every kind, and every page turned to later,
   passes the one gate here (clean.js). A kind gives its page whole; or, shown one part at a time (sheets, slides), {cls, names, drawOne:
   n=>an element not on the page}: the tabs above the canvas and the turning are made here, never by the kind itself */
export async function draw(o,sh){const got=await DRAW[o.kind]?.(o,sh);if(!got?.drawOne)return got&&clean(got);
  const d=el("",got.cls),tabs=sh.querySelector(".vtabs");let now=0;
  const turn=async n=>{now=n;const p=clean(await got.drawOne(n));if(now===n){d.replaceChildren(...p.childNodes);sh.querySelector(".vview").scrollTo(0,0)}};
  if(got.names.length>1){tabs.innerHTML=got.names.map((n,i)=>`<button class="${i?"":"on"}" data-vt="${i}">${esc(n)}</button>`).join("");
    tabs.querySelectorAll("[data-vt]").forEach(b=>b.onclick=()=>{tabs.querySelectorAll("button").forEach(x=>x.classList.toggle("on",x===b));turn(+b.dataset.vt).catch(e=>toast(tr("打不开：")+e.message))})}
  await turn(0);return d}
const DRAW={
  image:o=>new Promise((ok,no)=>{const img=new Image();img.draggable=false;img.alt="";img.onload=()=>{img.style.width=img.naturalWidth+"px";img.style.height=img.naturalHeight+"px";const d=el("","vimg");d.append(img);ok(d)};img.onerror=()=>no(new Error(tr("图片打不开")));img.src=o.url}),
  pdf:async(o,sh)=>{const d=el("","vpdf"),{all,shown:n}=await pdfPages(await bytes(o.url),d,sh.querySelector(".vview"));
    if(all>n)d.append(el(tr("只显示前 {n} 页；整份存下来看。",{n}),"vnote"));return d},
  /* a spreadsheet or CSV as a table, one sheet at a time */
  table:async o=>{const wb=await workbook(o.url,o.file);return {cls:"vtable",names:wb.SheetNames,drawOne:n=>el(sheetHtml(wb.Sheets[wb.SheetNames[n]]))}},
  /* read in the window: its words folded to the window's width; made into a file (docview.js: no window): page by page, as Word lays it out */
  word:async(o,sh)=>{await script(lib("jszip.js"));await script(lib("docx.js"));const d=el("","vword");
    await docx.renderAsync(await bytes(o.url),d,null,{inWrapper:true,ignoreLastRenderedPageBreak:false,ignoreWidth:!!sh,ignoreHeight:!!sh,breakPages:!sh,experimental:true,useBase64URL:true});return d},
  /* a web page in a sealed frame (no scripts run in it): the frame is the window and the page scrolls in it, as in a browser, so a page laid out by
     the height of the screen has one. Its links lead nowhere (one would take the frame away). The left edge stays the board's where a finger there goes back (sheet.js) */
  page:async o=>{const d=el("","vweb"+(STANDALONE?" vedge":"")),f=document.createElement("iframe");d.style.setProperty("--edge",EDGE+"px");f.setAttribute("sandbox","allow-same-origin");f.srcdoc=await textOf(o);d.append(f);
    d._size=k=>{f.contentDocument.documentElement.style.zoom=k===1?"":k};
    f.onload=()=>f.contentDocument.querySelectorAll("a,area").forEach(a=>a.style.setProperty("pointer-events","none","important"));return d},
  md:async o=>{const d=el(`<div class="doc md">${md(await textOf(o),true)}</div>`,"vmd");return d},
  plain:async o=>{const t=new TextDecoder().decode(await bytes(o.url));const d=el(`<pre>${esc(t.length>400000?t.slice(0,400000)+"\n…":t)}</pre>`,"vtext");return d}};

/* ---------- keeping a file ---------- */
/* one small share icon at the top right, as Apple's own apps have it. A computer downloads it. A phone only ever opens
   the system's share panel (存储到文件, 存储图像), never a download: in the home-screen app a download opens a file
   page with no way back (he met it; WebKit bug 290847). The panel opens only straight from a tap and only on https, so
   the file is made as the viewer opens (the icon is faint until then); on the http address the icon says to open the
   board at its https address. */
export const PHONE=matchMedia("(pointer:coarse)");
/* a ready file kept: a computer downloads it; a phone opens the share panel (call it straight from a tap) */
export async function give(f){
  if(!PHONE.matches){const u=URL.createObjectURL(f);const a=Object.assign(document.createElement("a"),{href:u,download:f.name});
    document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(u),4000);return}
  if(!(window.isSecureContext&&navigator.canShare))return toast(tr("用 https 开头的看板地址打开，才能存文件。"));
  if(!navigator.canShare({files:[f]}))return toast(tr("这个文件分享不了。"));
  try{await navigator.share({files:[f]})}catch(e){if(e.name==="NotAllowedError")toast(tr("再点一次图标。"));else if(e.name!=="AbortError")toast(tr("这个文件分享不了。"))}}
function bindKeep(sh,make){const b=sh.querySelector("[data-keep]");if(!b||!make)return b&&b.remove();
  if(!PHONE.matches){b.onclick=async()=>{try{give(await make())}catch(e){toast(tr("这个文件存不了：")+e.message)}};return}
  if(!(window.isSecureContext&&navigator.canShare)){b.onclick=()=>toast(tr("用 https 开头的看板地址打开，才能存文件。"));return}
  let file=null;b.style.opacity=".35";
  const got=make().then(f=>{if(navigator.canShare({files:[f]}))file=f}).catch(()=>{}).finally(()=>{b.style.opacity=""});
  b.onclick=async()=>{if(!file){await got;if(!file)return toast(tr("这个文件分享不了。"))}give(file)}}
