/* the overview tab: the whole state of development on one page */
import {esc, S, WIDE} from "./core.js";
import {orig, STATE, tr} from "./words.js";
import {bar, pill} from "./bits.js";
import {focusTask, OPEN} from "./nav.js";
import {workList} from "./cards.js";
import {hsum, isRed} from "./health.js";
import {mapLegend, taskLegend} from "./map.js";
import {ringOf} from "./quota.js";

/* one task button: its turn (1 is being built, then those queued in his order), its state, its name */
function taskChip(t,on){return `<button class="fchip${on?" on":""}" data-of="${esc(t.id)}">${t.turn?tr("第 {n} 个",{n:t.turn})+" · ":""}${esc(STATE[t.state]?.[0]||t.state)} · ${orig(t)}${esc(t.title)}</button>`}
export function overviewView(){
  const P=S.proj,T=P.tasks||[],F=focusTask(),W=T.find(OPEN);const ai=(P.ais||{})[P.ai]||P.ai;  /* W: the task being worked on (first in work order); F: the one he follows */
  const dev=(S.usage||[]).findIndex(u=>u.ai===P.ai);const u=dev>=0?S.usage[dev]:null;
  /* ① what the AI is doing now */
  const now=P.running?tr("{ai} 正在做事",{ai:esc(ai)}):P.needs.length?tr("{ai} 在等你",{ai:esc(ai)}):tr("{ai} 空闲",{ai:esc(ai)});
  const nowSub=P.running&&W?esc(W.line):P.needs.length?esc(P.needs[0].needs):W?esc(W.line):tr("没有进行中的任务");
  let h=`<div class="card status" ${WIDE.matches?"":'data-tab="chat"'}><div class="main"><div class="t">${P.running?`<span class="dots" style="margin-right:6px"><i></i><i></i><i></i></span>`:""}${now}</div><div class="s">${nowSub}</div></div>${u?ringOf(u,dev):""}</div>`;
  /* the version he has now: the first version heading of the project's version history */
  if(P.release)h+=`<div class="group" style="margin-top:12px"><button class="row" data-doc="CHANGELOG.md"><div class="main"><div class="t">${tr("版本 {v}",{v:esc(P.release.version)})}</div><div class="s">${esc(P.release.date)}${P.release.status?" · "+esc(tr(P.release.status)):""} · ${tr("看版本历史")}</div></div><span class="chev">›</span></button></div>`;
  /* the project's own web product on his phone (产品网页, set in project settings): one tap opens it */
  if(P.web?.url)h+=`<div class="group" style="margin-top:12px"><a class="row" href="${esc(P.web.url)}" target="_blank" rel="noopener"><div class="main"><div class="t">${tr("在手机上打开")}</div><div class="s" style="overflow-wrap:anywhere">${tr("这个项目的网页 · 只有你自己的设备能打开")}</div></div><span class="chev">›</span></a></div>`;
  /* ② what needs him */
  if(P.needs.length)h+=`<div class="sec">${tr("待你处理")}</div>`+P.needs.map(k=>`<button class="needs" style="display:block;width:calc(100% - 32px);text-align:left" data-task="${esc(k.id)}"><b>${orig(k)}${esc(k.title)}</b><div class="s">${esc(k.needs)}</div></button>`).join("");
  if(!T.length)return h+`<div class="empty">${tr("还没有任务。到「对话」里说你要做什么，AI 会写一份方案。")}</div>`;
  /* ③ the task being followed: bar, its steps with the current one lit, who is doing it */
  if(F){const cur=F.started?F.done:-1;const O=T.filter(OPEN);
    h+=`<div class="sec">${cur>=0?tr("正在做的任务"):tr("选中的任务")}</div>`+(O.length>1?`<div class="filters">${O.map(t=>taskChip(t,t===F)).join("")}</div>`:"")+`<button class="card" data-task="${esc(F.id)}"><div style="display:flex;gap:8px;align-items:flex-start"><div class="t" style="flex:1">${orig(F)}${esc(F.title)}</div>${pill(F.state)}</div>${bar(F)}`+
      ((F.steps||[]).length?`<div class="steps">`+F.steps.map((s,i)=>`<div class="stp ${i<F.done?"done":i===cur?"cur":""}"><span class="n">${i<F.done?"✓":i+1}</span><span>${esc(s)}</span></div>`).join("")+`</div>`:"")+
      `<div class="s" style="margin-top:8px">${esc(F.line)}</div>${whoLine(F)}</button>`}
  /* ④ the map: what this task changes, lit on the project's module map */
  if((P.modules||[]).length){
    const mods=F?.modules||[];const bad=P.modules.filter(m=>isRed(m.id)).length;
    h+=`<div class="sec"><span>${tr("架构图")}</span><button data-act="tostructure">${tr("在「结构」里看")} ›</button></div>`+
      `<div class="graph" data-graph="overview" data-keep id="g-overview" style="min-height:${S.gh.overview||0}px"><div class="empty">${tr("正在排版…")}</div></div>`+
      mapLegend(mods.length?F:null)+`<div class="legend">${mods.length?taskLegend(F)+"<br>":""}${tr("两指拖动、放大：灰色大框是一组，放大看每个模块由哪些类组成；点一个模块，看它用别的模块做什么。")}${bad?" "+tr("要先修的模块 {n} 个。",{n:bad}):""}</div>`}
  if(P.health?.verdict)h+=`<div class="group" style="margin-top:12px"><button class="row" data-act="tohealth"><div class="main"><div class="t">${tr("健康")}</div><div class="s">${hsum()}</div></div><span class="chev">›</span></button></div>`;
  if(F&&(F.classes||[]).length)h+=workList(F,true);
  /* ⑤ what changed lately (the task's last lines of progress) */
  if(F&&(F.recent||[]).length)h+=`<div class="sec">${tr("最近改了什么")}</div><div class="group">`+F.recent.map(x=>`<div class="recent">${esc(x)}</div>`).join("")+`</div>`;
  /* ⑥ the other tasks, folded */
  const others=T.filter(t=>t!==F);
  if(others.length){const open=others.filter(OPEN),closed=others.filter(t=>!OPEN(t));
    const list=a=>`<div class="group">`+a.map(t=>`<button class="row" data-task="${esc(t.id)}"><div class="main"><div class="t">${orig(t)}${esc(t.title)}</div><div class="s">${esc(t.line)}</div>${bar(t)}</div>${pill(t.state)}<span class="chev">›</span></button>`).join("")+`</div>`;
    if(open.length)h+=`<div class="sec">${tr("其他进行中的任务")}</div>`+list(open);
    if(closed.length)h+=`<details class="more" id="more-done"><summary><div class="sec"><span>${tr("做完的 {n} 件",{n:closed.length})}</span><span class="chev">›</span></div></summary>${list(closed)}</details>`}
  return h}
function whoLine(t){const w=t.who;if(!w)return "";return `<div class="s" style="color:var(--sub);font-size:12px;margin-top:4px">${tr("谁在做：{n}",{n:esc(w.board?tr("看板上的这个对话"):w.name)})}${!w.board&&w.id?" · "+tr("不是看板上的对话"):""}</div>`}
