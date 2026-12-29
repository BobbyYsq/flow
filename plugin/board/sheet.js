import {$, esc, S, WIDE} from "./core.js";
import {openPage} from "./opening.js";
import {tr} from "./words.js";
import {toast} from "./bits.js";

/* ---------- sheets: a stack of pages in one sheet, as in iOS ----------
   Opening something from inside a sheet pushes a page that slides in from the right; 「‹ title」 or a swipe from the
   left edge goes back one page; 「完成」, the backdrop or dragging the sheet down closes them all. Each page is one entry
   in the browser's history (state sd = pages open), so the browser's back and Safari's own edge swipe go back too. */
export const SH={stack:[],root:null,bg:null,small:null};
history.replaceState({sd:0,n:0},"",location.href);
function pageHTML(title,body,prev,act,small){const inner=`<div class="scroll"><div class="pad">${body}</div></div>`;
  if(small)return `<div class="phead"><h1>${esc(title)}</h1><button data-close>${tr("完成")}</button></div>`+inner;
  return `<div class="nav"><div class="side">${prev!=null?`<button class="navbtn" data-back>‹ ${esc(prev)}</button>`:""}</div><h1><span class="ttl">${esc(title)}</span></h1><div class="side r">${act||""}<button class="navbtn" data-close style="font-weight:600">${tr("完成")}</button></div></div>`+inner}

/* ---------- the small size: for a look, or one choice ----------
   sheet(…,{small:the button he tapped}): the same sheet, only as high as what is in it, growing out of that button and back into it. While it is
   open another such button changes what is in it, the same one closes it; a page opened from inside it makes it whole (grow),
   going back makes it small again (shrink). Opened while a whole sheet is there, it is a page of that one, like any other.
   Only transform, translate, clip-path and opacity move: the browser lays nothing out again on the way. SH.small: {key, at, up}, while the sheet
   began small: its button as a selector (the page behind is drawn anew meanwhile), where that button was seen last, whether the panel is above it. */
const GAP=8,ROUND=20;
const keyOf=el=>"."+el.classList[0]+[...el.attributes].filter(a=>a.name.startsWith("data-")).map(a=>`[${a.name}="${CSS.escape(a.value)}"]`).join("");
export const still=()=>matchMedia("(prefers-reduced-motion:reduce)").matches;
export const curve=n=>getComputedStyle(document.documentElement).getPropertyValue(n).trim();
function place(){const P=SH.small,r=SH.root,b=document.querySelector(P.key);if(b){const x=b.getBoundingClientRect();if(x.width)P.at=x}
  const a=P.at,W=document.documentElement.clientWidth,H=document.documentElement.clientHeight,w=Math.min(380,W-2*GAP),mid=a.left+a.width/2,left=Math.max(GAP,Math.min(W-w-GAP,mid-w/2));
  P.up=a.top>H/2;const far=GAP+a.height/2,st=r.style;st.width=w+"px";st.left=left+"px";st.top=P.up?"":a.bottom+GAP+"px";st.bottom=P.up?H-a.top+GAP+"px":"";
  st.maxHeight=`calc(${Math.round(P.up?a.top:H-a.bottom)-2*GAP}px - var(${P.up?"--safe-t":"--safe-b"}))`;
  st.transformOrigin=`${mid-left}px ${P.up?`calc(100% + ${far}px)`:-far+"px"}`}
const unplace=r=>{for(const k of ["width","left","top","bottom","maxHeight","height","transformOrigin"])r.style[k]=""};
/* where it stands, and what is seen of it this moment (cut and moved when a change is still on its way), so the next change goes on from there */
const box=r=>({left:r.offsetLeft,top:r.offsetTop,right:r.offsetLeft+r.offsetWidth,bottom:r.offsetTop+r.offsetHeight});
function seen(r){const b=box(r),c=getComputedStyle(r),n=(c.clipPath.match(/inset\(([^)]*?)( round|\))/)||[])[1]?.split(" ").map(parseFloat)||[0],[t,ri=t,bo=t,l=ri]=n,[x=0,y=0]=c.translate==="none"?[]:c.translate.split(" ").map(parseFloat);
  return {left:b.left+l+x,top:b.top+t+y,right:b.right-ri+x,bottom:b.bottom-bo+y}}
const inset=(t,r,b,l,round)=>`inset(${t}px ${r}px ${b}px ${l}px round ${round}px)`;
/* the changes on their way; over() ends them at once, where they were going */
let going=[],after=null;
function over(){going.forEach(a=>a.cancel());going=[];const f=after;after=null;f?.()}
function run(list,easing,ms,end){after=end;if(still())return over();
  going=list.map(([el,from,to])=>el.animate([from,to],{duration:ms,easing,fill:"both"}));const mine=going;going[0].finished.then(()=>{if(going===mine)over()},()=>{})}
/* another content, or the same drawn anew: from the size and place it is seen at to the new one; the edge away from the button moves */
function morph(change){const r=SH.root,a=seen(r);over();change();place();const b=box(r),up=SH.small.up,d=(b.bottom-b.top)-(a.bottom-a.top),x=a.left-b.left,y=up?a.bottom-b.bottom:a.top-b.top;
  if(Math.abs(d)<1&&Math.abs(x)<1&&Math.abs(y)<1)return;
  if(d<0)r.style.height=a.bottom-a.top+"px";  /* room for what it shrinks from */
  const cut=n=>up?inset(n,0,0,0,ROUND):inset(0,0,n,0,ROUND),n0=Math.max(d,0),n1=Math.max(-d,0),k=curve("--spring");
  run([[r,{clipPath:cut(n0),translate:`${x}px ${y}px`},{clipPath:cut(n1),translate:"0px 0px"}],...(up?[...r.children].map(c=>[c,{translate:`0px ${n0}px`},{translate:`0px ${n1}px`}]):[])],k,600,()=>{r.style.height=""})}
/* a page that is on top again stands where it belongs, wherever a finger or the page over it had moved it; how: its transition on the way */
const onTop=(el,how)=>{el.style.transition=how;el.style.transform="";el.classList.remove("behind")};
/* the small page keeps its place while the sheet around it is whole */
const pin=(el,p)=>{for(const k of ["left","top","width","height"])el.style[k]=p?p[k]+"px":"";el.style.right=el.style.bottom=p?"auto":""};
function grow(add){const r=SH.root,a=seen(r),first=SH.stack[0].el;over();unplace(r);r.classList.remove("small");SH.bg.classList.remove("light");const b=box(r);
  const P=SH.small.was={left:a.left-b.left,top:a.top-b.top,width:a.right-a.left,height:a.bottom-a.top};pin(first,P);const el=add();
  run([[r,{clipPath:inset(P.top,b.right-a.right,b.bottom-a.bottom,P.left,ROUND)},{clipPath:inset(0,0,0,0,12)}],[el,{opacity:0},{opacity:1}]],curve("--settle"),520,()=>first.classList.add("behind"))}
function shrink(gone,instant){const r=SH.root,first=SH.stack[0].el,P=SH.small.was,b=box(r),W=b.right-b.left,H=b.bottom-b.top;over();onTop(first,"none");SH.bg.classList.add("light");
  const end=()=>{gone.forEach(x=>x.remove());pin(first,null);first.style.transition="";r.style.transition="none";r.classList.add("small");place();void r.offsetWidth;r.style.transition=""};
  if(instant){after=end;return over()}
  run([[r,{clipPath:inset(0,0,0,0,12)},{clipPath:inset(P.top,W-P.left-P.width,H-P.top-P.height,P.left,ROUND)}],...gone.map(x=>[x,{opacity:1},{opacity:0}])],curve("--settle"),420,end)}
/* the keyboard goes, the window changes: it stays beside its button */
const again=()=>{if(SH.root?.classList.contains("small"))morph(()=>{})};
addEventListener("resize",again);window.visualViewport?.addEventListener("resize",again);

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
  const top=SH.stack[SH.stack.length-1];
  if(opt.over){if(!isTop(opt.over))return opt.over;const prev=SH.stack[SH.stack.length-2],sm=top.small,at=top.el.querySelector(".scroll")?.scrollTop||0;
    const draw=()=>{top.title=title;top.el.innerHTML=pageHTML(title,body,prev?prev.title:null,opt.act,sm);onbind&&onbind(top.el);top.el.querySelector(".scroll").scrollTop=at};
    if(sm)morph(draw);else draw();return top.el}
  const page=(prev,small)=>{const el=document.createElement("div");el.className="spage"+(small?" sm":"");el.innerHTML=pageHTML(title,body,prev?prev.title:null,opt.act,small);return el};
  if(top?.small&&opt.small){moved();const key=keyOf(opt.small);if(key===SH.small.key){closeSheet();return top.el}
    const el=page(null,true);morph(()=>{SH.small={key};top.el.replaceWith(el);Object.assign(top,{title,el});onbind&&onbind(el)});if(!still())el.animate([{opacity:0},{opacity:1}],220);return el}
  moved();const small=!SH.root&&!!opt.small;
  if(!SH.root){SH.bg=document.createElement("div");SH.bg.className="sheet-bg"+(small?" light":"");SH.root=document.createElement("div");SH.root.className="sheet"+(small?" small":"");SH.root.setAttribute("role","dialog");SH.small=small?{key:keyOf(opt.small),at:opt.small.getBoundingClientRect()}:null;
    SH.root.innerHTML=`<div class="grab"></div><div class="spages"></div>`;document.body.append(SH.bg,SH.root);
    /* beside a small one its buttons are seen: a tap on one is that button's */
    SH.bg.onclick=e=>{const b=SH.root?.classList.contains("small")&&document.elementsFromPoint(e.clientX,e.clientY).map(x=>x.closest("[data-who],[data-quota],[data-look]")).find(Boolean);b&&keyOf(b)!==SH.small.key?b.click():closeSheet()};
    dragSheet(SH.root)}
  const el=page(top,small),push=()=>{SH.root.querySelector(".spages").append(el);SH.stack.push({title,el,small});history.pushState({sd:SH.stack.length,n:history.state?.n||0},"");  /* n: the page's steps, kept (nav.js go) */return el};
  if(top?.small)grow(push);
  else{if(top){el.style.transition="none";el.style.transform="translateX(100%)"}
    push();if(top){void el.offsetWidth;el.style.transition="";el.style.transform="";top.el.classList.add("behind")}}
  onbind&&onbind(el);
  if(!top){if(small)place();void SH.root.offsetHeight;SH.bg.classList.add("show");SH.root.classList.add("show")}
  return el}
/* down to n pages open; the history already says so (called from popstate). The one place a going-back moves the
   pages: from wherever they are (a swipe hands over mid-way), to where they end. instant: the browser already showed
   its own going-back animation (Safari's edge swipe), so the pages are just put where they end, not animated twice. */
function popTo(n,instant){moved();if(n===0&&SH.done){SH.done();SH.done=SH.closing=null}if(SH.stack.length<=n)return;
  const tr0=instant?"none":"";
  if(n===0){const r=SH.root,b=SH.bg;SH.stack=[];SH.root=SH.bg=SH.small=null;after=null;r.style.transition=b.style.transition=tr0;r.classList.remove("show");r.style.transform="";b.classList.remove("show");setTimeout(()=>{r.remove();b.remove()},instant?0:450);return}
  if(n===1&&SH.stack[0].small)return shrink(SH.stack.splice(1).map(x=>x.el),instant);
  while(SH.stack.length>n){const pg=SH.stack.pop();pg.el.style.transition=tr0;pg.el.style.transform="translateX(100%)";setTimeout(()=>pg.el.remove(),instant?0:450)}
  const top=SH.stack[SH.stack.length-1];SH.root.classList.toggle("vfull",!!top.el.dataset.full);  /* full screen belongs to the viewer page that asked for it */onTop(top.el,tr0);
  if(instant)requestAnimationFrame(()=>top.el.style.transition="")}
/* back to the page he was on when n were open, and then what comes next (then: something he sees there) */
export const backTo=(n,then)=>{addEventListener("popstate",()=>then?.(),{once:true});history.go(n-SH.stack.length)};
/* closing goes through the history (back n entries); whatever changes the address next waits for it (a Promise) */
export function closeSheet(){if(!SH.stack.length)return Promise.resolve();if(SH.closing)return SH.closing;moved();
  const mine=SH.closing=new Promise(res=>SH.done=res);history.go(-SH.stack.length);
  /* what this waits for: history.go answers with a popstate within a frame or two; none in 600 ms means those entries were
     not the page's (it was reloaded with pages open), so it closes them itself. This closing only: what he opened since stays */
  setTimeout(()=>{if(SH.closing===mine)popTo(0)},600);
  return mine}
window.addEventListener("popstate",e=>{popTo(e.state?.sd||0,!!e.hasUAVisualTransition);if(S.full&&!e.state?.full&&!e.state?.sd)dropFull()});
/* drag the sheet down by its top or by its content when that is scrolled to the top: it follows the finger; let go
   past a quarter of its height, or flicked down, it closes; otherwise it springs back (numbers as Vaul uses) */
function dragSheet(root){let y0=0,x0=0,t0=0,dy=0,on=false,live=false,sc=null,lastY=0,lastT=0,v=0;
  root.addEventListener("touchstart",e=>{if(e.touches.length!==1||root._edge)return;const t=e.touches[0];
    const top=SH.stack[SH.stack.length-1]?.el;sc=top?.querySelector(".scroll");
    const atTop=e.target.closest(".grab")||e.target.closest(".spage>.nav,.phead")||(sc&&sc.contains(e.target)&&sc.scrollTop<=0&&!e.target.closest(".pzview,input,textarea"));
    if(!atTop)return;on=true;live=false;y0=lastY=t.clientY;x0=t.clientX;t0=lastT=e.timeStamp;dy=0},{passive:true});
  root.addEventListener("touchmove",e=>{if(!on)return;const t=e.touches[0];const d=t.clientY-y0;
    if(!live){if(Math.abs(t.clientX-x0)>Math.abs(d)||d<=4){if(d<-4||Math.abs(t.clientX-x0)>8)on=false;return}live=true;root.style.transition="none";SH.bg.style.transition="none"}
    e.preventDefault();dy=Math.max(0,d);v=(t.clientY-lastY)/Math.max(1,e.timeStamp-lastT);lastY=t.clientY;lastT=e.timeStamp;
    root.style.transform=`translateY(${dy}px)`;SH.bg.style.opacity=String(1-Math.min(1,dy/root.offsetHeight))},{passive:false});
  const end=()=>{if(!on)return;on=false;if(!live)return;live=false;root.style.transition="";SH.bg.style.transition="";SH.bg.style.opacity="";
    if(dy>root.offsetHeight*.25||v>.4){if(!root.classList.contains("small"))root.style.transform="translateY(100%)";closeSheet()}else root.style.transform=""};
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
      else if(a.id==="app")openPage(null);
      else{a.style.transition="transform .3s var(--ease)";a.style.transform="translateX(100%)";setTimeout(()=>history.back(),250)}}
    else{a.style.transition="transform .3s var(--ease)";a.style.transform="";if(b){b.style.transition="";b.style.transform=""}}};
  document.addEventListener("touchend",end);document.addEventListener("touchcancel",end)})();
function dropFull(){const d=$(".gfull");S.full=null;if(FULL.done){FULL.done();FULL.done=null}if(!d)return;d.classList.remove("show");setTimeout(()=>d.remove(),250)}
/* full screen is a layer over the tab page, like a sheet: going anywhere else first closes it, through its history entry */
const FULL={done:null};
export function closeFull(){if(!S.full)return Promise.resolve();if(FULL.done)return FULL.wait;
  const mine=FULL.wait=new Promise(res=>FULL.done=res);history.back();
  setTimeout(()=>{if(FULL.done&&FULL.wait===mine)dropFull()},600);  /* waits for history.back's popstate, as closeSheet does: none in 600 ms means the entry was not the page's (reloaded in full screen) */
  return FULL.wait}
