/* a chat project's page (module chat-project; his decision 38), laid out as a project of the Claude app: its name, his
   few lines about it, 「指令」「文件」「记忆」, its chats newest used first, 「＋」 for a new one. The board's page does
   not know this file: chatproj.py puts it on the page (on_page) and it registers itself in page.js's KIND_VIEWS, so the dependency goes one
   way (this uses the board's pieces, never the other way round). Its styles are chat.css, every class cp-. */
import {$, S, WIDE, ago, api, ask, esc, md, toast, tr} from "./core.js";
import {KIND_VIEWS, loadChat, loadProject, render} from "./page.js";
import {adoptChat, chatView} from "./overview.js";
import {closeSheet, sheet} from "./sheets.js";
import {KINDS, setTab} from "./events.js";
import {listPage, outRow, outputs} from "./files.js";
import {viewFile} from "./viewer.js";

const P=()=>S.proj||{};
const aiName=c=>(P().ais||{})[c.ai]||c.ai;
function chatRows(){const all=P().chats||[],C=all.filter(c=>!c.hidden),H=all.filter(c=>c.hidden);
  const row=c=>`<div class="row cp-chat${c.board?" sel":""}"><button class="main" data-cpchat="${esc(c.id)}"><div class="t">${esc(c.name)}</div><div class="s">${esc([ago(c.last),aiName(c)].filter(Boolean).join(" · "))}</div></button><button class="cp-more" data-cpmore="${esc(c.id)}" aria-label="${tr("更多")}">…</button></div>`;
  return (C.length?`<div class="group">`+C.map(row).join("")+`</div>`:`<div class="empty">${tr("还没有对话。点右下角「＋」开始。")}</div>`)
    +(H.length?`<button class="btn plain cp-hid" data-cp="hidden">${S.cpHidden?tr("收起藏起来的对话"):tr("藏起来的对话（{n} 个）",{n:H.length})}</button>`+(S.cpHidden?`<div class="group">`+H.map(row).join("")+`</div>`:""):"")}
/* the page itself (phone: a screen of its own; computer: the right-hand column) */
function body(){const p=P();
  return `<div class="large">${esc(p.name||"")}</div>
  ${p.about?.trim()?`<button class="cp-about md" data-cp="about">${md(p.about,true)}</button>`:`<button class="cp-about cp-ph" data-cp="about">${tr("写一段说明：这个项目是用来聊什么的")}</button>`}
  <div class="cp-btns"><button data-cp="instructions"><b>${tr("指令")}</b><span>${p.instructions?.trim()?tr("已写"):tr("未写")}</span></button><button data-cp="files"><b>${tr("文件")}</b><span>${tr("{n} 个",{n:(p.outputs||[]).length+(p.files||[]).length})}</span></button><button data-cp="memory"><b>${tr("记忆")}</b><span>${tr("{n} 条",{n:(p.memory||"").split("\n").filter(l=>l.trim().startsWith("-")).length})}</span></button></div>
  <div class="sec">${tr("最近")}</div>${chatRows()}`}
function page(){const name=P().name||"";
  if(S.tab==="chat")return `<div class="nav solid"><div class="side"><button class="navbtn" data-cp="list" aria-label="${tr("回到 {p}",{p:name})}">‹ ${esc(name)}</button></div><h1><span class="ttl">${esc(name)}</span></h1><div class="side r"><button class="navbtn" data-act="psettings">${tr("项目设置")}</button></div></div>${chatView()}`;
  return `<div class="nav"><div class="side"><button class="navbtn" data-act="home" aria-label="${tr("返回项目列表")}">‹ ${tr("项目")}</button></div><h1><span class="ttl">${esc(name)}</span></h1><div class="side r"><button class="navbtn" data-act="psettings">${tr("项目设置")}</button></div></div>
  <div class="scroll" id="sc-cp"><div class="pad">${body()}</div></div><button class="cp-fab" data-cp="new" aria-label="${tr("新对话")}">＋</button>`}
function desk(){return `<div class="nav"><h1 style="text-align:left">${esc(P().name||"")}</h1><div class="side r"><button class="navbtn" data-cp="new">＋ ${tr("新对话")}</button></div></div><div class="scroll" id="sc-cp-r"><div class="pad">${body()}</div></div>`}
KIND_VIEWS.chat={page,desk};
render();

/* ---------- what his taps do ---------- */
async function newChat(){try{let r=await api("/api/chat-new",{p:S.pid});
    if(r.result==="open"||r.result==="background"){if(!await ask(r.result==="open"?tr("现在的对话正在你的终端里开着。开新对话会把终端里的它关掉（内容都在，列表里点它就能回去）。要开吗？"):tr("现在的对话在后台还有事在跑。开新对话会先停掉这些事。要开吗？"),tr("开新对话")))return;
      r=await api("/api/chat-new",{p:S.pid,take:true})}
    if(r.result!=="ok")return toast(r.result==="busy"?tr("AI 还在回答。等它说完，或先点红色按钮停下。"):sayWhy(r.result));
    await loadProject();await loadChat(true);if(!WIDE.matches)setTab("chat");$("#say")?.focus()}catch(e){toast(e.message)}}
async function openChat(id){const c=(P().chats||[]).find(x=>x.id===id);if(!c)return;
  if(!c.board&&!await adoptChat(c.id,c.name))return;
  await loadProject();if(!WIDE.matches)setTab("chat")}
/* one of the three texts: read and change it here (his edits win over the AI's: the AI reads the file each chat) */
const DOCS={about:[()=>tr("说明"),()=>tr("写给你自己看：这个项目是用来聊什么的。显示在项目最上面。")],
  instructions:[()=>tr("指令"),()=>tr("这个项目里的每个对话、每家 AI 都照这里做。例如：回答简短一点，用中文。")],
  memory:[()=>tr("记忆"),()=>tr("AI 在这个项目里记下的事，一行一条，新对话也会先读。你可以直接改或删；也可以跟 AI 说「忘掉…」。")]};
function openDocSheet(which){const [title,why]=DOCS[which];
  sheet(title(),`<div class="large">${esc(title())}</div><div class="explain" style="margin-top:0">${why()}</div><div class="group"><textarea class="field cp-text" id="cpdoc" rows="10">${esc(P()[which]||"")}</textarea></div><button class="btn" id="cpsave">${tr("保存")}</button>`,sh=>{
    $("#cpsave",sh).onclick=async e=>{e.target.disabled=true;try{const r=await api("/api/chat-doc",{p:S.pid,doc:which,text:$("#cpdoc",sh).value});
        if(r.result!=="ok"&&r.result!=="unkept")throw new Error(r.result);await loadProject();closeSheet();toast(r.result==="ok"?tr("已保存"):tr("保存了，但没存进版本历史，以后找不回这一版。"))}catch(err){toast(err.message);e.target.disabled=false}}})}
/* the files he put in: open one, take one out, put more in (only kinds the AI answering now can read, as attachments) */
const size=n=>n>1048576?(n/1048576).toFixed(1)+" MB":Math.max(1,Math.round(n/1024))+" KB";
const fileRow=f=>`<div class="row"><button class="main cp-left" data-cpopen="${esc(f.id)}"><div class="t" style="overflow-wrap:anywhere">${esc(f.id)}</div><div class="s">${esc(size(f.size)+" · "+ago(f.t))}</div></button><button class="btn plain cp-rm" data-cprm="${esc(f.id)}">${tr("移除")}</button></div>`;
const drawers=()=>[{id:"output",name:tr("输出文件"),items:outputs(),row:outRow},{id:"put",name:tr("你放的"),items:(P().files||[]).map(f=>({...f,id:f.name,path:f.name})),row:fileRow,empty:tr("还没有文件。")}];
const filesHTML=()=>listPage("chatfiles",drawers)+`<button class="btn" data-cpadd>＋ ${tr("放进文件")}</button>`;
function openFiles(){
  sheet(tr("文件"),`<div class="large">${tr("文件")}</div><div class="explain" style="margin-top:0">${tr("你放进来的资料，这个项目里的对话都能读，只能放 AI 看得了的种类。AI 给你做的东西在「输出文件」里。")}</div><div id="cpfiles">${filesHTML()}</div>`,sh=>{
    const redraw=async()=>{await loadProject();$("#cpfiles",sh).innerHTML=filesHTML()};
    sh.addEventListener("click",async e=>{const t=e.target.closest("[data-cpopen],[data-cprm],[data-cpadd]");if(!t)return;const d=t.dataset;
      if(d.cpopen)return viewFile("chat-file",d.cpopen,d.cpopen);
      if(d.cprm){if(!await ask(tr("从这个项目里移除「{f}」？存档里还留着，要找回跟 AI 说一声。",{f:d.cprm}),tr("移除"),true))return;
        const r=await api("/api/chat-file/remove",{p:S.pid,f:d.cprm});if(r.result!=="ok")toast(r.result==="failed"?tr("没删成，文件还在。过一会儿再试。"):tr("那个文件已经不在了"));return redraw()}
      if("cpadd" in d){const i=document.createElement("input");i.type="file";i.multiple=true;
        i.accept=(P().reads||["text"]).map(k=>(KINDS()[k]||{}).accept).filter(Boolean).join(",");
        i.onchange=async()=>{for(const file of i.files){if(file.size>(P().uploads?.max||0)){toast(tr("「{name}」超过 {mb}MB，没加上。",{name:file.name,mb:Math.round((P().uploads?.max||0)/1048576)}));continue}
            try{const r=await fetch(`/api/chat-file?p=${encodeURIComponent(S.pid)}&name=${encodeURIComponent(file.name)}`,{method:"POST",headers:{"X-Flow-Board":"1","Content-Type":"application/octet-stream"},body:file});
              const j=await r.json().catch(()=>({}));if(!r.ok)throw new Error(j.key?tr(j.key,j.vars):j.error||("HTTP "+r.status));if(j.kept===false)toast(tr("放进去了，但没存进版本历史，以后找不回这一版。"))}catch(err){toast(tr("没传上去：")+err.message)}}
          redraw()};i.click()}})})}
/* 「…」 on a chat: rename it, or hide it from the list (nothing deleted) */
function openMore(id){const c=(P().chats||[]).find(x=>x.id===id);if(!c)return;
  sheet(tr("对话"),`<div class="large">${tr("对话")}</div><div class="sec">${tr("名字")}</div><div class="group"><div class="row"><input class="field" id="cpname" value="${esc(c.name)}"></div></div><button class="btn" id="cpren">${tr("改名")}</button>
    ${c.hidden?`<button class="btn plain" id="cphide">${tr("放回列表")}</button>`:`<button class="btn plain" id="cphide"${c.board?" disabled":""}>${tr("从列表里藏起来")}</button><div class="explain">${c.board?tr("正在用的对话不能藏：先点「＋」开新对话，或换到别的对话。"):tr("藏起来只是不在列表里显示，内容都还在：列表最下面「藏起来的对话」里能找回。")}</div>`}`,sh=>{
    const done=async r=>{if(r.result!=="ok")return toast(r.result==="long"?tr("名字太长了，200 个字以内"):r.result==="board"?tr("正在用的对话不能藏"):tr("那个对话已经不在了"));await loadProject();closeSheet()};
    $("#cpren",sh).onclick=async()=>done(await api("/api/chat-note",{p:S.pid,chat:id,name:$("#cpname",sh).value}));
    $("#cphide",sh).onclick=async()=>done(await api("/api/chat-note",{p:S.pid,chat:id,hidden:!c.hidden}))})}
document.addEventListener("click",e=>{const el=e.target.closest("[data-cp],[data-cpchat],[data-cpmore]");if(!el||el.closest(".sheet"))return;const d=el.dataset;
  if(d.cpchat)return openChat(d.cpchat);
  if(d.cpmore)return openMore(d.cpmore);
  if(d.cp==="new")return newChat();
  if(d.cp==="list")return setTab("overview");
  if(d.cp==="hidden"){S.cpHidden=!S.cpHidden;return render()}
  if(d.cp==="files")return openFiles();
  if(DOCS[d.cp])return openDocSheet(d.cp)});
