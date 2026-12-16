/* The way to an AI for someone who knows none of this: which one do you use? (the names come from the vendor table, module
   ais), then one step at a time until it has really answered. What both kinds of page here share (accounts.js: the AIs he
   signs in to) is also here. */
import {$, api, ask, esc, said, toast, tr} from "./core.js";
import {SH, sheet} from "./sheets.js";
export const pillOf=a=>a.ready?["p-green",tr("能用")]:a.state==="ready"?["p-blue",tr("已登录")]:a.state==="login"?["p-orange",tr("要登录")]:a.id&&a.key_end?["p-orange",tr("要试一句")]:["p-gray",a.state==="install"?tr("没装"):tr("没填")];
export const row=(a,i,kind)=>{const [c,w]=pillOf(a);return `<button class="row" data-acc="${kind}:${i}"><div class="main"><div class="t">${esc(a.title)}</div><div class="s">${esc(a.line)}${a.untried&&!a.ready?" · "+tr("还没用真账号试过"):""}</div></div><span class="pill ${c}">${w}</span><span class="chev">›</span></button>`};
export const step=(n,at,t)=>`<div class="row"><div class="main"><div class="t" style="${n>at?"color:var(--sub)":""}">${n+1}. ${t}</div></div><span class="pill ${n<at?"p-green":n===at?"p-blue":"p-gray"}">${n<at?tr("好了"):n===at?tr("现在做"):tr("等一下")}</span></div>`;
/* nobody has used this one with a real account yet: he is told, and that his word about it helps */
export const untried=a=>a.untried&&!a.ready?`<div class="explain">${tr("这一家是照官方说明接的，还没有人用真账号试过。不成的话，在看板设置里点「反馈」告诉作者。")}</div>`:"";
export const link=(u,t,main)=>`<a class="btn${main?"":" plain"}" style="text-align:center;text-decoration:none" href="${esc(u)}" target="_blank" rel="noopener">${t}</a>`;
/* a wait of more than a moment: something that turns, and the seconds, so nobody thinks it is stuck */
export const waiting=(text,from)=>`<span class="spin"></span>${text} <span data-since="${from}"></span>`;
setInterval(()=>document.querySelectorAll("[data-since]").forEach(e=>{const n=Math.round((Date.now()-e.dataset.since)/1000);if(n>1)e.textContent=tr("已经 {n} 秒",{n})}),1000);
export const whyLine=a=>a.why?`<div class="explain say" style="margin-top:0">${esc(a.why)}</div>`:"";
/* the first thing on the page: what already works, then the question. L: signed in to, P: with a key, each row's place in
   its list is how it is opened; the ones near him first */
export function askBody(L,P,d){const all=[...L.map((a,i)=>[a,i,"login"]),...P.map((a,i)=>[a,i,"key"])],name=([a,i,k])=>`<button class="row" data-acc="${k}:${i}:ask"><div class="main"><div class="t">${esc(said(a.ask.name))}</div></div><span class="chev">›</span></button>`;
  const works=all.filter(x=>x[0].ready),asks=all.filter(x=>x[0].ask).sort((x,y)=>(y[2]===d.near)-(x[2]===d.near)),pick=all.find(([a])=>(a.id===d.pick.id||a.vendor===d.pick.id));
  return (works.length?`<div class="sec">${tr("已经能用的")}</div><div class="group">${works.map(([a,i,k])=>row(a,i,k)).join("")}</div>`:"")+
    `<div class="sec">${tr("你平时用哪个 AI？")}</div><div class="explain" style="margin-top:0">${tr("flow 自己不带 AI，用的是你的。点一个，一步一步带你连上；有一个能用就够。")}</div><div class="group">${asks.map(name).join("")}</div>
    <div class="group" style="margin-top:12px"><button class="row" data-acc="${pick[2]}:${pick[1]}:pick"><div class="main"><div class="t" style="color:var(--blue)">${tr("都没用过，帮我选一个")}</div><div class="s">${esc(said(d.pick.why))}</div></div><span class="chev">›</span></button></div>`}
/* one AI he pastes a key for. The step he is at is kept in this browser: the vendor's site opens in another tab, and a
   phone may throw this page away meanwhile. */
export function openKey(a,back){
  const S0="flow3-connect:"+a.vendor,steps=[...(a.buy?[a.plan?{t:tr("在官网买套餐"),s:tr("点下面打开它的官网，用手机号注册或登录，选一档买下来。价格：{p}。买好了回到这里。",{p:a.line}),u:a.buy,b:tr("打开购买页")}
      :{t:tr("在官网登录，充一点钱"),s:tr("点下面打开它的官网，用手机号注册或登录，充一点钱就够试。它可能会要你实名认证。充好了回到这里。"),u:a.buy,b:tr("打开充值页")}]:[]),
    {t:tr("新建一把密钥，复制下来"),s:tr("密钥是一长串字，像一把钥匙：flow 拿着它，替你用这个 AI。在打开的页面上点「新建」或「创建」，名字随便起，然后马上复制：有的网站只给看一次。别发给别人。"),tip:a.tip?said(a.tip):"",u:a.key,b:tr("打开密钥页")},
    {t:tr("贴到这里，试一句"),paste:true}];
  let at=a.key_end?steps.length-1:Math.min(+localStorage.getItem(S0)||0,steps.length-1),bad="";
  const move=n=>{at=n;bad="";localStorage.setItem(S0,n);draw()};
  const paste=()=>`<div class="group" style="margin-top:12px"><div class="row"><input class="field" id="pkey" type="password" autocomplete="off" placeholder="${a.key_end?tr("已经有一把 …{k}，留空就用它",{k:esc(a.key_end)}):tr("把复制的那一长串字粘贴在这里")}"></div></div>${bad?`<div class="explain" id="kbad" style="color:var(--red);overflow-wrap:anywhere">${esc(bad)}</div>`:""}<button class="btn" id="pgo">${tr("试一句，看它真的回答")}</button>
    <div class="explain">${tr("密钥只存在这台电脑上，只有你能读。")} ${a.plan?tr("套餐只能你本人用。用完了会自己停，不会多扣钱。"):tr("试一句会用掉很少一点钱。flow 每天用到上限就停：没改过的话是 100 万个 token（大约是字数），在「看全部 AI 和密钥」里能改。")}</div>`;
  const body=()=>{const s=steps[at];return whyLine(a)+untried(a)+`<div class="group">${steps.map((x,i)=>step(i,at,x.t)).join("")}</div>`+
    (s.paste?paste():`<div class="explain say">${esc(s.s)}${s.tip?" "+esc(s.tip):""}</div>${link(s.u,s.b,true)}<button class="btn plain" id="knext">${tr("做好了，下一步")}</button>`)+
    (at?`<button class="btn plain" id="kback">${tr("回上一步")}</button>`:"")+(a.id?`<button class="btn danger" id="pdel">${tr("删掉这把密钥")}</button>`:"")};
  const page=sheet(a.title,body(),el=>bind(el));const draw=()=>{if(SH.stack[SH.stack.length-1]?.el===page)sheet(a.title,body(),bind,{replace:true})};
  function bind(el){const next=$("#knext",el),prev=$("#kback",el),go=$("#pgo",el),del=$("#pdel",el);
    if(next)next.onclick=()=>move(at+1);if(prev)prev.onclick=()=>move(at-1);
    if(go)go.onclick=async()=>{const key=$("#pkey",el).value.trim(),tell=t=>{bad=t;draw();const f=$("#pkey",page);if(f)f.value=key};
      if(!key&&!a.id)return tell(tr("先把密钥贴进来。"));
      if(/[^\x21-\x7e]/.test(key))return tell(tr("这不像一把密钥：密钥里没有空格和中文。回到它的网站，点密钥旁边的「复制」再贴。"));
      el.querySelectorAll("button:not([data-close]):not([data-back])").forEach(b=>b.disabled=true);$("#kbad",el)?.remove();go.innerHTML=waiting(tr("正在试。第一次要先装一个程序，可能要几分钟"),Date.now());
      try{const r=await api("/api/account",key?{do:"key",vendor:a.vendor,key}:{ai:a.id,do:"try"});
        if(key&&r.ai&&!a.id)a.id=r.ai;
        if(r.said)return tell(said(r.said));
        localStorage.removeItem(S0);toast(tr("能用了"));addEventListener("popstate",()=>back(a.id),{once:true});history.back()}catch(e){tell(e.message)}};
    if(del)del.onclick=async()=>{if(!await ask(tr("删掉这把密钥？"),tr("删除"),true))return;try{await api("/api/apikey",{delete:a.id.slice(4)});addEventListener("popstate",()=>back(),{once:true});history.back()}catch(e){toast(e.message)}}}}
