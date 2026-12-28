/* a lesson walks him along the real buttons (lessons.js says which): one ring, one bubble, from its first moment to its last;
   the page round it looks as it always does, and a veil nobody sees keeps his taps to what is ringed.
   Four phases: walk (the button nearest to where it goes that can be seen now is lit, wherever he starts from and whatever he opens
   meanwhile), teach (what is there, one thing at a time), self (back at the start, no veil, one line at the edge: he goes alone, and only after IDLE without a tap is the
   way lit), done. It listens to his taps on the real buttons and never taps for him. Which phase and which thing is kept in this tab, so it
   goes on when another page loads. What it cannot find for LOST ends it: a veil never stays over a page it does not fit. */
import {api, draft, openPage, S, WIDE} from "./core.js";
import {tr} from "./words.js";
import {toast} from "./bits.js";
import {closeSheet, curve, SH, still} from "./sheet.js";
import {setTab} from "./nav.js";
import {answer, begun, nameOf} from "./guide.js";
import {LESSONS} from "./lessons.js";

const KEY="flow3-lesson",FROM="flow3-lesson-from",IDLE=8000,LOST=10000,GLIDE=460,PAD=6,GAP=12;
let L=null,P="",I=0;               /* the lesson, its phase, the thing taught */
let root,veil,ring,tip,cover;      /* what is drawn */
let loop=0,last=null,calm=0,lit=null,said="",missing=0,setUp=-1,tapped=0,own=0,moving=0,scrolled="",rolls=0,sent=null;
const now=()=>performance.now(),title=()=>L.name?.()||nameOf(L.id);
const keep=()=>{try{L?sessionStorage.setItem(KEY,JSON.stringify([L.id,P,I])):sessionStorage.removeItem(KEY)}catch(e){}};
const to=(p,i=0)=>{P=p;I=i;missing=0;scrolled="";sent=null;keep()};

/* ---------- what is lit now ---------- */
/* what lies on top takes the taps, so only what is in it can be lit */
const upper=()=>document.querySelector(".alert-bg.show .alert")||(SH.stack.length?SH.stack[SH.stack.length-1].el:null);
const find=sel=>{const u=upper();return [...document.querySelectorAll(sel)].find(e=>(!u||u.contains(e))&&!root.contains(e)&&e.getClientRects().length)};
/* the furthest button of the way that he can see; under a page that is not on the way: how that page is closed */
const step=()=>{for(let i=L.route.length-1;i>=0;i--){const el=find(L.route[i][0]);if(el)return {el,key:"w"+i,say:L.route[i][1]()}}};
const way=()=>step()||shut();
/* a small window is no page: a tap anywhere beside it closes it, so it is closed for him */
function shut(){if(upper()&&SH.root?.classList.contains("small")&&!document.querySelector(".alert-bg.show")){if(now()-own>1000){own=now();closeSheet()}return null}
  const el=upper()&&find("[data-a='0'],[data-close]");return el?{el,key:"shut",say:tr("先把这一页关掉")}:null}
/* {el, key, say, look: he reads and taps 「下一步」 (open: and may use what is lit); wait: he only watches until it is over; free: nothing lit, the page is his} */
function want(){
  if(P==="walk"&&L.there())to("teach",I);
  if(P==="walk")return way();
  if(P==="teach"){const t=L.teach[I];if(t.when&&!t.when()){next();return want()}const el=find(t.at);
    if(t.until?.()){next();return want()}
    if(el){if(t.set&&setUp!==I){setUp=I;t.set()}return {el,key:"t"+I,say:t.say(el),look:!t.tap&&!t.until,open:t.open,wait:t.wait}}
    if(!L.there()&&!upper()&&now()-tapped>1500)to("walk",I);
    else if(t.maybe&&missing&&now()-missing>700)next();
    else if(!t.maybe&&(lit?.key==="shut"||missing&&now()-missing>900))return shut();
    return null}
  if(P==="self"){if(L.there()&&now()-own>600){to("done");answer(L.id,"learned")}
    else return now()-Math.max(tapped,own)>IDLE?way():{free:true,key:"self",say:tr("换你自己走一次：从这里走到「{n}」。",{n:title()})}}
  return {free:true,key:"done",say:L.bye?.()||tr("学会了")}}
function next(){if(I+1<L.teach.length)return to("teach",I+1);
  if(!L.there||L.bye)return to("done"),answer(L.id,"learned");
  own=now();to("self");closeSheet().then(()=>{own=now();if(L&&S.pid)setTab(WIDE.matches?"overview":"chat")})}

/* ---------- how it is drawn: only clip-path, translate and opacity move; the bubble's height with them ---------- */
/* where a thing is, measured from the corner everything here is drawn from. Not from the window's: while its keyboard pushes the page up, an iPhone counts
   a thing's place from what he sees, but draws what is fixed (this lesson) from the whole page */
const at=el=>{const r=el.getBoundingClientRect(),o=root.getBoundingClientRect();return {left:r.left-o.left,right:r.right-o.left,top:r.top-o.top,bottom:r.bottom-o.top,height:r.height}};
/* what he sees of the page: an iPhone's keyboard takes its lower part and may push the rest up (top) */
const view=()=>{const v=window.visualViewport,top=Math.round(v?.offsetTop||0),h=Math.round(v?.height||innerHeight);return {w:document.documentElement.clientWidth,h,top,end:top+h}};
/* always the same number of points, so one hole becomes the next: a round corner is five of them */
const ARC=[0,1,2,3,4].map(i=>i*Math.PI/8);
function round(b,g){const r=Math.min(12+g,(b.r-b.l)/2+g,(b.b-b.t)/2+g),l=b.l-g,t=b.t-g,x=b.r+g,y=b.b+g,p=(cx,cy,a)=>`${(cx+r*Math.cos(a)).toFixed(1)}px ${(cy+r*Math.sin(a)).toFixed(1)}px`,Q=Math.PI/2;
  const a=[...ARC.map(a=>p(x-r,y-r,a)),...ARC.map(a=>p(l+r,y-r,a+Q)),...ARC.map(a=>p(l+r,t+r,a+2*Q)),...ARC.map(a=>p(x-r,t+r,a+3*Q))];return [...a,a[0]].join(",")}
const holed=b=>`polygon(evenodd,0 0,100% 0,100% 100%,0 100%,0 0,${round(b,0)},0 0)`,ringed=b=>`polygon(evenodd,${round(b,4)},${round(b,0)})`;
function glide(el,prop,goal,ms=GLIDE){const from=getComputedStyle(el)[prop];el._go?.cancel();el.style[prop]=goal;if(still()||from==="none"||!from)return;
  const a=el._go=el.animate([{[prop]:from},{[prop]:goal}],{duration:ms,easing:curve("--settle")});return a}
/* the thing's place, cut to what can be seen of it; null: out of sight in what it scrolls in, which is moved first */
function boxOf(el){const r=at(el),v=view();let s=el.parentElement;while(s&&!(s.scrollHeight>s.clientHeight+1&&/auto|scroll/.test(getComputedStyle(s).overflowY)))s=s.parentElement;
  const q=s?at(s):{top:v.top,bottom:v.end},top=Math.max(q.top,v.top),bottom=Math.min(q.bottom,v.end),shown=Math.min(r.bottom,bottom)-Math.max(r.top,top);
  return {raw:r,hid:s&&shown<Math.min(r.height,(bottom-top)*.5)-2?s:null,l:Math.max(r.left-PAD,3),t:Math.max(r.top-PAD,v.top+3),r:Math.min(r.right+PAD,v.w-3),b:Math.min(r.bottom+PAD,v.end-3,bottom+PAD)}}
const near=(a,b,n=.6)=>a&&b&&["l","t","r","b"].every(k=>Math.abs(a[k]-b[k])<n);
/* where the bubble stands while nothing is lit: under the top bar of the page he is on; above the bottom one when the button he looks for is there */
function edge(){const v=view(),h=tip._h,small=SH.root?.classList.contains("small"),box=el=>el?.getClientRects().length?at(el):null;
  const bar=box((!small&&SH.stack.length?SH.stack[SH.stack.length-1].el:document).querySelector(".nav")),high=Math.max(bar?.bottom||0,v.top)+8;
  const low=Math.min(v.end,...[".composer",".tabbar"].map(s=>box(document.querySelector(s))?.top??v.end))-h-8,goal=P==="self"&&box(step()?.el);
  return Math.round(goal&&goal.top<high+h+4&&goal.bottom>high-4?low:high)}
function place(b,ms){const v=view(),w=tip.offsetWidth,h=tip._h;let x,y;
  if(!b){x=(v.w-w)/2;y=edge()}
  else{x=Math.max(GAP,Math.min(v.w-w-GAP,(b.l+b.r)/2-w/2));const under=v.end-b.b,over=b.t-v.top;
    y=under>=h+2*GAP||under>=over&&under>=h+GAP?b.b+GAP:over>=h+GAP?b.t-h-GAP:v.end-h-2*GAP}
  glide(tip,"translate",`${Math.round(x)}px ${Math.round(y)}px`,ms)}
function write(w){const id=w.key+w.say;if(said===id)return;const first=!said;said=id;const h0=tip.offsetHeight,done=P==="done",line=w.key==="self",out=`<button class="lx" data-lx aria-label="${tr("退出这一课")}">✕</button>`,more=L.teach.slice(I+1).some(t=>!t.when||t.when());
  tip.classList.toggle("line",line);tip.innerHTML=line?`<div class="lin"><div class="lt">${w.say}</div>${out}</div>`:`<div class="lin"><div class="lh"><span>${title()}</span>${out}</div>`+
    (done?`<div class="ldone"><svg width="44" height="44" viewBox="0 0 44 44" fill="none" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="22" cy="22" r="20" pathLength="1"/><path d="M13 23l6.5 6.5L32 16" pathLength="1"/></svg><b>${w.say}</b></div>`:`<div class="lt">${w.say}</div>`)+
    (done?`<div class="lb"><button data-lx>${tr("好")}</button></div>`:w.look?`<div class="lb"><button data-ln>${more?tr("下一步"):L.bye?tr("学会了"):tr("我自己走一次")}</button></div>`:"")+`</div>`;
  tip._h=tip.firstChild.offsetHeight;if(still()||first)return void(tip.style.height=tip._h+"px");
  tip.style.height=h0+"px";glide(tip,"height",tip._h+"px");tip.firstChild.animate([{opacity:0},{opacity:1}],{duration:260,easing:"ease-out"})}
function show(on){if(veil._on===on)return;veil._on=on;for(const e of [veil,ring])glide(e,"opacity",on?"1":"0",300);veil.style.pointerEvents=on?"":"none"}
function frame(){loop=requestAnimationFrame(frame);if(document.hidden)return;const w=want();
  if(!w){cover.hidden=!lit;if(!missing)missing=now();else if(now()-missing>LOST){const at=`${L.id} ${P} ${I}`;quit();toast(tr("这一课和页面对不上，先到这里"));setTimeout(()=>{throw new Error("a lesson lost its way: "+at)})}return}
  missing=0;
  if(w.free){show(false);cover.hidden=true;lit=null;const k=w.key+view().w;if(last?.key!==k){last={key:k};write(w);last.y=edge();place(null);tip.classList.add("on");return}
    const y=edge();calm=last.now===y?calm+1:0;last.now=y;if(calm===2&&last.y!==y){last.y=y;place(null)}return}  /* another page came, or the keyboard: it goes along once that stands still */
  const b=boxOf(w.el);calm=last?.key===w.key&&near(last.b,b)?calm+1:0;last={key:w.key,b};
  cover.hidden=!w.wait&&(!w.look||w.open)&&lit?.key===w.key&&now()>moving;  /* on its way, or only to be read: what shows through the hole takes no tap */
  /* what is lit already moves (the keyboard comes, a line is added): the ring stays on it */
  if(lit?.el===w.el&&said===w.key+w.say&&!b.hid&&now()>lit.t+GLIDE){if(!near(lit.b,b)){lit.b=b;for(const [e,c] of [[veil,holed(b)],[ring,ringed(b)]]){e._go?.cancel();e.style.clipPath=c}place(b,200)}return}
  /* its place is reached before it is lit: a busy browser begins late and rests on the way. Up to three times: the page drawn anew stops a scroll */
  if(sent){if(sent.on.isConnected&&Math.abs(sent.on.scrollTop-sent.to)>1.5&&now()-sent.t<2000)return;sent=null;calm=0;return}
  if(calm<(lit?.key!==w.key?2:said!==w.key+w.say?12:2))return;  /* what moves is waited for: a page sliding in, a list being scrolled; longer when the same thing has another button now: it may only be there until what he just tapped is done */
  if(b.hid&&(scrolled!==w.key||rolls<3)){rolls=scrolled===w.key?rolls+1:1;scrolled=w.key;const s=b.hid,h=s.clientHeight,d=b.raw.top-at(s).top;
    sent={on:s,to:Math.max(0,Math.min(s.scrollTop+d-Math.max(16,Math.min((h-b.raw.height)/2,h*.3)),s.scrollHeight-h)),t:now()};s.scrollTo({top:sent.to,behavior:still()?"auto":"smooth"});return}
  if(lit?.key===w.key&&near(lit.b,b,1)&&said===w.key+w.say){lit.el=w.el;return}  /* drawn anew in the same place */
  if(!lit){const wide={l:b.l-60,t:b.t-60,r:b.r+60,b:b.b+60};for(const e of [veil,ring])e._go?.cancel();veil.style.clipPath=holed(wide);ring.style.clipPath=ringed(wide)}
  lit={key:w.key,b,el:w.el,t:now()};moving=now()+GLIDE*.6;show(true);write(w);
  glide(veil,"clipPath",holed(b));glide(ring,"clipPath",ringed(b));place(b);tip.classList.add("on")}

/* ---------- his taps ---------- */
function tapping(e){if(!L)return;const el=e.target;
  if(el.closest("[data-lx]"))return quit()
  if(el.closest("[data-ln]"))return P==="teach"&&next();
  if(root.contains(el)&&!tip.contains(el)){/* the veil: a quick hand is ahead of the light; the button is there already */
    const w=want(),t=w&&!w.free&&!w.look&&!w.wait&&document.elementsFromPoint(e.clientX,e.clientY).find(x=>w.el.contains(x));
    if(t)return t.click();
    if(lit)ring.animate([{opacity:1},{opacity:.25},{opacity:1}],{duration:420});return}
  if(tip.contains(el))return;
  tapped=now();const t=P==="teach"&&L.teach[I],w=P==="self"?null:want();
  if(w?.el?.contains(el)){if(!still()&&!el.closest("textarea,input"))w.el.animate([{scale:1},{scale:.95},{scale:1}],{duration:320,easing:curve("--spring")});if(t?.tap)next()}}
/* going back is his way out, except where he walks alone, and what a tap of his or the lesson itself closed */
const back=()=>{if(L&&P!=="self"&&P!=="done"&&now()-Math.max(tapped,own)>1000)quit()};
const key=e=>{if(L&&e.key==="Escape")quit()};

function draw(){root=document.createElement("div");root.className="lesson";root.innerHTML=`<div class="lveil"></div><div class="lring"></div><div class="lcover" hidden></div><div class="ltip" role="dialog" aria-live="polite"></div>`;
  [veil,ring,cover,tip]=root.children;document.body.append(root);last=lit=null;said="";calm=0;setUp=-1;missing=0;veil._on=null;
  document.addEventListener("click",tapping,true);addEventListener("popstate",back);document.addEventListener("keydown",key);cancelAnimationFrame(loop);frame()}
export function quit(){if(!L)return;const learnt=P==="done";L=null;keep();cancelAnimationFrame(loop);document.removeEventListener("click",tapping,true);removeEventListener("popstate",back);document.removeEventListener("keydown",key);
  const r=root;r.style.pointerEvents="none";r.classList.add("off");
  /* back to the page he came from: from the practice project always (nobody is left in a project that is not his), else when he went through the lesson */
  let from=null;try{from=sessionStorage.getItem(FROM);sessionStorage.removeItem(FROM)}catch(e){}setTimeout(()=>{r.remove();if(from&&(S.proj?.kind==="practice"||learnt)&&!from.startsWith(location.pathname+"#"))location.assign(from)},360)}
/* begin a lesson; one that was open ends */
export function begin(id){const l=LESSONS[id];if(!l)return;if(L){L=null;root.remove();cancelAnimationFrame(loop);document.removeEventListener("click",tapping,true);removeEventListener("popstate",back);document.removeEventListener("keydown",key)}
  tapped=own=now();L=l;to("walk");begun(id);if(S.proj?.kind!=="practice")try{sessionStorage.setItem(FROM,location.pathname+(location.hash||"#"))}catch(e){}
  if(l.practice)return api("/api/practice",{show:id}).then(r=>{draft.set("",r.id);openPage(r.id,"chat");if(S.pid===r.id)location.reload()}).catch(e=>{L=null;keep();toast(e.message)});  /* another page, where it goes on (goOn) */
  return closeSheet().then(()=>{own=now();draw()})}
/* the page was loaded anew in the middle of one (another project, the list): it goes on */
export function goOn(){let k;try{k=JSON.parse(sessionStorage.getItem(KEY))}catch(e){}const l=k&&LESSONS[k[0]];if(!l||L)return;
  if(l.practice&&S.proj?.kind!=="practice")return void(keep(),sessionStorage.removeItem(FROM));  /* he left the practice project himself */
  L=l;[,P,I]=k;tapped=own=now();if(P==="done"||!l.teach[I])return void(L=null,keep());draw()}
