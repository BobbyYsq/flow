import {$, esc, openPage, S, WIDE} from "./core.js";
import {tr} from "./words.js";
import {toast} from "./bits.js";

/* ---------- sheets: a stack of pages in one sheet, as in iOS ----------
   Opening something from inside a sheet pushes a page that slides in from the right; 「‹ title」 or a swipe from the
   left edge goes back one page; 「完成」, the backdrop or dragging the sheet down closes them all. Each page is one entry
   in the browser's history (state sd = pages open), so the browser's back and Safari's own edge swipe go back too. */
export const SH={stack:[],root:null,bg:null};
history.replaceState({sd:0,n:0},"",location.href);
function pageHTML(title,body,prev,act){return `<div class="nav"><div class="side">${prev!=null?`<button class="navbtn" data-back>‹ ${esc(prev)}</button>`:""}</div><h1><span class="ttl">${esc(title)}</span></h1><div class="side r">${act||""}<button class="navbtn" data-close style="font-weight:600">${tr("完成")}</button></div></div><div class="scroll"><div class="pad">${body}</div></div>`}
/* is this page (what sheet() returned) the one he sees now? */
export const isTop=page=>SH.stack[SH.stack.length-1]?.el===page;
/* Nothing late covers what he is looking at now, and that is kept here, for every page:
   a page that must read something before it opens opens through whenRead, never after an await of its own: when he has opened,
   closed or gone to anything else meanwhile (moved), it does not open;
   opt.over: a page already open, drawn anew where it is: when it is no longer the one he sees, nothing is drawn.
   opt.act: buttons beside 「完成」. */
let turn=0;
export const moved=()=>{turn++};
/* read() gives what open(got) needs; what it throws is told to him, as say(e) words it */
export async function whenRead(read,open,say=e=>e.message){const my=++turn;let got;
  try{got=await read()}catch(e){return toast(say(e))}
  if(my===turn)return open(got)}
export function sheet(title,body,onbind,opt={}){
  if(opt.over){if(!isTop(opt.over))return opt.over;const pg=SH.stack[SH.stack.length-1];const prev=SH.stack[SH.stack.length-2];pg.title=title;pg.el.innerHTML=pageHTML(title,body,prev?prev.title:null,opt.act);onbind&&onbind(pg.el);return pg.el}
  moved();if(!SH.root){SH.bg=document.createElement("div");SH.bg.className="sheet-bg";SH.root=document.createElement("div");SH.root.className="sheet";SH.root.setAttribute("role","dialog");
    SH.root.innerHTML=`<div class="grab"></div><div class="spages"></div>`;document.body.append(SH.bg,SH.root);SH.bg.onclick=()=>closeSheet();
    dragSheet(SH.root);void SH.root.offsetHeight;SH.bg.classList.add("show");SH.root.classList.add("show")}
  const prev=SH.stack[SH.stack.length-1];
  const el=document.createElement("div");el.className="spage";el.innerHTML=pageHTML(title,body,prev?prev.title:null,opt.act);
  if(prev){el.style.transition="none";el.style.transform="translateX(100%)"}
  SH.root.querySelector(".spages").append(el);SH.stack.push({title,el});history.pushState({sd:SH.stack.length,n:history.state?.n||0},"");  /* n: the page's steps, kept (nav.js go) */
  if(prev){void el.offsetWidth;el.style.transition="";el.style.transform="";prev.el.classList.add("behind")}
  onbind&&onbind(el);return el}
/* down to n pages open; the history already says so (called from popstate). The one place a going-back moves the
   pages: from wherever they are (a swipe hands over mid-way), to where they end. instant: the browser already showed
   its own going-back animation (Safari's edge swipe), so the pages are just put where they end, not animated twice. */
function popTo(n,instant){moved();if(n===0&&SH.done){SH.done();SH.done=SH.closing=null}if(SH.stack.length<=n)return;
  const tr0=instant?"none":"";
  if(n===0){const r=SH.root,b=SH.bg;SH.stack=[];SH.root=SH.bg=null;r.style.transition=b.style.transition=tr0;r.classList.remove("show");r.style.transform="";b.classList.remove("show");setTimeout(()=>{r.remove();b.remove()},instant?0:450);return}
  while(SH.stack.length>n){const pg=SH.stack.pop();pg.el.style.transition=tr0;pg.el.style.transform="translateX(100%)";setTimeout(()=>pg.el.remove(),instant?0:450)}
  const top=SH.stack[SH.stack.length-1];SH.root.classList.toggle("vfull",!!top.el.dataset.full);  /* full screen belongs to the viewer page that asked for it */top.el.style.transition=tr0;top.el.style.transform="";top.el.classList.remove("behind");
  if(instant)requestAnimationFrame(()=>top.el.style.transition="")}
/* back to the page he was on when n were open, and then what comes next (then: something he sees there) */
export const backTo=(n,then)=>{addEventListener("popstate",()=>then?.(),{once:true});history.go(n-SH.stack.length)};
/* closing goes through the history (back n entries); whatever changes the address next waits for it (a Promise) */
export function closeSheet(){if(!SH.stack.length)return Promise.resolve();if(SH.closing)return SH.closing;moved();
  SH.closing=new Promise(res=>SH.done=res);history.go(-SH.stack.length);
  /* what this waits for: history.go answers with a popstate within a frame or two; none in 600 ms means those entries were
     not the page's (it was reloaded with pages open), so it closes them itself */
  setTimeout(()=>{if(SH.stack.length||SH.done)popTo(0)},600);
  return SH.closing}
window.addEventListener("popstate",e=>{popTo(e.state?.sd||0,!!e.hasUAVisualTransition);if(S.full&&!e.state?.full&&!e.state?.sd)dropFull()});
/* drag the sheet down by its top or by its content when that is scrolled to the top: it follows the finger; let go
   past a quarter of its height, or flicked down, it closes; otherwise it springs back (numbers as Vaul uses) */
function dragSheet(root){let y0=0,x0=0,t0=0,dy=0,on=false,live=false,sc=null,lastY=0,lastT=0,v=0;
  root.addEventListener("touchstart",e=>{if(e.touches.length!==1||root._edge)return;const t=e.touches[0];
    const top=SH.stack[SH.stack.length-1]?.el;sc=top?.querySelector(".scroll");
    const atTop=e.target.closest(".grab")||e.target.closest(".spage>.nav")||(sc&&sc.contains(e.target)&&sc.scrollTop<=0&&!e.target.closest(".pzview,input,textarea"));
    if(!atTop)return;on=true;live=false;y0=lastY=t.clientY;x0=t.clientX;t0=lastT=e.timeStamp;dy=0},{passive:true});
  root.addEventListener("touchmove",e=>{if(!on)return;const t=e.touches[0];const d=t.clientY-y0;
    if(!live){if(Math.abs(t.clientX-x0)>Math.abs(d)||d<=4){if(d<-4||Math.abs(t.clientX-x0)>8)on=false;return}live=true;root.style.transition="none";SH.bg.style.transition="none"}
    e.preventDefault();dy=Math.max(0,d);v=(t.clientY-lastY)/Math.max(1,e.timeStamp-lastT);lastY=t.clientY;lastT=e.timeStamp;
    root.style.transform=`translateY(${dy}px)`;SH.bg.style.opacity=String(1-Math.min(1,dy/root.offsetHeight))},{passive:false});
  const end=()=>{if(!on)return;on=false;if(!live)return;live=false;root.style.transition="";SH.bg.style.transition="";SH.bg.style.opacity="";
    if(dy>root.offsetHeight*.25||v>.4){root.style.transform="translateY(100%)";closeSheet()}else root.style.transform=""};
  root.addEventListener("touchend",end);root.addEventListener("touchcancel",end)}
/* a swipe from the left edge goes back, following the finger (a sheet's page, or the project page back to the list).
   Only where the system has no such gesture: the board added to the home screen. In Safari the system's own swipe uses
   the history above. */
export const STANDALONE=navigator.standalone||matchMedia("(display-mode: standalone)").matches;
export const EDGE=20;  /* px from the left edge where a finger means going back */
(function edgeSwipe(){if(!STANDALONE)return;let on=false,live=false,x0=0,y0=0,dx=0,v=0,lx=0,lt=0,a=null,b=null;
  document.addEventListener("touchstart",e=>{const t=e.touches[0];if(e.touches.length!==1||t.clientX>EDGE)return;
    /* the top layer goes back one: a page in a sheet, else full screen, else the project page (a sheet's first page is dragged down by its bar) */
    if(SH.stack.length>1){a=SH.stack[SH.stack.length-1].el;b=SH.stack[SH.stack.length-2].el}else if(SH.stack.length)return;else if(S.full){a=$(".gfull");b=null}else if(S.view==="project"&&!WIDE.matches){a=$("#app");b=null}else return;
    /* the project page goes back to the page he was on before (nav.js go), or to the list when there is none */
    on=true;live=false;x0=lx=t.clientX;y0=t.clientY;lt=e.timeStamp;dx=0;if(SH.root)SH.root._edge=true},{passive:true});
  document.addEventListener("touchmove",e=>{if(!on)return;const t=e.touches[0];const d=t.clientX-x0;
    if(!live){if(Math.abs(t.clientY-y0)>Math.abs(d)){on=false;if(SH.root)SH.root._edge=false;return}if(d<6)return;live=true;a.style.transition="none";if(b)b.style.transition="none"}
    e.preventDefault();dx=Math.max(0,d);v=(t.clientX-lx)/Math.max(1,e.timeStamp-lt);lx=t.clientX;lt=e.timeStamp;
    a.style.transform=`translateX(${dx}px)`;if(b)b.style.transform=`translateX(${-30+30*dx/innerWidth}%)`},{passive:false});
  /* let go: going back is finished by popTo alone, from where the finger left both pages (they are not moved here
     first, so nothing jumps back before going on), at once (not after the browser's back arrives a few frames later;
     that popstate then finds the pages already there); not far enough, both spring back */
  const end=()=>{if(!on)return;on=false;if(SH.root)SH.root._edge=false;if(!live)return;
    if(dx>innerWidth/3||v>.4){if(b){popTo(SH.stack.length-1);history.back()}
      else if(a.id==="app"&&history.state?.n>0){/* the page before is drawn under the finger's page as the address goes back (page.route), then the page is put back in place */
        const home=()=>{clearTimeout(t);removeEventListener("hashchange",home);a.style.transition="none";a.style.transform="";requestAnimationFrame(()=>a.style.transition="")};
        const t=setTimeout(home,600);addEventListener("hashchange",home);history.back()}
      else{a.style.transition="transform .3s var(--ease)";a.style.transform="translateX(100%)";setTimeout(()=>a.classList.contains("gfull")?history.back():openPage(null),250)}}
    else{a.style.transition="transform .3s var(--ease)";a.style.transform="";if(b){b.style.transition="";b.style.transform=""}}};
  document.addEventListener("touchend",end);document.addEventListener("touchcancel",end)})();
function dropFull(){const d=$(".gfull");S.full=null;if(FULL.done){FULL.done();FULL.done=null}if(!d)return;d.classList.remove("show");setTimeout(()=>d.remove(),250)}
/* full screen is a layer over the tab page, like a sheet: going anywhere else first closes it, through its history entry */
const FULL={done:null};
export function closeFull(){if(!S.full)return Promise.resolve();if(FULL.done)return FULL.wait;
  FULL.wait=new Promise(res=>FULL.done=res);history.back();
  setTimeout(()=>{if(S.full)dropFull()},600);  /* waits for history.back's popstate, as closeSheet does: none in 600 ms means the entry was not the page's (reloaded in full screen) */
  return FULL.wait}
