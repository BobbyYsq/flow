/* one project's settings, adding a project and taking one off the board */
import {$, api, esc, S} from "./core.js";
import {openPage} from "./opening.js";
import {said, tr} from "./words.js";
import {ask, toast} from "./bits.js";
import {loadHome, loadProject, render} from "./data.js";
import {closeSheet, sheet} from "./sheet.js";
import {askSetup, sayTo, sayWhy} from "./say.js";
import {openBackup} from "./backup.js";
import {openPaid} from "./paid.js";
import {canTable, whoRow, withAIs} from "./roles.js";

export async function removeProject(id){const p=(S.home?.projects||[]).find(x=>x.id===id);
  const practice=id===S.pid&&S.proj?.kind==="practice";
  if(!await ask(practice?tr("删掉这个练习？你自己的项目不受影响，以后点「？」能再开一次。"):tr("从看板上移除「{p}」？电脑上的文件都不会删，以后能再添加回来。",{p:p?p.name:id}),practice?tr("删掉"):tr("移除"),true))return false;
  const r=await api("/api/remove",{p:id});if(r.result==="not stopped"){toast(tr("它的 AI 没停下来，先没移除：在终端里关掉它，或过一会儿再试"));return false}
  if(id===S.pid)openPage(null);await loadHome();render();return true}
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
        if(r.kind){openPage(r.id,"overview");return}  /* a chat project, new or added again, has nothing to set up: its page at once */
        await askSetup(r.id)}
      catch(err){toast(err.message);e.target.disabled=false;e.target.textContent=tr("添加")}}})}
/* the project's settings. Who develops and who reviews: a line each, picked with the same part as in the chat (roles.js openPick).
   What each AI can do is asked when the page opens (/api/ais). */
export function openPSettings(){return withAIs(tr("项目设置"),psettings)}
function psettings(page){const P=S.proj,again=()=>withAIs(tr("项目设置"),psettings,page);
  sheet(tr("项目设置"),`<div class="sec">${tr("谁来做")}</div><div class="group">${whoRow("developer")}${whoRow("checker")}</div><div class="explain">${tr("额度用完了，就换另一家来开发：它会先读项目文件，接着做。审查的和开发的不是同一家，更容易看出问题。")}</div>
  <div class="sec">${tr("位置")}</div><div class="explain" style="margin-top:0;overflow-wrap:anywhere">${esc(P.path)}</div>
  <button class="btn plain" id="pbackup">${tr("备份到别处（可选）")}</button><button class="btn danger" id="premove">${tr("从看板上移除（不删任何文件）")}</button>
  <details class="more" id="pcan"><summary><div class="sec"><span>${tr("功能对照表")}</span><span class="chev">›</span></div></summary>${canTable()}</details>
  <details class="more" id="padv"><summary><div class="sec"><span>${tr("高级")}</span><span class="chev">›</span></div></summary>
  <div class="sec" style="margin-top:0">${tr("产品网页")}</div><div class="explain" style="margin-top:0">${P.public?tr("这个项目做的是网页时，填它在这台电脑上用的端口（例如 8787），概览上就出现「在手机上打开」。它会有一个公网网址，打开前要输看板的密码。留空就关掉。"):tr("这个项目做的是网页时，填它在这台电脑上用的端口（例如 8787），概览上就出现「在手机上打开」。用的是你的 Tailscale，只有登录了你 Tailscale 账号的设备能打开，外人打不开。留空就关掉。")}</div>
  <div class="group"><div class="row"><input class="field" id="webport" type="number" min="1" max="65535" inputmode="numeric" value="${esc(P.web?.port||"")}" placeholder="8787" autocomplete="off"></div></div><button class="btn" id="websave">${tr("保存")}</button>
  <div class="sec">${tr("项目程序要用的密钥")}</div><div class="explain" style="margin-top:0">${tr("跟选哪家 AI 来开发无关。只有这个项目自己的程序要用付费 AI 接口时才需要，比如你在做一个会调用 AI 的 App。打开哪一条，看板就把那把密钥写进这个项目的密钥文件 {f}（只有你能读，不在项目文件夹里），程序不管是 AI 运行还是你自己打开，都从那里读；开发的 AI 不会拿它去登录。用了会花那家的钱；flow 数不到程序用了多少，你设的每天上限管不到它。这里的密钥和「看板设置 → AI 账号」里的是同一份，在哪边加都行。",{f:esc(P.key_file||"")})}</div>
  <div class="group">${(P.keys||[]).map(e=>`<label class="row"><div class="main"><div class="t">${esc(e.name)}</div><div class="s">${tr("程序用这个名字读它：{n}",{n:esc(e.env)})}</div></div><input type="checkbox" class="sw" data-pk="${esc(e.id)}"${(P.project_keys||[]).includes(e.id)?" checked":""}></label>`).join("")}<button class="row" id="pkadd"><div class="main"><div class="t" style="color:var(--blue)">${tr("加一个 API 密钥")}</div></div></button></div></details>`,sh=>{
    sh.querySelectorAll("[data-pk]").forEach(c=>c.onchange=async()=>{const on=c.checked,e=(P.keys||[]).find(x=>x.id===c.dataset.pk)||{};
      try{const set=instead=>api("/api/projectkey",{p:S.pid,id:c.dataset.pk,on,instead}),r=await set(false);
        if(r.result==="same"){  /* the program reads both by one name: it can only have one */
          if(!await ask(tr("{a}（…{k}）已经打开了，程序用同一个名字 {n} 读它们，一次只能用一把。\n要换成 {b} 吗？换了以后，{a} 会关掉。",{a:r.name,k:r.end,n:r.env,b:e.name}),tr("换成这把"))){c.checked=false;return}
          await set(true)}
        await loadProject();sh.querySelectorAll("[data-pk]").forEach(x=>x.checked=S.proj.project_keys.includes(x.dataset.pk));toast(on?tr("这个项目的程序能用 {n} 了",{n:e.name}):tr("这个项目的程序不再拿到 {n}",{n:e.name}))}catch(err){c.checked=!on;toast(err.message)}});
    $("#websave",sh).onclick=async()=>{const b=$("#websave",sh),was=b.textContent;b.disabled=true;b.textContent=tr("打开，再从手机的地址试一次…");
      try{const r=await api("/api/web",{p:S.pid,port:Number($("#webport",sh).value||0)});await loadProject();
        if(r.said){  /* handed on, but his phone would not see the page: said now, with the way out, not when he stands there with the phone */
          if(await ask(said(r.said)+"\n"+tr("要让 AI 去查、去修吗？"),tr("让 AI 去修"))){const x=await sayTo(tr("产品网页从手机打不开：{u}。flow 试出来的原因：{w} 请查清楚、修好，再用这个网址自己打开一次。",{u:r.url,w:said(r.said)}));toast(x==="ok"||x==="queued"?tr("已交给 AI，去「对话」里看。"):x==="declined"?tr("没发"):sayWhy(x))}}
        else toast(r.result==="ok"?(r.url?tr("已打开，从手机的地址试过了：{u}",{u:r.url}):tr("已关掉")):tr("没打开：{w}",{w:said(r.why)}))}catch(e){toast(e.message)}b.disabled=false;b.textContent=was};
    $("#pkadd",sh).onclick=()=>openPaid("",async()=>{await loadProject();again()});
    $("#pbackup",sh).onclick=openBackup;
    $("#premove",sh).onclick=async()=>{const id=S.pid;closeSheet();await removeProject(id)}},{over:page})}
