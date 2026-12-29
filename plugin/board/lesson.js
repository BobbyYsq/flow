/* a lesson walks him along the real buttons (lessons.js says which): one ring, one bubble, from its first moment to its last;
   the page round it looks as it always does, a veil nobody sees keeps his taps to what is ringed, and the box he writes in takes no word.
   Four phases: walk (the button nearest to where it goes that can be seen now is lit, wherever he starts from and whatever he opens
   meanwhile), teach (what is there, one thing at a time), self (back at the start, no veil, one line at the edge: he goes alone, and only after IDLE without a tap is the
   way lit), done. It listens to his taps on the real buttons and never taps for him. Which phase and which thing is kept in this tab, so it
   goes on when another page loads. What it cannot find for LOST ends it: a veil never stays over a page it does not fit. */
import {$, api, draft, S, WIDE} from "./core.js";
import {openPage} from "./opening.js";
import {tr} from "./words.js";
import {ask, toast} from "./bits.js";
import {closeSheet, curve, SH, still} from "./sheet.js";
import {setTab, workNow} from "./nav.js";
import {answer, begun, nameOf, tellOf} from "./guide.js";
import {LESSONS} from "./lessons.js";

const GIVEN=["paste","dragover","drop"],KEY="flow3-lesson",FROM="flow3-lesson-from",IDLE=8000,LOST=10000,READ=6000,GLIDE=460,PAD=6,GAP=12,TICK=1100,NOTE=2200;
let L=null,P="",I=0;               /* the lesson, its phase, the thing taught */
let root,veil,ring,tip,cover;      /* what is drawn */
let loop=0,last=null,calm=0,lit=null,said="",missing=0,setUp=-1,tapped=0,own=0,moving=0,scrolled="",rolls=0,sent=null,ended=0,hint=0,asking=false,room=[0,0];
const now=()=>performance.now(),title=()=>nameOf(L.id);
const keep=()=>{try{L?sessionStorage.setItem(KEY,JSON.stringify([L.id,P,I])):sessionStorage.removeItem(KEY)}catch(e){}};
/* while the way is shown, what stands in the box is what the lesson put there: he sends it, and changes nothing. Looked at every frame: the page may draw the box anew,
   and a letter typed before the next frame is refused (typed); a picture pasted or a file dropped too (given) */
const hold=on=>{const t=$("#say");if(t&&t.readOnly!==on)t.readOnly=on},led=()=>P==="walk"||P==="teach",typed=e=>{if(led()&&e.target.id==="say")e.preventDefault()},given=e=>{if(led()){e.preventDefault();e.stopPropagation()}};
const to=(p,i=0)=>{P=p;I=i;missing=0;scrolled="";sent=null;ended=0;keep()};

/* ---------- what is lit now ---------- */
/* what lies on top takes the taps, so only what is in it can be lit */
const upper=()=>document.querySelector(".alert-bg.show .alert")||(SH.stack.length?SH.stack[SH.stack.length-1].el:null);
const find=sel=>{const u=upper();return [...document.querySelectorAll(sel)].find(e=>(!u||u.contains(e))&&!root.contains(e)&&e.getClientRects().length)};
/* the furthest button of the way that he can see; under a page that is not on the way: how that page is closed */
const step=()=>{for(let i=L.route.length-1;i>=0;i--){const el=find(L.route[i][0]);if(el)return {el,key:"w"+i,say:L.route[i][1]()}}};
const way=()=>step()||shut();
/* a page that only says it is being read is not the wrong one: what he looks for may come. Not for ever: it may stay as empty as it is */
let fresh=null,since=0;const reading=el=>{if(fresh!==el){fresh=el;since=now()}return !!el.querySelector(".empty")&&!el.querySelector(".group,.card,.explain")&&now()-since<READ};
/* a small window is no page: a tap anywhere beside it closes it, so it is closed for him */
function shut(){if(upper()&&SH.root?.classList.contains("small")&&!document.querySelector(".alert-bg.show")){if(now()-own>1000){own=now();closeSheet()}return null}
  if(upper()&&reading(upper()))return null;
  const el=upper()&&find("[data-a='0'],[data-close]");return el?{el,key:"shut",say:tr("先把这一页关掉")}:null}
/* {el, key, say, look: he reads and taps 「下一步」 (open: and may use what is lit); wait: he only watches until it is over (ended: it is, said for a moment); free: nothing lit, the page is his (with look: nothing but 「下一步」)} */
function want(){
  if(P==="walk"&&L.there())to("teach",I);
  if(P==="walk")return way();
  if(P==="teach"){const t=L.teach[I];if(t.when&&!t.when()){next();return want()}if(!t.at)return {free:true,look:true,key:"t"+I,say:t.say()};const el=find(t.at);
    if(t.until?.()){if(t.wait&&el&&lit?.key==="t"+I){ended||=now();if(now()-ended<TICK)return {el,key:"t"+I,say:t.say(el),wait:true,ended:true}}
      next();return want()}
    if(el){if(t.set&&setUp!==I&&t.set()!==false)setUp=I;return {el,key:"t"+I,say:t.say(el),look:!t.tap&&!t.until,open:t.open,wait:t.wait}}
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
  const words=el.closest(".composer");  /* the bubble covers neither the thing nor the words that go with it (o), nor the top bar (u) */
  return {o:words?at(words).top-PAD:1/0,u:under(v),raw:r,hid:s&&shown<Math.min(r.height,(bottom-top)*.5)-2?s:null,l:Math.max(r.left-PAD,3),t:Math.max(r.top-PAD,v.top+3),r:Math.min(r.right+PAD,v.w-3),b:Math.min(r.bottom+PAD,v.end-3,bottom+PAD)}}
const near=(a,b,n=.6)=>a&&b&&["l","t","r","b","o","u"].every(k=>a[k]===b[k]||Math.abs(a[k]-b[k])<n);
/* the top bar of the page he is on: the bubble leaves it free, for that is where a page is closed */
const box=el=>el?.getClientRects().length?at(el):null;
const under=v=>Math.max(v.top,box((SH.stack.length&&!SH.root?.classList.contains("small")?SH.stack[SH.stack.length-1].el:document).querySelector(".nav"))?.bottom||0);
/* where the bubble stands while nothing is lit: under the top bar of the page he is on; above the bottom one when it has much to say, or the button he looks for is up there */
function edge(){const v=view(),h=tip._h,high=under(v)+8;
  const low=Math.min(v.end,...[".composer",".tabbar"].map(s=>box(document.querySelector(s))?.top??v.end))-h-8,goal=P==="self"&&box(step()?.el);
  return Math.round(P==="teach"||goal&&goal.top<high+h+4&&goal.bottom>high-4?low:high)}
/* the chat makes room where the bubble stands, so what the AI just said is read and not covered: at its end, or before its first words when the bubble stands high.
   The room only grows while the lesson lasts, so the words do not go up and down with every bubble */
const ROOM=["--room-over","--room-under"],roomless=()=>{room=[0,0];for(const k of ROOM)document.documentElement.style.removeProperty(k)};
function spare(x,y){const m=$("#msgs");if(!m||P==="done"||upper())return;const r=at(m),h=tip._h;if(x>=r.right||x+tip.offsetWidth<=r.left)return;
  const inside=!!lit&&m.contains(lit.el),i=inside||y+h/2>(r.top+r.bottom)/2?1:0,n=Math.min(Math.ceil(inside?h+2*GAP:i?r.bottom-y+GAP:y+h-r.top),Math.round(r.height-110));if(n<=room[i])return;
  const end=m.scrollHeight-m.scrollTop-m.clientHeight<80,c=[...m.children],was=c.at(-1)?.getBoundingClientRect().top;room[i]=n;document.documentElement.style.setProperty(ROOM[i],n+"px");
  if(end)m.scrollTop=m.scrollHeight;const d=was-c.at(-1)?.getBoundingClientRect().top;if(d&&!still())for(const e of c.slice(-15))e.animate([{translate:`0 ${d}px`},{translate:"0 0"}],{duration:GLIDE,easing:curve("--settle")})}
function place(b,ms){const v=view(),w=tip.offsetWidth,h=tip._h;let x,y;
  if(!b){x=(v.w-w)/2;y=edge()}
  else{x=Math.max(GAP,Math.min(v.w-w-GAP,(b.l+b.r)/2-w/2));const top=Math.min(b.t,b.o),low=top<b.t?0:v.end-b.b,over=top-b.u;
    y=low>=h+2*GAP||low>=over&&low>=h+GAP?b.b+GAP:over>=h+GAP?top-h-GAP:v.end-h-2*GAP}
  glide(tip,"translate",`${Math.round(x)}px ${Math.round(y)}px`,ms);spare(x,y)}
function write(w){const id=w.key+w.say;if(said===id)return;const first=!said;said=id;const h0=tip.offsetHeight,done=P==="done",line=w.key==="self",out=`<button class="lx" data-lx aria-label="${tr("退出这一课")}">✕</button>`,more=L.teach.slice(I+1).some(t=>!t.when||t.when());
  tip.classList.toggle("line",line);tip.innerHTML=line?`<div class="lin"><div class="lt">${w.say}</div>${out}</div>`:`<div class="lin"><div class="lh"><span>${title()}</span>${out}</div>`+
    (done?`<div class="ldone"><svg width="44" height="44" viewBox="0 0 44 44" fill="none" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="22" cy="22" r="20" pathLength="1"/><path d="M13 23l6.5 6.5L32 16" pathLength="1"/></svg><b>${w.say}</b></div>${tellOf(L.id)?`<div class="lt">${tellOf(L.id)}</div>`:""}`:`<div class="lt">${w.say}</div>`)+
    (done?`<div class="lb">${L.next?`<button class="later" data-lx>${tr("以后再说")}</button><button data-lesson="${L.next}">${tr("接着走")}</button>`:`<button data-lx>${tr("好")}</button>`}</div>`:w.look?`<div class="lb"><button data-ln>${more?tr("下一步"):L.bye?tr("学会了"):tr("我自己走一次")}</button></div>`:"")+(w.wait?`<div class="lwork"><div class="lrow"><i class="spin"></i><b></b></div><div class="bar"><i></i></div><span>${tr("不用点，做好了自己往下走")}</span></div>`:"")+`<div class="lnote"></div></div>`;
  clearTimeout(hint);work(w);tip._h=tip.firstChild.offsetHeight;if(still()||first)return void(tip.style.height=tip._h+"px");
  tip.style.height=h0+"px";glide(tip,"height",tip._h+"px");tip.firstChild.animate([{opacity:0},{opacity:1}],{duration:260,easing:"ease-out"})}
/* while the AI works: which step it is at, always moving, so nobody takes it for stuck */
function work(w){const row=tip.querySelector(".lwork"),{at}=workNow();if(!row)return;
  const k=w.ended?"over":at?at.done+"/"+at.total:"?";if(row._k===k||k==="?"&&row._k)return;row._k=k;row.classList.toggle("over",!!w.ended);
  row.querySelector("b").textContent=w.ended?tr("做好了"):at?tr("AI 正在做，第 {a} 步，共 {b} 步",{a:Math.min(at.done+1,at.total),b:at.total}):tr("AI 正在做");
  row.querySelector(".bar i").style.width=(w.ended?100:at?.total?100*at.done/at.total:0)+"%"}
/* a tap beside the light is answered: the ring springs, and the bubble says for a moment what to do instead ("": no more) */
function note(text){const el=tip.querySelector(".lnote");clearTimeout(hint);if(!el||el.textContent===text&&!text)return;
  if(el.textContent!==text){el.textContent=text;const h0=tip.offsetHeight;tip._h=tip.firstChild.offsetHeight;if(!still())tip.style.height=h0+"px";glide(tip,"height",tip._h+"px",240);place(lit?.b||null,240)}
  if(text)hint=setTimeout(()=>L&&note(""),NOTE)}
function beside(w){if(!w||w.ended||w.free&&!w.look||lit&&lit.key!==w.key||now()<moving)return;
  if(lit){const {b}=lit,g={l:b.l-5,t:b.t-5,r:b.r+5,b:b.b+5};ring.animate(still()?[{opacity:1},{opacity:.25},{opacity:1}]:[{clipPath:ringed(b)},{clipPath:ringed(g)},{clipPath:ringed(b)}],{duration:420,easing:"ease-out"})}
  note(w.wait?tr("还在做，马上好"):w.look?tr("看完了，点「{b}」",{b:tip.querySelector("[data-ln]")?.textContent||""}):tr("先点蓝框里的"))}
function show(on){if(veil._on===on)return;veil._on=on;for(const e of [veil,ring])glide(e,"opacity",on?"1":"0",300);veil.style.pointerEvents=on?"":"none"}
function frame(){loop=requestAnimationFrame(frame);if(document.hidden)return;hold(led());if(asking)return;const w=want();
  if(!w){cover.hidden=!lit;if(!missing)missing=now();else if(now()-missing>LOST){const at=`${L.id} ${P} ${I}`;quit();toast(tr("这一课和页面对不上，先到这里"));setTimeout(()=>{throw new Error("a lesson lost its way: "+at)})}return}
  missing=0;
  if(w.free){show(false);cover.hidden=true;lit=null;veil.style.pointerEvents=w.look?"":"none";if(w.look){veil._go?.cancel();veil.style.clipPath="none"}
    const k=w.key+view().w;if(last?.key!==k){last={key:k};write(w);last.y=edge();place(null);tip.classList.add("on");return}
    const y=edge();calm=last.now===y?calm+1:0;last.now=y;if(calm===2){if(last.y!==y){last.y=y;place(null)}else spare((view().w-tip.offsetWidth)/2,y)}return}  /* another page came, or the keyboard: it goes along once that stands still */
  if(w.wait&&said===w.key+w.say)work(w);
  const b=boxOf(w.el);calm=last?.key===w.key&&near(last.b,b)?calm+1:0;last={key:w.key,b};
  cover.hidden=!w.wait&&(!w.look||w.open)&&lit?.key===w.key&&now()>moving;  /* on its way, or only to be read: what shows through the hole takes no tap */
  /* what is lit already moves (the keyboard comes, a line is added): the ring stays on it */
  if(lit?.el===w.el&&said===w.key+w.say&&!b.hid&&now()>lit.t+GLIDE){if(!near(lit.b,b)){lit.b=b;for(const [e,c] of [[veil,holed(b)],[ring,ringed(b)]]){e._go?.cancel();e.style.clipPath=c}place(b,200)}return}
  /* its place is reached before it is lit: a busy browser begins late and rests on the way. Up to three times: the page drawn anew stops a scroll */
  if(sent){if(sent.on.isConnected&&Math.abs(sent.on.scrollTop-sent.to)>1.5&&now()-sent.t<2000)return;sent=null;calm=0;return}
  if(calm<(lit?.key!==w.key?2:said!==w.key+w.say&&!w.el.closest(".alert")?12:2))return;  /* what moves is waited for: a page sliding in, a list being scrolled; longer when the same thing has another button now: it may only be there until what he just tapped is done */
  if(b.hid&&(scrolled!==w.key||rolls<3)){rolls=scrolled===w.key?rolls+1:1;scrolled=w.key;const s=b.hid,h=s.clientHeight,d=b.raw.top-at(s).top;
    sent={on:s,to:Math.max(0,Math.min(s.scrollTop+d-Math.max(16,Math.min((h-b.raw.height)/2,h*.3)),s.scrollHeight-h)),t:now()};s.scrollTo({top:sent.to,behavior:still()?"auto":"smooth"});return}
  if(lit?.key===w.key&&near(lit.b,b,1)&&said===w.key+w.say){lit.el=w.el;return}  /* drawn anew in the same place */
  if(!lit){const wide={l:b.l-60,t:b.t-60,r:b.r+60,b:b.b+60};for(const e of [veil,ring])e._go?.cancel();veil.style.clipPath=holed(wide);ring.style.clipPath=ringed(wide)}
  lit={key:w.key,b,el:w.el,t:now()};moving=now()+GLIDE*.6;show(true);write(w);
  glide(veil,"clipPath",holed(b));glide(ring,"clipPath",ringed(b));place(b);tip.classList.add("on")}

/* ---------- his taps: heard before anything of the page hears them (window): a tap beside the light closes nothing there either ---------- */
function tapping(e){if(!L)return;const el=e.target;if(asking)return;
  if(el.closest("[data-lx]"))return leave()
  if(el.closest("[data-ln]"))return P==="teach"&&next();
  if(root.contains(el)&&!tip.contains(el)){e.stopPropagation();/* the veil: a quick hand is ahead of the light; the button is there already */
    const w=want(),t=w&&!w.free&&!w.look&&!w.wait&&document.elementsFromPoint(e.clientX,e.clientY).find(x=>w.el.contains(x));
    if(t)return t.click();
    return beside(w)}
  if(tip.contains(el)){if(!el.closest("button"))e.stopPropagation();return}
  const t=P==="teach"&&L.teach[I],w=want();
  /* a key of a computer reaches what the veil covers */
  if(e.isTrusted&&(veil._on||w?.free&&w.look)&&!(w?.el?.contains(el)&&!w.wait&&(!w.look||w.open))){e.preventDefault();e.stopPropagation();return}
  tapped=now();if(P==="self")return;
  if(w?.el?.contains(el)){if(!still()&&!el.closest("textarea,input"))w.el.animate([{scale:1},{scale:.95},{scale:1}],{duration:320,easing:curve("--spring")});if(t?.tap)next()}}
/* going back is his way out, except where he walks alone, and what a tap of his or the lesson itself closed */
const back=()=>{if(L&&P!=="self"&&P!=="done"&&now()-Math.max(tapped,own)>1000)quit()};
const key=e=>{if(L&&e.key==="Escape"&&!asking)leave()};

function draw(){root=document.createElement("div");root.className="lesson";root.innerHTML=`<div class="lveil"></div><div class="lring"></div><div class="lcover" hidden></div><div class="ltip" role="dialog" aria-live="polite"></div>`;
  [veil,ring,cover,tip]=root.children;document.body.append(root);document.activeElement?.blur?.();last=lit=null;said="";calm=0;setUp=-1;missing=0;veil._on=null;
  addEventListener("click",tapping,true);addEventListener("beforeinput",typed,true);for(const n of GIVEN)addEventListener(n,given,true);addEventListener("popstate",back);document.addEventListener("keydown",key);cancelAnimationFrame(loop);frame()}
/* his ✕: asked first, for it lies near what he is to tap. Meanwhile the lesson steps aside */
async function leave(){if(P==="done")return quit();asking=true;root.classList.add("aside");const yes=await ask(tr("要退出教程吗？以后在「？」里还能再走。"),tr("退出教程"));
  asking=false;root?.classList.remove("aside");tapped=own=now();missing=0;if(yes)quit()}
/* it is over: the page is his again */
function over(){L=null;hold(false);roomless();clearTimeout(hint);cancelAnimationFrame(loop);removeEventListener("click",tapping,true);removeEventListener("beforeinput",typed,true);for(const n of GIVEN)removeEventListener(n,given,true);removeEventListener("popstate",back);document.removeEventListener("keydown",key)}
export function quit(){if(!L)return;const learnt=P==="done";over();keep();
  const r=root;r.style.pointerEvents="none";r.classList.add("off");
  /* back to the page he came from: from the practice project always (nobody is left in a project that is not his), else when he went through the lesson */
  let from=null;try{from=sessionStorage.getItem(FROM);sessionStorage.removeItem(FROM)}catch(e){}setTimeout(()=>{r.remove();if(from&&(S.proj?.kind==="practice"||learnt)&&!from.startsWith(location.pathname+"#"))location.assign(from)},360)}
/* begin a lesson; one that was open ends */
export function begin(id){const l=LESSONS[id];if(!l)return;if(L){root.remove();over()}
  tapped=own=now();L=l;to("walk");begun(id);if(S.proj?.kind!=="practice")try{sessionStorage.setItem(FROM,location.pathname+(location.hash||"#"))}catch(e){}
  if(l.practice)return api("/api/practice",{show:id}).then(r=>{draft.set("",r.id);openPage(r.id,"chat");if(S.pid===r.id)location.reload()}).catch(e=>{L=null;keep();toast(e.message)});  /* another page, where it goes on (goOn) */
  return closeSheet().then(()=>{own=now();draw()})}
/* the page was loaded anew in the middle of one (another project, the list): it goes on */
export function goOn(){let k;try{k=JSON.parse(sessionStorage.getItem(KEY))}catch(e){}const l=k&&LESSONS[k[0]];if(!l||L)return;
  if(l.practice&&S.proj?.kind!=="practice")return void(keep(),sessionStorage.removeItem(FROM));  /* he left the practice project himself */
  L=l;[,P,I]=k;tapped=own=now();if(P==="done"||!l.teach[I])return void(L=null,keep());draw()}
