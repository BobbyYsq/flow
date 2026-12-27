/* A notice on his computer when the AI has finished or waits for him (the browser's own, so the board's page must be open somewhere,
   also behind other windows). It compares what the board just answered with what it answered before, and only plain values: a
   task's state, and whether the AI is at work. What he is looking at right now is not told, nor is what was so when the page opened. */
import {$, openPage, S, WIDE} from "./core.js";
import {tr} from "./words.js";
import {toast} from "./bits.js";
import {render, wanted} from "./data.js";
import {sheet} from "./sheet.js";

const ON="flow3-notices",SEEN="flow3-looking";  /* in this browser, shared by its tabs: "on" | "off"; the project he looks at, and when it last said so */
const keep=(k,v)=>{try{localStorage.setItem(k,v)}catch(e){}},kept=k=>{try{return localStorage.getItem(k)}catch(e){return null}};
/* a phone's browser has no such notice for an open page (iPhone: none; Android refuses it) */
const why=()=>matchMedia("(pointer: coarse)").matches?tr("手机上还没有提醒，只有电脑上有。"):!("Notification" in window)||!isSecureContext?tr("这个浏览器弹不出提醒。换成在这台电脑上用 Chrome、Edge 或 Safari 打开看板试试。"):"";
export const canNotice=()=>!why()&&Notification.permission!=="denied";
export const noticesOn=()=>!why()&&Notification.permission==="granted"&&kept(ON)==="on";

function show(title,body,tag,pid){
  try{const n=new Notification(title,{body,tag,icon:"/icon-180.png"});
    n.onclick=()=>{window.focus();n.close();if(pid&&(S.pid!==pid||!WIDE.matches))openPage(pid,"chat")};return true}catch(e){return false}}
/* one of the browser's tabs tells, whichever holds this lock; when it is closed the next has it. What he looks at in another tab it reads from SEEN */
let mine=!navigator.locks;if(navigator.locks&&!why())navigator.locks.request("flow3-notices",()=>{mine=true;return new Promise(()=>{})}).catch(()=>{});
const FRESH=5000,ME=Math.random();  /* a page he looks at says so at every beat, 1 to 2 s, and at once when he turns away */
const seen=()=>{try{return JSON.parse(kept(SEEN))||{}}catch(e){return {}}},leave=()=>{if(seen().by===ME)keep(SEEN,"{}")};
addEventListener("blur",leave);document.addEventListener("visibilitychange",()=>{if(document.hidden)leave()});
function looks(){if(!document.hidden&&document.hasFocus()&&S.pid)keep(SEEN,JSON.stringify({pid:S.pid,t:Date.now(),by:ME}));
  const d=seen();return Date.now()-d.t<FRESH&&d.pid}

const WORDS={"awaiting-acceptance":t=>tr("做完了，等你试：{t}",{t:t.title}),"awaiting-approval":t=>tr("方案写好了，等你看：{t}",{t:t.title}),"stuck":t=>tr("等你处理：{w}",{w:t.needs&&t.needs!=="-"?t.needs:t.title})};
const before={};  /* project: {running, states: {task: state}, told: a task of it was told in this round} */
/* asked at every beat of the page (page.js), on what it has read. S.all: every project is to be read, also in a narrow window that shows one */
export function notice(){
  const at=looks();S.all=mine&&noticesOn();
  for(const p of wanted()?S.home?.projects||[]:[]){
    const was=before[p.id],run=!!p.running,now={running:run,states:{...was?.states},told:!!was?.told&&!(run&&!was.running)},news=[];  /* a task that is not in the folder for a moment (another branch) is remembered */
    for(const t of p.tasks||[]){if(was&&WORDS[t.state]&&was.states[t.id]!==t.state)news.push([t.id,WORDS[t.state](t)]);now.states[t.id]=t.state}
    if(news.length)now.told=true;
    else if(was?.running&&!run&&!now.told)news.push(["round",tr("{ai} 这一轮结束了，回来看看",{ai:p.ais?.[p.ai]||"AI"})]);
    before[p.id]=now;
    if(mine&&noticesOn()&&at!==p.id)for(const [what,text] of news)show(p.name||p.id,text,p.id+"/"+what,p.id)}}

/* his yes, by a tap: the browser asks him once more, and only a tap may make it ask */
async function turn(on){
  if(on&&Notification.permission==="default")await Notification.requestPermission();
  keep(ON,on&&Notification.permission==="granted"?"on":"off");render();
  if(on&&noticesOn()&&!show("flow",tr("提醒打开了。AI 做完，或者在等你时，就这样告诉你。"),"try"))toast(tr("没弹出来。看看电脑的通知设置里，有没有允许这个浏览器。"))}
/* the page of it; ask: he said yes to being asked, so the browser asks at once, beside the page */
export function openNotices(ask){const no=why();
  sheet(tr("电脑提醒"),`<div class="explain" style="margin-top:0">${tr("AI 做完了、方案写好了，或者在等你处理时，电脑上弹一条提醒，点一下就到那个对话。你正看着那个对话时不弹。")}</div>`+
    (no?`<div class="explain">${no}</div>`:Notification.permission==="denied"?`<div class="explain">${tr("浏览器现在不让看板弹提醒。点地址栏左边的图标，把「通知」改成「允许」，再回来打开。")}</div>`:
      `<div class="group"><label class="row"><div class="main"><div class="t">${tr("做完了，或者在等我时提醒我")}</div></div><input type="checkbox" class="sw" id="noon"${noticesOn()?" checked":""}></label></div><button class="btn plain" id="notry">${tr("弹一条试试")}</button>`)+
    `<div class="explain">${tr("看板的网页要开着，最小化没关系；整个关掉就弹不出来。每个浏览器各开各的。没看到弹出来，就看看电脑的通知设置，有没有允许这个浏览器。")}</div>`,sh=>{
      const sw=$("#noon",sh);if(!sw)return;
      const set=async on=>{await turn(on);sw.checked=noticesOn();if(Notification.permission==="denied")toast(tr("浏览器没让弹。点地址栏左边的图标，把「通知」改成「允许」，再打开一次。"))};
      sw.onchange=()=>set(sw.checked);if(ask&&!noticesOn())set(true);
      $("#notry",sh).onclick=()=>noticesOn()?show("flow",tr("提醒就长这样。"),"try"):toast(tr("先打开上面的开关。"))})}
