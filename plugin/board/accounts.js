/* 「AI 账号」: every AI he can use, in one place: the ones he signs in to, the monthly plans he pastes a key for, and the
   keys paid by use. Where he is with each comes from this computer (module ais-setup); green only after a real answer. */
import {$, api, ask, esc, S, said, toast, tr} from "./core.js";
import {SH, sheet} from "./sheets.js";
import {openPaid} from "./structure.js";
import {loadHome} from "./page.js";
const pillOf=a=>a.ready?["p-green",tr("能用")]:a.state==="ready"?["p-blue",tr("已登录")]:a.state==="login"?["p-orange",tr("要登录")]:a.id&&a.key_end?["p-orange",tr("要试一句")]:["p-gray",a.state==="install"?tr("没装"):tr("没填")];
const row=(a,i,kind)=>{const [c,w]=pillOf(a);return `<button class="row" data-acc="${kind}:${i}"><div class="main"><div class="t">${esc(a.title)}</div><div class="s">${esc(a.line)}${a.untried&&!a.ready?" · "+tr("还没用真账号试过"):""}</div></div><span class="pill ${c}">${w}</span><span class="chev">›</span></button>`};
/* onready(ai): called when an AI has just answered for the first time (the first-run guide goes on from there) */
export async function openAccounts(onready){
  const page=sheet(tr("AI 账号"),`<div class="empty">${tr("正在查每家 AI 能不能用…")}</div>`);const on=()=>SH.stack[SH.stack.length-1]?.el===page;
  const draw=async()=>{let d;try{[d]=await Promise.all([api("/api/accounts"),S.home?0:loadHome()])}catch(e){return toast(e.message)}if(!on())return;
    const L=d.logins.map(a=>({...a,title:a.name,line:{claude:tr("Claude 的订阅（Pro 或 Max）"),codex:tr("ChatGPT 的订阅"),antigravity:tr("谷歌账号"),copilot:tr("GitHub 账号，免费档也能用"),grok:tr("Grok 的订阅（SuperGrok）")}[a.id]||""})),P=d.plans.map(a=>({...a,title:said(a.name),line:said(a.price)}));
    sheet(tr("AI 账号"),accountsBody(L,P),el=>{
      el.querySelectorAll("[data-acc]").forEach(b=>b.onclick=()=>{const [k,i]=b.dataset.acc.split(":");/* it answered, or its key is gone: the guide goes on; otherwise the list is fresh when he comes back to it */
        const back=ai=>{if(ai&&onready)return onready(ai);if(on())return draw();addEventListener("popstate",draw,{once:true})};k==="login"?openLogin(L[i],back):openPlan(P[i],back)});
      $("#paidadd",el).onclick=()=>openPaid("",async()=>{history.back();addEventListener("popstate",()=>{history.back();addEventListener("popstate",draw,{once:true})},{once:true})})},{replace:true})};
  await draw()}
function accountsBody(L,P){const K=S.home?.paid||[],plans=abroad=>P.map((a,i)=>!!a.abroad===!!abroad?row(a,i,"plan"):"").join("");
  return `<div class="explain" style="margin-top:0">${tr("flow 自己不带 AI，用的是你的。有一家能用就够；有两家，可以一家开发、一家检查。")}</div>
  <div class="sec">${tr("用你的订阅登录")}</div><div class="group">${L.map((a,i)=>row(a,i,"login")).join("")}</div><div class="explain">${tr("Claude、ChatGPT 和谷歌不对中国大陆提供服务。在国内，用下面的国内套餐。")}</div>
  <div class="sec">${tr("国内的编程套餐：每月固定的钱，粘贴密钥")}</div><div class="group">${plans(0)}</div><div class="explain">${tr("Kimi 和百度千帆的套餐只许本人坐在电脑前用，flow 会在你离开时接着做，所以没有列。")}</div>
  <div class="sec">${tr("海外的编程套餐：每月固定的钱，粘贴密钥")}</div><div class="group">${plans(1)}</div>
  <div class="sec">${tr("API 密钥（按量付费）")}</div><div class="explain" style="margin-top:0">${tr("用多少付多少，没有固定月费。每一条都有你设的每天上限。")}</div>
  <div class="group">${K.map(e=>`<button class="row" data-cap="${esc(e.id)}"><div class="main"><div class="t">${esc(e.name)}${e.model?` · ${esc(e.model)}`:""}</div><div class="s">${tr("密钥 …{k}；今天用了 {u} 字，上限 {c}",{k:esc(e.key_end),u:e.used_today,c:e.daily_tokens||tr("没设")})}${e.turns?" · "+tr("大约够 {n} 句",{n:e.turns}):""}</div></div><span class="chev">›</span></button>`).join("")}<button class="row" id="paidadd"><div class="main"><div class="t" style="color:var(--blue)">${tr("加一个 API 密钥")}</div></div></button></div>`}
const step=(n,at,t)=>`<div class="row"><div class="main"><div class="t" style="${n>at?"color:var(--sub)":""}">${n+1}. ${t}</div></div><span class="pill ${n<at?"p-green":n===at?"p-blue":"p-gray"}">${n<at?tr("好了"):n===at?tr("现在做"):tr("等一下")}</span></div>`;
/* nobody has used this one with a real account yet: he is told, and that his word about it helps */
const untried=a=>a.untried&&!a.ready?`<div class="explain">${tr("这一家是照官方说明接的，还没有人用真账号试过。不成的话，在看板设置里点「反馈」告诉作者。")}</div>`:"";
const link=(u,t)=>`<a class="btn plain" style="text-align:center;text-decoration:none" href="${esc(u)}" target="_blank" rel="noopener">${t}</a>`;
/* one AI he signs in to: install → sign in → one real question, each shown when it is its turn; while he is away signing
   in, the page asks every few seconds and goes on by itself */
function openLogin(a,back){let line="",timer=0,busy="";
  const at=()=>a.ready?3:{install:0,login:1,ready:2}[a.state];
  const body=()=>`<div class="group">${step(0,at(),tr("在电脑上装它的程序"))}${step(1,at(),tr("用你的账号登录"))}${step(2,at(),tr("试一句，看它真的回答"))}</div>`+
    (busy?`<div class="empty">${busy}</div>`:a.ready?`<div class="explain">${tr("能用了。在项目设置里可以选它来开发或检查。")}</div><button class="btn plain" data-do="try">${tr("再试一句")}</button>`:
     a.state==="install"?`<div class="explain">${tr("从它的官网下载安装，约 1～3 分钟。")}</div><button class="btn" data-do="install">${tr("安装")}</button>`:
     a.state==="login"?`<div class="explain">${tr("点下面，电脑上会打开一个黑色窗口和浏览器里的登录页。用你的账号登录、点同意，再回到这里。密码只给官方页面，flow 看不到。")}</div>${line?`<div class="sec">${tr("在这台电脑的终端里运行这一行")}</div><div class="doc"><code style="user-select:all">${esc(line)}</code></div>`:`<button class="btn" data-do="login">${tr("登录")}</button>`}`:
     `<button class="btn" data-do="try">${tr("试一句")}</button>`)+
    (a.buy&&!a.ready?`<div class="explain">${tr("还没有它的订阅？先看价格：")}</div>${link(a.buy,tr("打开 {n} 的价格页",{n:esc(a.name)}))}`:"")+untried(a);
  const page=sheet(a.name,body(),el=>bind(el));const on=()=>SH.stack[SH.stack.length-1]?.el===page;
  const draw=()=>{if(on())sheet(a.name,body(),bind,{replace:true})};
  const go=async(d,w)=>{busy=w;draw();let r=null;try{r=await api("/api/account",{ai:a.id,do:d});a.state=r.state;line=r.line||"";if(d==="try"){a.ready=!r.said;if(!r.said)back(a.id)}if(r.said)toast(said(r.said))}catch(e){toast(e.message)}busy="";draw();return r};
  function bind(el){el.querySelectorAll("[data-do]").forEach(b=>b.onclick=async()=>{const d=b.dataset.do;
    const r=await go(d,d==="install"?tr("正在安装，约 1～3 分钟…"):d==="login"?tr("正在打开登录窗口…"):tr("正在问它一句话…"));
    if(d==="install"&&r&&!r.said&&a.state==="ready")await go("try",tr("正在问它一句话…"));
    if(d==="login"){clearTimeout(timer);wait()}})}
  async function wait(){if(!SH.stack.some(x=>x.el===page)||a.state!=="login")return;
    try{a.state=(await api("/api/account",{ai:a.id,do:"look"})).state}catch(e){/* the board is away for a moment */}
    if(a.state==="ready"){line="";return go("try",tr("登录好了，正在问它一句话…"))}
    timer=setTimeout(wait,4000)}}
function openPlan(a,back){
  sheet(a.title,`<div class="explain" style="margin-top:0">${esc(a.line)}${tr("。由 Claude Code 这个程序来跑，没装的话会自动装。")}</div>${untried(a)}
    <div class="explain">${tr("1. 还没买的先买：")}</div>${link(a.buy,tr("打开购买页"))}<div class="explain">2. ${esc(said(a.tip))}</div>${link(a.key,tr("打开密钥页"))}<div class="explain">${tr("3. 贴在这里：")}</div>
    <div class="group"><div class="row"><input class="field" id="pkey" type="password" autocomplete="off" placeholder="${a.key_end?tr("已经有一把 …{k}，留空就用它",{k:esc(a.key_end)}):tr("粘贴")}"></div></div><button class="btn" id="pgo">${tr("保存并试一句")}</button>
    <div class="explain">${tr("密钥只存在这台电脑上，只有你能读。套餐只能你本人用，别把密钥给别人。用完了会自己停，不会多扣钱。")}</div>${a.id?`<button class="btn danger" id="pdel">${tr("删掉这把密钥")}</button>`:""}`,el=>{
    const b=$("#pgo",el),was=b.textContent;
    b.onclick=async()=>{const key=$("#pkey",el).value.trim();if(!key&&!a.id)return toast(tr("先把密钥贴进来"));b.disabled=true;b.textContent=tr("正在问它一句话…");
      try{if(key)a.id="api:"+(await api("/api/apikey",{vendor:a.vendor,key})).entry.id;const r=await api("/api/account",{ai:a.id,do:"try"});
        if(r.said)toast(said(r.said));else{toast(tr("能用了"));addEventListener("popstate",()=>back(a.id),{once:true});return history.back()}}catch(e){toast(e.message)}b.disabled=false;b.textContent=was};
    const d=$("#pdel",el);if(d)d.onclick=async()=>{if(!await ask(tr("删掉这把密钥？"),tr("删除"),true))return;try{await api("/api/apikey",{delete:a.id.slice(4)});addEventListener("popstate",()=>back(),{once:true});history.back()}catch(e){toast(e.message)}}})}
