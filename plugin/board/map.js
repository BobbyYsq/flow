/* the module map: one drawing for the overview, the structure tab and full screen */
import {$, esc, lib, painted, S} from "./core.js";
import {MSTATE, tr} from "./words.js";
import {COLOURS, HC, hbox, HM, lineOf} from "./health.js";
import {SH} from "./sheet.js";
import {focusTask, followed, OPEN} from "./nav.js";
import {WORK, wlook, wword} from "./cards.js";
import {gestures} from "./gestures.js";

/* the filter the map shows: everything, one open task's modules, or one module and its connections; read from the
   project each time, so a task's states are always current */
export function mapFilter(kind){const P=S.proj;if(kind==="full")return S.full?mapFilter(S.full):null;
  if(kind==="overview"){const F=focusTask();return F&&F.modules?.length?{task:F}:null}
  const f=S.sfilter,t=followed(kind==="classes");if(t)return {task:t};
  if(kind!=="classes"&&f?.mod&&P.modules.some(m=>m.id===f.mod))return {mod:f.mod};return null}
/* the ids left by that filter (one module: with those it uses and those that use it), or null: all. What is drawn and what the tags count are both this */
function scope(kind){const f=mapFilter(kind),M=S.proj.modules;
  if(f?.mod)return new Set([f.mod,...M.find(m=>m.id===f.mod).uses,...M.filter(m=>m.uses.includes(f.mod)).map(m=>m.id)]);return f?new Set((kind==="classes"?f.task.classes:f.task.modules).map(x=>x.id)):null}
/* the tags under a map or a tree, each with how many of those shown have it: the four colours of the health page, then what a box's edge says. A tap lights only those,
   on the map and in the list under it, a second tap lights all again (S.show). kind: which map, or "classes".
   → tags [{k, w, n, colour | look}], on: the one chosen (if any has it still), has(id) */
export function lit(kind){const P=S.proj,cls=kind==="classes",f=mapFilter(kind),T=f?.task,ts={},only=scope(kind),list=(cls?P.classes||[]:P.modules).filter(x=>!only||only.has(x.id));
  if(T)(cls?T.classes:T.modules)?.forEach(x=>{ts[x.id]=x.st});else if(!cls)P.tasks.filter(OPEN).forEach(t=>(t.modules||[]).forEach(x=>{if(x.st==="在改")ts[x.id]=x.st}));
  const of=Object.fromEntries(list.map(x=>[x.id,[lineOf((cls?HC:HM)(x.id)),!cls&&x.state!=="ok"&&MSTATE[x.state]&&ts[x.id]!=="有问题"&&x.state,ts[x.id]].filter(Boolean)])),n=k=>list.filter(x=>of[x.id].includes(k)).length;
  const tags=[...(P.health?.now?COLOURS().map(c=>({k:c.col,w:c.w,colour:c.col})):[]),...Object.keys(WORK).map(k=>({k,w:wword(k),look:wlook(k)})),...Object.entries(MSTATE).filter(([k])=>k!=="ok").map(([k,[w,look]])=>({k,w,look}))].map(t=>({...t,n:n(t.k)})).filter(t=>t.n||t.colour&&!only);
  const on=tags.find(t=>t.k===S.show&&t.n);return {tags,on:on?.k||"",w:on?.w,n:on?.n,has:id=>!on||!!of[id]?.includes(on.k)}}
export const mapTags=kind=>{const L=lit(kind);return `<div class="mleg">${L.on&&(kind==="overview"||!scope(kind))?`<button class="mtag" data-show="">‹ ${tr("看全部")}</button>`:""}${L.tags.map(t=>`<button class="mtag${L.on===t.k?" on":""}" data-show="${esc(t.k)}" aria-pressed="${L.on===t.k}"${t.n?"":" disabled"}>${t.colour?`<i class="hdot" style="background:var(--${t.colour})"></i>`:`<i class="key ${t.look}"></i>`}${t.w} <b>${t.n}</b></button>`).join("")}</div>`};
let ELK_P=null;
function loadElk(){return ELK_P??=new Promise((ok,no)=>{const sc=document.createElement("script");sc.src=lib("elk.js");sc.onload=()=>ok(new ELK());sc.onerror=()=>{ELK_P=null;no(new Error("elk"))};document.head.append(sc)})}
/* past this scale each module shows the classes it is made of (semantic zoom); below it, how many. Fixed in advance:
   crossing it only flips one class on the map, so nothing is drawn again while zooming */
const NEAR=.9;
/* an arrow head for each look of a line (map.css .edge, .hi, .dim): its colour, how strong. The strength is on the stroke and the head, never on the
   line as a whole: that makes Safari draw each of some 480 lines on a sheet of its own first */
const HEADS={arr:["gray",.75],arrh:["blue",1],arrd:["gray",.12]};
/* the module map, one drawing for three places: the overview (inside the page), 「结构」 and full screen. Drawn into
   a container render() never touches (data-keep), and drawn again only when what it shows changed. */
const LAID=new Map();
export async function drawGraph(g){
  const kind=g.dataset.graph,P=S.proj,M=P.modules,C=P.classes||[];if(!M.length)return;
  const flt=mapFilter(kind);const T=flt?.task?Object.fromEntries(flt.task.modules.map(x=>[x.id,x.st])):null;
  const TC=flt?.task?Object.fromEntries((flt.task.classes||[]).map(x=>[x.id,x.st])):{};const F0=flt?.mod||null;
  /* outside a task's map, a module some open task is changing right now says so */
  const live={};if(!T)P.tasks.filter(OPEN).forEach(t=>(t.modules||[]).forEach(x=>{if(x.st==="在改")live[x.id]=1}));
  const narrow=g.clientWidth<640,W=narrow?120:140,H=46;
  const cname=Object.fromEntries(C.map(c=>[c.id,c.name||c.id]));
  /* everything the drawing shows is in this key: a new thing on a box goes in here too, or the map stays as it was drawn before */
  const show=lit(kind),key=JSON.stringify([kind,narrow,F0,show.on,T,TC,live,M.map(m=>[m.id,m.name,m.group,m.state,m.uses,m.does,m.classes.map(c=>cname[c]),hbox(m.id)])]);
  if(g._key===key)return;g._key=key;const run=g._run=(g._run||0)+1;
  let elk;try{elk=await loadElk()}catch(e){g.innerHTML=`<div class="empty">${tr("排版用的程序没载入，刷新一下再试。下面的列表照样能用。")}</div>`;g._key=null;return}
  const around=ids=>new Set([...ids,...M.filter(m=>ids.includes(m.id)).flatMap(m=>m.uses),...M.filter(m=>m.uses.some(u=>ids.includes(u))).map(m=>m.id)]);
  const keep=F0?around([F0]):null;
  const MM=keep?M.filter(m=>keep.has(m.id)):M;
  const ids=new Set(MM.map(m=>m.id));const groups={};MM.forEach(m=>{(groups[m.group||tr("其他")]??=[]).push(m)});
  const lw=(x,f=1)=>8+[...x].reduce((a,c)=>a+(c.charCodeAt(0)>255?11:6.2),0)*f;
  /* each module's class chips are placed now, rows inside the module's box, so the box is tall enough for them */
  const chips={};for(const m of MM){let x=6,y=0,row=[];const out=[];
    for(const c of m.classes){const nm=(cname[c]||c)+(TC[c]?" · "+wword(TC[c]):"");const cw=Math.min(W-12,lw(nm,.82)+4);if(x+cw>W-6&&x>6){x=6;y+=18}out.push({id:c,nm,x,y,w:cw});x+=cw+4}
    chips[m.id]={list:out,h:out.length?y+18+8:0}}
  const graph={id:"root",layoutOptions:{"elk.algorithm":"layered","elk.direction":"DOWN","elk.hierarchyHandling":"INCLUDE_CHILDREN",
      "elk.edgeRouting":"ORTHOGONAL",
      "elk.layered.spacing.nodeNodeBetweenLayers":"34","elk.spacing.nodeNode":"14","elk.spacing.edgeNode":"10","elk.spacing.edgeEdge":"8",
      "elk.spacing.edgeLabel":"3","elk.layered.spacing.edgeNodeBetweenLayers":"12","elk.spacing.componentComponent":"20"},
    children:Object.entries(groups).map(([gn,ms],i)=>({id:"g"+i,name:gn,layoutOptions:{"elk.padding":"[top=30,left=10,bottom=10,right=10]"},
      children:ms.map(m=>({id:m.id,width:W,height:H+chips[m.id].h}))})),
    edges:MM.flatMap(m=>m.uses.filter(u=>ids.has(u)&&u!==m.id&&(!F0||m.id===F0||u===F0)).map(u=>({id:m.id+"→"+u,sources:[m.id],targets:[u]})))};
  /* the page is shown first, then this (a second on a slow phone, in which nothing on the page moves); the same map again is not worked out again */
  const want=JSON.stringify(graph);await painted();
  let r=LAID.get(want);if(!r)try{r=await elk.layout(graph);LAID.set(want,r);if(LAID.size>4)LAID.delete(LAID.keys().next().value)}catch(e){g.innerHTML=`<div class="empty">${tr("模块图排不出来：")}${esc(e.message||e)}</div>`;return}
  if(run!==g._run||!document.body.contains(g))return;
  const by=Object.fromEntries(M.map(m=>[m.id,m]));const F=F0,near=scope(kind)||new Set();
  const w=Math.ceil(r.width)+4,h=Math.ceil(r.height)+4;
  let sv=`<svg viewBox="-2 -2 ${w} ${h}" width="${w}" height="${h}" role="img" aria-label="${tr("模块图")}"><defs>${Object.entries(HEADS).map(([n,[c,o]])=>`<marker id="${n}-${kind}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0,0L10,5L0,10z" fill="var(--${c})" fill-opacity="${o}"/></marker>`).join("")}</defs>`;
  for(const gr of r.children)sv+=`<g class="grp"><rect x="${gr.x}" y="${gr.y}" width="${gr.width}" height="${gr.height}" rx="12"/><text x="${gr.x+12}" y="${gr.y+20}">${esc(gr.name)}</text></g>`;
  const home={};r.children.forEach(gr=>gr.children.forEach(c=>home[c.id]=gr));
  for(const e of r.edges||[]){const [a,b]=e.id.split("→");const hi=F&&(a===F||b===F);const dim=F&&!hi||T&&!(T[a]||T[b])||!(show.has(a)&&show.has(b));
    /* ELK gives an edge's points relative to the smallest box holding both ends: its group when both ends share one */
    const box=home[a]===home[b]?home[a]:{x:0,y:0};
    for(const sc of e.sections||[]){const pts=[sc.startPoint,...(sc.bendPoints||[]),sc.endPoint];
      sv+=`<path class="edge${hi?" hi":""}${dim?" dim":""}" marker-end="url(#${hi?"arrh":dim?"arrd":"arr"}-${kind})" d="M${pts.map(p=>(box.x+p.x)+","+(box.y+p.y)).join(" L")}"/>`}}
  for(const gr of r.children)for(const c of gr.children){const n={...c,x:gr.x+c.x,y:gr.y+c.y};const m=by[n.id];const ts=T?T[n.id]:null;
    /* the box has the colour and word of the health page and no other meaning. Anything else is a tag on its edge: how far the task whose map it
       is got with it (counted from git), or that some task is changing it; a plain fault or an outdated card. On the lower edge: the arrows come in at the upper one */
    const hb=hbox(n.id),tags=[ts?[wword(ts),wlook(ts)]:live[n.id]&&[wword("在改"),wlook("在改")],ts!=="有问题"&&m.state!=="ok"&&MSTATE[m.state]].filter(Boolean);
    let tx=n.x+n.width-6,ty=n.y+n.height-8;const tg=tags.map(([w,look])=>{const tw=lw(w,.92)+4;if(tx-tw<n.x+4){tx=n.x+n.width-6;ty=n.y-8}tx-=tw;const s=`<g class="tag ${look}${w===wword("在改")?" now":""}"><rect x="${tx}" y="${ty}" width="${tw}" height="16" rx="8"/><text x="${tx+tw/2}" y="${ty+11.5}" text-anchor="middle">${esc(w)}</text></g>`;tx-=4;return s}).join("");
    const nm=m.name||m.id;const max=narrow?8:10;const short=[...nm].length>max?[...nm].slice(0,max-1).join("")+"…":nm;
    const ch=chips[n.id];const y0=n.y+H-4;
    let cs="";if(ch.list.length){cs=`<text class="csum" x="${n.x+n.width/2}" y="${y0+ch.h/2+2}" text-anchor="middle">${tr("{n} 个类",{n:ch.list.length})}</text><g class="cls">`+
      ch.list.map(k=>{const s=TC[k.id];return `<g class="kc${s?" "+wlook(s):""}" data-cls="${esc(k.id)}"><rect x="${n.x+k.x}" y="${y0+k.y}" width="${k.w}" height="15" rx="7.5"/><text x="${n.x+k.x+k.w/2}" y="${y0+k.y+11}" text-anchor="middle">${esc(k.nm)}</text></g>`}).join("")+`</g>`}
    sv+=`<g class="node${hb?" h-"+hb.col:""}${F&&!near.has(n.id)||T&&!ts||!show.has(n.id)?" dim":""}" data-mod="${esc(n.id)}" tabindex="0"><title>${esc(nm+"："+(m.does||""))}</title><rect class="box" x="${n.x}" y="${n.y}" width="${n.width}" height="${n.height}" rx="9"/><text class="nm" x="${n.x+n.width/2}" y="${n.y+20}" text-anchor="middle">${esc(short)}</text>${hb?`<text class="st" x="${n.x+n.width/2}" y="${n.y+36}" text-anchor="middle"${lw(hb.w)>n.width?` textLength="${n.width-12}" lengthAdjust="spacingAndGlyphs"`:""}>${esc(hb.w)}</text>`:""}${cs}${tg}</g>`}
  sv+="</svg>";
  const full=kind==="full",coop=!full;
  g.innerHTML=`<div class="zoom"><button data-z="out" aria-label="${tr("缩小")}">－</button><button data-z="fit">${tr("适合屏幕")}</button><button data-z="in" aria-label="${tr("放大")}">＋</button>${full?"":`<button data-z="full">${tr("全屏")}</button>`}</div><div class="pzview${coop?" coop":""}"><div class="pzin">`+sv+"</div></div>";
  const view=g.querySelector(".pzview"),inner=g.querySelector(".pzin"),svg=inner.firstChild,vw=view.clientWidth;
  if(full)view.style.height=Math.max(200,g.clientHeight-44)+"px";
  else view.style.height=Math.round(Math.min(window.innerHeight*(kind==="overview"?.6:.72),Math.max(200,h*Math.min(1,(vw-8)/w)+16)))+"px";
  const vh=view.clientHeight,fit=Math.min(1,(vw-8)/w,(vh-8)/h);g.style.minHeight="";S.gh[kind]=g.offsetHeight;
  const fitT=()=>({x:(vw-w*fit)/2,y:Math.max(4,(vh-h*fit)/2*(full?1:0)+4),k:fit});
  const pkey=S.pid+"/"+kind+"/"+JSON.stringify([F0,flt?.task?.id||""]);
  const nearNow=t=>view.classList.toggle("near",t.k>=NEAR);
  const gz=gestures(view,inner,{t:S.pz?.[pkey]||fitT(),coop,min:Math.min(.15,fit),max:3,size:k=>{svg.setAttribute("width",w*k);svg.setAttribute("height",h*k)},onT:nearNow,onEnd:t=>{(S.pz??={})[pkey]=t}});
  g.querySelectorAll("[data-z]").forEach(b=>b.onclick=()=>{const z=b.dataset.z;if(z==="full")return openFull(kind);
    if(z==="fit"){delete (S.pz||{})[pkey];return gz.set(fitT())}const t=gz.get();gz.zoomAt(vw/2,vh/2,t.k*(z==="in"?1.4:1/1.4));(S.pz??={})[pkey]=gz.get()})
}
/* full screen: only the map, over everything; 「完成」 or going back closes it. A module or class opens its page above. */
function openFull(from){if(SH.stack.length||$("#g-full"))return;S.full=from;const d=document.createElement("div");d.className="gfull";
  d.innerHTML=`<div class="nav"><div class="side"></div><h1><span class="ttl" style="opacity:1">${tr("模块图")}</span></h1><div class="side r"><button class="navbtn" data-act="closefull" style="font-weight:600">${tr("完成")}</button></div></div><div class="graph" data-graph="full" id="g-full"></div>`;
  document.body.append(d);history.pushState({sd:0,full:1,n:history.state?.n||0},"");requestAnimationFrame(()=>{d.classList.add("show");drawGraph(d.querySelector(".graph"))})}
/* a task whose history could not be read is said, with the reason, never shown as "not begun" */
export const unread=t=>t&&t.unread?`<div class="legend"><b style="color:var(--red)">${tr("读不到这个项目的版本历史，所以不知道每个模块改到哪了：{w}",{w:esc(t.unread)})}</b></div>`:"";
