/* The page's side of being told when the AI has finished or waits for him. What is told, and when, the board decides (scripts/notices.py).
   On his computer this page shows it, so it must be open somewhere, also behind other windows. On a phone no page need be open: the
   phone is signed up here, its maker wakes it, and sw.js shows it. */
import {$, api, S, WIDE} from "./core.js";
import {openPage} from "./opening.js";
import {tr} from "./words.js";
import {fold, toast} from "./bits.js";
import {render} from "./data.js";
import {sheet} from "./sheet.js";

const ON="flow3-notices";  /* in this browser, shared by its tabs: "on" | "off" */
const keep=v=>{try{localStorage.setItem(ON,v)}catch(e){}},kept=()=>{try{return localStorage.getItem(ON)}catch(e){return null}};
const PHONE=matchMedia("(pointer: coarse)").matches,IPHONE=/iPhone|iPad/.test(navigator.userAgent)||PHONE&&navigator.platform==="MacIntel";
const pushes="serviceWorker" in navigator&&"PushManager" in window&&"Notification" in window;
const why=()=>PHONE?pushes?"":IPHONE?tr("iPhone 要先把看板加到主屏幕：在 Safari 里点「分享」→「添加到主屏幕」，再从那个图标打开看板，回到这里。手机要 iOS 16.4 或更新。"):tr("这个浏览器弹不出提醒。换成用 Chrome 打开看板试试。"):!("Notification" in window)||!isSecureContext?tr("这个浏览器弹不出提醒。换成在这台电脑上用 Chrome、Edge 或 Safari 打开看板试试。"):"";
export const canNotice=()=>!why()&&Notification.permission!=="denied";
export const noticesOn=()=>!why()&&Notification.permission==="granted"&&kept()==="on";

const go=pid=>{if(pid&&(S.pid!==pid||!WIDE.matches))openPage(pid,"chat")};
function show(title,body,tag,pid){
  try{const n=new Notification(title,{body,tag,icon:"/icon-180.png"});
    n.onclick=()=>{window.focus();n.close();go(pid)};return true}catch(e){return false}}
/* one of the browser's tabs tells, whichever holds this lock; when it is closed the next has it */
let mine=!navigator.locks,last=-1;if(navigator.locks&&!PHONE)navigator.locks.request("flow3-notices",()=>{mine=true;return new Promise(()=>{})}).catch(()=>{});
const ME=Math.random().toString(36).slice(2),tells=()=>!PHONE&&mine&&noticesOn();
/* he touched the page. A phone whose page is lit is in his hand: it turns itself off when it is not */
let hand=Date.now();for(const k of ["pointerdown","pointermove","keydown","wheel"])addEventListener(k,()=>{hand=Date.now()},{capture:true,passive:true});
const looks=()=>{const front=!document.hidden&&document.hasFocus();return {me:ME,at:S.pid||"",front:front?1:0,idle:PHONE&&front?0:Math.ceil((Date.now()-hand)/1000)}};
/* what the page adds to its question at every beat (page.js): is its project in front of him, was he there, and, when it is the one that tells, the last thing it was told */
export function asking(){if(!tells())last=-1;
  return {...looks(),...(tells()?{since:last}:{})}}
export function notice(told){if(!told||!tells())return;last=told.n;for(const e of told.news)show(e.title,e.text,e.tag,e.p)}
const leave=()=>{api("/api/version?"+new URLSearchParams({...looks(),front:0})).catch(()=>{})};  /* he turned away: said at once, not at the next beat */
addEventListener("blur",leave);document.addEventListener("visibilitychange",()=>{if(document.hidden)leave()});

/* ---------- a phone ---------- */
const bytes=t=>Uint8Array.from(atob(t.replace(/-/g,"+").replace(/_/g,"/")),c=>c.charCodeAt(0));
const worker=()=>navigator.serviceWorker.register("/sw.js?w="+encodeURIComponent(tr("flow 有新消息，打开看板看看"))).then(()=>navigator.serviceWorker.ready);
const phone=(what,end)=>api("/api/phone",{do:what,end}).then(r=>{if(r.said)throw new Error(tr(r.said.key,r.said.vars));return r});
async function signUp(){const reg=await worker(),old=await reg.pushManager.getSubscription();
  if(old){await phone("off",old.endpoint);await old.unsubscribe()}  /* it may be signed with another computer's key */
  const k=await api("/api/phone");if(!k.key)throw new Error(tr(k.said.key,k.said.vars));
  const sub=await reg.pushManager.subscribe({userVisibleOnly:true,applicationServerKey:bytes(k.key)});
  try{await phone("on",sub.endpoint)}catch(e){await sub.unsubscribe();throw e}
  return sub}
const signed=async()=>(await (await worker()).pushManager.getSubscription())?.endpoint;
if(PHONE&&pushes){navigator.serviceWorker.addEventListener("message",e=>go(e.data?.open));
  /* at every opening: the board may have lost it (all devices signed out), the phone too */
  if(noticesOn())signed().then(end=>end?phone("on",end).then(r=>r.again&&anew()):keep("off")).catch(()=>{})}
/* its maker no longer takes our waking for signed by who it signed up with: signed up anew, or he is told */
const anew=()=>signUp().catch(()=>toast(tr("手机的提醒现在送不到。到看板设置 → 提醒，把开关关掉再打开一次。")));

/* his yes, by a tap: the browser asks him once more, and only a tap may make it ask */
async function turn(on){
  if(on&&Notification.permission==="default")await Notification.requestPermission();
  const yes=on&&Notification.permission==="granted";
  if(PHONE)try{if(yes)await signUp();else{const end=await signed();if(end)await phone("off",end)}}catch(e){keep(on?"off":"on");render();toast(e.message);return}  /* not turned off: the board could not be told, so it still rings */
  keep(yes?"on":"off");render();if(yes)await sample(tr("提醒打开了。AI 做完，或者在等你时，就这样告诉你。"))}
async function sample(text){
  if(PHONE)try{const end=await signed();if(!end)throw new Error(tr("先打开上面的开关。"));await phone("try",end);toast(tr("叫了一下手机，几秒内会弹出来。没弹就看看手机的通知设置，有没有允许 flow。"))}catch(e){toast(e.message)}
  else if(!show("flow",text,"try"))toast(tr("没弹出来。看看电脑的通知设置里，有没有允许这个浏览器。"))}
/* the page of it; ask: he said yes to being asked, so the browser asks at once, beside the page */
export function openNotices(ask){const no=why();
  const denied=PHONE?tr("手机现在不让看板弹提醒。到手机的设置 → 通知里，允许 flow（安卓是允许 Chrome），再回来打开。"):tr("浏览器现在不让看板弹提醒。点地址栏左边的图标，把「通知」改成「允许」，再回来打开。");
  sheet(tr("提醒"),`<div class="explain" style="margin-top:0">${tr("AI 做完了、方案写好了，或者在等你处理时，弹一条提醒，点一下就到那个对话。你正看着那个对话时不弹。")}</div>`+
    (no?`<div class="explain">${no}</div>`:Notification.permission==="denied"?`<div class="explain">${denied}</div>`:
      `<div class="group"><label class="row"><div class="main"><div class="t">${tr("做完了，或者在等我时提醒我")}</div></div><input type="checkbox" class="sw" id="noon"${noticesOn()?" checked":""}></label></div><button class="btn plain" id="notry">${tr("弹一条试试")}</button>`)+
    fold(tr("详细"),`<div class="explain">${PHONE?tr("手机锁着、看板没开着也会弹，只要电脑开着。任务的名字会显示在锁屏上；苹果和谷歌只负责叫醒手机，看不到内容。手机的 Tailscale 没连上时，只说「有新消息」。每台手机各开各的。"):tr("看板的网页要开着，最小化没关系；整个关掉就弹不出来。每个浏览器各开各的；手机要在手机上打开。没看到弹出来，就看看电脑的通知设置，有没有允许这个浏览器。")}</div>`),sh=>{
      const sw=$("#noon",sh);if(!sw)return;
      const set=async on=>{sw.disabled=true;await turn(on);sw.disabled=false;sw.checked=noticesOn();if(Notification.permission==="denied")toast(denied)};
      sw.onchange=()=>set(sw.checked);if(ask&&!noticesOn())set(true);
      $("#notry",sh).onclick=()=>noticesOn()?sample(tr("提醒就长这样。")):toast(tr("先打开上面的开关。"))})}
