/* flow's own version: what runs here, whether there is a newer one, the switch for updating by itself (module update). */
import {$, api, esc, S} from "./core.js";
import {ago, tr} from "./words.js";
import {ask, toast} from "./bits.js";
import {sheet, whenRead} from "./sheet.js";

const KEY="flow3-seen-version",wait=ms=>new Promise(r=>setTimeout(r,ms));
/* what kind of version it is, said before its number */
export const named=v=>(v.includes(".dev.")?tr("开发版"):v.includes("-")?tr("测试版"):tr("正式版"))+" "+esc(v);
/* after an update, once, on the home page */
export function updatedCard(){const d=S.home?.update?.done;if(!d||localStorage.getItem(KEY)===d.version)return "";
  return `<div class="needs"><b>${d.back?tr("flow 换回了 {v}",{v:esc(d.version)}):tr("flow 已更新到 {v}",{v:named(d.version)})}</b><div class="s">${d.back?tr("后来那一版有毛病，收回了。")+(d.settings?" "+tr("它写坏了设置，所以设置、项目列表和 flow 存的聊天也换回了装它以前的样子。"):""):tr("{t}自动装好的。",{t:esc(ago(d.at))})} ${d.version.includes(".dev.")?"":`<a href="${esc(S.home.update.page)}" target="_blank" rel="noopener" style="color:var(--blue)">${tr("看改了什么")}</a> · `}<button data-act="upseen" style="color:var(--blue)">${tr("知道了")}</button></div></div>`}
export function seenUpdate(){localStorage.setItem(KEY,S.home?.update?.done?.version||"")}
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
    on("#upcheck",async b=>{busy(b);try{d=await api("/api/update",{do:"check"});draw();if(!d.answered)toast(tr("没连上发布的地方，过一会儿再试"));else if(!d.latest)toast(tr("已经是最新的"))}catch(e){toast(e.message);draw()}});
    on("#upnow",async b=>{busy(b);const was=d.version;try{await api("/api/update",{do:"now"})}catch(e){toast(e.message);return draw()}
      d=await done()||d;
      draw();toast(d.version!==was?tr("已更新到 {v}",{v:d.version}):d.held?held(d):d.failed?tr("{v} 装上后打不开，已换回原来的版本，并记下来了",{v:d.failed}):tr("没装成，过一会儿再试"))});
    const a=$("#upauto",el);if(a)a.onchange=async e=>{try{d=await api("/api/update",{do:"auto",on:e.target.checked})}catch(x){toast(x.message)}draw()};
    const t=$("#uptest",el);if(t)t.onchange=async e=>{t.disabled=true;try{d=await api("/api/update",{do:"testers",on:e.target.checked});if(!d.answered)toast(tr("记下了。没连上发布的地方：过一会儿点「现在查一下」"))}catch(x){toast(x.message)}draw()}};
  draw()}
/* nothing was begun: what is in the way, for him to delete */
const held=d=>tr("没有更新：上次留下的旧程序删不掉。请先自己删掉这个文件夹，再更新：{p}",{p:d.held});
function body(d){
  return `<div class="group"><div class="row"><div class="main"><div class="t">flow ${named(d.version)}</div><div class="s">${d.back?tr("这一版有毛病，收回了。会换回 {v}",{v:esc(d.latest)}):d.latest?tr("有新版 {v}",{v:esc(d.latest)}):d.checked?tr("已经是最新的")+" · "+tr("查过：{t}",{t:esc(ago(d.checked))}):tr("还没查过新版")}</div></div></div>`+
    (d.folder?"":`<label class="row"><div class="main"><div class="t">${tr("自动更新")}</div><div class="s">${tr("每 {n} 小时查一次，AI 都停着的时候装，大约一分钟",{n:d.hours})}</div></div><input type="checkbox" class="sw" id="upauto"${d.auto?" checked":""}></label>`)+
    (d.folder?"":`<label class="row"><div class="main"><div class="t">${tr("愿意试测试版")}</div><div class="s" style="-webkit-line-clamp:none">${tr("新东西先到，但可能有毛病。关掉后只收正式版，不会退回旧版")}</div></div><input type="checkbox" class="sw" id="uptest"${d.testers?" checked":""}></label>`)+
    `<a class="row" href="${esc(d.page)}" target="_blank" rel="noopener" style="text-decoration:none;color:inherit"><div class="main"><div class="t">${tr("每一版改了什么")}</div></div><span class="chev">›</span></a></div>`+
    (d.held?`<div class="explain">${esc(held(d))}</div>`:"")+
    (d.kept.length?`<div class="explain">${esc(tr("上次换版本时，有些设置没能放回去。原来的都在这里，让 AI 帮你放回：{p}",{p:d.kept.join(tr("、"))}))}</div>`:"")+
    (d.startup?"":`<div class="explain">${tr("这台电脑不让 flow 设置开机自动打开，可能是安全软件拦的。开机后点桌面上的 flow 图标就能打开。")}</div>`)+
    (d.folder?`<div class="explain">${tr("这台电脑上的 flow 是从它的代码文件夹装的，不自动更新。")}</div>`:
      d.latest?`<button class="btn" id="upnow">${d.back?tr("现在换回 {v}",{v:esc(d.latest)}):tr("现在更新到 {v}",{v:esc(d.latest)})}</button><div class="explain">${d.settings?tr("看板会断开一会儿再回来。这一版写坏了设置，所以设置、项目列表和 flow 存的聊天也换回它装上以前的样子；你的项目文件夹不动。"):tr("看板会断开一会儿再回来。你的项目和对话不受影响；新版打不开就自动换回现在这版。")}</div>`:`<button class="btn plain" id="upcheck">${tr("现在查一下")}</button>`)}
