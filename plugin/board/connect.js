/* The way to an AI for someone who knows none of this: which one do you use? (the names come from the vendor table, module
   ais), then one step at a time until it has really answered. What both kinds of page here share (accounts.js: the AIs he
   signs in to) is also here. */
import {$, api, esc, S} from "./core.js";
import {said, tr} from "./words.js";
import {ask, step, toast} from "./bits.js";
import {bindMonthly, dropKey, monthly, openCap, sayMonthly} from "./paid.js";
import {capRule} from "./quota.js";
import {backTo, SH, sheet} from "./sheet.js";

/* signed out, and he counts on it: it worked here, or a project uses it. The one test, for the line in the settings and for its own page */
export const lost=a=>a.out&&(a.worked||(S.home?.projects||[]).some(p=>!p.gone&&Object.values(p.roles||{}).includes(a.id)));
const pillOf=a=>a.answered?["p-green",tr("能用")]:a.state==="in"?["p-blue",tr("已登录")]:a.state==="login"?["p-orange",tr("要登录")]:a.id&&a.key_end?["p-orange",tr("要试一句")]:["p-gray",a.state==="install"?tr("没装"):tr("没填")];
export const row=(a,i,kind)=>{const [c,w]=pillOf(a);return `<button class="row" data-acc="${kind}:${i}"><div class="main"><div class="t">${esc(a.title)}</div><div class="s">${esc(a.line)}${a.id&&a.unsure&&!a.monthly?" · "+tr("每天上限 {c} 字",{c:Number(a.daily_tokens||0).toLocaleString()}):""}${a.untried&&!a.answered?" · "+tr("还没用真账号试过"):""}</div></div><span class="pill ${c}">${w}</span><span class="chev">›</span></button>`};
/* nobody has used this one with a real account yet: he is told, and that his word about it helps */
export const untried=a=>a.untried&&!a.answered?`<div class="explain">${tr("这一家是照官方说明接的，还没有人用真账号试过。不成的话，在看板设置里点「告诉作者哪里不对」说一声。")}</div>`:"";
export const link=(u,t,main)=>`<a class="btn${main?"":" plain"}" style="text-align:center;text-decoration:none" href="${esc(u)}" target="_blank" rel="noopener">${t}</a>`;
/* a wait of more than a moment: something that turns, and the seconds, so nobody thinks it is stuck */
export const waiting=(text,from)=>`<span class="spin"></span>${text} <span data-since="${from}"></span>`;
setInterval(()=>document.querySelectorAll("[data-since]").forEach(e=>{const n=Math.round((Date.now()-e.dataset.since)/1000);if(n>1)e.textContent=tr("已经 {n} 秒",{n})}),1000);
export const whyLine=a=>a.why?`<div class="explain say" style="margin-top:0">${esc(a.why)}</div>`:"";
/* the one question before everything: did he ever make a program? Not "do you know AI": whoever chats with one every day
   would say yes, and still not know what a key is. setGuide: his answer, kept on this computer;
   at: the home page is drawn again and again, so its buttons go through the page's one click handler (events.js) */
export const guideAsk=(at="guide")=>`<div class="explain say">${tr("先问一句：你写过程序，或者用 AI 写过程序吗？")}</div><button class="btn" data-${at}="steps">${tr("没写过，一步一步带我")}</button><button class="btn plain" data-${at}="all">${tr("写过，我自己来")}</button><div class="explain">${tr("拿不准就选第一个。以后随时能换。")}</div>`;
export const setGuide=async g=>{const r=await api("/api/account",{do:"guide",guide:g});if(S.home)S.home.guide=r.guide;return r.guide};
export const bindGuide=(el,then)=>el.querySelectorAll("[data-guide]").forEach(b=>b.onclick=async()=>{try{then(await setGuide(b.dataset.guide))}catch(e){toast(e.message)}});
/* the detailed way: what already works, then the question. L: signed in to, P: with a key, each row's place in
   its list is how it is opened; the ones near him first */
export function askBody(L,P,d){const all=[...L.map((a,i)=>[a,i,"login"]),...P.map((a,i)=>[a,i,"key"])],name=([a,i,k])=>`<button class="row" data-acc="${k}:${i}:ask"><div class="main"><div class="t">${esc(said(a.ask.name))}</div></div><span class="chev">›</span></button>`;
  const works=all.filter(x=>x[0].answered),asks=all.filter(x=>x[0].ask).sort((x,y)=>(y[2]===d.near)-(x[2]===d.near)),pick=all.find(([a])=>(a.id===d.pick.id||a.vendor===d.pick.id));
  return (works.length?`<div class="sec">${tr("已经能用的")}</div><div class="group">${works.map(([a,i,k])=>row(a,i,k)).join("")}</div>`:"")+
    `<div class="sec">${tr("你平时用哪个 AI？")}</div><div class="explain" style="margin-top:0">${tr("flow 自己不带 AI，用的是你的。点一个，一步一步带你连上；有一个能用就够。")}</div><div class="group">${asks.map(name).join("")}</div>
    <div class="group" style="margin-top:12px"><button class="row" data-acc="${pick[2]}:${pick[1]}:pick"><div class="main"><div class="t" style="color:var(--blue)">${tr("都没用过，帮我选一个")}</div><div class="s">${esc(said(d.pick.why))}</div></div><span class="chev">›</span></button></div>`}
/* one AI he pastes a key for: one step at a time, or (a.whole, he has done this before) all on one page. The step he is at is kept in this browser: the vendor's site opens in another tab, and a
   phone may throw this page away meanwhile. */
export function openKey(a,back){
  const S0="flow3-connect:"+a.vendor,steps=[...(a.buy?[a.plan?{t:tr("在官网买套餐"),s:tr("点下面打开它的官网，用手机号注册或登录，选一档买下来。价格：{p}。买好了回到这里。",{p:a.line}),u:a.buy,b:tr("打开购买页")}
      :{t:tr("在官网登录，充一点钱"),s:tr("点下面打开它的官网，用手机号注册或登录，充一点钱就够试。它可能会要你实名认证。充好了回到这里。"),u:a.buy,b:tr("打开充值页")}]:[]),
    {t:tr("新建一把密钥，复制下来"),s:tr("密钥是一长串字，像一把钥匙：flow 拿着它，替你用这个 AI。在打开的页面上点「新建」或「创建」，名字随便起，然后马上复制：有的网站只给看一次。别发给别人。"),tip:a.tip?said(a.tip):"",u:a.key,b:tr("打开密钥页")},
    {t:tr("贴到这里，试一句"),paste:true}];
  let at=a.key_end||a.whole?steps.length-1:Math.min(+localStorage.getItem(S0)||0,steps.length-1),bad="";
  const move=n=>{at=n;bad="";localStorage.setItem(S0,n);draw()};
  const paste=()=>`<div class="group" style="margin-top:12px"><div class="row"><input class="field" id="pkey" type="password" autocomplete="off" placeholder="${a.key_end?tr("已经有一把 …{k}，留空就用它",{k:esc(a.key_end)}):a.whole?tr("粘贴"):tr("把复制的那一长串字粘贴在这里")}"></div></div>${bad?`<div class="explain" id="kbad" style="color:var(--red);overflow-wrap:anywhere">${esc(bad)}</div>`:""}<button class="btn" id="pgo">${tr("试一句，看它真的回答")}</button>
    <div class="explain">${tr("密钥只存在这台电脑上，只有你能读。")} ${a.plan?a.unsure&&!a.id?tr("套餐只能你本人用，用完了会自己停。用多少付多少的密钥贴在这里也能用，会按量扣钱，flow 分不出来：所以新贴的先设每天 {n} 字的上限，你说了是包月的再去掉。",{n:S.home?.new_cap?.toLocaleString()}):a.unsure?tr("套餐只能你本人用。"):tr("套餐只能你本人用。用完了会自己停，不会多扣钱。"):tr("试一句会用掉很少一点钱。每天的上限没改过的话是 {n} 个 token（大约是字数），在「看全部 AI 和密钥」里能改。",{n:S.home?.new_cap?.toLocaleString()})+" "+capRule()}</div>`;
  const whole=()=>`<div class="explain" style="margin-top:0">${esc(a.line)}${tr("。由 Claude Code 这个程序来跑，没装的话会自动装。")}</div>${untried(a)}
    <div class="explain">${tr("1. 还没买的先买：")}</div>${link(a.buy,tr("打开购买页"))}<div class="explain">2. ${esc(said(a.tip))}</div>${link(a.key,tr("打开密钥页"))}<div class="explain">${tr("3. 贴在这里：")}</div>${paste()}`;
  const body=()=>{const s=steps[at],del=a.id?monthly(a)+(a.unsure&&!a.monthly?`<button class="btn plain" id="pcapgo">${tr("改上限")}</button>`:"")+`<button class="btn danger" id="pdel">${tr("删掉这把密钥")}</button>`:"";return a.whole?whole()+del:whyLine(a)+untried(a)+`<div class="group">${steps.map((x,i)=>step(i,at,x.t)).join("")}</div>`+
    (s.paste?paste():`<div class="explain say">${esc(s.s)}${s.tip?" "+esc(s.tip):""}</div>${link(s.u,s.b,true)}<button class="btn plain" id="knext">${tr("做好了，下一步")}</button>`)+
    (at?`<button class="btn plain" id="kback">${tr("回上一步")}</button>`:"")+del};
  const page=sheet(a.title,body(),el=>bind(el));const draw=()=>sheet(a.title,body(),bind,{over:page}),leave=ai=>backTo(SH.stack.findIndex(x=>x.el===page),()=>back(ai));
  function bind(el){const next=$("#knext",el),prev=$("#kback",el),go=$("#pgo",el),del=$("#pdel",el),cap=$("#pcapgo",el);
    bindMonthly(el,a.id?.slice(4),e=>{a.monthly=e.monthly;a.daily_tokens=e.daily_tokens;draw();back()});if(cap)cap.onclick=()=>openCap(a.id.slice(4));
    if(next)next.onclick=()=>move(at+1);if(prev)prev.onclick=()=>move(at-1);
    if(go)go.onclick=async()=>{const key=$("#pkey",el).value.trim(),tell=t=>{bad=t;draw();const f=$("#pkey",page);if(f)f.value=key};
      if(!key&&!a.id)return tell(tr("先把密钥贴进来。"));
      if(/[^\x21-\x7e]/.test(key))return tell(tr("这不像一把密钥：密钥里没有空格和中文。回到它的网站，点密钥旁边的「复制」再贴。"));
      el.querySelectorAll("button:not([data-close]):not([data-back])").forEach(b=>b.disabled=true);$("#kbad",el)?.remove();go.innerHTML=waiting(tr("正在试。第一次要先装一个程序，可能要几分钟"),Date.now());
      try{const r=await api("/api/account",key?{do:"key",vendor:a.vendor,key}:{ai:a.id,do:"try"});
        if(key&&r.ai&&!a.id)a.id=r.ai;
        if(r.said){back();return tell(said(r.said))}
        localStorage.removeItem(S0);
        if(key&&a.unsure&&await ask(tr("能用了。这把密钥是包月套餐的，还是用多少付多少的？flow 分不出来，所以先设了每天 {n} 字的上限。",{n:Number(a.daily_tokens||S.home?.new_cap||0).toLocaleString()}),tr("是包月的"),false,tr("先留着上限")))await sayMonthly(a.id.slice(4),true);
        toast(tr("能用了"));leave(a.id)}catch(e){back();tell(e.message)}};
    if(del)del.onclick=async()=>{if(await dropKey(a.id.slice(4)))leave()}}}
