/* 「AI 账号」: every AI he can use, in one place: first whether he ever made a program; one who did not
   is asked which one he knows and led (connect.js); one who did gets the whole list: the ones he signs in to, the monthly plans he pastes a key for, and the keys paid by use. Where he is with each comes from this computer (module ais-setup); green only after a real answer. */
import {$, api, esc, S} from "./core.js";
import {said, tr} from "./words.js";
import {ask, step, toast} from "./bits.js";
import {loadHome} from "./data.js";
import {isTop, SH, sheet} from "./sheet.js";
import {askBody, bindGuide, guideAsk, link, lost, openKey, row, setGuide, untried, waiting, whyLine} from "./connect.js";
import {openPaid} from "./paid.js";

/* onready(ai): called when an AI has just answered for the first time (the first-run guide goes on from there) */
export async function openAccounts(onready){
  const page=sheet(tr("AI 账号"),`<div class="empty">${tr("正在查每家 AI 能不能用…")}</div>`);const on=()=>isTop(page);
  /* something in the list changed on a page above it: read again as soon as he is back on it */
  let due=false;const fresh=()=>{if(on())return draw();if(!due&&SH.stack.some(x=>x.el===page)){due=true;addEventListener("popstate",()=>{due=false;fresh()},{once:true})}};
  const draw=async()=>{let d;try{[d]=await Promise.all([api("/api/accounts"),S.home?0:loadHome()])}catch(e){return toast(e.message)}if(!on())return;
    const L=d.logins.map(a=>({...a,title:a.name,line:tr(a.account)})),P=d.keyed.map(a=>({...a,title:said(a.name),line:said(a.price)}));
    const show=()=>{if(!d.guide)return sheet(tr("AI 账号"),guideAsk()+past(d),el=>{bindPast(el,d);bindGuide(el,g=>{d.guide=g;show()})},{over:page});
     const all=d.guide==="all";sheet(tr("AI 账号"),(all?allBody(L,P,d):askBody(L,P,d)+past(d))+`<button class="btn plain" id="accall">${all?tr("换成一步一步带我"):tr("看全部 AI 和密钥")}</button>`,el=>{
      /* it answered, or its key is gone: the guide goes on; otherwise the list is fresh when he comes back to it */
      const back=ai=>{if(ai&&onready)return onready(ai);fresh()};
      el.querySelectorAll("[data-acc]").forEach(b=>b.onclick=()=>{const [k,i,why]=b.dataset.acc.split(":"),a=(k==="login"?L:P)[i];
        (k==="login"?openLogin:openKey)({...a,whole:all,title:why==="ask"?said(a.ask.name):a.title,why:why==="pick"?said(d.pick.why):why?said(a.ask.why):""},back)});
      $("#accall",el).onclick=async()=>{try{d.guide=await setGuide(all?"steps":"all");if(on()){show();page.querySelector(".scroll").scrollTop=0}}catch(e){toast(e.message)}};
      bindPast(el,d);
      const add=$("#paidadd",el);if(add)add.onclick=()=>openPaid("",draw)},{over:page})};
    show()};
  await draw()}
/* his switch: Claude past its quota line (scripts/quota.py), off until he taps it */
const past=d=>`<div class="sec">${tr("额度用完以后")}</div><div class="group"><label class="row"><div class="main"><div class="t">${tr("Claude 用完订阅后接着用（会花钱）")}</div><div class="s" style="-webkit-line-clamp:none">${tr("关着：用到 95%，flow 就不再开始新的一轮。打开：用过 100% 以后，要是你的 Claude 账号开了超额付费，就会扣钱")}</div></div><input type="checkbox" class="sw" id="claudepast"${d.claude_past?" checked":""}></label></div><div class="explain">${tr("Codex 用到 90% 停下，没有开关。Gemini、Copilot、Grok 的订阅 flow 拦不住：不想多花钱，就别在它们的账号里打开超额付费。")}</div>`;
function bindPast(el,d){const b=$("#claudepast",el);b.onchange=async()=>{b.disabled=true;try{d.claude_past=(await api("/api/claude-past",{on:b.checked})).on}catch(e){toast(e.message)}b.checked=d.claude_past;b.disabled=false}}
/* K: the keys paid by use, each with its limit; one pasted on a plan's card is in P, limit and all */
/* what he has first, then the switch about money, then every other AI, folded: with one that works he need not read them */
function allBody(L,P,d){const K=(S.home?.paid||[]).filter(e=>!P.some(a=>a.plan&&a.id==="api:"+e.id)),has=a=>a.answered||a.state==="in"||a.key_end||lost(a),mine=[...L.map((a,i)=>[a,i,"login"]),...P.map((a,i)=>[a,i,"key"])].filter(([a,,k])=>has(a)&&(k==="login"||a.plan));
  const rest=(A,kind,f=()=>true)=>A.map((a,i)=>f(a)&&!mine.some(([m])=>m===a)?row(a,i,kind):"").join(""),part=(t,rows,more="",lead="")=>rows||lead?`<div class="sec">${t}</div>${lead}${rows?`<div class="group">${rows}</div>`:""}${more}`:"";
  const using=mine.map(([a,i,k])=>row(a,i,k)).join("")+K.map(e=>`<button class="row" data-cap="${esc(e.id)}"><div class="main"><div class="t">${esc(e.name)}${e.model?` · ${esc(e.model)}`:""}</div><div class="s">${tr("密钥 …{k}；今天用了 {u} 字，上限 {c}",{k:esc(e.key_end),u:e.used_today,c:e.daily_tokens||tr("没设")})}${e.turns?" · "+tr("大约够 {n} 句",{n:e.turns}):""}</div></div><span class="pill p-blue">${tr("改上限")}</span><span class="chev">›</span></button>`).join("");
  const add=part(tr("用你的订阅登录"),rest(L,"login"),`<div class="explain">${tr("{names} 不对中国大陆提供服务。在国内，用下面的国内套餐。",{names:L.filter(a=>!a.in_china).map(a=>a.name).join(tr("、"))})}</div>`)+
    part(tr("国内的编程套餐：每月固定的钱，粘贴密钥"),rest(P,"key",a=>a.plan&&!a.abroad),`<div class="explain">${said(d.left_out)}</div>`)+
    part(tr("海外的编程套餐：每月固定的钱，粘贴密钥"),rest(P,"key",a=>a.plan&&a.abroad))+
    part(tr("API 密钥（按量付费）"),`<button class="row" id="paidadd"><div class="main"><div class="t" style="color:var(--blue)">${tr("加一个 API 密钥")}</div></div></button>`,"",`<div class="explain" style="margin-top:0">${tr("用多少付多少，没有固定月费。每一条都有你设的每天上限。")}</div>`);
  return (using?`<div class="sec">${tr("你在用的")}</div><div class="group">${using}</div>`:"")+`<div class="explain"${using?"":' style="margin-top:0"'}>${tr("flow 自己不带 AI，用的是你的。有一家能用就够；有两家，可以一家开发、一家检查。")}</div>`+past(d)+
    `<details class="more"${using?"":" open"}><summary><div class="group" style="margin-top:22px"><div class="row"><div class="main"><div class="t" style="color:var(--blue)">${tr("加一个 AI")}</div></div><span class="chev">›</span></div></div></summary>${add}</details>`}
/* one AI he signs in to, and out of: install → sign in → one real question, each shown when it is its turn; while he is away signing
   in, the page asks every few seconds and goes on by itself */
function openLogin(a,back){let line="",left="",timer=0,busy="",began=0;
  const at=()=>a.answered?3:{install:0,login:1,in:2}[a.state];
  const body=()=>whyLine(a)+`<div class="group">${step(0,at(),tr("在电脑上装它的程序"))}${step(1,at(),tr("用你的账号登录"))}${step(2,at(),tr("试一句，看它真的回答"))}</div>`+
    (busy?`<div class="empty">${waiting(busy,began)}</div>`:a.answered?`<div class="explain">${tr("能用了。在项目设置里可以选它来开发或检查。")}</div><button class="btn plain" data-do="try">${tr("再试一句")}</button>`:
     a.state==="install"?`<div class="explain">${tr("从它的官网下载安装，约 1～3 分钟。")}</div><button class="btn" data-do="install">${tr("安装")}</button>`:
     a.state==="login"?`<div class="explain">${tr("点下面，电脑上会打开一个黑色窗口和浏览器里的登录页。用你的账号登录、点同意，再回到这里。密码只给官方页面，flow 看不到。")}</div>${line?`<div class="sec">${tr("在这台电脑的终端里运行这一行")}</div><div class="doc"><code style="user-select:all">${esc(line)}</code></div>`:`<button class="btn" data-do="login">${tr("登录")}</button>`}`:
     `<button class="btn" data-do="try">${tr("试一句")}</button>`)+
    (a.buy&&!a.answered?`<div class="explain">${tr("还没有它的订阅？先看价格：")}</div>${link(a.buy,tr("打开 {n} 的价格页",{n:esc(a.name)}))}`:"")+untried(a)+
    ((a.state==="in"||a.answered&&a.state!=="install")&&!busy?`<button class="btn danger" id="accout">${tr("退出登录")}</button><div class="explain">${tr("只退出这台电脑上的 {n}。你在浏览器里登录的网页版，要在它的网站上另外退出；终端里开着的对话，请自己关掉。",{n:esc(a.name)})}</div>${left?`<div class="explain" id="accleft" style="color:var(--red)">${esc(left)}</div>`:""}`:"");
  const page=sheet(a.name,body(),el=>bind(el));
  const draw=()=>sheet(a.name,body(),bind,{over:page});
  const go=async(d,w,more)=>{busy=w;began=Date.now();draw();let r=null;try{r=await api("/api/account",{ai:a.id,do:d,...more});a.state=r.state;line=r.line||"";if(d==="try"){a.answered=!r.said;if(!r.said)back(a.id)}if(r.said)toast(said(r.said))}catch(e){toast(e.message)}busy="";draw();return r};
  /* out: his yes, and once more when something still works on this login: it is stopped first */
  async function out(){left="";if(!await ask(tr("在这台电脑上退出 {n}？项目和聊天记录都留着；重新登录以前，它不能接着做。",{n:a.name}),tr("退出登录"),true))return;
    let r=await go("logout",tr("正在退出…"));
    if(r?.busy){const who=b=>[...b.projects,...(b.others?[tr("你自己开的 {n} 个对话",{n:b.others})]:[]),...(b.unread?[tr("可能还有别的对话（现在读不到它的对话列表）")]:[])].join(tr("、"));
      if(!await ask(tr("{n} 还在用这个账号：{w}。先停掉它们，再退出？",{n:a.name,w:who(r.busy)}),tr("停掉并退出"),true))return;
      r=await go("logout",tr("正在退出…"),{take:true});if(r?.busy){left=tr("还没退出：{w}没停下来。在终端里开着的，关掉那个窗口，再点一次「退出登录」。",{w:who(r.busy)});return draw()}}
    if(r&&!r.said&&a.state!=="in"){a.answered=false;draw();toast(tr("已退出"));back()}}
  function bind(el){const o=$("#accout",el);if(o)o.onclick=out;el.querySelectorAll("[data-do]").forEach(b=>b.onclick=async()=>{const d=b.dataset.do;
    const r=await go(d,d==="install"?tr("正在安装，约 1～3 分钟…"):d==="login"?tr("正在打开登录窗口…"):tr("正在问它一句话…"));
    if(d==="install"&&r&&!r.said&&a.state==="in")await go("try",tr("正在问它一句话…"));
    if(d==="login"){clearTimeout(timer);wait()}})}
  async function wait(){if(!SH.stack.some(x=>x.el===page)||a.state!=="login")return;
    try{a.state=(await api("/api/account",{ai:a.id,do:"look"})).state}catch(e){/* the board is away for a moment */}
    if(a.state==="in"){line="";return go("try",tr("登录好了，正在问它一句话…"))}
    timer=setTimeout(wait,4000)}}
