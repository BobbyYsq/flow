/* flow's own version: what runs here, whether there is a newer one, the switch for updating by itself (module update). */
import {$, api, esc, S} from "./core.js";
import {ago, tr} from "./words.js";
import {ask, toast} from "./bits.js";
import {SH, sheet, whenRead} from "./sheet.js";
import {render} from "./data.js";
import {md} from "./md.js";
import {nameOf} from "./guide.js";

const wait=ms=>new Promise(r=>setTimeout(r,ms));
/* what kind of version it is, said before its number; both are the program's to say (module update: {kind, shown}) */
const KIND={dev:()=>tr("开发版"),beta:()=>tr("测试版"),official:()=>tr("正式版")};
export const named=n=>KIND[n.kind]()+" "+esc(n.shown);
/* ---------- what a version brought (module version-notes): the page that opens by itself once after an update, and every version there was ---------- */
const newsNow=()=>S.proj?S.proj.news:S.home?.news;
const told=()=>api("/api/notes",{do:"seen"}).then(r=>{for(const x of [S.proj,S.home])if(x)x.news=r.news;render()},()=>{});
export const seenUpdate=told;
/* a line on the home page instead: he wants no page by itself, or the version was taken back */
export function updatedCard(){const d=S.home?.update?.done;if(!d||S.home.news!=="line")return "";
  return `<div class="needs"><b>${d.back?tr("flow 换回了 {v}",{v:esc(S.home.update.names.done.shown)}):tr("flow 已更新到 {v}",{v:named(S.home.update.names.done)})}</b><div class="s">${d.back?tr("后来那一版有毛病，收回了。")+(d.settings?" "+tr("它写坏了设置，所以设置、项目列表和 flow 存的聊天也换回了装它以前的样子。"):""):tr("{t}自动装好的。",{t:esc(ago(d.at))})} ${d.back?"":`<button data-act="news" style="color:var(--blue)">${tr("看改了什么")}</button> · `}<button data-act="upseen" style="color:var(--blue)">${tr("知道了")}</button></div></div>`}
/* asked at every beat of the page (page.js): it opens over nothing he is reading, and not while he is writing */
let typed=0,opened=false;document.addEventListener("input",()=>{typed=Date.now()});
export function tellNews(){if(opened||newsNow()!=="page"||SH.root||document.hidden||document.querySelector(".alert-bg")||Date.now()-typed<15000)return;opened=true;openNews()}
const note=n=>{const tries=n.try.filter(nameOf);
  return `<div class="doc">${md(n.text)}</div>`+tries.map(id=>`<div class="group"><div class="row"><div class="main"><div class="t">${nameOf(id)}</div></div><div class="featb"><button class="go" data-lesson="${id}">${tr("带我走一遍")}</button></div></div></div>`).join("")};
export const openNews=()=>whenRead(()=>api("/api/notes"),d=>{const N=d.notes.filter(n=>d.new.includes(n.version));if(newsNow())told();
  sheet(tr("这一版更新了什么"),N.map(n=>`<div class="sec">${named(n)} · ${esc(n.day)}</div>${note(n)}`).join("")+`<button class="btn plain" id="nhist">${tr("更新历史")}</button><div class="group"><label class="row"><div class="main"><div class="t">${tr("更新后自动打开这一页")}</div></div><input type="checkbox" class="sw" id="ntell"${d.tell?" checked":""}></label></div>`,el=>{
    $("#nhist",el).onclick=()=>history_(d);$("#ntell",el).onchange=e=>api("/api/notes",{do:"tell",on:e.target.checked}).catch(x=>toast(x.message))})});
const firstLine=t=>t.replace(/^[-#\s]+/,"").split("\n")[0].replace(/[*`]/g,"");
function history_(d){sheet(tr("更新历史"),`<div class="group">${d.notes.map(n=>`<button class="row" data-v="${esc(n.version)}"><div class="main"><div class="t">${named(n)}</div><div class="s">${esc(n.day)} · ${esc(firstLine(n.text))}</div></div>${n.version===d.here?`<span class="pill p-green">${tr("正在用")}</span>`:""}<span class="chev">›</span></button>`).join("")}</div>`,
  el=>el.querySelectorAll("[data-v]").forEach(b=>b.onclick=()=>{const n=d.notes.find(x=>x.version===b.dataset.v);sheet(n.shown,`<div class="sec">${named(n)} · ${esc(n.day)}</div>${note(n)}`)}))}
/* the board restarts on the way: not answering for a while is part of it */
async function done(){for(let i=0;i<150;i++){await wait(2000);try{const d=await api("/api/update");if(!d.busy)return d}catch(e){}}return null}
/* the health page: the ruler was changed here, so this version is put in once more as published */
export async function rulerBack(){if(!await ask(tr("把 flow 重装一遍，换回发布的原样？AI 正在做的事会停下。"),tr("换回原样")))return;
  try{const d=await api("/api/update",{do:"again"});if(d.folder)return toast(tr("这台电脑上的 flow 是从它的代码文件夹装的，不自动更新。"));toast(tr("请稍等…"));await done();location.reload()}catch(e){toast(e.message)}}
export const openUpdate=()=>whenRead(()=>api("/api/update"),open);
function open(d){
  let page;const draw=()=>page=sheet(tr("flow 的版本"),body(d),el=>bind(el),{over:page});
  const bind=el=>{
    const on=(id,f)=>{const b=$(id,el);if(b)b.onclick=()=>f(b)},busy=b=>{b.disabled=true;b.textContent=tr("请稍等…")};
    on("#uphist",()=>whenRead(()=>api("/api/notes"),history_));
    on("#upcheck",async b=>{busy(b);try{d=await api("/api/update",{do:"check"});draw();if(!d.answered)toast(tr("没连上发布的地方，过一会儿再试"));else if(!d.latest)toast(tr("已经是最新的"))}catch(e){toast(e.message);draw()}});
    on("#upnow",async b=>{busy(b);const was={version:d.version,kind:d.names.version.kind};try{await api("/api/update",{do:"now"})}catch(e){toast(e.message);return draw()}
      d=await done()||d;
      draw();toast(d.version!==was.version||d.names.version.kind!==was.kind?tr("已更新到 {v}",{v:d.names.version.shown}):d.held?held(d):d.failed?tr("{v} 装上后打不开，已换回原来的版本，并记下来了",{v:d.names.failed.shown}):tr("没装成，过一会儿再试"))});
    const a=$("#upauto",el);if(a)a.onchange=async e=>{try{d=await api("/api/update",{do:"auto",on:e.target.checked})}catch(x){toast(x.message)}draw()};
    const t=$("#uptest",el);if(t)t.onchange=async e=>{t.disabled=true;try{d=await api("/api/update",{do:"testers",on:e.target.checked});if(!d.answered)toast(tr("记下了。没连上发布的地方：过一会儿点「现在查一下」"))}catch(x){toast(x.message)}draw()}};
  draw()}
/* nothing was begun: what is in the way, for him to delete */
const held=d=>tr("没有更新：上次留下的旧程序删不掉。请先自己删掉这个文件夹，再更新：{p}",{p:d.held});
function body(d){
  return `<div class="group"><div class="row"><div class="main"><div class="t">flow ${named(d.names.version)}</div><div class="s">${d.back?tr("这一版有毛病，收回了。会换回 {v}",{v:esc(d.names.latest.shown)}):d.latest?tr("有新版 {v}",{v:esc(d.names.latest.shown)}):d.checked?tr("已经是最新的")+" · "+tr("查过：{t}",{t:esc(ago(d.checked))}):tr("还没查过新版")}</div></div></div>`+
    (d.folder?"":`<label class="row"><div class="main"><div class="t">${tr("自动更新")}</div><div class="s">${tr("每 {n} 小时查一次，AI 都停着的时候装，大约一分钟",{n:d.hours})}</div></div><input type="checkbox" class="sw" id="upauto"${d.auto?" checked":""}></label>`)+
    (d.folder?"":`<label class="row"><div class="main"><div class="t">${tr("愿意试测试版")}</div><div class="s" style="-webkit-line-clamp:none">${tr("新东西先到，但可能有毛病。关掉后只收正式版，不会退回旧版")}</div></div><input type="checkbox" class="sw" id="uptest"${d.testers?" checked":""}></label>`)+
    `<button class="row" id="uphist"><div class="main"><div class="t">${tr("更新历史")}</div><div class="s">${tr("每一版改了什么")}</div></div><span class="chev">›</span></button></div>`+
    (d.held?`<div class="explain">${esc(held(d))}</div>`:"")+
    (d.kept.length?`<div class="explain">${esc(tr("上次换版本时，有些设置没能放回去。原来的都在这里，让 AI 帮你放回：{p}",{p:d.kept.join(tr("、"))}))}</div>`:"")+
    (d.startup?"":`<div class="explain">${tr("这台电脑不让 flow 设置开机自动打开，可能是安全软件拦的。开机后点桌面上的 flow 图标就能打开。")}</div>`)+
    (d.folder?`<div class="explain">${tr("这台电脑上的 flow 是从它的代码文件夹装的，不自动更新。")}</div>`:
      d.latest?`<button class="btn" id="upnow">${d.back?tr("现在换回 {v}",{v:esc(d.names.latest.shown)}):tr("现在更新到 {v}",{v:esc(d.names.latest.shown)})}</button><div class="explain">${d.settings?tr("看板会断开一会儿再回来。这一版写坏了设置，所以设置、项目列表和 flow 存的聊天也换回它装上以前的样子；你的项目文件夹不动。"):tr("看板会断开一会儿再回来。你的项目和对话不受影响；新版打不开就自动换回现在这版。")}</div>`:`<button class="btn plain" id="upcheck">${tr("现在查一下")}</button>`)}
