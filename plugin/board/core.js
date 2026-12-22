/* the board page's shared pieces: words (tr), the data it was sent (S), small drawing helpers, markdown, the AI names, loading his language */

export const $=(s,r=document)=>r.querySelector(s);
export const esc=s=>String(s??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
export const ICON={
 overview:'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><rect x="3" y="3" width="8" height="8" rx="2"/><rect x="13" y="3" width="8" height="5" rx="2"/><rect x="13" y="10" width="8" height="11" rx="2"/><rect x="3" y="13" width="8" height="8" rx="2"/></svg>',
 chat:'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M4 5h16v11H9l-5 4z" stroke-linejoin="round"/></svg>',
 structure:'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><rect x="3" y="3" width="7" height="6" rx="1.5"/><rect x="14" y="15" width="7" height="6" rx="1.5"/><rect x="14" y="3" width="7" height="6" rx="1.5"/><path d="M10 6h4M17.5 9v6"/></svg>',
 docs:'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M6 3h9l4 4v14H6z" stroke-linejoin="round"/><path d="M9 11h7M9 15h7"/></svg>'};
/* words: tr() looks a label up; the Chinese text is the key; WORDS holds his language (empty for 中文) */
let WORDS={};
export function tr(s,v){let r=WORDS[s]||s;if(v)for(const k in v)r=r.split("{"+k+"}").join(v[k]);return r}
/* a sentence a flow program wrote ({text, key, vars}, see scripts/msg.py): in his language when the key has a translation */
/* what a program said, in his language; a model and an effort among its values are shown by name, as everywhere */
export function said(m){if(!m)return "";if(!m.key)return m.text||"";const v={...(m.vars||{})};if(v.model)v.model=modelName(v.model);if(v.effort)v.effort=effortName(v.effort);return tr(m.key,v)}
/* a task or card the board shows in his language: one without a current translation is shown as written, marked so */
export function orig(x){return x&&x.src==="original"?`<span class="orig">${tr("原文")}</span>`:""}  /* put before the name: a long name is cut at its end */
export let STATE,MSTATE,TABS,DOCNAME,HL,CELLS;
function labels(){
HL={ok:[tr("健康"),"p-green"],unjudged:[tr("还没查"),"p-gray"],warn:[tr("注意"),"p-orange"],problem:[tr("有问题"),"p-red"]};
CELLS=[["one_job",tr("一件事")],["coupling",tr("牵连")],["dups",tr("重复")],["size",tr("大小")],["card",tr("卡对上")],["other",tr("其他")]];
STATE={planning:[tr("写方案中"),"p-blue"],"awaiting-approval":[tr("等你看方案"),"p-orange"],queued:[tr("排队中"),"p-gray"],"in-progress":[tr("进行中"),"p-blue"],paused:[tr("暂停了"),"p-gray"],stuck:[tr("卡住了"),"p-red"],"awaiting-acceptance":[tr("等你验收"),"p-orange"],done:[tr("完成"),"p-green"],stopped:[tr("停了"),"p-gray"]};
MSTATE={ok:[tr("可用"),"p-green"],broken:[tr("有问题"),"p-red"],stale:[tr("过时"),"p-gray"]};
TABS=[["overview",tr("概览")],["chat",tr("对话")],["structure",tr("结构")],["docs",tr("文档")]];
DOCNAME={decisions:tr("决策记录"),lessons:tr("经验教训"),how:tr("开发规范"),overview:tr("项目总览"),"flow-rules":tr("flow 规则"),"flow-principles":tr("flow 原则解释"),"CHANGELOG.md":tr("版本历史")};}
labels();
/* a document's name for him: flow's own records by the board's word for them, the others by their own title in his
   language (translations.title), the file name only when a document has no title */
export function docName(d){return DOCNAME[d.id]||d.title||d.path.split("/").pop()}
/* one page shows one project: its address is /p/<project>#<tab>; another project is another page load, so nothing late from one project can land in another */
const PAGE_PID=(location.pathname.match(/^\/p\/([^/]+)/)||[])[1];
/* S.sheetN: a ticket; every sheet that loads takes a new one, closing takes one too, so only the newest request may still open a page */
export let S={view:PAGE_PID?"project":"home",pid:PAGE_PID?decodeURIComponent(PAGE_PID):null,tab:"overview",sview:"mods",sfilter:null,home:null,proj:null,chat:[],chatN:0,queue:[],running:false,ver:"",online:true,trouble:"",sheetN:0,sp:{},gh:{}};
export const draft={get:()=>localStorage.getItem("flow3-draft:"+S.pid)||"",set:v=>v?localStorage.setItem("flow3-draft:"+S.pid,v):localStorage.removeItem("flow3-draft:"+S.pid)};
/* what goes with his next words: a skill picked from 「＋」 or by typing "/" (shown as a tag at the start of the box) and
   the files he attached (stored names from /api/upload; up: still uploading). Kept in the browser like the draft. */
export const compose={get:()=>{const c=JSON.parse(localStorage.getItem("flow3-compose:"+S.pid)||"null")||{};return {chip:c.chip||"",att:(c.att||[]).filter(a=>a.f)}},
  set:c=>c&&(c.chip||c.att?.length)?localStorage.setItem("flow3-compose:"+S.pid,JSON.stringify(c)):localStorage.removeItem("flow3-compose:"+S.pid)};
export const UPLOADING=[];  /* files on their way up (not kept: a reload drops them) */
/* what he sent stays his until the chat shows it: greyed while on its way; back in the box if an error comes first (kept in the browser, survives a reload) */
export const pending={get:()=>JSON.parse(localStorage.getItem("flow3-pending:"+S.pid)||"null"),set:(v,pid=S.pid)=>v?localStorage.setItem("flow3-pending:"+pid,JSON.stringify(v)):localStorage.removeItem("flow3-pending:"+pid)};
/* the chat shows his words as the AI's record keeps them: spacing folded, a skill command as /plan (never /flow:plan) */
export const sameWords=(a,b)=>{const n=s=>s.replace(/^\s*\/flow:/,"/").replace(/\s+/g," ").trim();return n(a)===n(b)};
export function openPage(pid,tab,task){location.assign(pid?`/p/${encodeURIComponent(pid)}#${tab||"overview"}${task?"/"+encodeURIComponent(task):""}`:"/")}
/* reads give up after 15 s (a lost network must not freeze the page); writes are never cut off, or a message could be sent twice */
export async function api(path,body){
  const opt=body?{method:"POST",headers:{"Content-Type":"application/json","X-Flow-Board":"1"},body:JSON.stringify(body)}:{signal:AbortSignal.timeout(15000)};
  const r=await fetch(path,opt);
  if(r.status===401){location.reload();throw new Error("auth")}
  const j=await r.json().catch(e=>{if(r.ok)throw e;return {}});/* a good answer cut off on its way is no answer, not an empty one */
  if(!r.ok)throw Object.assign(new Error(j.key?tr(j.key,j.vars):j.error||("HTTP "+r.status)),{said:!!j.key});/* said: the board answered, and this is what it has to say */
  return j;
}
/* the page has no new data: the board cannot be reached, or it answered what is wrong */
export const cut=e=>{S.online=false;S.trouble=e.said?e.message:""};
export function toast(t){const e=$("#toast");e.textContent=t;e.classList.add("show");clearTimeout(e._t);e._t=setTimeout(()=>e.classList.remove("show"),2200)}
/* yes/no drawn like an iOS alert (the browser's own box shows the board's address on top); resolves true on the right button */
export function ask(text,ok,danger){return new Promise(res=>{const bg=document.createElement("div");bg.className="alert-bg";
  bg.innerHTML=`<div class="alert" role="alertdialog"><div class="am">${esc(text)}</div><div class="ab"><button data-a="0">${tr("取消")}</button><button data-a="1" class="${danger?"red":"bold"}">${esc(ok||tr("好"))}</button></div></div>`;
  document.body.append(bg);requestAnimationFrame(()=>bg.classList.add("show"));
  bg.addEventListener("click",e=>{e.stopPropagation();const b=e.target.closest("[data-a]");if(!b)return;bg.classList.remove("show");setTimeout(()=>bg.remove(),200);res(b.dataset.a==="1")})})}
/* the ruler's label for a module or a class (health.py, his decision 37): healthy / look at it / a problem, always
   with its reasons in words, never colour alone */
export const HM=id=>S.proj?.health?.modules?.[id],HC=id=>S.proj?.health?.classes?.[id];
export function hpill(h){return h?`<span class="pill ${HL[h.label][1]}">${HL[h.label][0]}</span>`:""}
export function hwarn(id){const h=HM(id);return h&&h.label!=="ok"&&h.label!=="unjudged"?h.reasons.map(r=>tr(r)):[]}
/* a module's six cells on the health page and in its details: one job, coupling, repeats, size, card, other principles */
export const CELLC={ok:"hc-ok",warn:"hc-warn",problem:"hc-bad",unknown:"hc-none"};
export function cells(x){return `<span class="hcells">`+CELLS.map(([k,w])=>`<span class="hc ${CELLC[x.checks?.[k]||"unknown"]}">${w}</span>`).join("")+`</span>`}
export function healthKv(id){const h=HM(id);if(!h)return "—";const by=Object.fromEntries((S.proj.modules||[]).map(x=>[x.id,x]));const H=S.proj.health;
  const sub=t=>`<div style="font-size:13px;color:var(--sub);overflow-wrap:anywhere">${t}</div>`;const nm=k=>esc(by[k]?.name||k);
  const m=by[id]||{},J=h.judged,fit=(h.fits==="no"?tr("AI 判：不符合"):!h.unjudged?tr("独立 AI 查过，没查出毛病"):tr(h.unjudged)+tr("：做它的 AI 自己说的不算数，要没参与开发的 AI 查过才算"))+(J?tr("（{w} 在 {d} 查过{o}）",{w:esc(J.by),d:esc(J.day),o:J.holds?"":tr("，后来又改过")}):"");
  /* each cell names its principle (from the health data) and who checks it as the rules table says: no copy here */
  const P=Object.fromEntries((H.principles||[]).map(p=>[p.n,p]));
  const who=CELLS.map(([k,w])=>{const n=(H.cells||{})[k];return n?(P[n]?.by?tr("{c}：原则 {n}，{b}",{c:w,n,b:esc(P[n].by.replace(/`/g,""))}):tr("{c}：原则 {n}",{c:w,n})):tr("{c}：别的原则，各条谁来查见原则页",{c:w})}).join("；");
  return `<div>${hpill(h)} ${h.reasons.map(r=>esc(tr(r))).join("、")}</div><div style="margin:4px 0">${cells(h)}</div>`+sub(who)+`<div>${fit}</div>`+(J&&J.report?`<button class="btn plain" data-file="${esc(J.report)}">${tr("看检查报告原文")}</button>`:"")+(h.fits==="no"&&m.gap&&m.gap!=="-"?sub(esc(m.gap)):"")+`<div>${tr("用到 {n} 个模块",{n:h.uses})}</div><div>${tr("代码 {n} 行，{f} 个文件",{n:h.lines,f:h.files})}</div>`+
    h.oversize.map(o=>`<div>${tr("{f}：{n} 行、{k} 字，超过 {m} 行或 {l} 字",{f:esc(o.file),n:o.lines,k:o.letters,m:H.limits.lines,l:H.limits.letters})}</div>`).join("")+
    (h.ghosts||[]).map(g=>`<div>${tr("卡上写了「{m}」，没有这个模块",{m:esc(g)})}</div>`).join("")+(h.misclassed||[]).map(w=>`<div>${tr("卡上的类和文件对不上")}</div>`+sub(esc(w))).join("")+
    (h.matches===null?`<div>${tr("没法全量")}</div>`+sub(tr("这些文件的调用读不出来（看不懂的语言，或读坏了）：{f}",{f:esc(h.unread.join("、"))})):
     h.matches?`<div>${tr("卡和代码对得上")}</div>`:`<div>${tr("卡和代码对不上")}</div>`+
      Object.entries(h.extra).map(([k,w])=>`<div>${tr("卡上没写，代码却用到「{m}」",{m:nm(k)})}</div>`+sub(esc(w.join("、")))).join(""))+
    H.cycles.filter(c=>c.modules.includes(id)).map(c=>`<div>${tr("和「{m}」互相调用",{m:c.modules.filter(x=>x!==id).map(nm).join("、")})}</div>`+sub(esc(c.where.join("；")))).join("")+
    H.dups.filter(d=>d.modules.includes(id)).map(d=>`<div>${tr("同样的 {n} 行代码出现在 {k} 处",{n:d.lines,k:d.at.length})}</div>`+sub(esc(d.at.join("、")))).join("")}
export function pill(state,map=STATE){const [t,c]=map[state]||[state||"—","p-gray"];return `<span class="pill ${c}">${esc(t)}</span>`}
export function bar(k){if(!k.total)return"";const p=Math.round(100*Math.min(k.done,k.total)/k.total);return `<div class="bar" aria-label="${p}%"><i style="width:${p}%"></i></div><div class="s" style="font-size:12px;margin-top:4px">${tr("第 {a} / {b} 步",{a:k.done,b:k.total})}</div>`}
export function seg(items,on,attr,style){const i=Math.max(0,items.findIndex(([k])=>k===on));
  return `<div class="seg" style="--n:${items.length};--i:${i};${style||""}"><span class="thumb"></span>`+items.map(([k,t])=>`<button class="${k===on?"on":""}" ${attr}="${esc(k)}">${esc(t)}</button>`).join("")+`</div>`}
/* text to the clipboard, true when it got there: the browser's clipboard where it allows (https, localhost), else the
   old select-and-copy (the board's plain http address), inside the open sheet when there is one */
export async function copyText(text){
  try{if(navigator.clipboard?.writeText){await navigator.clipboard.writeText(text);return true}}catch(_){}
  const t=document.createElement("textarea");t.value=text;t.setAttribute("readonly","");t.style.cssText="position:fixed;top:0;left:0;opacity:0";
  ([...document.querySelectorAll(".sheet")].pop()||document.body).append(t);t.select();t.setSelectionRange(0,text.length);let ok=false;try{ok=document.execCommand("copy")}catch(_){}t.remove();return ok}
export const copyFailed=()=>toast(tr("没复制上，长按文字自己选吧"));
/* ---------- markdown (small, safe) ---------- */
/* a picture in markdown shows only when it is in the text itself (boarddata.with_pictures put it there) or on https */
function inline(s){return esc(s).replace(/`([^`]+)`/g,"<code>$1</code>").replace(/\*\*([^*]+)\*\*/g,"<b>$1</b>").replace(/(^|[^*])\*([^*\n]+)\*/g,"$1<i>$2</i>").replace(/!\[([^\]]*)\]\((data:image\/[\w.+-]+;base64,[\w+/=]+|https:[^)\s]+)\)/g,'<img src="$2" alt="$1" style="max-width:100%">').replace(/\[([^\]]+)\]\((https?:[^)\s]+)\)/g,'<a href="$2" target="_blank" rel="noopener">$1</a>')}
/* text between two lines of ``` (or ~~~): wrapped, never wider than the screen, with a copy button that gives exactly
   what stands between them. plain: without the button, where a tap cannot reach it (the viewer's canvas, a kept file) */
const boxed=(lines,plain)=>{const pre=`<pre><code>${esc(lines.join("\n"))}</code></pre>`;return plain?pre:`<div class="cbox"><button class="cbcopy" data-cbcopy>${tr("复制")}</button>${pre}</div>`};
export function md(src,plain){
  const L=String(src||"").replace(/\r/g,"").split("\n");let h="",i=0;
  while(i<L.length){const l=L[i];
    const f=l.match(/^(\s*)(`{3,}|~{3,})(?!.*`)/);  /* it ends at a line of the same marks, at least as many: text about ``` stays whole */
    if(f){const b=[],end=new RegExp(`^\\s*${f[2][0]}{${f[2].length},}\\s*$`),indent=new RegExp(`^\\s{0,${f[1].length}}`);i++;while(i<L.length&&!end.test(L[i]))b.push(L[i++].replace(indent,""));i++;h+=boxed(b,plain);continue}
    if(/^\s*(-{3,}|\*{3,}|_{3,})\s*$/.test(l)){h+="<hr>";i++;continue}
    let m=l.match(/^(#{1,4})\s+(.*)/);if(m){const n=Math.min(m[1].length+0,3);h+=`<h${n}>${inline(m[2])}</h${n}>`;i++;continue}
    if(/^\s*\|/.test(l)&&i+1<L.length&&/^\s*\|?\s*:?-{2,}/.test(L[i+1])){const row=r=>r.trim().replace(/^\||\|$/g,"").split("|").map(c=>c.trim());
      let t="<table><tr>"+row(l).map(c=>`<th>${inline(c)}</th>`).join("")+"</tr>";i+=2;
      while(i<L.length&&/^\s*\|/.test(L[i])){t+="<tr>"+row(L[i]).map(c=>`<td>${inline(c)}</td>`).join("")+"</tr>";i++}h+=t+"</table>";continue}
    if(/^\s*[-*]\s+/.test(l)){h+="<ul>";while(i<L.length&&/^\s*[-*]\s+/.test(L[i]))h+=`<li>${inline(L[i++].replace(/^\s*[-*]\s+/,""))}</li>`;h+="</ul>";continue}
    if(/^\s*\d+[.)]\s+/.test(l)){h+="<ol>";while(i<L.length&&/^\s*\d+[.)]\s+/.test(L[i]))h+=`<li>${inline(L[i++].replace(/^\s*\d+[.)]\s+/,""))}</li>`;h+="</ol>";continue}
    if(!l.trim()){i++;continue}
    let p=[];while(i<L.length&&L[i].trim()&&!/^(#|\s*(```|~~~)|\s*[-*]\s|\s*\d+[.)]\s|\s*\||\s*(-{3,}|\*{3,}|_{3,})\s*$)/.test(L[i]))p.push(L[i++]);
    if(!p.length)p.push(L[i++]);h+=`<p>${p.map(inline).join("<br>")}</p>`}
  return h}
/* ---------- drawing the page ----------
   Every read (every 1–2 s while the AI works, the quota every minute) calls render(). render() describes the whole page
   and idiomorph changes only what differs from what is on screen: what he is reading keeps its scroll position, the box
   he is typing in keeps its text and cursor, an open list stays open. A map (data-keep) is never touched by it: drawGraph
   redraws a map only when what it shows changed. */
export const WIDE=matchMedia("(min-width:1000px)");
export const LANGS=["中文","English","日本語","한국어","Español","Français","Deutsch"];  /* the languages the board offers by name (any other can be typed in settings) */
let LANG="";export function myLang(){return LANG}  /* his language, as the board names it (/api/words) */
/* a model id as its maker writes the name (claude-opus-5-5 → Claude Opus 5.5, gpt-6.3-astra → GPT-6.3-Astra); others as they are */
export const modelName=id=>{if(!id)return "";const w=id.split("-");if(w[0]==="claude"){const v=[],n=[];w.slice(1).forEach(x=>/^\d+$/.test(x)?v.push(x):n.push(x[0].toUpperCase()+x.slice(1)));return ["Claude",...n,v.join(".")].filter(Boolean).join(" ")}
  if(w[0]==="gpt")return "GPT-"+w.slice(1).map(x=>/^[a-z]/.test(x)?x[0].toUpperCase()+x.slice(1):x).join("-");return id};
/* when something was last used, as a chat app says it: 刚刚, 3 分钟前, 2 小时前, then the day */
export function ago(t){if(!t)return "";const s=Date.now()/1000-t;if(s<90)return tr("刚刚");if(s<3600)return tr("{n} 分钟前",{n:Math.round(s/60)});
  if(s<86400)return tr("{n} 小时前",{n:Math.round(s/3600)});return new Date(t*1000).toLocaleDateString([], {month:"numeric",day:"numeric"})}
export const effortName=x=>({low:tr("低"),medium:tr("中"),high:tr("高"),xhigh:tr("更高"),max:tr("最高")})[x]||x;
export async function loadWords(){let r=null;try{r=await api("/api/words");WORDS=r.words||{};LANG=r.missing||r.language||"";document.documentElement.lang=r.code||"zh"}catch(e){WORDS={}}labels();return r}
/* how full something is, as a ring (a quota, the chat's length), with a label in its middle when there is room; col: its
   color, else by how full: orange from 70, red from 90 */
export function ring(pct,size,width,label="",col=""){const m=size/2,r=m-width/2-3.5*(size>40),c=2*Math.PI*r,v=pct==null?0:Math.max(0,Math.min(100,pct));
  return `<svg width="${size}" height="${size}" viewBox="0 0 ${size} ${size}" aria-hidden="true"><circle cx="${m}" cy="${m}" r="${r}" fill="none" stroke="var(--line)" stroke-width="${width}"/><circle cx="${m}" cy="${m}" r="${r}" fill="none" stroke="${pct==null?"var(--gray)":col||(v>=90?"var(--red)":v>=70?"var(--orange)":"var(--blue)")}" stroke-width="${width}" stroke-linecap="round" stroke-dasharray="${c*v/100} ${c}" transform="rotate(-90 ${m} ${m})"/>${label?`<text x="${m}" y="${m+size*.09}" text-anchor="middle" font-size="${size*.25}" fill="currentColor">${label}</text>`:""}</svg>`}
