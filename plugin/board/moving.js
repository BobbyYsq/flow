/* 「从旧电脑搬来」 and 「搬到新电脑」 (module page-move): the two pages of one move, each on its own computer. What is moved and how is
   the board's (scripts/movelink.py); here he types the code, ticks what goes, sees how far it is and what is left to do. One page each,
   drawn anew as the move goes on (follow). */
import {$, api, esc, S} from "./core.js";
import {loadWords, said, tr} from "./words.js";
import {ask, bar, setRow, step, toast} from "./bits.js";
import {isTop, sheet, whenRead} from "./sheet.js";
import {loadHome, render} from "./data.js";
import {sayFirst} from "./say.js";
import {openAccounts} from "./accounts.js";

const act=body=>api("/api/move",body);
const size=n=>n>=1e9?(n/1e9).toFixed(1)+" GB":Math.max(1,Math.round(n/1e6))+" MB";
const row=(t,s="",more="")=>`<div class="row"><div class="main"><div class="t">${t}</div>${s?`<div class="s wrap">${s}</div>`:""}</div>${more}</div>`;
const names=(a,n=6)=>a.slice(0,n).map(x=>x.key?said(x):x).join(tr("、"))+(a.length>n?tr(" 等 {n} 个",{n:a.length}):""),few=a=>esc(names(a));
/* what was never saved to Git and stayed on the old computer: how many, and all their names behind it */
const stayed=(p,i)=>p.left.length?`<button class="row" data-mvleft="${i}"><div class="main"><div class="t">${tr("{n} 个没存过档，留在旧电脑",{n:p.left.length})}</div><div class="s">${esc(p.name)}</div></div><span class="chev">›</span></button>`:"";
const showStayed=(el,P)=>el.querySelectorAll("[data-mvleft]").forEach(b=>b.onclick=()=>{const p=P[+b.dataset.mvleft];
  sheet(tr("留在旧电脑的文件"),`<div class="explain">${tr("项目要用的：自己拷到新电脑，或者回旧电脑，打开「没存过档的文件也搬过去」再搬一次。")}</div><div class="group">${row(esc(p.name),p.left.map(esc).join("<br>"))}</div>`)});

/* the page, drawn by what the move says of itself, until it has ended or the page is no longer the one he sees */
function follow(title,el,draw){let was="";
  const go=async()=>{if(!el.isConnected)return;
    if(isTop(el)){let s;try{s=await api("/api/move/state")}catch(e){return setTimeout(go,2000)}
      const now=s.phase+(s.code||"")+(s.at||"").toString();if(now!==was&&isTop(el)){was=now;const [html,bind]=draw(s);sheet(title,html,bind,{over:el})}
      live(el,s);if(["done","failed",""].includes(s.phase))return}
    setTimeout(go,700)};go()}
/* only the numbers change between two drawings: a page drawn anew every second cannot be read */
function live(el,s){const b=$("#mvbar",el),l=$("#mvleft",el);if(b)b.innerHTML=bar({done:s.done,total:s.total||1})+`<div class="s">${size(s.done)} / ${size(s.total)}</div>`;
  if(l)l.textContent=tr("还有 {m} 分 {s} 秒换一串新的",{m:Math.floor(s.left/60),s:s.left%60})}
const going=s=>`<div class="group">${s.phase==="checking"?row(tr("正在核对，放到该在的地方…"),tr("先别关电脑")):row(s.role==="new"||s.role==="open"?tr("正在搬进来…"):s.role==="file"?tr("正在存…"):tr("正在传…"),"",``)+`<div class="row"><div class="main" id="mvbar"></div></div>`}</div>${s.phase==="checking"?"":`<button class="btn plain" id="mvstop">${tr("停下")}</button><div class="explain">${tr("两台电脑都别合上、别断网。停下或断了都没关系：两边原来的东西都不动，可以重来。")}</div>`}`;
const stopping=el=>{const b=$("#mvstop",el);if(b)b.onclick=()=>act({do:"stop"}).catch(e=>toast(e.message))};
const failed=(s,again)=>[`<div class="group">${row(tr("没有搬成"),esc(said(s.why)))}</div><button class="btn" id="mvagain">${tr("再来一次")}</button>`,el=>$("#mvagain",el).onclick=again];
const leave=el=>{const t=setInterval(()=>{if(el.isConnected)return;clearInterval(t);api("/api/move/state").then(s=>s.phase==="looking"&&act({do:"stop"})).catch(()=>{})},1000)};
const dropping=(el,over)=>{const b=$("#mvdrop",el);if(b)b.onclick=async()=>{if(!await ask(tr("删掉这个搬家文件？电脑上的项目不会动。"),tr("删掉"),true))return;try{await act({do:"drop",file:b.dataset.f});b.closest(".mvfile").remove();toast(tr("删掉了"))}catch(e){toast(e.message)}}};
const fileBox=(f,s)=>f?`<div class="mvfile"><div class="sec">${tr("搬家文件")}</div><div class="group">${row(esc(f),s)}</div><button class="btn plain" id="mvdrop" data-f="${esc(f)}">${tr("删掉搬家文件")}</button></div>`:"";

/* he closed the page while it was on its way: opened again, it shows that move */
const onItsWay=async(...roles)=>{const s=await api("/api/move/state");return roles.includes(s.role)&&["moving","checking"].includes(s.phase)};

/* ---------- the new computer ---------- */
export async function openMoveIn(){let el;
  try{if(!await onItsWay("new","open"))await act({do:"receive"})}catch(e){return toast(e.message)}
  el=sheet(tr("从旧电脑搬来"),`<div class="explain">${tr("请稍等…")}</div>`);leave(el);
  follow(tr("从旧电脑搬来"),el,s=>drawIn(s,el))}
function drawIn(s,el){
  if(s.phase==="failed")return failed(s,()=>restart(el));
  if(s.phase==="")return [`<div class="explain">${tr("已经停下，什么都没有动。")}</div><button class="btn" id="mvagain">${tr("再来一次")}</button>`,p=>$("#mvagain",p).onclick=()=>restart(el)];
  if(s.phase==="done")return arrived(s.result);
  if(s.phase!=="looking")return [going(s),stopping];
  return [`<div class="mvcode" aria-label="${tr("配对码")}">${s.code.length===9?esc(s.code):"····-····"}</div><div class="explain" style="text-align:center" id="mvleft"></div>
    <div class="group">${row("1. "+tr("旧电脑也打开 flow"),tr("两台连同一个 Wi-Fi；旧电脑的 flow 先更新到最新版"))}${row("2. "+tr("在旧电脑上点「看板设置」→「换电脑」→「搬到新电脑」"),tr("勾上要搬的项目，填上面这一串"))}${row("3. "+tr("等着就行"),tr("传完这里会自己变"))}</div>
    <div class="explain">${tr("这一串只填在你自己的旧电脑上，别给别人：谁填对了，谁就能往这台电脑上放东西。")}</div>
    ${s.at.length?`<div class="explain">${tr("旧电脑说找不到这台时，在那边填这个地址：")}<b style="user-select:all;-webkit-user-select:all">${esc(s.at[0])}</b>${s.at.length>1?tr("（不行就试 {x}）",{x:esc(s.at.slice(1).join(tr("、")))}):""}</div>`:`<div class="explain">${tr("这台电脑好像没连上网络。先连 Wi-Fi。")}</div>`}
    <div class="explain">${tr("电脑弹窗问要不要允许访问网络时，点「允许」。")}</div>
    <button class="btn plain" id="mvfile">${tr("连不上？用文件搬")}</button>`,p=>$("#mvfile",p).onclick=openFile]}
async function restart(el){try{await act({do:"receive"});follow(tr("从旧电脑搬来"),el,s=>drawIn(s,el))}catch(e){toast(e.message)}}
/* the words that begin its conversation here: what the AI must know to go on */
function goOn(p){return [tr("这个项目刚从旧电脑搬到这台电脑。先读 flow 文件夹里的记录，用大白话告诉我：做到哪了、接下来做什么。"),
  p.again.length&&tr("这些能重新下载的零件没有搬过来，把项目要用的装回来：{x}",{x:p.again.slice(0,30).join(tr("、"))}),
  p.left.length&&tr("这些文件从没存过档，没有搬过来，还在旧电脑上。项目要用时，告诉我是自己拷过来还是去哪里重新填：{x}",{x:names(p.left,30)}),
  p.missed.length&&tr("这些文件在这台电脑上放不下来（名字或链接不能用），看看要不要紧：{x}",{x:p.missed.slice(0,30).join(tr("、"))}),
  p.trees.length&&tr("旧电脑上这个项目还有放在别处的工作副本，没有搬过来：{x}",{x:p.trees.join(tr("、"))})].filter(Boolean).join("\n")}
function arrived(r){const P=r.projects,unread=[...new Set(P.flatMap(p=>p.unread))],stay=P.reduce((n,p)=>n+p.left.length,0),lost=P.reduce((n,p)=>n+p.missed.length+p.trees.length,0)+unread.length+r.missed.length,login=!(S.home?.ready||[]).length;
  const notes=[!r.keys&&tr("密钥没有搬：付费密钥、备份用的密钥。要用时重新填。"),P.some(p=>p.backup)&&tr("备份原来放在旧电脑的文件夹里，要在项目设置里重新选一个地方。"),r.beside.length&&tr("你给 AI 定的规矩，这台电脑上已经有一份不一样的：这边的没动，旧电脑的放在旁边：{x}",{x:esc(r.beside.join(tr("、")))}),
    unread.length&&tr("有的 AI 的聊天记录没能搬过来：{x}",{x:esc(unread.map(u=>u.endsWith("/closed")?tr("{ai} 自己归档或压缩了的（flow 读不出是哪个项目的）",{ai:u.split("/")[0]}):u).join(tr("、")))}),r.missed.length&&tr("没能放过来的：{x}",{x:few(r.missed)})].filter(Boolean);
  return [`<div class="group">${row(lost?tr("搬好了，有 {n} 个没能放过来",{n:lost}):stay?tr("搬好了，有 {n} 个没存过档的留在旧电脑",{n:stay}):tr("都到齐了"),lost?tr("别的都逐个核对过。没放过来的，接着做时 AI 会看要不要紧。"):stay?tr("搬过来的都逐个核对过，和旧电脑上的一样"):tr("每个文件都逐个核对过"),`<span class="pill ${lost||stay?"p-orange":"p-green"}">${lost||stay?tr("看一下"):tr("好了")}</span>`)}</div>
    ${login?`<div class="sec">${tr("先做这一步")}</div><div class="group">${step(0,0,tr("登录你自己的 AI"),tr("账号的登录搬不过来，要在这台电脑上再登录一次"))}</div><button class="btn" id="mvlogin">${tr("登录 AI")}</button>`:""}
    <div class="sec">${tr("搬来的项目")}</div><div class="group">${P.map((p,i)=>`<div class="row"><div class="main"><div class="t">${esc(p.name)}</div><div class="s wrap">${esc(p.path)}${p.missed.length?"<br>"+tr("没能放过来的：{x}",{x:few(p.missed)}):""}${p.trees.length?"<br>"+tr("放在别处的工作副本：{x}",{x:few(p.trees)}):""}${p.cut.length?"<br>"+tr("Git 设置里可能有密码的几行没搬：{x}",{x:few(p.cut)}):""}</div></div><button class="pill p-blue mvgo" data-mvgo="${i}">${tr("接着做")}</button></div>${stayed(p,i)}`).join("")}</div>
    ${notes.map(n=>`<div class="explain">${n}</div>`).join("")}<div class="explain">${tr("旧电脑上什么都没有删。这边确认好用之前先留着，也别在两台电脑上同时做同一个项目。要在手机上用，在这台电脑的看板设置里重新连一次。")}</div>${fileBox(r.file,tr("它没有上锁，谁拿到都能打开：用完就删"))}`,
    async p=>{dropping(p);showStayed(p,P);const b=$("#mvlogin",p);if(b)b.onclick=()=>openAccounts();
      p.querySelectorAll("[data-mvgo]").forEach(x=>x.onclick=async()=>{x.disabled=true;try{await sayFirst(P[+x.dataset.mvgo].id,goOn(P[+x.dataset.mvgo]))}catch(e){x.disabled=false;toast(e.message)}});
      if(!p.dataset.mvread){p.dataset.mvread=1;try{await loadHome();await loadWords();render()}catch(e){toast(e.message)}}}]}
const openFile=()=>whenRead(()=>api("/api/move"),d=>{const T=tr("用文件搬进来");
  const el=sheet(T,`<div class="explain">${tr("在旧电脑的看板设置 →「换电脑」→「搬到新电脑」里点「存成一个文件」，用移动硬盘或网盘带到这台电脑。")}</div><div class="sec">${tr("在这台电脑上找到的")}</div><div class="group">${d.files.length?d.files.map(f=>`<button class="row" data-mvopen="${esc(f.path)}"><div class="main"><div class="t">${esc(f.path.split(/[\\/]/).pop())}</div><div class="s">${size(f.bytes)} · ${esc(f.path)}</div></div><span class="chev">›</span></button>`).join(""):row(tr("还没有"),tr("桌面、下载和插着的硬盘上都没看到"))}</div>
    <div class="sec">${tr("放在别处")}</div><div class="group"><div class="row"><input class="field" id="mvpath" placeholder="${tr("文件的位置，以 .flowmove 结尾")}" autocapitalize="off" autocorrect="off" spellcheck="false"></div></div><button class="btn plain" id="mvtake">${tr("用这个文件")}</button>`,p=>{
      const go=async path=>{try{await act({do:"stop"});await act({do:"open",path});follow(T,el,s=>s.phase==="failed"?failed(s,()=>history.back()):s.phase==="done"?arrived(s.result):s.phase===""?[`<div class="explain">${tr("已经停下，什么都没有动。")}</div>`]:[going(s),stopping])}catch(e){toast(e.message)}};
      p.querySelectorAll("[data-mvopen]").forEach(b=>b.onclick=()=>go(b.dataset.mvopen));$("#mvtake",p).onclick=()=>{const v=$("#mvpath",p).value.trim();if(v)go(v)}})});

/* 「换电脑」 in the settings: which of the two this computer is */
export const openMove=()=>sheet(tr("换电脑"),`<div class="explain" style="margin-top:0">${tr("项目、聊天记录和设置，从一台电脑直接传到另一台。")}</div><div class="group">${setRow({act:"moveout",name:tr("搬到新电脑"),sub:tr("这台是旧的")})}${setRow({act:"movein",name:tr("从旧电脑搬来"),sub:tr("这台是新的")})}</div>`);
/* ---------- the old computer ---------- */
let kept={};  /* what he had filled in, for another try */
export const openMoveOut=()=>whenRead(()=>Promise.all([api("/api/move"),onItsWay("old","file")]),([d,way])=>{const el=sheet(tr("搬到新电脑"),...formOut(d,()=>el));leave(el);if(way)follow(tr("搬到新电脑"),el,s=>drawOut(s,el))});
const CK=`<span class="ck"><svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3.2" stroke-linecap="round" stroke-linejoin="round"><path d="M5 12.5l4.5 4.5L19 7.5"/></svg></span>`;
const choice=(id,on,t,lines)=>`<label class="row"><div class="main"><div class="t">${t}</div><div class="s wrap">${lines.join("<br>")}</div></div><input type="checkbox" class="sw" id="${id}"${on?" checked":""}></label>`;
function formOut(d,at){const P=d.projects.filter(p=>!p.gone),on=p=>kept.off?!kept.off.includes(p.id):true;
  if(!P.length)return [`<div class="explain">${tr("还没有项目可以搬。")}</div>`];
  return [`<div class="explain">${tr("两台电脑连同一个 Wi-Fi 直接传，不经过网上。这台电脑上的东西一样都不会少。")}</div>
    <div class="sec">${tr("搬哪些项目")}</div><div class="group">${P.map(p=>`<button class="row lgp" data-mvp="${esc(p.id)}" aria-pressed="${on(p)}">${CK}<div class="main"><div class="t">${esc(p.name)}</div>${p.busy?`<div class="s">${tr("AI 正在做事，等它做完再搬")}</div>`:""}${p.loose?`<div class="s wrap">${p.saved?tr("有 {n} 个文件没存过档",{n:p.loose}):tr("从没存过档，共 {n} 个文件：下面第一个开关关着的话，程序文件都会留下",{n:p.loose})}</div>`:""}</div></button>`).join("")}</div>
    <div class="explain">${tr("它们的聊天记录、AI 的记忆和你定的规矩、flow 的设置都跟着去。聊天里你打过的、AI 读到过的，还有存进过项目历史版本的密钥，会跟着那些记录一起过去。")}</div>
    <div class="group">${choice("mvloose",kept.loose,tr("没存过档的文件也搬过去"),[tr("里面可能有密码，flow 认不出是哪些。聊天里附的图片和文件、你在看板上删掉的，也算没存过档。"),tr("打开：全都搬，能重新下载的零件除外。"),tr("关着：一个都不搬，搬完给你看名单（能重新下载的零件、Git 自己放的样例不列）。")])}
      ${choice("mvkeys",kept.keys,tr("密钥也搬过去"),[tr("付费密钥、备份用的密钥、项目 Git 设置里的密码、你给 AI 装的技能里的密钥。关着：留下，到那边重新填。"),tr("AI 账号的登录搬不了。")])}</div>
    <div class="explain">${tr("两个开关都关着，这些还是会跟着走：存过档或准备存过档的文件（后来撤回的、用 Git 暂时收起来的也算），不管里面写了什么；Git 自己的记录（提交说明这些）；技能里、Git 地址里写法少见的密钥。")}</div>
    <div class="sec">${tr("新电脑屏幕上的配对码")}</div><div class="group"><div class="row"><input class="field mvtype" id="mvcode" maxlength="12" placeholder="ABCD-EFGH" autocapitalize="characters" autocorrect="off" autocomplete="off" spellcheck="false"></div></div>
    <div class="explain">${tr("在新电脑上装好 flow，第一次打开时选「从旧电脑搬来」（用过了就在它的看板设置 →「换电脑」里点），屏幕上就有。")}</div>
    <div class="group"${kept.at?"":" hidden"} id="mvatbox"><div class="row"><input class="field" id="mvat" value="${esc(kept.at||"")}" placeholder="${tr("新电脑屏幕上写的地址，例如")} 192.168.1.23" inputmode="decimal" autocorrect="off" spellcheck="false"></div></div>
    <button class="btn" id="mvsend">${tr("开始传")}</button><button class="btn plain" id="mvathow">${tr("说找不到新电脑？填它的地址")}</button><button class="btn plain" id="mvtofile">${tr("连不上？存成一个文件")}</button>${d.windows?`<div class="explain">${tr("电脑弹窗问要不要允许访问网络时，点「允许」。")}</div>`:""}`,el=>{
    const all=[...el.querySelectorAll("[data-mvp]")],picked=()=>{const y=all.filter(b=>b.getAttribute("aria-pressed")==="true").map(b=>b.dataset.mvp);kept={off:all.map(b=>b.dataset.mvp).filter(i=>!y.includes(i)),keys:$("#mvkeys",el).checked,loose:$("#mvloose",el).checked,at:$("#mvat",el).value.trim()};return y};
    all.forEach(b=>b.onclick=()=>b.setAttribute("aria-pressed",b.getAttribute("aria-pressed")!=="true"));
    $("#mvathow",el).onclick=()=>{$("#mvatbox",el).hidden=false;$("#mvat",el).focus()};
    const begin=async body=>{const projects=picked();if(!projects.length)return toast(tr("勾上要搬的项目。"));const page=at();
      try{await act({...body(),projects,keys:kept.keys,loose:kept.loose});follow(tr("搬到新电脑"),page,s=>drawOut(s,page))}catch(e){toast(e.message)}};
    $("#mvsend",el).onclick=()=>begin(()=>({do:"send",code:$("#mvcode",el).value,address:kept.at}));
    $("#mvtofile",el).onclick=async()=>{if(!picked().length)return toast(tr("勾上要搬的项目。"));place(d,folder=>begin(()=>({do:"file",folder})))}}]}
/* where the file goes; the choice comes back to the page below, which then shows how far it is */
function place(d,then){const pick=f=>{addEventListener("popstate",()=>then(f),{once:true});history.back()};
  sheet(tr("存在哪里"),`<div class="explain">${tr("选移动硬盘，或网盘在这台电脑上的文件夹。文件没有上锁，拿到的人都能打开，别放在别人看得到的地方。")}</div><div class="group">${d.places.map(p=>`<button class="row" data-mvpl="${esc(p)}"><div class="main"><div class="t">${esc(p.split(/[\\/]/).filter(Boolean).pop()||p)}</div><div class="s">${esc(p)}</div></div><span class="chev">›</span></button>`).join("")}</div>
    <div class="sec">${tr("别的文件夹")}</div><div class="group"><div class="row"><input class="field" id="mvfolder" placeholder="${tr("文件夹的位置")}" autocapitalize="off" autocorrect="off" spellcheck="false"></div></div><button class="btn plain" id="mvput">${tr("存在这里")}</button>`,el=>{
    el.querySelectorAll("[data-mvpl]").forEach(b=>b.onclick=()=>pick(b.dataset.mvpl));$("#mvput",el).onclick=()=>{const v=$("#mvfolder",el).value.trim();if(v)pick(v)}})}
function drawOut(s,page){
  const again=()=>api("/api/move").then(d=>sheet(tr("搬到新电脑"),...formOut(d,()=>page),{over:page}),e=>toast(e.message));
  if(s.phase==="failed")return failed(s,again);
  if(s.phase==="")return [`<div class="explain">${tr("已经停下，什么都没有动。")}</div><button class="btn" id="mvagain">${tr("再来一次")}</button>`,p=>$("#mvagain",p).onclick=again];
  if(s.phase==="looking")return [`<div class="group">${row(tr("正在找新电脑…"),tr("最多找 45 秒。新电脑的屏幕上要一直显示着配对码"))}</div><button class="btn plain" id="mvstop">${tr("停下")}</button>`,stopping];
  if(s.phase!=="done")return [going(s),stopping];
  const r=s.result,P=r.projects,some=P.some(p=>p.left.length||p.trees.length||p.cut.length);
  return [`<div class="group">${row(r.file?tr("存好了"):tr("都传过去了"),r.file?tr("带到新电脑，在「从旧电脑搬来」里点「用文件搬」"):tr("新电脑逐个核对过。到新电脑上点「接着做」"),`<span class="pill p-green">${tr("好了")}</span>`)}</div>
    ${some?`<div class="sec">${tr("没有搬过去的")}</div><div class="group">${P.map((p,i)=>stayed(p,i)+(p.trees.length||p.cut.length?row(esc(p.name),[p.cut.length&&tr("Git 设置里可能有密码的几行没搬：{x}",{x:few(p.cut)}),p.trees.length&&tr("放在别处的工作副本：{x}",{x:few(p.trees)})].filter(Boolean).join("<br>")):"")).join("")}</div>`:""}
    <div class="explain">${tr("这台电脑上什么都没有删。新电脑确认好用之前先留着，也别在两台电脑上同时做同一个项目。")}</div>${fileBox(r.file,tr("它没有上锁，谁拿到都能打开：别给别人，搬完就删"))}`,el=>{dropping(el);showStayed(el,P)}]}
