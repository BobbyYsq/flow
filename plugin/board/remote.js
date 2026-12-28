/* 「在手机上用」: from this computer to his phone in a few steps, each shown only when it is his turn (the computer says
   which: /api/remote, module remote). While the page is open it asks again every few seconds, so it moves on by itself
   when he has signed in, agreed, or added the phone. Before all that, which phone he has: each kind gets the app its own
   way, and one that cannot get it (an iPhone with a Chinese App Store) hears so before anything is installed. */
import {$, api, esc, lib, S} from "./core.js";
import {said, tr} from "./words.js";
import {ask, copyFailed, copyText, fold, step, toast} from "./bits.js";
import {render} from "./data.js";
import {isTop, SH, sheet, whenRead} from "./sheet.js";

/* on this computer itself, the home page says a phone can be used too, until one is or he says later. Asked once per
   page (Tailscale's answer takes a moment), then kept current by the sheet below. */
const LATER="flow3-phone-later",KIND="flow3-phone",HERE=["127.0.0.1","localhost"].includes(location.hostname);
let AT="",asked=false;
const now=step=>{if(step!==AT){AT=step;render()}};
/* "" : nothing to say here (he is on the phone, or it has a web address of its own, or not known yet), "off", "on" */
export function phoneState(){if(!HERE)return "";if(!asked){asked=true;api("/api/remote").then(s=>now(s.step),()=>{asked=false})}
  return !AT||AT==="public"?"":AT==="ready"?"on":"off"}
/* the same, asked now (the line in the settings); on a phone it is on: he is using it there */
export async function phoneNow(){if(!HERE)return matchMedia("(pointer: coarse)").matches?"on":"";now((await api("/api/remote")).step);return phoneState()}
export const phoneCard=()=>phoneState()!=="off"||localStorage.getItem(LATER)||S.home.learn?.tips?.phone?"":`<div class="needs" style="margin-top:12px"><b>${tr("手机上也能用 flow")}</b><div class="s">${tr("出门在外，用手机就能看 AI 做到哪、跟它说话。电脑开着就行。")}</div>
  <div style="display:flex;flex-wrap:wrap;gap:8px;margin-top:10px"><button class="btn" data-act="remote" style="margin:0;width:auto;flex:1;white-space:nowrap">${tr("连上手机")}</button><button class="btn plain" data-act="phlater" style="margin:0;width:auto;flex:1;white-space:nowrap">${tr("以后再说")}</button></div></div>`;
export function phoneLater(){localStorage.setItem(LATER,"1");render();toast(tr("好。想用时：看板设置 → 在手机上用"))}
const PHONE="https://tailscale.com/download";  /* Tailscale's own page: an iPhone is sent to the App Store, Android to Google Play */
const APK="https://pkgs.tailscale.com/stable/tailscale-android-universal-latest.apk";  /* the same app from Tailscale itself, for phones without Google Play */
async function code(text){const {default:qr}=await import(lib("qrcode.js"));const q=qr(0,"M");q.addData(text);q.make();
  return `<div class="qr" role="img" aria-label="${tr("二维码")}">${q.createSvgTag({cellSize:4,margin:16,scalable:true})}</div>`}
const copyBox=t=>`<div class="group"><div class="row"><div class="main"><div class="s" style="overflow-wrap:anywhere;user-select:text;font-family:ui-monospace,monospace">${esc(t)}</div></div></div></div><button class="btn plain" data-cp="${esc(t)}">${tr("复制")}</button>`;
async function publicBody(s){const r=await api("/api/remote",{do:"address"});
  return `<div class="explain" style="margin-top:0">${tr("看板装在服务器上，用这个网址在哪里都能打开，先输密码。")}</div>${copyBox(r.url)}${await code(r.url)}
  <div class="explain">${tr("打开后，iPhone 点「分享」→「添加到主屏幕」，安卓点浏览器菜单 →「添加到主屏幕」，以后像 App 一样打开。")}</div>
  <div class="sec">${tr("登录着的设备")}</div><div class="explain" style="margin-top:0">${tr("现在有 {n} 台。手机丢了，或怀疑别人进来过，就点下面：全部退出，都要重新输密码。忘了密码，在服务器上运行 {cmd}，会给一个新的。",{n:s.devices,cmd:`<code>python3 ~/.flow3/plugin/install.py public ${esc(new URL(r.url).host)}</code>`})}</div>
  <button class="btn danger" id="rout">${tr("让所有设备退出")}</button>`}
/* which phone: the question, and what only that kind needs to hear */
const kindAsk=()=>`<div class="explain say" style="margin-top:0">${tr("你的手机是哪一种？")}</div><button class="btn plain" data-kind="iphone">iPhone</button><button class="btn plain" data-kind="android">${tr("安卓手机")}</button>`;
const warn=k=>k==="android"?`<div class="explain say">${tr("先看一眼：华为手机如果是 HarmonyOS 5 或更新的系统，装不了安卓的安装包，现在还连不上，先只在电脑上用 flow。别的安卓手机都可以往下做。")}</div>`:`<div class="explain say">${tr("先看一眼：你的 App Store 如果是中国区的，里面没有 Tailscale，要用其他地区的 Apple 账号下载。没有的话，先只在电脑上用 flow。手机要 iOS 16 或更新。")}</div>`;
const account=k=>k==="iphone"?tr("iPhone 用苹果账号最省事。"):tr("安卓用谷歌账号最省事；在国内用微软账号，没有的话先去微软官网免费建一个。");
const pin=k=>k==="iphone"?tr("打开后，点「分享」→「添加到主屏幕」，以后像 App 一样打开。"):tr("打开后，点浏览器菜单 →「添加到主屏幕」，以后像 App 一样打开。");
async function appCode(k){const then=tr("装好后打开它，点「允许」添加 VPN，再用和电脑一样的账号登录。");
  const shop=`${await code(PHONE)}<div class="explain">${tr("用手机相机扫，会打开应用商店。")} `,file=`${await code(APK)}<div class="explain">${tr("用手机自带的相机扫，别用微信扫。会从 Tailscale 官网下载安装包（100 MB 出头），手机问要不要安装时点允许。")} `;
  if(k==="iphone")return shop+then+"</div>";
  const cn=S.home?.settings?.language==="中文";  /* in China a phone has no Google Play: the file itself comes first */  /* not shown to him: what the server calls it */
  return cn?file+then+"</div>"+fold(tr("手机上有谷歌商店"),shop+"</div>"):shop+then+"</div>"+fold(tr("安卓手机没有谷歌商店"),file+"</div>")}
const phone=async(s,k)=>fold(tr("第一个码：手机装 Tailscale"),await appCode(k)+(s.step==="ready"?warn(k):""),s.step==="phone"?" open":"")+`
    <div class="sec">${tr("第二个码：打开看板")}</div>`+
    (s.step==="phone"?`<div class="explain" style="margin-top:0">${tr("手机登录 Tailscale 以后，这里自己出现。")}</div><div class="empty">${tr("正在等你的手机…")}</div>`
     :`<div id="rqr"><button class="btn" id="rshow">${tr("显示二维码")}</button></div><div class="explain">${tr("这个码里有你看板的口令：别拍照发给别人。")} ${pin(k)}</div>`);
/* every step scripts/remote.py status() names: which of the four lines it is on, and what is shown under them ("public" has its
   own page). A step is one row here */
const STEPS={
  install:{line:0,show:s=>s.command?"":`<div class="explain">${tr("点下面的按钮，flow 从 Tailscale 官网下载、核对、安装。电脑会问一次你的开机密码；弹出要「允许」的窗口，都点允许。")}</div><button class="btn" id="rgo" data-do="install">${tr("安装 Tailscale")}</button>`},
  stopped:{line:1,show:s=>s.command?"":`<div class="explain">${tr("Tailscale 装好了，但现在关着。")}</div><button class="btn" id="rgo" data-do="login">${tr("打开 Tailscale")}</button>`},
  silent:{line:1,show:s=>`<div class="explain">${tr("Tailscale 装好了，但没有回应：可能还没打开。")}</div>`+(s.command?"":`<button class="btn" id="rgo" data-do="wake">${tr("打开 Tailscale")}</button>`)},
  login:{line:1,show:(s,k)=>`<div class="explain">${tr("会打开 Tailscale 的登录页。用谷歌、微软、苹果或 GitHub 账号登录，不能用手机号或邮箱注册。")} ${account(k)} ${tr("记住用了哪个：手机上要用同一个。")}</div>`+
    (s.link?`<a class="btn" style="text-align:center;text-decoration:none" href="${esc(s.link)}" target="_blank" rel="noopener">${tr("打开登录页")}</a>`:s.command?"":`<button class="btn" id="rgo" data-do="login">${tr("登录 Tailscale")}</button>`)},
  refused:{line:2,show:s=>`<div class="explain">${esc(said(s.said))}</div>`},
  https:{line:2,show:s=>`<div class="explain">${tr("https 让手机和电脑之间的内容都加密，手机上也才能保存文件。在打开的页面上点一次同意就行，以后不用再点。")}</div>`+
    (s.link?`<a class="btn" style="text-align:center;text-decoration:none" href="${esc(s.link)}" target="_blank" rel="noopener">${tr("打开同意页")}</a>`:`<button class="btn" id="rgo" data-do="https">${tr("同意开 https")}</button>`)},
  phone:{line:3,show:phone},ready:{line:4,show:phone}};
async function body(s){if(s.step==="public")return publicBody(s);const k=localStorage.getItem(KIND);if(!k)return kindAsk();const at=STEPS[s.step]?.line;
  if(at==null)return `<div class="explain" style="margin-top:0">${tr("看板刚更新过，这一页还是旧的：刷新一下再看。")}</div>`;
  let h=`<div class="explain" style="margin-top:0">${tr("手机在哪里都能打开这台电脑上的看板。中间用的是 Tailscale：一个只连你自己几台设备的私人网络，外人进不来。")}</div>${at<4?warn(k):""}
  <div class="group">${step(0,at,tr("在这台电脑上装 Tailscale"))}${step(1,at,tr("登录 Tailscale"))}${step(2,at,tr("同意开 https"))}${step(3,at,tr("手机装上 Tailscale，扫码打开看板"))}</div>`;
  if(s.command)h+=`<div class="sec">${tr("在这台电脑的终端里运行这一行")}</div>${copyBox(s.command)}<div class="explain">${s.step==="silent"?tr("会问你的电脑密码。做好后这一页自己往下走。"):tr("会问你的电脑密码，再给出 Tailscale 的登录网址（这一页上也会出现）。做好后这一页自己往下走。")}</div>`;
  h+=await STEPS[s.step].show(s,k);
  if(at>=3)h+=`<div class="explain">${tr("电脑要开着、连着网。插着电时 flow 不让它自己睡着；笔记本合上盖子还是会睡。")}</div>`;
  return h+`<button class="btn plain" data-kind="${k==="iphone"?"android":"iphone"}">${k==="iphone"?tr("我的手机是安卓"):tr("我的手机是 iPhone")}</button><div class="explain">${tr("Tailscale 是别家的产品，个人非商业使用免费；用它赚钱或给公司干活，请看它的付费方案：")} <a href="https://tailscale.com/pricing" target="_blank" rel="noopener">tailscale.com/pricing</a></div>`}
export const openRemote=()=>whenRead(()=>api("/api/remote"),open);
async function open(s){
  let timer=0,busy=false;const title=tr("在手机上用");
  const bind=el=>{
    el.querySelectorAll("[data-kind]").forEach(b=>b.onclick=async()=>{localStorage.setItem(KIND,b.dataset.kind);await draw();page.querySelector(".scroll").scrollTop=0});
    el.querySelectorAll("[data-cp]").forEach(b=>b.onclick=async()=>await copyText(b.dataset.cp)?toast(tr("已复制")):copyFailed());
    const show=$("#rshow",el);if(show)show.onclick=async()=>{try{const r=await api("/api/remote",{do:"address"});$("#rqr",el).innerHTML=await code(r.url)}catch(e){toast(e.message)}};
    const out=$("#rout",el);if(out)out.onclick=async()=>{if(!await ask(tr("所有设备都要重新输密码，包括这一台。"),tr("全部退出"),true))return;try{await api("/api/remote",{do:"signout"})}catch(e){return toast(e.message)}location.reload()};
    const go=$("#rgo",el);if(go)go.onclick=async()=>{busy=true;go.disabled=true;go.textContent=go.dataset.do==="install"?tr("正在下载、安装，约 1～3 分钟…"):tr("请稍等…");
      try{const r=await api("/api/remote",{do:go.dataset.do});if(r.said)toast(said(r.said))}catch(e){toast(e.message)}busy=false;look(true)}};
  const draw=async()=>sheet(title,await body(s),bind,{over:page});
  const page=sheet(title,`<div class="empty">${tr("载入中…")}</div>`);
  const look=async force=>{clearTimeout(timer);if(!SH.stack.some(x=>x.el===page))return;  /* closed: stop asking */
    if(!busy&&isTop(page))try{const n=await api("/api/remote");if(force||JSON.stringify(n)!==JSON.stringify(s)){s=n;now(s.step);await draw()}}catch(e){/* the board is away for a moment: ask again */}
    timer=setTimeout(look,s.step==="ready"?15000:3000)};
  now(s.step);await draw();timer=setTimeout(look,3000)}
