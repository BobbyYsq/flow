/* 「告诉作者哪里不对」: what goes wrong with flow, sent to its makers (module feedback). Asked once on the home page; his own words
   any time; every note is seen here before and after it goes. The page's own errors become notes too. */
import {$, api, esc, S} from "./core.js";
import {ago, said, tr} from "./words.js";
import {copyFailed, copyText, toast} from "./bits.js";
import {loadHome} from "./data.js";
import {sheet, whenRead} from "./sheet.js";

const PROMISE=()=>tr("只发 flow 的问题，不发代码和聊天，随时能关。");
const post=x=>api("/api/feedback",x);
export const askFeedback=()=>`<div class="needs" style="margin-top:12px"><b>${tr("把 flow 出的问题自动告诉作者？")}</b><div class="s">${PROMISE()} ${tr("每一条发之前、发之后你都看得到。")}</div>
  <div style="display:flex;gap:8px;margin-top:10px"><button class="btn" data-act="fbyes" style="margin:0;width:auto;flex:1">${tr("好")}</button><button class="btn plain" data-act="fbno" style="margin:0;width:auto;flex:1">${tr("不用")}</button></div></div>`;
export async function answerFeedback(on){try{await post({do:"on",on});await loadHome();toast(on?tr("谢谢。随时能在看板设置里关"):tr("好，不发。想说什么，看板设置里有「告诉作者哪里不对」"))}catch(e){toast(e.message)}}
export const openFeedback=()=>whenRead(()=>api("/api/feedback"),open);
function open(d){
  let page;const draw=()=>page=sheet(tr("告诉作者哪里不对"),body(d),el=>bind(el),{over:page});
  const act=async(x,done)=>{try{d=await post(x);draw();if(done)toast(done);return true}catch(e){toast(e.message);return false}};  /* true: the board has it */
  const bind=el=>{
    $("#fbgo",el).onclick=async e=>{const text=$("#fbtext",el).value.trim();if(!text)return toast(tr("先写一句"));const b=e.target;b.disabled=true;b.textContent=tr("请稍等…");
      const was=new Set(d.notes.map(n=>n.id));if(!await act({do:"write",text,who:$("#fbwho",el).value})){b.disabled=false;b.textContent=tr("发给作者");return}const n=d.notes.find(x=>!was.has(x.id));toast(n?.state==="sent"?tr("发出去了，谢谢"):tr("先存着，网络通了自动发"))};
    $("#fbmail",el).onclick=e=>{e.currentTarget.href=letter(d,$("#fbtext",el).value.trim())};
    $("#fbaddr",el).onclick=()=>copy(d.mail);
    $("#fbon",el).onchange=e=>act({do:"on",on:e.target.checked});
    const c=$("#fbcopy",el);if(c)c.onclick=()=>copy(waiting(d).map(n=>n.text).join("\n\n"));
    const a=$("#fbagain",el);if(a)a.onclick=async()=>{a.disabled=true;a.textContent=tr("请稍等…");if(!await act({do:"again"})){a.disabled=false;a.textContent=tr("现在发");return}toast(waiting(d).length?tr("还是没发出去，会自动再试"):tr("都发出去了，谢谢"))};
    el.querySelectorAll("[data-fbdrop]").forEach(b=>b.onclick=()=>act({do:"drop",id:b.dataset.fbdrop},tr("这条不发了")))};
  draw()}
const waiting=d=>d.notes.filter(n=>n.state==="waiting");
/* his own mail program, with the makers' address and his words in it: what he is writing, else what could not be sent.
   A long one would be cut off on its way there (Windows takes about 2000 letters): he copies it, the letter says paste */
function letter(d,text){const words=text||waiting(d).map(n=>n.text).join("\n\n"),to=x=>`mailto:${d.mail}?subject=${encodeURIComponent(tr("flow 反馈"))}&body=${encodeURIComponent(x+"\n\n"+d.about)}`;
  if(to(words).length<=1900)return to(words);
  copy(words);return to(tr("（内容太长，已经复制好了，粘贴在这里）"))}
function body(d){const w=waiting(d),gone=d.notes.filter(n=>n.state!=="waiting");
  const row=(n,more)=>`<div class="row"><div class="main"><div class="t" style="white-space:pre-wrap;overflow-wrap:anywhere;font-size:15px">${esc(n.text)}</div><div class="s">${said(n.from)} · ${esc(ago(n.state==="sent"?n.sent:n.at))}${n.state==="refused"?" · "+tr("没收"):""}</div></div>${more||""}</div>`;
  return `<div class="sec">${tr("哪里不对，或者想要什么")}</div><div class="group"><div class="row"><textarea class="field" id="fbtext" rows="4" style="resize:none" placeholder="${tr("例如：点了「开始」以后一直在转。")}"></textarea></div>
    <div class="row"><input class="field" id="fbwho" value="${esc(d.who)}" placeholder="${tr("怎么称呼你（可以不填）")}" autocomplete="off"></div></div><button class="btn" id="fbgo">${tr("发给作者")}</button><a class="btn plain" id="fbmail" style="text-decoration:none" href="mailto:${esc(d.mail)}">${tr("用邮件发")}</a>
    <div class="explain">${tr("打开你的邮件软件，收件人和内容都填好。没有打开就自己写信到：")}<button id="fbaddr" style="display:inline;padding:0;font:inherit;color:var(--blue);overflow-wrap:anywhere">${esc(d.mail)}</button></div>
    <div class="group" style="margin-top:16px"><label class="row"><div class="main"><div class="t">${tr("自动发 flow 出的问题")}</div><div class="s">${PROMISE()}</div></div><input type="checkbox" class="sw" id="fbon"${d.on?" checked":""}></label></div>`+
    (w.length?`<div class="sec">${tr("还有 {n} 条没发出",{n:w.length})}</div><div class="group">${w.map(n=>row(n,`<button class="navbtn" data-fbdrop="${esc(n.id)}">${tr("不发")}</button>`)).join("")}</div>
      <div class="explain">${!d.open?tr("作者的收件地址还没开通，先存在这台电脑上。"):d.on?tr("过几分钟自动发；网络不通就过一会儿再试。"):tr("你没打开自动发，这些只留在这台电脑上。")}</div>
      ${d.open&&(d.on||w.some(n=>n.source==="owner"))?`<button class="btn plain" id="fbagain">${tr("现在发")}</button>`:""}<button class="btn plain" id="fbcopy">${tr("复制出来，用微信发")}</button>`:"")+
    (gone.length?`<details class="more"><summary><div class="sec"><span>${tr("发出去的 {n} 条",{n:gone.length})}</span><span class="chev">›</span></div></summary><div class="group">${gone.map(n=>row(n)).join("")}</div></details>`:"")}
const copy=async text=>await copyText(text)?toast(tr("复制好了")):copyFailed();
/* an error of the page itself: said once a visit; the same one again is the same note */
const told=new Set();
function pageError(e){const t=[e?.message||String(e),...String(e?.stack||"").split("\n").map(l=>l.replace(/https?:\/\/[^/]+/,"").trim())].join("\n").slice(0,1500);
  if(!S.online||told.size>4||told.has(t)||/fetch|network|load failed|abort|timed? ?out|ResizeObserver/i.test(e?.message||""))return;told.add(t);post({do:"page-error",text:t}).catch(()=>{})}
addEventListener("error",e=>{if(e.error)pageError(e.error)});addEventListener("unhandledrejection",e=>{if(e.reason?.said)toast(e.reason.message);if(e.reason instanceof Error)pageError(e.reason)});
