/* the board's own settings: one short list, seen whole without scrolling; each line says how it stands now and opens its own page */
import {api, S} from "./core.js";
import {tr} from "./words.js";
import {setNow, setRow} from "./bits.js";
import {loadHome} from "./data.js";
import {isTop, SH, sheet} from "./sheet.js";
import {lost} from "./connect.js";
import {langNow} from "./language.js";
import {noticesOn} from "./notices.js";
import {phoneNow} from "./remote.js";
import {named} from "./update.js";

/* how each line stands: [words, true when it asks something of him]; what is not known yet is not said */
const version=()=>{const u=S.home?.update;return !u?.version?[""]:u.latest?[u.back?tr("要换回"):tr("有新版"),true]:[named(u.names.version)]};
/* the AIs he can use, or that one he counts on is signed out */
const ais=d=>d.logins.some(lost)?[tr("要登录"),true]:[d.logins.filter(a=>a.state==="in"||a.answered).map(a=>a.name).join(tr("、"))||(d.keyed.some(a=>a.id)?tr("用密钥"):tr("还没有"))];
export function openSettings(){
  const row=(act,icon,name,more)=>setRow({act,icon,name,...more}),group=(t,rows)=>`<div class="sec">${t}</div><div class="group">${rows.join("")}</div>`;
  const page=sheet(tr("看板设置"),group(tr("常用"),[row("accounts","ai",tr("AI 账号")),row("notices","bell",tr("提醒")),row("remote","phone",tr("在手机上用")),row("language","globe",tr("语言"))])+
    group(tr("帮助"),[row("features","learn",tr("学着用 flow")),row("feedback","talk",tr("告诉作者哪里不对"))])+
    group(tr("这台电脑"),[row("update","version",tr("flow 的版本")),row("move","computer",tr("换电脑")),row("uninstall","",tr("卸载 flow"),{danger:true})]));
  const say=(act,[t,warn])=>setNow(page,act,t,warn),here=()=>{say("notices",[noticesOn()?tr("开着"):tr("关着")]);say("language",[langNow()]);say("update",version())};
  const late=(get,act,words)=>get().then(x=>say(act,words(x)),()=>{});  /* not answered: the line says nothing, its own page tells why */
  const look=()=>{here();late(()=>api("/api/accounts"),"accounts",ais);late(phoneNow,"remote",on=>[on===""?"":on==="on"?tr("已连上"):tr("没连上")])};
  /* back from one of its pages: what he changed there shows here */
  const back=()=>{if(!SH.stack.some(x=>x.el===page))return removeEventListener("popstate",back);if(isTop(page)){page.querySelectorAll(".going").forEach(b=>b.classList.remove("going"));look();loadHome().then(here,()=>{})}};
  addEventListener("popstate",back);look();
  /* the line he tapped stays gray until its page is there, and fades when he is back */
  page.addEventListener("click",e=>{const b=e.target.closest(".row[data-act]");if(!b||!page.contains(b))return;b.classList.add("going");setTimeout(()=>{if(isTop(page))b.classList.remove("going")},1500)})}
