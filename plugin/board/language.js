/* 「语言」: the language the board and the AI speak to him, and what to do about what is not translated into it yet */
import {$, api, esc, S} from "./core.js";
import {LANGS, loadWords, myLang, tr} from "./words.js";
import {fold, toast} from "./bits.js";
import {loadHome, render} from "./data.js";
import {closeSheet, sheet, whenRead} from "./sheet.js";

export const langNow=()=>S.home?.settings?.language||myLang();
/* switching language: one flow. Count what would stay untranslated, then ask him in the language he reads now;
   cancel changes nothing. Translating means understanding, so each project's own chat does it (skill language). */
function switchLanguage(v,fill){
  if(v===langNow()&&!fill)return history.back();
  return whenRead(()=>api(`/api/language/preview?lang=${encodeURIComponent(v)}`),pv=>untranslated(v,fill,pv))}
/* who translates a project, what, and at whose cost: the board's answer, for the projects he has ticked (asked again when he changes them) */
const doing=p=>`<div class="s">${tr("文档 {d} 份，任务和卡片 {s} 份",{d:p.docs,s:p.shown})}${p.words?tr("；还翻看板上的字"):""}${p.flow?tr("；还翻 flow 的规则页和原则解释"):""}</div><div class="s">${p.paid?tr("由 {ai} 翻：按量付费，会花钱，到你设的每天上限就不再开始",{ai:esc(p.ai)}):p.past?tr("由 {ai} 翻：用订阅额度。你打开了「用完订阅后接着用」，额度用完以后可能会扣钱",{ai:esc(p.ai)}):tr("由 {ai} 翻：用订阅额度，额度快用完时不开始",{ai:esc(p.ai)})}</div>`;
function untranslated(v,fill,pv){
  const ps=pv.projects.filter(p=>p.docs||p.shown||p.words||p.flow);const total=pv.words+pv.flow+ps.reduce((a,p)=>a+p.docs+p.shown,0);
  const go=async(translate,ids)=>{try{const r=await api("/api/language",{language:v,translate,...(ids?{projects:ids}:{})});S.home.settings.language=v;await loadWords();closeSheet();await loadHome();render();
      const sent=Object.entries(r.sent||{});const ok=sent.filter(([,x])=>x==="ok").length;const not=sent.filter(([,x])=>x!=="ok").map(([id])=>(S.home.projects.find(p=>p.id===id)||{}).name||id);
      toast(!translate?tr("已改成 {v}",{v}):not.length?tr("已交给 {n} 个项目的对话去翻；{p} 的对话这次没接上（正忙、在终端里开着，或读不到对话列表），等一会儿在看板设置 → 语言里点「翻译还没翻的」。",{n:ok,p:not.join("、")}):tr("已交给 {n} 个项目的对话去翻；翻好后看板自动换上。",{n:ok}))}
    catch(e){toast(e.message)}};
  if(!total){if(fill)return toast(tr("{v} 都翻好了。",{v}));return go(false)}
  /* no project yet, so no chat that could translate */
  if(!ps.length)return fill?toast(tr("还没有项目：翻译由项目的对话来做。")):go(false);
  sheet(fill?tr("翻译还没翻的"):tr("换成 {v}",{v}),`<div class="explain" style="margin-top:0">${tr("下面这些还没有 {v} 版，或者旧了：",{v:esc(v)})}</div><div class="group">`+
    (pv.words?`<div class="row"><div class="main"><div class="t">${tr("看板上的字")}</div><div class="s">${tr("{n} 句",{n:pv.words})}</div></div></div>`:"")+
    (pv.flow?`<div class="row"><div class="main"><div class="t">${tr("flow 的规则页和原则解释")}</div><div class="s">${tr("{n} 份",{n:pv.flow})}</div></div></div>`:"")+
    ps.map(p=>`<button class="row lgp" data-lgp="${esc(p.id)}" aria-pressed="true"><span class="ck"><svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3.2" stroke-linecap="round" stroke-linejoin="round"><path d="M5 12.5l4.5 4.5L19 7.5"/></svg></span><div class="main"><div class="t">${esc(p.name)}</div><div class="doing">${doing(p)}</div></div></button>`).join("")+`</div>
    ${ps.length>1?`<div class="explain">${tr("不勾的项目这次不翻，照样显示原文；以后想翻，在看板设置 → 语言里点「翻译还没翻的」再勾上。")}</div>`:""}
    <div class="explain">${tr("翻译由每个项目自己的对话来做，大约几分钟到半小时；翻好存下来；换回来时只翻这期间改过的。没翻到的地方先显示原文，标「原文」。")}</div>
    <button class="btn" id="lgall">${fill?tr("全部翻译"):tr("换并全部翻译")}</button>${fill?"":`<button class="btn plain" id="lgonly">${tr("只换语言")}</button>`}<button class="btn plain" id="lgno">${tr("取消")}</button>`,sh=>{
    /* each project he ticks is translated, the others keep showing their original (he may not want every project translated) */
    const ticked=()=>[...sh.querySelectorAll("[data-lgp]")].filter(b=>b.getAttribute("aria-pressed")==="true").map(b=>b.dataset.lgp);
    const all=$("#lgall",sh),label=all.textContent;let asked=0;
    const again=async ids=>{const my=++asked;all.disabled=true;if(!ids.length)return;
      try{const now=await api(`/api/language/preview?lang=${encodeURIComponent(v)}&only=${ids.map(encodeURIComponent).join(",")}`);if(my!==asked)return;
        sh.querySelectorAll("[data-lgp]").forEach(b=>{const p=now.projects.find(p=>p.id===b.dataset.lgp)||{...ps.find(p=>p.id===b.dataset.lgp),words:false,flow:0};b.querySelector(".doing").innerHTML=doing(p)});all.disabled=false}
      catch(e){if(my===asked)toast(e.message)}};
    sh.querySelectorAll("[data-lgp]").forEach(b=>b.onclick=e=>{e.stopPropagation();b.setAttribute("aria-pressed",b.getAttribute("aria-pressed")==="true"?"false":"true");
      const n=ticked().length;again(ticked());  /* the board's words go to one of the ticked projects too: none ticked, nobody would translate anything */
      all.textContent=n===ps.length?label:fill?tr("翻译勾上的 {n} 个",{n}):tr("换并翻译勾上的 {n} 个",{n})});
    all.onclick=()=>go(true,ticked());const o=$("#lgonly",sh);if(o)o.onclick=()=>go(false);$("#lgno",sh).onclick=()=>history.back()})}
export function openLanguage(){
  const lang=langNow(),all=LANGS.includes(lang)?LANGS:[lang,...LANGS];
  sheet(tr("语言"),`<div class="explain" style="margin-top:0">${tr("看板上的字、项目的文档、AI 对你说的话都跟着换。换之前先告诉你还有多少没翻。")}</div><div class="group">`+all.map(o=>`<button class="row" data-lang="${esc(o)}"><div class="main"><div class="t">${esc(o)}</div></div>${o===lang?'<span style="color:var(--blue)">✓</span>':""}</button>`).join("")+`</div>
  <div class="group" style="margin-top:12px"><div class="row"><input class="field" id="langother" placeholder="${tr("其他语言，直接写名字")}"><button class="navbtn" id="langsave">${tr("换")}</button></div></div>
  <button class="btn plain" id="langfill">${tr("翻译还没翻的")}</button>`+fold(tr("详细"),`<div class="explain">${tr("翻译由每个项目自己的对话来做，翻好存下来；换回来时只翻这期间改过的。没翻到的地方先显示原文，标「原文」。")}</div>`),sh=>{
    sh.querySelectorAll("[data-lang]").forEach(b=>b.onclick=()=>switchLanguage(b.dataset.lang));$("#langfill",sh).onclick=()=>switchLanguage(lang,true);
    $("#langsave",sh).onclick=()=>{const v=$("#langother",sh).value.trim();if(v)switchLanguage(v)}})}
