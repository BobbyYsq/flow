/* The first time: no project yet, so the home page is three steps, one at a time: an AI that answers, a name, and what he
   wants to make. The last two are one form; his words go to the AI with the request to set the project up. */
import {$, api, S} from "./core.js";
import {LANG_OF, loadWords, tr} from "./words.js";
import {step, toast} from "./bits.js";
import {loadHome} from "./data.js";
import {closeSheet, sheet, whenRead} from "./sheet.js";
import {askSetup} from "./say.js";
import {openAccounts} from "./accounts.js";
import {guideAsk} from "./connect.js";
import {phoneState} from "./remote.js";
import {demo, nameOf, partLeft} from "./guide.js";

/* the very first thing, as on a new phone: begin anew, or bring everything from the old computer. Asked until he answered what comes after it */
let fresh=false;export const startFresh=()=>{fresh=true};
const choose=()=>`<div class="explain say">${tr("欢迎用 flow。你以前在别的电脑上用过它吗？")}</div><button class="btn" data-act="fresh">${tr("没用过，全新开始")}</button><button class="btn plain" data-act="movein">${tr("用过，从旧电脑搬来")}</button><div class="explain">${tr("搬来：项目、聊天记录和设置直接从旧电脑传过来，不用 U 盘，搬完接着做。")}</div>`;
export function firstRunView(){if(!S.home.guide&&!fresh)return choose();
  if(!S.home.guide)return `<div class="explain" style="margin-top:0">${tr("欢迎用 flow。你用大白话说想做什么，AI 来写程序，你来做决定。")}</div>${guideAsk("home-guide")}`;
  const at=(S.home.ready||[]).length?1:0,ph=phoneState();
  return `<div class="explain" style="margin-top:0">${tr("欢迎用 flow。你用大白话说想做什么，AI 来写程序，你来做决定。")}</div>${!partLeft()?"":`<button class="btn plain" data-lesson="${partLeft()}">${partLeft()==="practice"?tr("先走一遍练习，看看怎么用"):tr("接着练习，{n}",{n:nameOf(partLeft())})}</button><div class="explain">${tr("不用连 AI，也不花额度。")}</div>`}<div class="sec">${tr("三步开始")}</div><div class="group">${step(0,at,tr("连上你的 AI"),tr("用你自己的订阅或密钥，flow 不另收钱"))}${step(1,at,tr("给项目起个名字"),tr("电脑上会多一个这个名字的文件夹"))}${step(2,at,tr("说你想做什么"),tr("像跟人说话一样，不用懂编程"))}${ph?`<button class="row" data-act="remote"><div class="main"><div class="t">4. ${tr("在手机上用")}</div><div class="s">${tr("出门也能看 AI 做到哪、跟它说话")}</div></div><span class="pill ${ph==="on"?"p-green":"p-gray"}">${ph==="on"?tr("好了"):tr("想用再弄")}</span><span class="chev">›</span></button>`:""}</div>
    <button class="btn" data-act="${at===0?"frai":"frgo"}">${at===0?tr("连上 AI"):tr("起名，说想做什么")}</button>
    <button class="btn plain" data-act="add">${tr("我已经有一个项目")}</button><button class="btn plain" data-act="movein">${tr("从旧电脑搬来")}</button>`}
export const firstAI=()=>openAccounts(async()=>{await closeSheet();whenRead(loadHome,openStart)});
export function openStart(){
  sheet(tr("开始第一个项目"),`<div class="sec">${tr("项目的名字")}</div><div class="group"><div class="row"><input class="field" id="frname" placeholder="${tr("例如")} my-app" autocapitalize="off" autocorrect="off" spellcheck="false"></div></div>
    <div class="sec">${tr("你想做什么？")}</div><div class="group"><div class="row"><textarea class="field" id="frwhat" rows="5" style="resize:none" placeholder="${tr("例如：给我的小店做一个预约网页，客人选时间、留电话，我每天早上看当天的名单。")}"></textarea></div></div><button class="btn plain" id="frdemo">${tr("没想好？先做个购物清单练手")}</button>
    <div class="explain">${tr("说给谁用、用来干什么就行。AI 会先问你几个问题，再给你一份大白话方案；方案旁边有「开工」，你点了它才开始做。")}</div><button class="btn" id="frstart">${tr("开始")}</button>`,el=>{
    const b=$("#frstart",el);$("#frdemo",el).onclick=()=>{const n=$("#frname",el),w=$("#frwhat",el);n.value=n.value||tr("购物清单");w.value=demo()};b.onclick=async()=>{const name=$("#frname",el).value.trim().replace(/\s+/g,"-"),what=$("#frwhat",el).value.trim();
      if(!name)return toast(tr("先起个名字"));if(!what)return toast(tr("说一句你想做什么"));
      b.disabled=true;b.textContent=tr("请稍等…");
      try{const r=await api("/api/add",{path:"",name});
        await askSetup(r.id,"\n"+tr("这是一个新项目，还没有代码。我想做的是：{w}",{w:what}))}
      catch(e){toast(e.message);b.disabled=false;b.textContent=tr("开始")}}})}
/* before he picked a language: the one his browser speaks, if the board has it, else English (he can change it in the settings) */
export async function firstLanguage(){
  await api("/api/language",{language:LANG_OF[(navigator.language||"").slice(0,2).toLowerCase()]||"English"});await loadWords();S.home=await api("/api/home")}
