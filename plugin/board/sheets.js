/* sheets: a stack of pages in one sheet, as in iOS (settings, a task, a module, a class, a document) */
import {$, HC, MSTATE, S, WIDE, api, ask, bar, effortName, esc, healthKv, hpill, loadWords, md, modelName, myLang, openPage, orig, pill, said, toast, tr, LANGS} from "./core.js";
import {OPEN, adoptChat, canTable} from "./overview.js";
import {dropFull, linkText, openPaid, workList} from "./structure.js";
import {setTab} from "./events.js";
import {sayTo, sayWhy} from "./say.js";
import {openBackup} from "./backup.js";
import {loadHome, loadProject, removeProject, render} from "./page.js";

/* ---------- sheets: a stack of pages in one sheet, as in iOS ----------
   Opening something from inside a sheet pushes a page that slides in from the right; 「‹ title」 or a swipe from the
   left edge goes back one page; 「完成」, the backdrop or dragging the sheet down closes them all. Each page is one entry
   in the browser's history (state sd = pages open), so the browser's back and Safari's own edge swipe go back too. */
export const SH={stack:[],root:null,bg:null};
history.replaceState({sd:0,n:0},"",location.href);
function pageHTML(title,body,prev,act){return `<div class="nav"><div class="side">${prev!=null?`<button class="navbtn" data-back>‹ ${esc(prev)}</button>`:""}</div><h1><span class="ttl">${esc(title)}</span></h1><div class="side r">${act||""}<button class="navbtn" data-close style="font-weight:600">${tr("完成")}</button></div></div><div class="scroll"><div class="pad">${body}</div></div>`}
export function sheet(title,body,onbind,opt={}){
  if(opt.replace&&SH.stack.length){const pg=SH.stack[SH.stack.length-1];const prev=SH.stack[SH.stack.length-2];pg.title=title;pg.el.innerHTML=pageHTML(title,body,prev?prev.title:null,opt.act);onbind&&onbind(pg.el);return pg.el}
  if(!SH.root){SH.bg=document.createElement("div");SH.bg.className="sheet-bg";SH.root=document.createElement("div");SH.root.className="sheet";SH.root.setAttribute("role","dialog");
    SH.root.innerHTML=`<div class="grab"></div><div class="spages"></div>`;document.body.append(SH.bg,SH.root);SH.bg.onclick=()=>closeSheet();
    dragSheet(SH.root);void SH.root.offsetHeight;SH.bg.classList.add("show");SH.root.classList.add("show")}
  const prev=SH.stack[SH.stack.length-1];
  const el=document.createElement("div");el.className="spage";el.innerHTML=pageHTML(title,body,prev?prev.title:null,opt.act);
  if(prev){el.style.transition="none";el.style.transform="translateX(100%)"}
  SH.root.querySelector(".spages").append(el);SH.stack.push({title,el});history.pushState({sd:SH.stack.length,n:history.state?.n||0},"");  /* n: the page's steps, kept (events.go) */
  if(prev){void el.offsetWidth;el.style.transition="";el.style.transform="";prev.el.classList.add("behind")}
  onbind&&onbind(el);return el}
/* down to n pages open; the history already says so (called from popstate). The one place a going-back moves the
   pages: from wherever they are (a swipe hands over mid-way), to where they end. instant: the browser already showed
   its own going-back animation (Safari's edge swipe), so the pages are just put where they end, not animated twice. */
function popTo(n,instant){S.sheetN++;if(n===0&&SH.done){SH.done();SH.done=SH.closing=null}if(SH.stack.length<=n)return;
  const tr0=instant?"none":"";
  if(n===0){const r=SH.root,b=SH.bg;SH.stack=[];SH.root=SH.bg=null;r.style.transition=b.style.transition=tr0;r.classList.remove("show");r.style.transform="";b.classList.remove("show");setTimeout(()=>{r.remove();b.remove()},instant?0:450);return}
  while(SH.stack.length>n){const pg=SH.stack.pop();pg.el.style.transition=tr0;pg.el.style.transform="translateX(100%)";setTimeout(()=>pg.el.remove(),instant?0:450)}
  const top=SH.stack[SH.stack.length-1];SH.root.classList.toggle("vfull",!!top.el.dataset.full);  /* full screen belongs to the viewer page that asked for it */top.el.style.transition=tr0;top.el.style.transform="";top.el.classList.remove("behind");
  if(instant)requestAnimationFrame(()=>top.el.style.transition="")}
/* closing goes through the history (back n entries); whatever changes the address next waits for it (a Promise) */
export function closeSheet(){if(!SH.stack.length)return Promise.resolve();if(SH.closing)return SH.closing;S.sheetN++;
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
    /* the project page goes back to the page he was on before (events.go), or to the list when there is none */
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
/* details open the same way wherever their name appears: a page pushed in a sheet that is open, else a new sheet */
export async function openTask(tid){
  const my=++S.sheetN;
  try{const t=await api(`/api/task?p=${encodeURIComponent(S.pid)}&t=${encodeURIComponent(tid)}`);if(my!==S.sheetN)return;const h=t.header,sec=t.sections;
    const [done,total]=(h.step||"0/0").split("/").map(Number);
    let b=`<div class="group" style="padding:12px 16px"><div style="display:flex;justify-content:space-between;align-items:center;gap:8px"><b>${orig(t)}${esc(h._title||tid)}</b>${pill(h.state)}</div><div class="s" style="color:var(--sub);margin-top:6px">${esc(h.line||"")}</div>${bar({done:done||0,total:total||0})}${h.ai&&h.ai!=="-"?`<div class="s" style="color:var(--sub);font-size:13px;margin-top:6px">${tr("在做的 AI：")}${esc(h.ai)}</div>`:""}${parseInt(h.checks)>0?`<div class="s" style="color:var(--sub);font-size:13px;margin-top:4px">${tr("已查 {n} 次（每件任务做好的东西最多查一次；你说再查才再查）",{n:parseInt(h.checks)})}</div>`:""}${t.checks_changed?`<div class="s" style="color:var(--sub);font-size:13px;margin-top:4px;overflow-wrap:anywhere">${t.checks_changed.length?`<b>${tr("这次动过检查：")}</b>${esc(t.checks_changed.join("、"))}`:tr("这次没动过检查（按文件名认，起了怪名字的认不出）")}</div>`:""}</div>`;
    const T=(S.proj.tasks||[]).find(x=>x.id===tid)||{};const w=T.who;const live=!["done","stopped"].includes(h.state);
    if(h.state==="paused")b+=`<button class="btn" data-tsay="${esc(tr("接着做任务「{t}」",{t:h._title||tid}))}">${tr("接着做")}</button>`;
    if(T.modules&&T.modules.length&&live)b+=`<button class="btn plain" id="tmap">${tr("在模块图上看这件任务改到哪")}</button>`;
    if(live)b+=workList(T);
    /* one chat per project: he talks to it only in 「对话」, where waiting and 「停下，先听这句」 already live; this page only says who is doing it */
    if(live){b+=`<div class="sec">${tr("谁在做")}</div><div class="group" style="padding:10px 12px">`+
      `<div class="s" style="margin-bottom:8px">${!w?tr("这件任务还没写是谁在做。"):w.board?tr("看板上的这个对话。"):w.id?tr("「{n}」，不是看板上现在的对话。点「换成它」，看板以后就跟它说（你在终端里说的也是它）。",{n:esc(w.name)}):tr("「{n}」，它已经不在你的对话列表里。看板上的对话会从任务记录接着做。",{n:esc(w.name)})}</div>`+
      `<div class="s" style="color:var(--sub);margin-bottom:8px">${tr("做到哪了就看上面的进度和下面每一步的记录，不用问它。要跟它说话去「对话」：它正在做事时，能插话的 AI 这一轮就读到你的话，其他的排队到这一轮做完；急的话点「停下，先听这句」。")}</div>`+
      (w&&!w.board&&w.id?`<button class="btn plain" id="tadopt" style="margin:0 0 8px;width:100%">${tr("换成它")}</button>`:"")+
      `<button class="btn" id="tgo" style="margin:0;width:100%">${w&&!w.board&&w.id?tr("换成它，去「对话」里说"):tr("去「对话」里说这件事")}</button></div>`}
    if(h["needs-him"]&&h["needs-him"]!=="-")b+=`<div class="needs"><b>${tr("需要你")}</b><div class="s">${esc(h["needs-him"])}</div></div>`;
    for(const [k,label] of [["handback",tr("验收（做完了什么、怎么试）")],["plan",tr("方案")],["summary",tr("总结")],["progress",tr("每一步的记录")],["asked",tr("你的原话")]])
      if(sec[k])b+=`<div class="sec">${label}</div><div class="doc md">${md(sec[k])}</div>`;
    sheet(h._title||tid,b,sh=>{
      const tm=$("#tmap",sh);if(tm)tm.onclick=()=>{closeSheet();showStructure({task:tid})};
      const ad=$("#tadopt",sh);if(ad)ad.onclick=async()=>{if(await adoptChat(w.id,w.name)){closeSheet();toast(tr("看板换成了「{n}」",{n:w.name}))}};
      /* to 「对话」 with a line ready for him to send: the chat doing it is not the board's → adopt it first, so he never talks to a second chat */
      const go=async text=>{if(w&&!w.board&&w.id&&!await adoptChat(w.id,w.name))return;
        await closeSheet();if(!WIDE.matches)await setTab("chat");const say=$("#say");if(say){say.value=text;say.focus()}};
      const tg=$("#tgo",sh);if(tg)tg.onclick=()=>go(tr("（关于任务「{t}」）",{t:h._title||tid}));
      for(const x of sh.querySelectorAll("[data-tsay]"))x.onclick=()=>go(x.dataset.tsay)})}catch(e){toast(tr("打不开：")+e.message)}}
/* 「结构」 with a filter chosen: from a task (its modules) or from a module (it and its connections) */
export function showStructure(f){S.sfilter=f;S.sview="mods";return setTab("structure")}
export function openMod(id){
  const M=S.proj.modules;const m=M.find(x=>x.id===id);if(!m)return;
  const usedBy=M.filter(x=>x.uses.includes(id));const by=Object.fromEntries(M.map(x=>[x.id,x]));
  /* each connection with what it is used for (the card's words in brackets after the id): the map's lines carry none */
  const chips=(a,what)=>a.length?`<div class="links col">`+a.map(x=>{const w=what(x);return `<button data-mod="${esc(x)}">${esc(by[x]?.name||x)}${w?`<span class="lp"> — ${esc(w)}</span>`:""}</button>`}).join("")+`</div>`:"—";
  const cls=Object.fromEntries((S.proj.classes||[]).map(c=>[c.id,c]));
  const tasks=S.proj.tasks.filter(t=>OPEN(t)&&(t.modules||[]).some(x=>x.id===id));
  const b=`<div class="doc">${m.src==="original"?`<div class="explain" style="margin-top:0">${tr("还没有译文，下面是原文。")}</div>`:""}<div class="kv"><span class="k">${tr("状态")}</span><span>${pill(m.state||"ok",MSTATE)}</span>${tasks.length?`<span class="k">${tr("在改它的")}</span><span><div class="links">${tasks.map(t=>`<button data-task="${esc(t.id)}">${esc(t.title)} · ${tr(t.modules.find(x=>x.id===id).st)}</button>`).join("")}</div></span>`:""}<span class="k">${tr("健康")}</span><span>${healthKv(id)}</span><span class="k">${tr("负责")}</span><span>${esc(m.does)}</span><span class="k">${tr("输入")}</span><span>${esc(m.inputs||"—")}</span><span class="k">${tr("输出")}</span><span>${esc(m.outputs||"—")}</span><span class="k">${tr("用到")}</span><span>${chips(m.uses,x=>(m.labels||{})[x])}</span><span class="k">${tr("被谁用")}</span><span>${chips(usedBy.map(x=>x.id),x=>(by[x].labels||{})[id])}</span><span class="k">${tr("由哪些类")}</span><span>${m.classes.length?`<div class="links">`+m.classes.map(c=>`<button data-cls="${esc(c)}">${esc(cls[c]?.name||c)}</button>`).join("")+`</div>`:"—"}</span><span class="k">${tr("文件")}</span><span style="font-size:13px;color:var(--sub);overflow-wrap:anywhere">${esc(m.files||"—")}</span></div></div>
  <button class="btn plain" id="mfocus">${tr("在图上只看它和它的连接")}</button>`;
  sheet(m.name||id,b,sh=>{$("#mfocus",sh).onclick=()=>{closeSheet();showStructure({mod:id})}})}
export function openCls(id){
  const C=S.proj.classes;const c=C.find(x=>x.id===id);if(!c)return toast(tr("没有这个类的说明"));
  const kids=C.filter(x=>x.parent===id);const parent=C.find(x=>x.id===c.parent);
  const used=S.proj.modules.filter(m=>m.classes.includes(id));
  /* where it sits: every ancestor from the root down, each one tappable */
  const up=[];for(let p=parent;p&&!up.includes(p);p=C.find(x=>x.id===p.parent))up.unshift(p);
  const path=up.length?`<div class="cpath">${up.map(p=>`<button data-cls="${esc(p.id)}">${esc(p.name||p.id)}</button>`).join(" › ")} › <b>${esc(c.name||id)}</b></div>`:"";
  const b=`${path}<div class="doc">${c.src==="original"?`<div class="explain" style="margin-top:0">${tr("还没有译文，下面是原文。")}</div>`:""}<div class="kv"><span class="k">${tr("是什么")}</span><span>${esc(c.is)}</span><span class="k">${tr("规矩")}</span><span>${esc(c.rules||"—")}</span><span class="k">${tr("哪种")}</span><span>${c.kind==="abstract"?tr("抽象：只是一份定义，自己不装东西，用的是从它派生的具体类"):tr("具体：项目里真有的东西是它的实例")}</span>${(c.links||[]).length?`<span class="k">${tr("和谁有关")}</span><span>${c.links.map(l=>esc(linkText(l,C))).join("；")}</span>`:""}<span class="k">${tr("母类")}</span><span>${parent?`<div class="links"><button data-cls="${esc(parent.id)}">${esc(parent.name||parent.id)}</button></div>`:tr("（它自己就是母类）")}</span><span class="k">${tr("派生出")}</span><span>${kids.length?`<div class="links">`+kids.map(k=>`<button data-cls="${esc(k.id)}">${esc(k.name||k.id)}</button>`).join("")+`</div>`:"—"}</span><span class="k">${tr("实例")}</span><span>${c.instances&&c.instances.length?esc(c.instances.join("、")):"—"}</span>${HC(id)?`<span class="k">${tr("健康")}</span><span>${hpill(HC(id))} ${HC(id).reasons.map(r=>esc(tr(r))).join("、")}${HC(id).unowned.length?`<div style="font-size:13px;color:var(--sub);overflow-wrap:anywhere">${tr("不归任何模块的文件：{f}",{f:esc(HC(id).unowned.join("、"))})}</div>`:""}</span>`:""}<span class="k">${tr("符合吗")}</span><span>${c.fits==="yes"?`<span class="pill p-green">${tr("符合")}</span>`:`<span class="pill p-orange">${c.fits?tr("不符合"):tr("没写符不符合")}</span><div style="margin-top:6px">${esc(c.gap&&c.gap!=="-"?c.gap:"")}</div>`}</span><span class="k">${tr("用在")}</span><span>${used.length?`<div class="links">`+used.map(m=>`<button data-mod="${esc(m.id)}">${esc(m.name||m.id)}</button>`).join("")+`</div>`:"—"}</span></div></div>`;
  sheet(c.name||id,b)}
/* switching language: one flow. Count what would stay untranslated, then ask him in the language he reads now;
   cancel changes nothing. Translating means understanding, so each project's own chat does it (skill language). */
async function switchLanguage(v,fill){
  const cur=S.home?.settings?.language||myLang();if(v===cur&&!fill)return closeSheet();
  let pv;try{pv=await api(`/api/language/preview?lang=${encodeURIComponent(v)}`)}catch(e){return toast(e.message)}
  const ps=pv.projects.filter(p=>p.docs||p.shown||p.words||p.flow);const total=pv.words+pv.flow+ps.reduce((a,p)=>a+p.docs+p.shown,0);
  const go=async(translate,ids)=>{try{const r=await api("/api/language",{language:v,translate,...(ids?{projects:ids}:{})});S.home.settings.language=v;await loadWords();closeSheet();await loadHome();render();
      const sent=Object.entries(r.sent||{});const ok=sent.filter(([,x])=>x==="ok").length;const not=sent.filter(([,x])=>x!=="ok").map(([id])=>(S.home.projects.find(p=>p.id===id)||{}).name||id);
      toast(!translate?tr("已改成 {v}",{v}):not.length?tr("已交给 {n} 个项目的对话去翻；{p} 的对话这次没接上（正忙、在终端里开着，或读不到对话列表），等一会儿在设置里点「翻译还没翻的」。",{n:ok,p:not.join("、")}):tr("已交给 {n} 个项目的对话去翻；翻好后看板自动换上。",{n:ok}))}
    catch(e){toast(e.message)}};
  if(!total){if(fill)return toast(tr("{v} 都翻好了。",{v}));return go(false)}
  sheet(fill?tr("翻译还没翻的"):tr("换成 {v}",{v}),`<div class="explain" style="margin-top:0">${tr("下面这些还没有 {v} 版，或者旧了：",{v:esc(v)})}</div><div class="group">`+
    (pv.words?`<div class="row"><div class="main"><div class="t">${tr("看板上的字")}</div><div class="s">${tr("{n} 句",{n:pv.words})}</div></div></div>`:"")+
    (pv.flow?`<div class="row"><div class="main"><div class="t">${tr("flow 的规则页和原则解释")}</div><div class="s">${tr("{n} 份",{n:pv.flow})}</div></div></div>`:"")+
    ps.map(p=>`<button class="row lgp" data-lgp="${esc(p.id)}" aria-pressed="true"><span class="ck"><svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3.2" stroke-linecap="round" stroke-linejoin="round"><path d="M5 12.5l4.5 4.5L19 7.5"/></svg></span><div class="main"><div class="t">${esc(p.name)}</div><div class="s">${tr("文档 {d} 份，任务和卡片 {s} 份",{d:p.docs,s:p.shown})}${p.words?tr("；还翻看板上的字"):""}${p.flow?tr("；还翻 flow 的规则页和原则解释"):""}</div><div class="s">${p.paid?tr("由 {ai} 翻：按量付费，会花钱，到你设的每天上限就不再开始",{ai:esc(p.ai)}):tr("由 {ai} 翻：用订阅额度，额度快用完时不开始",{ai:esc(p.ai)})}</div></div></button>`).join("")+`</div>
    ${ps.length>1?`<div class="explain">${tr("不勾的项目这次不翻，照样显示原文；以后想翻，在设置里点「翻译还没翻的」再勾上。")}</div>`:""}
    <div class="explain">${tr("翻译由每个项目自己的对话来做，大约几分钟到半小时；翻好存下来；换回来时只翻这期间改过的。没翻到的地方先显示原文，标「原文」。")}</div>
    <button class="btn" id="lgall">${fill?tr("全部翻译"):tr("换并全部翻译")}</button>${fill?"":`<button class="btn plain" id="lgonly">${tr("只换语言")}</button>`}<button class="btn plain" id="lgno">${tr("取消")}</button>`,sh=>{
    /* each project he ticks is translated, the others keep showing their original (he may not want every project translated) */
    const ticked=()=>[...sh.querySelectorAll("[data-lgp]")].filter(b=>b.getAttribute("aria-pressed")==="true").map(b=>b.dataset.lgp);
    const all=$("#lgall",sh),label=all.textContent;
    sh.querySelectorAll("[data-lgp]").forEach(b=>b.onclick=e=>{e.stopPropagation();b.setAttribute("aria-pressed",b.getAttribute("aria-pressed")==="true"?"false":"true");
      const n=ticked().length;all.disabled=!n;  /* the board's words go to one of the ticked projects too: none ticked, nobody would translate anything */
      all.textContent=n===ps.length?label:fill?tr("翻译勾上的 {n} 个",{n}):tr("换并翻译勾上的 {n} 个",{n})});
    all.onclick=()=>go(true,ticked());const o=$("#lgonly",sh);if(o)o.onclick=()=>go(false);$("#lgno",sh).onclick=()=>history.back()})}
export function openAdd(){
  sheet(tr("添加项目"),`<div class="seg" id="addseg" style="--n:2;--i:0"><span class="thumb"></span><button class="on" data-m="old">${tr("已有的项目")}</button><button data-m="new">${tr("新建项目")}</button></div>
  <div id="addold"><div class="sec">${tr("项目文件夹在电脑上的位置")}</div><div class="group"><div class="row"><input class="field" id="addpath" placeholder="${tr("例如")} ~/code/my-app" autocapitalize="off" autocorrect="off" spellcheck="false"></div></div>
  <div class="explain">${tr("项目乱也没关系：AI 会先全部读一遍，整理好再告诉你发现了什么。")}</div></div>
  <div id="addnew" hidden><div class="sec">${tr("哪一种")}</div><div class="seg" id="addkind" style="--n:2;--i:0"><span class="thumb"></span><button class="on" data-k="">${tr("软件开发")}</button><button data-k="chat">${tr("聊天")}</button></div>
  <div class="sec">${tr("新项目的名字")}</div><div class="group"><div class="row"><input class="field" id="addname" placeholder="${tr("例如")} my-app" autocapitalize="off" autocorrect="off" spellcheck="false"></div></div>
  <div class="explain" id="addwhy">${tr("会在电脑的 ~/code 下新建这个文件夹。")}</div></div>
  <button class="btn" id="addgo">${tr("添加")}</button>`,sh=>{
    let mode="old",kind="";sh.querySelectorAll("#addseg button").forEach((b,i)=>b.onclick=()=>{mode=b.dataset.m;$("#addseg",sh).style.setProperty("--i",i);sh.querySelectorAll("#addseg button").forEach(x=>x.classList.toggle("on",x===b));$("#addold",sh).hidden=mode!=="old";$("#addnew",sh).hidden=mode!=="new"});
    /* a chat project (his decision 38): only chatting, like a project of the Claude app; always new */
    sh.querySelectorAll("#addkind button").forEach((b,i)=>b.onclick=()=>{kind=b.dataset.k;$("#addkind",sh).style.setProperty("--i",i);sh.querySelectorAll("#addkind button").forEach(x=>x.classList.toggle("on",x===b));
      $("#addname",sh).placeholder=tr("例如")+(kind?" "+tr("日常"):" my-app");$("#addwhy",sh).textContent=kind?tr("一个只用来聊天的项目，像 Claude App 里的「项目」：有说明、指令、文件和记忆，可以开很多个对话。会在电脑的 ~/code 下新建这个文件夹，名字可以用中文。"):tr("会在电脑的 ~/code 下新建这个文件夹。")});
    $("#addgo",sh).onclick=async e=>{e.target.disabled=true;e.target.textContent=tr("添加中…");
      try{const r=await api("/api/add",mode==="old"?{path:$("#addpath",sh).value}:{path:"",name:$("#addname",sh).value,kind});
        if(mode==="new"&&kind){openPage(r.id,"overview");return}  /* a chat project has nothing to set up: its page at once */
        const text=tr("把这个项目接入 flow（用技能 setup）。");  /* said for him the same way he says anything: kept until the chat shows it */
        await api("/api/say",{p:r.id,text});localStorage.setItem("flow3-pending:"+r.id,JSON.stringify({text,t:Date.now()/1000}));
        openPage(r.id,"chat")}
      catch(err){toast(err.message);e.target.disabled=false;e.target.textContent=tr("添加")}}})}
export function openSettings(replace){
  const lang=S.home?.settings?.language||myLang();
  const opts=LANGS;
  sheet(tr("看板设置"),`<div class="sec">${tr("在手机上用")}</div><button class="btn plain" data-act="remote" style="margin-top:0">${tr("连上手机，或看二维码")}</button><div class="sec">${tr("AI 和看板对你说话用的语言")}</div><div class="group">`+opts.map(o=>`<button class="row" data-lang="${o}"><div class="main"><div class="t">${o}</div></div>${o===lang?'<span style="color:var(--blue)">✓</span>':""}</button>`).join("")+`</div>
  <div class="group" style="margin-top:12px"><div class="row"><input class="field" id="langother" placeholder="${tr("其他语言，直接写名字")}"></div></div><button class="btn plain" id="langsave">${tr("用这个语言")}</button>
  <button class="btn plain" id="langfill">${tr("翻译还没翻的")}</button>
  <div class="explain">${tr("看板上的字、项目的文档、任务和卡片、AI 对你说的话都跟着换。换之前看板先告诉你还有多少没翻；翻译由每个项目自己的对话来做，翻好存下来；换回来时只翻这期间改过的。")}</div>
  <div class="sec">${tr("AI 账号")}</div><button class="btn plain" data-act="accounts" style="margin-top:0">${tr("登录 AI，或填密钥")}</button>
  <div class="sec">${tr("反馈")}</div><button class="btn plain" data-act="feedback" style="margin-top:0">${tr("告诉 flow 的作者哪里不对")}</button><button class="btn plain" data-act="update">flow ${esc(S.home?.update?.version||"")}${S.home?.update?.latest?" · "+tr(S.home.update.back?"要换回 {v}":"有新版 {v}",{v:esc(S.home.update.latest)}):""}</button><button class="btn danger" data-act="uninstall">${tr("卸载 flow")}</button>`,sh=>{
    const set=v=>switchLanguage(v);
    sh.querySelectorAll("[data-lang]").forEach(b=>b.onclick=()=>set(b.dataset.lang));$("#langfill",sh).onclick=()=>switchLanguage(lang,true);$("#langsave",sh).onclick=()=>{const v=$("#langother",sh).value.trim();if(v)set(v)}},{replace})}
/* why a role was not switched: the AI is answering, or the AI or model cannot run here */
function roleWhy(r,why){return r==="busy"?tr("AI 还在做上一件事。等它做完，或先点红色按钮停下，再换。"):r==="unavailable"?aiWhy(why):tr("没换成：")+r}
function aiWhy(why){return why==="not installed"?tr("这台电脑上没装它。"):why==="not logged in"?tr("还没登录。"):why==="model not offered"?tr("你的账号现在不能用这个模型。"):why||""}
/* "AI · model", the AI's name left out when the model's name already starts with it (Claude Opus 5.5, not Claude · Claude Opus 5.5) */
export const withName=(ai,m)=>{const n=m?modelName(m):tr("它自己的默认模型");return m&&n.split(" ")[0]===String(ai).split(" ")[0]?n:ai+" · "+n};
/* the project's settings. Each role: which AI (only one that can run here: installed, signed in), which of the models
   that AI offers his account (each with its last probe and 「测一下」), which effort that model takes. What each AI can
   do is asked when the page opens (/api/ais), and once more after a probe. */
export async function openPSettings(replace){
  if(!S.aiStates||!replace){const wait=replace?null:sheet(tr("项目设置"),`<div class="empty">${tr("正在查每家 AI 能不能用…")}</div>`);
    try{S.aiStates=(await api("/api/ais")).ais}catch(e){S.aiStates={}}
    /* he may have closed it or opened something else while the AIs were asked: then draw nothing */
    if(wait&&SH.stack[SH.stack.length-1]?.el!==wait)return;replace=true}
  const P=S.proj;const R=P.roles||{developer:P.ai,checker:""};const M=P.models||{};const E=P.efforts||{};const AS=S.aiStates||{};
  const state=a=>!a?"":a.paid?(a.logged_in?tr("已填密钥 · 按量付费"):tr("未填密钥：在看板设置 → AI 账号里填")):!a.installed?tr("未安装"):a.logged_in===false?tr("未登录：在看板设置 → AI 账号里登录"):
    [tr("已安装"),a.logged_in?tr("已登录"):"",a.version?tr("版本 {v}",{v:esc(a.version)}):""].filter(Boolean).join(" · ")+(a.old?" · "+tr("版本过旧（最新 {v}），新模型可能列不出来：在终端里更新它",{v:esc(a.latest)}):"");
  const ok=a=>a&&a.installed&&a.logged_in!==false;
  const probeOf=(a,m,e)=>(a?.probes||{})[`${m}|${e}`];
  const pillOf=p=>!p?`<span class="pill p-gray">${tr("未检测")}</span>`:p.s==="ok"?`<span class="pill p-green">${tr("可用")}</span>`:p.s==="busy"?`<span class="pill p-orange">${tr("服务繁忙")}</span>`:`<span class="pill p-red">${tr("不可用")}</span>`;
  const pick=(role,title,explain)=>{const cur=R[role],a=AS[cur]||{};const m=M[role]||"",e=E[role]||"";const D=a.default||{};
    let h=`<div class="sec">${title}</div><div class="explain" style="margin-top:0">${explain}</div><div class="group">`+
      Object.entries(P.ais||{}).map(([k,t])=>{const st=AS[k];const can=ok(st)||k===cur;
        return `<button class="row" data-role="${role}" data-ai="${k}"${can?"":" disabled style=\"opacity:.45\""}><div class="main"><div class="t">${esc(t)}</div><div class="s" style="overflow-wrap:anywhere">${state(st)}</div></div>${cur===k?'<span style="color:var(--blue)">✓</span>':""}</button>`}).join("")+`</div>`;
    if(a.has_models&&ok(a)){const ms=a.models||[];
      h+=`<div class="explain" style="margin:10px 20px 6px">${a.paid?tr("{ai} 用哪个模型。列的是这家现在对你的密钥开放的；点「检测」会真发一句很短的话，会花一点钱，算在你设的每天上限里。",{ai:esc(a.name)})+(ms.length?"":" "+tr("这次这家没列出模型（没有回应，或密钥不对）：先用默认，或过一会儿再打开这一页。")):tr("{ai} 用哪个模型。列的是你的账号现在能用的；点「检测」会真发一句很短的话（用订阅额度，不花钱）。",{ai:esc(a.name)})}</div><div class="group">`+
        `<button class="row" data-model="${role}" data-name=""><div class="main"><div class="t">${D.model?tr("{m} · 默认",{m:esc(modelName(D.model))}):tr("默认（它自己选）")}</div>${D.model?`<div class="s">${tr("不选的话就用它；它变了这里跟着变")}</div>`:""}</div>${!m?'<span style="color:var(--blue)">✓</span>':""}</button>`+
        ms.map(x=>{const p=probeOf(a,x.id,m===x.id?e:"");return `<div class="row" style="padding-right:12px"><button class="main" style="text-align:left" data-model="${role}" data-name="${esc(x.id)}"><div class="t" style="overflow-wrap:anywhere">${esc(modelName(x.id))}</div>${modelName(x.id)!==x.id?`<div class="s" style="overflow-wrap:anywhere">${esc(x.id)}</div>`:""}${p&&p.s!=="ok"&&p.why?`<div class="s" style="overflow-wrap:anywhere">${esc(p.why)}</div>`:""}</button>${pillOf(p)}<button class="btn plain" style="width:auto;flex:none;margin:0;padding:6px 10px" data-probe="${role}" data-name="${esc(x.id)}">${tr("检测")}</button>${m===x.id?'<span style="color:var(--blue)">✓</span>':""}</div>`}).join("")+`</div>`;
      const lv=(ms.find(x=>x.id===m)||{}).efforts||a.efforts||[];const de=m?(ms.find(x=>x.id===m)||{}).default_effort:D.effort;
      if(lv.length)h+=`<div class="explain" style="margin:10px 20px 6px">${tr("强度：越高想得越深、越慢，也越费额度。")}</div><div class="filters" style="flex-wrap:wrap;padding:0 16px">`+
        [""].concat(lv).map(x=>`<button class="fchip${e===x?" on":""}" data-effort="${role}" data-name="${esc(x)}">${x?effortName(x):de?tr("{e} · 默认",{e:effortName(de)}):tr("默认")}</button>`).join("")+`</div>`;
      else h+=`<div class="explain" style="margin:10px 20px 6px">${tr("强度：这家不提供，用它自己的默认。")}</div>`}
    return h};
  const set=async(role,ai,model,effort,said)=>{try{let r=await api("/api/role",{p:S.pid,role,ai,model,effort});
    if(r.result==="open"||r.result==="background"){if(!await ask(r.result==="open"?tr("现在的对话正在你的终端里开着。换开发会把终端里的它关掉（内容都在，换回来还能接着说）。要换吗？"):tr("现在的对话在后台还有事在跑。换开发会先停掉这些事。要换吗？"),tr("换")))return;
      r=await api("/api/role",{p:S.pid,role,ai,model,effort,take:true})}
    if(r.result!=="ok")return toast(r.result==="open"||r.result==="background"?tr("没停下来，还在占着：在终端里关掉它，或等后台的事做完"):roleWhy(r.result,r.why));await loadProject();openPSettings(true);toast(said)}catch(e){toast(e.message)}};
  sheet(tr("项目设置"),pick("developer",tr("谁来开发"),tr("和你对话、出方案、写代码的 AI。一家的额度用完了，就换另一家：它会先读项目文件，从任务记录里接着做。"))+
  pick("checker",tr("谁来做代码审查"),tr("做完以后只读不改、做代码审查的 AI。和开发的不是同一家，更容易看出问题。"))+`
  <div class="sec">${tr("位置")}</div><div class="explain" style="margin-top:0;overflow-wrap:anywhere">${esc(P.path)}</div>
  <button class="btn plain" id="pbackup">${tr("备份到别处（可选）")}</button><button class="btn danger" id="premove">${tr("从看板上移除（不删任何文件）")}</button>
  <details class="more" id="pcan"><summary><div class="sec"><span>${tr("功能对照表")}</span><span class="chev">›</span></div></summary>${canTable()}</details>
  <details class="more" id="padv"><summary><div class="sec"><span>${tr("高级")}</span><span class="chev">›</span></div></summary>
  <div class="sec" style="margin-top:0">${tr("产品网页")}</div><div class="explain" style="margin-top:0">${tr("这个项目做的是网页时，填它在这台电脑上用的端口（例如 8787），概览上就出现「在手机上打开」。用的是你的 Tailscale，只有登录了你 Tailscale 账号的设备能打开，外人打不开。留空就关掉。")}</div>
  <div class="group"><div class="row"><input class="field" id="webport" type="number" min="1" max="65535" inputmode="numeric" value="${esc(P.web?.port||"")}" placeholder="8787" autocomplete="off"></div></div><button class="btn" id="websave">${tr("保存")}</button>
  <div class="sec">${tr("项目程序要用的密钥")}</div><div class="explain" style="margin-top:0">${tr("跟选哪家 AI 来开发无关。只有这个项目自己的程序要用付费 AI 接口时才需要，比如你在做一个会调用 AI 的 App。打开哪一条，看板就把那把密钥写进这个项目的密钥文件 {f}（只有你能读，不在项目文件夹里），程序不管是 AI 运行还是你自己打开，都从那里读；开发的 AI 不会拿它去登录。用了会花那家的钱；flow 数不到程序用了多少，你设的每天上限管不到它。这里的密钥和「看板设置 → AI 账号」里的是同一份，在哪边加都行。",{f:esc(P.key_file||"")})}</div>
  <div class="group">${(P.keys||[]).map(e=>`<label class="row"><div class="main"><div class="t">${esc(e.name)}</div><div class="s">${tr("程序用这个名字读它：{n}",{n:esc(e.env)})}</div></div><input type="checkbox" class="sw" data-pk="${esc(e.id)}"${(P.project_keys||[]).includes(e.id)?" checked":""}></label>`).join("")}<button class="row" id="pkadd"><div class="main"><div class="t" style="color:var(--blue)">${tr("加一个 API 密钥")}</div></div></button></div></details>`,sh=>{
    const nameOf=k=>(P.ais||{})[k]||k,roleName=r=>r==="developer"?tr("开发"):tr("代码审查");
    sh.querySelectorAll("[data-role]").forEach(b=>b.onclick=()=>{const role=b.dataset.role,ai=b.dataset.ai;if(R[role]===ai)return;
      set(role,ai,"","",tr("{r}改成 {v}",{r:roleName(role),v:nameOf(ai)}))});
    sh.querySelectorAll("[data-model]").forEach(b=>b.onclick=()=>{const role=b.dataset.model,m=b.dataset.name;if((M[role]||"")===m)return;
      const lv=(((AS[R[role]]||{}).models||[]).find(x=>x.id===m)||{}).efforts||[];const e=lv.includes(E[role])?E[role]:"";
      set(role,R[role],m,e,tr("{r}用 {v}",{r:roleName(role),v:nameOf(R[role])+" · "+(m||tr("默认"))}))});
    sh.querySelectorAll("[data-effort]").forEach(b=>b.onclick=()=>{const role=b.dataset.effort,e=b.dataset.name;if((E[role]||"")===e)return;
      set(role,R[role],M[role]||"",e,tr("强度：{v}",{v:e?effortName(e):tr("默认")}))});
    sh.querySelectorAll("[data-probe]").forEach(b=>b.onclick=async()=>{const role=b.dataset.probe,m=b.dataset.name,ai=R[role];
      b.disabled=true;b.textContent=tr("检测中…");try{const r=await api("/api/probe",{ai,model:m,effort:M[role]===m?(E[role]||""):""});
        if(r.s==="refused"){openPSettings(true);return toast(said(r.said))}  /* not started (his daily limit, Codex near its line): says why, the model keeps its last result */
        ((S.aiStates[ai]||{}).probes||(S.aiStates[ai].probes={}))[`${m}|${M[role]===m?(E[role]||""):""}`]=r;openPSettings(true);
        toast(r.s==="ok"?tr("{m} 可用（{s} 秒）",{m,s:(r.ms/1000).toFixed(1)}):r.s==="busy"?tr("{m} 服务繁忙，过一会儿再试",{m}):tr("{m} 不可用",{m}))}catch(e){toast(e.message);openPSettings(true)}});
    sh.querySelectorAll("[data-pk]").forEach(c=>c.onchange=async()=>{const on=c.checked,e=(P.keys||[]).find(x=>x.id===c.dataset.pk)||{};
      try{await api("/api/projectkey",{p:S.pid,id:c.dataset.pk,on});await loadProject();toast(on?tr("这个项目的程序能用 {n} 了",{n:e.name}):tr("这个项目的程序不再拿到 {n}",{n:e.name}))}catch(err){c.checked=!on;toast(err.message)}});
    $("#websave",sh).onclick=async()=>{const b=$("#websave",sh),was=b.textContent;b.disabled=true;b.textContent=tr("打开，再从手机的地址试一次…");
      try{const r=await api("/api/web",{p:S.pid,port:Number($("#webport",sh).value||0)});await loadProject();
        if(r.said){  /* handed on, but his phone would not see the page: said now, with the way out, not when he stands there with the phone */
          if(await ask(said(r.said)+"\n"+tr("要让 AI 去查、去修吗？"),tr("让 AI 去修"))){const x=await sayTo(tr("产品网页从手机打不开：{u}。flow 试出来的原因：{w} 请查清楚、修好，再用这个网址自己打开一次。",{u:r.url,w:said(r.said)}));toast(x==="ok"||x==="queued"?tr("已交给 AI，去「对话」里看。"):x==="declined"?tr("没发"):sayWhy(x))}}
        else toast(r.result==="ok"?(r.url?tr("已打开，从手机的地址试过了：{u}",{u:r.url}):tr("已关掉")):tr("没打开：{w}",{w:r.why}))}catch(e){toast(e.message)}b.disabled=false;b.textContent=was};
    $("#pkadd",sh).onclick=()=>openPaid("",async()=>{await loadProject();openPSettings(true)});
    $("#pbackup",sh).onclick=openBackup;
    $("#premove",sh).onclick=async()=>{const id=S.pid;closeSheet();await removeProject(id)}},{replace:true})}
