/* one of his documents in the viewer: one original, with its versions (the version history: module documents), its
   languages (module translations) and its formats (made when he keeps it). Every drawer of the documents page and
   every file an AI made for him opens here, the same way.
   Above the canvas: 「附录」 (only when other files are part of it: module documents), 「语言」 (only for a document in words)
   and last 「版本」 (only when it has more than one: coming and going, it moves neither of the others). The language
   menu lists the languages it has, nothing it lacks; its last item 「翻成别的语言…」 asks the project's AI, the way
   anything he says in the chat does (say.js). The icon at the top right opens the box to keep it: version, language,
   format; a language it does not have yet is asked of the AI first, and the box shows where that stands. */
import {api, esc, S} from "./core.js";
import {docName, LANGS, myLang, tr} from "./words.js";
import {ask, toast} from "./bits.js";
import {md} from "./md.js";
import {sayTo, sayWhy} from "./say.js";
import {whenRead} from "./sheet.js";
import {kindName, kindOf} from "./kinds.js";
import {draw, give, PHONE, sheetHtml, show, viewFile, workbook} from "./viewer.js";
import {fileOf, loadOthers} from "./files.js";

const enc=encodeURIComponent,base=f=>(f||"").split("/").pop();
/* the languages the AI can be asked to translate into: a chat project has no skills, so none there */
const newLangs=have=>S.proj?.kind==="chat"?[]:LANGS.filter(x=>!have.includes(x));
const fileUrl=(id,lang,v)=>`/api/doc-file?p=${enc(S.pid)}&f=${enc(id)}${lang?"&lang="+enc(lang):""}${v?"&v="+enc(v):""}`;
const getDoc=(id,lang,v)=>api(`/api/doc?p=${enc(S.pid)}&d=${enc(id)}&lang=${enc(lang||"")}${v?"&v="+enc(v):""}`);
const day=t=>{const d=new Date(t*1000),z=n=>String(n).padStart(2,"0");return `${d.getFullYear()}-${z(d.getMonth()+1)}-${z(d.getDate())} ${z(d.getHours())}:${z(d.getMinutes())}`};
const opts=(list,on)=>list.map(([k,t])=>`<option value="${esc(k)}"${k===on?" selected":""}>${esc(t)}</option>`).join("");

/* ---------- opening ---------- */
/* one of his documents by its id (any drawer, any kind); a file the lists no longer name opens as a plain file */
export function openFile(id){if(fileOf(id))return openDoc(id);viewFile("doc-file",id,base(id))}
/* over: the page it is drawn over (another version or language of the same document). at: {lang ("" as written; undefined: his language when it has one), v (a version; "" now)} */
export function openDoc(id,at={},over){const d=fileOf(id)||{id,path:id,langs:{},text:false},L=myLang();
  const lang=at.lang!==undefined?at.lang:d.langs?.[L]&&d.own!==L?L:"",v=at.v||"";
  return whenRead(()=>Promise.all([getDoc(id,lang,v),api(`/api/versions?p=${enc(S.pid)}&d=${enc(id)}`).then(x=>x.versions)]),([r,vs])=>{
    if(r.gone)return toast(tr("那一版里还没有这份文档"));
    const title=docName(d);
    show({title,kind:kindOf(r.file),file:r.file,text:r.text??undefined,url:r.text==null?fileUrl(id,r.lang,v):undefined,top:bar(d,r,vs),pics:v?[]:d.pics||[],over,
      onKeep:sh=>keepBox(sh,d,r,vs),bind:sh=>bindBar(sh,d,r,vs,lang)})},e=>tr("打不开：")+e.message)}

/* the languages a document has, in the version shown (now: its translations; an older version: the ones it had then) */
const has=(d,r)=>[d.own,...(r.v?r.langs_at||[]:Object.keys(d.langs||{}))].filter((x,i,a)=>x&&a.indexOf(x)===i);
const verList=vs=>[["",tr("最新")],...vs.slice(1).map(x=>[x.v,day(x.t)])];  /* the commit's own words are for AIs (English, technical): he sees when */
/* the files that are this one document, whichever of them is open: itself, its appendices, the same in another format. An appendix is
   called by its own title, without the document's in front of it */
function partsOf(d){const whole=d.parts?d:fileOf(d.of?.[0]),all=(whole?.parts||[]).map(fileOf).filter(Boolean);
  if(!all.length||whole!==d&&!all.includes(d))return "";
  const own=docName(whole),name=x=>x===whole?tr("正文"):x.copy?(x.copy===whole.id?"":name(fileOf(x.copy))+" · ")+kindName(x.path):docName(x).startsWith(own)?docName(x).slice(own.length).replace(/^[\s·:：—–-]+/,"")||docName(x):docName(x);
  return `<label class="vsel">${all.some(x=>!x.copy)?tr("附录"):tr("格式")}<select data-dp>${opts([whole,...all].map(x=>[x.id,name(x)]),d.id)}</select></label>`}
function bar(d,r,vs){const shown=r.lang||d.own,parts=partsOf(d);
  const ver=vs.length>1?`<label class="vsel">${tr("版本")}<select data-dv>${opts(verList(vs),r.v)}</select></label>`:"";
  const lng=d.text?`<label class="vsel">${tr("语言")}<select data-dl>${opts([...has(d,r).map(x=>[x,x]),...(r.v||!newLangs(has(d,r)).length?[]:[["+",tr("翻成别的语言…")]])],shown)}</select></label>`:"";
  const old=r.v?`<div class="explain vline">${tr("这是 {d} 的版本，只能看。",{d:esc(day(vs.find(x=>x.v===r.v)?.t||0))})} <button class="linkbtn" data-dback>${tr("退回到这一版")}</button></div>`:"";
  const stale=!r.v&&r.lang&&d.langs?.[r.lang]?.stale?`<div class="explain vline">${tr("原文后来改过，这份译文是照旧的原文翻的。")} <button class="linkbtn" data-dre>${tr("更新")}</button></div>`:"";
  return (parts||ver||lng?`<div class="vbar">${parts}${lng}${ver}</div>`:"")+old+stale+`<div class="vmore"></div>`}
/* asked: the language he chose, also when this part of the document has none in it */
function bindBar(sh,d,r,vs,asked){const title=docName(d);
  sh.querySelector("[data-dp]")?.addEventListener("change",e=>openDoc(e.target.value,{lang:asked},sh));  /* one it is not in yet: as written */
  sh.querySelector("[data-dv]")?.addEventListener("change",e=>openDoc(d.id,{lang:r.lang,v:e.target.value},sh));
  sh.querySelector("[data-dl]")?.addEventListener("change",e=>{const l=e.target.value;
    if(l!=="+")return openDoc(d.id,{lang:l===d.own?"":l,v:r.v},sh);
    e.target.value=r.lang||d.own;const more=sh.querySelector(".vmore"),have=has(d,r);
    more.innerHTML=`<div class="explain">${tr("让 AI 把这份翻成：")}</div><div class="vchips">`+newLangs(have).map(x=>`<button class="btn plain" data-dto="${esc(x)}">${esc(x)}</button>`).join("")+`</div>`;
    more.querySelectorAll("[data-dto]").forEach(b=>b.onclick=()=>translate(d,b.dataset.dto).then(ok=>ok&&(more.innerHTML="")))});
  sh.querySelector("[data-dre]")?.addEventListener("click",()=>ask(tr("让 AI 照现在的原文重翻「{t}」的 {l} 版？",{t:title,l:r.lang}),tr("重翻")).then(y=>y&&tell(tr("把「{t}」（{f}）的 {l} 译文照现在的原文重翻。",{t:title,f:d.path,l:r.lang}))));
  sh.querySelector("[data-dback]")?.addEventListener("click",()=>{const x=vs.find(y=>y.v===r.v);
    ask(tr("让 AI 把「{t}」退回到 {d} 那一版？退回本身也会记进版本，还能再退。",{t:title,d:day(x.t)}),tr("退回")).then(y=>y&&tell(tr("把「{t}」（{f}）退回到 {d} 那一版（{v}）。",{t:title,f:d.path,d:day(x.t),v:r.v})))})}
/* his words to the project's AI, as if typed in the chat: sent, queued after what it is doing now, or why not */
async function tell(text){const r=await sayTo(text);if(r==="declined")return false;
  if(r==="queued"){toast(tr("AI 正在做别的事，做完这一段就做这件"));return true}
  if(r!=="ok"){toast(sayWhy(r));return false}toast(tr("已交给 AI"));return true}
const translate=(d,l)=>tell(tr("把「{t}」（{f}）翻成 {l}。",{t:docName(d),f:d.path,l}));

/* ---------- keeping: version × language × format ---------- */
/* the formats a document can be kept in, from the kind of what is shown */
const FORMATS={md:["orig","web","pdf"],page:["web","pdf"],plain:["orig","pdf"],word:["orig","pdf"],table:["orig","pdf"]};
const fmtName=(f,file)=>f==="pdf"?"PDF":f==="web"?tr("网页"):tr("原格式（{e}）",{e:"."+(file.split(".").pop()||"")});
function keepBox(sh,d,r,vs){const box=sh.querySelector(".vkeep");if(box)return box.remove();
  const el=document.createElement("div");el.className="vkeep";sh.querySelector(".vbar,.vmore,.vtabs,.zoom")?.before(el);
  const st={v:r.v,lang:r.lang||d.own,doc:r};
  const draw=()=>{const k=kindOf(st.doc.file),fs=FORMATS[k]||["orig"],have=has(d,st.doc);
    el.innerHTML=`<div class="vbar">`+(d.text?`<label class="vsel">${tr("语言")}<select data-kl>${opts([...have.map(x=>[x,x]),...(st.v?[]:newLangs(have).map(x=>[x,x+" · "+tr("先让 AI 翻")]))],st.lang)}</select></label>`:"")+
      (vs.length>1?`<label class="vsel">${tr("版本")}<select data-kv>${opts(verList(vs),st.v)}</select></label>`:"")+
      `<label class="vsel">${tr("格式")}<select data-kf>${opts(fs.map(f=>[f,fmtName(f,st.doc.file)]),st.f&&fs.includes(st.f)?st.f:fs[fs.length-1])}</select></label></div>`+
      `<button class="btn" data-kgo>${have.includes(st.lang)?tr("导出"):tr("先翻译再导出")}</button><div class="vsteps"></div>`;
    el.querySelector("[data-kv]")?.addEventListener("change",async e=>{st.v=e.target.value;st.doc=await getDoc(d.id,"",st.v);if(!has(d,st.doc).includes(st.lang))st.lang=d.own;draw()});
    el.querySelector("[data-kl]")?.addEventListener("change",e=>{st.lang=e.target.value;draw()});
    el.querySelector("[data-kf]").addEventListener("change",e=>{st.f=e.target.value});
    st.f=el.querySelector("[data-kf]").value;
    el.querySelector("[data-kgo]").onclick=()=>keep(el,d,st)};
  draw()}
async function keep(el,d,st){const steps=el.querySelector(".vsteps"),go=el.querySelector("[data-kgo]");go.disabled=true;
  const line=(n,t,on)=>`<div class="vstep${on?" on":""}"><b>${n}</b>${esc(t)}</div>`;
  try{const want=st.lang===d.own?"":st.lang;
    if(want&&!has(fileOf(d.id)||d,st.doc).includes(want)){  /* as it is now: translated since this box opened, it is not asked for again */
      steps.innerHTML=line("①",tr("AI 翻译中…"),1)+line("②",tr("生成文件"))+line("③",tr("好了 · 存下来"));
      if(!await translate(d,want))return steps.innerHTML="";
      await until(()=>{if(d.group==="rest")loadOthers(true);const l=fileOf(d.id)?.langs?.[want];return l&&!l.stale},el);
      if(!el.isConnected)return}
    steps.innerHTML=(want&&steps.innerHTML?line("①",tr("翻好了")):"")+line(want&&steps.innerHTML?"②":"①",tr("生成文件…"),1);
    const r=await getDoc(d.id,want,st.v),file=await make(d,r,st.f);
    steps.innerHTML=`<button class="btn" data-kget>${tr("存下来：{n}",{n:esc(file.name)})}</button>`;
    steps.querySelector("[data-kget]").onclick=()=>give(file);
    if(!PHONE.matches)give(file)}  /* a phone shares only straight from a tap: the button above */
  catch(e){steps.innerHTML=`<div class="explain">${esc(e.message)}</div>`}
  finally{go.disabled=false}}
/* waits until the document list (refreshed by the page's own heartbeat) shows what was asked; ends when the box closes */
const until=(ok,el)=>new Promise(res=>{const t=setInterval(()=>{if(!el.isConnected||ok()){clearInterval(t);res()}},2000)});

/* the file kept: its name says the language; a web page or a PDF is made from what the viewer draws */
async function make(d,r,f){const title=docName(d).replace(/\.[a-z0-9]{1,5}$/i,""),kind=kindOf(r.file),name=d.text?`${title}（${r.lang||d.own}）`:title;
  if(f==="orig"){const b=r.text!=null&&kind!=="page"?new Blob([r.text]):await fetch(fileUrl(d.id,r.lang,r.v)).then(x=>x.ok?x.blob():Promise.reject(new Error(tr("那个文件已经不在了"))));
    return new File([b],`${name}.${r.file.split(".").pop()}`)}
  const html=await pageFor(title,kind,r,fileUrl(d.id,r.lang,r.v));
  if(f==="web")return new File([html],`${name}.html`,{type:"text/html"});
  const x=await fetch(`/api/pdf?p=${enc(S.pid)}`,{method:"POST",headers:{"X-Flow-Board":"1","Content-Type":"text/html"},body:html});
  if((x.headers.get("Content-Type")||"").includes("json")){const j=await x.json();throw new Error(j.key?tr(j.key,j.vars):j.error)}
  if(!x.ok)throw new Error("HTTP "+x.status);
  return new File([await x.blob()],`${name}.pdf`,{type:"application/pdf"})}
/* one web page with everything inside it, drawn as the viewer draws the kind */
async function pageFor(title,kind,r,url){
  if(kind==="page")return r.text;
  if(kind==="md")return pageOf(title,md(r.text,true));
  if(kind==="plain")return pageOf(title,`<pre style="white-space:pre-wrap">${esc(r.text)}</pre>`);
  if(kind==="word")return pageOf(title,(await draw({kind,url})).innerHTML,true);
  if(kind==="table"){const wb=await workbook(url,r.file);
    return pageOf(title,wb.SheetNames.map(n=>(wb.SheetNames.length>1?`<h2>${esc(n)}</h2>`:"")+sheetHtml(wb.Sheets[n])).join(""),true)}
  throw new Error(tr("这种文件只能按原格式存"))}
/* a web page readable on any phone or computer, and printed the same way */
const pageOf=(title,body,wide)=>`<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>${esc(title)}</title>
<style>body{font:16px/1.6 -apple-system,"PingFang SC","Helvetica Neue",sans-serif;${wide?"":"max-width:760px;"}margin:24px auto;padding:0 16px;color:#222}table{border-collapse:collapse}td,th{border:1px solid #ccc;padding:4px 8px}pre{background:#f5f5f5;padding:10px;overflow:auto}img{max-width:100%}@media print{pre{white-space:pre-wrap}}</style></head><body>${body}</body></html>`;
