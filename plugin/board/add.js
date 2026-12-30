/* 「添加项目」: a folder already on this computer, one brought from a website that keeps code, or a new one */
import {$, api, esc} from "./core.js";
import {openPage} from "./opening.js";
import {ago, said, tr} from "./words.js";
import {ask, fold, goes, toast} from "./bits.js";
import {sheet} from "./sheet.js";
import {askSetup} from "./say.js";
import {openHost} from "./backup.js";

export function openAdd(){
  sheet(tr("添加项目"),`<div class="seg" id="addseg" style="--n:3;--i:0"><span class="thumb"></span><button class="on" data-m="old">${tr("电脑上已有")}</button><button data-m="from">${tr("从 GitHub 拿")}</button><button data-m="new">${tr("新建项目")}</button></div>
  <div id="addold"><div class="sec">${tr("项目文件夹在电脑上的位置")}</div><div class="group"><div class="row"><input class="field" id="addpath" placeholder="${tr("例如")} ~/code/my-app" autocapitalize="off" autocorrect="off" spellcheck="false"></div></div>
  <div class="explain">${tr("项目乱也没关系：AI 会先全部读一遍，整理好再告诉你发现了什么。")}</div></div>
  <div id="addfrom" hidden><div class="explain" style="margin-top:0">${tr("项目放在代码网站上：下载一份到这台电脑，在这里改，改好再送回去。")}</div><div class="group" id="addhosts"></div>
  <div class="sec">${tr("或者贴它的网址")}</div><div class="group"><div class="row"><input class="field" id="addat" placeholder="https://github.com/…" inputmode="url" autocapitalize="off" autocorrect="off" spellcheck="false"></div></div></div>
  <div id="addnew" hidden><div class="sec">${tr("哪一种")}</div><div class="seg" id="addkind" style="--n:2;--i:0"><span class="thumb"></span><button class="on" data-k="">${tr("软件开发")}</button><button data-k="chat">${tr("聊天")}</button></div>
  <div class="sec">${tr("新项目的名字")}</div><div class="group"><div class="row"><input class="field" id="addname" placeholder="${tr("例如")} my-app" autocapitalize="off" autocorrect="off" spellcheck="false"></div></div>
  <div class="explain" id="addwhy">${tr("会在电脑的 ~/code 下新建这个文件夹。")}</div></div>
  <button class="btn" id="addgo">${tr("添加")}</button>
  <div id="addlov" hidden>${fold(tr("项目在 Lovable 上？先连上 GitHub"),`<div class="explain" style="margin-top:0">${tr("1. 在 Lovable 里打开这个项目，点「More」→「Developer」→「Git」→「GitHub」，照它说的连上。免费套餐也行。")}</div><div class="explain">${tr("2. 等它把代码放上去（一两分钟），回到这里点「GitHub」，选这个项目。")}</div><div class="explain">${tr("数据库、登录和上线都留在 Lovable，不用搬。")}</div>`)}</div>`,sh=>{
    for(const f of ["#addpath","#addat","#addname"])goes($(f,sh),$("#addgo",sh));
    let mode="old",kind="";sh.querySelectorAll("#addseg button").forEach((b,i)=>b.onclick=()=>{mode=b.dataset.m;$("#addseg",sh).style.setProperty("--i",i);sh.querySelectorAll("#addseg button").forEach(x=>x.classList.toggle("on",x===b));for(const k of ["old","from","new"])$("#add"+k,sh).hidden=mode!==k;$("#addlov",sh).hidden=mode!=="from";if(mode==="from")hosts()});
    const hosts=async()=>{const g=$("#addhosts",sh);if(g.innerHTML)return;try{hostRows(g,(await api("/api/repos")).hosts)}catch(e){toast(e.message)}};
    /* a chat project (his decision 38): only chatting, like a project of the Claude app; always new */
    sh.querySelectorAll("#addkind button").forEach((b,i)=>b.onclick=()=>{kind=b.dataset.k;$("#addkind",sh).style.setProperty("--i",i);sh.querySelectorAll("#addkind button").forEach(x=>x.classList.toggle("on",x===b));
      $("#addname",sh).placeholder=tr("例如")+(kind?" "+tr("日常"):" my-app");$("#addwhy",sh).textContent=kind?tr("一个只用来聊天的项目，像 Claude App 里的「项目」：有说明、指令、文件和记忆，可以开很多个对话。会在电脑的 ~/code 下新建这个文件夹，名字可以用中文。"):tr("会在电脑的 ~/code 下新建这个文件夹。")});
    $("#addgo",sh).onclick=async e=>{if(mode==="from")return bring(e.target,$("#addat",sh).value);e.target.disabled=true;e.target.textContent=tr("添加中…");
      try{const r=await api("/api/add",mode==="old"?{path:$("#addpath",sh).value}:{path:"",name:$("#addname",sh).value,kind});
        if(r.kind){openPage(r.id,"overview");return}  /* a chat project, new or added again, has nothing to set up: its page at once */
        await askSetup(r.id)}
      catch(err){toast(err.message);e.target.disabled=false;e.target.textContent=tr("添加")}}})}

/* the websites: one he gave a key for shows his projects there at once, another asks for the key first */
function hostRows(g,hosts){g.innerHTML=hosts.map(h=>`<button class="row" data-host="${esc(h.id)}"><div class="main"><div class="t">${esc(h.name)}</div>${h.user?`<div class="s">${esc(h.user)}</div>`:""}</div><span class="chev">›</span></button>`).join("");
  g.querySelectorAll("[data-host]").forEach(b=>b.onclick=()=>{const h=hosts.find(x=>x.id===b.dataset.host);h.user?theirs(b,h,null):key(h)})}
const key=h=>openHost(h,tr("看我有哪些项目"),(b,k)=>theirs(b,h,k));
async function theirs(b,h,k){const was=b.innerHTML;b.disabled=true;b.innerHTML=`<div class="main"><div class="t">${tr("请稍等…")}</div></div>`;let r;
  try{r=await (k===null?api("/api/repos?host="+h.id):api("/api/repos",{host:h.id,key:k}))}catch(e){r={said:null};toast(e.message)}
  b.disabled=false;b.innerHTML=was;if(r.repos)return pick(h,r.repos);
  if(r.said){toast(said(r.said));if(k===null)key(h)}}  /* the key kept here does not do it any more: another one */
function pick(h,repos){
  const row=r=>`<button class="row" data-at="${esc(r.at)}"><div class="main"><div class="t" style="overflow-wrap:anywhere">${esc(r.name)}</div>${r.t?`<div class="s">${tr("改过：{t}",{t:esc(ago(r.t))})}</div>`:""}</div><span class="chev">›</span></button>`;
  sheet(tr("选一个项目"),`${repos.length>8?`<div class="group"><div class="row"><input class="field" id="repofind" placeholder="${tr("搜索")}" autocapitalize="off" autocorrect="off" spellcheck="false"></div></div>`:""}<div class="group" id="repos" style="margin-top:10px"></div>
    <div class="explain">${tr("没看到想要的？在 Lovable 里先连上 GitHub，它才会出现在这里；或者换一把钥匙。")}</div><button class="btn plain" id="repokey">${tr("换一把钥匙")}</button>`,el=>{
    const g=$("#repos",el),draw=w=>{const some=repos.filter(r=>r.name.toLowerCase().includes(w.trim().toLowerCase())).slice(0,60);g.innerHTML=some.map(row).join("")||`<div class="row"><div class="main"><div class="s">${tr("没有找到")}</div></div></div>`};
    draw("");const f=$("#repofind",el);if(f)f.oninput=()=>draw(f.value);
    g.onclick=e=>{const b=e.target.closest("[data-at]");if(b)bring(b,b.dataset.at)};$("#repokey",el).onclick=()=>key(h)})}
/* it comes, and says how much is here; whole, it goes onto the board and the AI sets it up. He may close the page meanwhile: then he is asked */
async function bring(b,from){if(b.disabled)return;b.disabled=true;let r;
  try{r=await api("/api/bring",{from})}catch(e){toast(e.message)}
  b.disabled=false;if(!r)return;if(r.said)return toast(said(r.said));
  const name=from.trim().replace(/\/+$/,"").replace(/\.git$/,"").split("/").pop();
  const page=sheet(tr("正在下载"),`<div class="group"><div class="row"><span class="spin"></span><div class="main"><div class="t" style="overflow-wrap:anywhere">${esc(name)}</div><div class="s" id="brnow">${tr("正在连接…")}</div></div></div></div><div class="explain" id="brmore">${tr("大一点的项目要几分钟。可以先关掉这一页，好了会问你。")}</div>`,()=>{});
  const say=t=>{$("#brnow",page).textContent=t},no=t=>{say(tr("没拿下来"));$(".spin",page)?.remove();$("#brmore",page).textContent=t;if(!page.isConnected)toast(t)};  /* why not, whole: the way out is in it */
  for(let lost=0;!r.path&&!r.why;){await new Promise(f=>setTimeout(f,1000));
    try{r=await api("/api/bring");lost=0}catch(e){if(++lost>30)return no(tr("连不上看板了，过一会儿再点一次。"));continue}
    if(r.on&&r.mb)say(tr("已经下载 {n} MB",{n:r.mb}));if(!r.on&&!r.path&&!r.why)return no(tr("下载断了，回去再点一次。"))}
  if(r.why)return no(said(r.why));
  if(!page.isConnected&&!await ask(tr("「{p}」下载好了。现在让 AI 接入它吗？",{p:name}),tr("接入")))return;
  say(tr("下载好了，正在加到看板上…"));
  try{const a=await api("/api/add",{path:r.path});if(a.kind)return openPage(a.id,"overview");await askSetup(a.id)}catch(e){no(e.message)}}
