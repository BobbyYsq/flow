/* The first time: no project yet, so the home page is three steps, one at a time: an AI that answers, a name, and what he
   wants to make. The last two are one form; his words go to the AI with the request to set the project up. */
import {$, api, esc, LANGS, loadWords, openPage, S, toast, tr} from "./core.js";
import {closeSheet, sheet} from "./sheets.js";
import {openAccounts} from "./accounts.js";
import {guideAsk} from "./connect.js";
import {phoneState} from "./remote.js";
import {loadHome} from "./page.js";
const row=(n,at,t,s)=>`<div class="row"><div class="main"><div class="t" style="${n>at?"color:var(--sub)":""}">${n}. ${t}</div><div class="s">${s}</div></div><span class="pill ${n<at?"p-green":n===at?"p-blue":"p-gray"}">${n<at?tr("好了"):n===at?tr("现在做"):tr("等一下")}</span></div>`;
export function firstRunView(){if(!S.home.guide)return `<div class="explain" style="margin-top:0">${tr("欢迎用 flow。你用大白话说想做什么，AI 来写程序，你来做决定。")}</div>${guideAsk("home-guide")}`;
  const at=(S.home.ready||[]).length?2:1,ph=phoneState();
  return `<div class="explain" style="margin-top:0">${tr("欢迎用 flow。你用大白话说想做什么，AI 来写程序，你来做决定。")}</div><div class="sec">${tr("三步开始")}</div><div class="group">${row(1,at,tr("连上你的 AI"),tr("用你自己的订阅或密钥，flow 不另收钱"))}${row(2,at,tr("给项目起个名字"),tr("电脑上会多一个这个名字的文件夹"))}${row(3,at,tr("说你想做什么"),tr("像跟人说话一样，不用懂编程"))}${ph?`<button class="row" data-act="remote"><div class="main"><div class="t">4. ${tr("在手机上用")}</div><div class="s">${tr("出门也能看 AI 做到哪、跟它说话")}</div></div><span class="pill ${ph==="on"?"p-green":"p-gray"}">${ph==="on"?tr("好了"):tr("想用再弄")}</span><span class="chev">›</span></button>`:""}</div>
    <button class="btn" data-act="${at===1?"frai":"frgo"}">${at===1?tr("连上 AI"):tr("起名，说想做什么")}</button>
    <button class="btn plain" data-act="add">${tr("我已经有一个项目")}</button>`}
export const firstAI=()=>openAccounts(async()=>{await closeSheet();await loadHome();openStart()});
export function openStart(){
  sheet(tr("开始第一个项目"),`<div class="sec">${tr("项目的名字")}</div><div class="group"><div class="row"><input class="field" id="frname" placeholder="${tr("例如")} my-app" autocapitalize="off" autocorrect="off" spellcheck="false"></div></div>
    <div class="sec">${tr("你想做什么？")}</div><div class="group"><div class="row"><textarea class="field" id="frwhat" rows="5" style="resize:none" placeholder="${tr("例如：给我的小店做一个预约网页，客人选时间、留电话，我每天早上看当天的名单。")}"></textarea></div></div>
    <div class="explain">${tr("说给谁用、用来干什么就行。AI 会先问你几个问题，再给你一份大白话方案；你说「做」它才开始做。")}</div><button class="btn" id="frstart">${tr("开始")}</button>`,el=>{
    const b=$("#frstart",el);b.onclick=async()=>{const name=$("#frname",el).value.trim().replace(/\s+/g,"-"),what=$("#frwhat",el).value.trim();
      if(!name)return toast(tr("先起个名字"));if(!what)return toast(tr("说一句你想做什么"));
      b.disabled=true;b.textContent=tr("请稍等…");
      try{const r=await api("/api/add",{path:"",name});const text=tr("把这个项目接入 flow（用技能 setup）。")+"\n"+tr("这是一个新项目，还没有代码。我想做的是：{w}",{w:what});
        await api("/api/say",{p:r.id,text});localStorage.setItem("flow3-pending:"+r.id,JSON.stringify({text,t:Date.now()/1000}));openPage(r.id,"chat")}
      catch(e){toast(e.message);b.disabled=false;b.textContent=tr("开始")}}})}
/* before he picked a language: the one his browser speaks, if the board has it, else English (he can change it in the settings) */
export async function firstLanguage(){const by={zh:"中文",ja:"日本語",ko:"한국어",es:"Español",fr:"Français",de:"Deutsch"},l=by[(navigator.language||"").slice(0,2).toLowerCase()]||"English";
  await api("/api/language",{language:LANGS.includes(l)?l:"English"});await loadWords();S.home=await api("/api/home")}
