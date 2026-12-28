/* the page of one task */
import {$, api, esc, S, WIDE} from "./core.js";
import {orig, tr} from "./words.js";
import {bar, pill, toast} from "./bits.js";
import {md} from "./md.js";
import {closeSheet, sheet, whenRead} from "./sheet.js";
import {OPEN, setTab, showStructure} from "./nav.js";
import {workList} from "./cards.js";
import {adoptChat} from "./chatinfo.js";
import {fillBox} from "./compose.js";

/* details open the same way wherever their name appears: a page pushed in a sheet that is open, else a new sheet */
export const openTask=tid=>whenRead(()=>api(`/api/task?p=${encodeURIComponent(S.pid)}&t=${encodeURIComponent(tid)}`),t=>draw(tid,t),e=>tr("打不开：")+e.message);
function draw(tid,t){const h=t.header,sec=t.sections,row=(S.proj.tasks||[]).find(x=>x.id===tid)||{};  /* row: as the lists show it, also when its file cannot be read as a task */
  let b=`<div class="group" style="padding:12px 16px"><div style="display:flex;justify-content:space-between;align-items:center;gap:8px"><b>${orig(t)}${esc(h._title||tid)}</b>${pill(h.state||row.state)}</div><div class="s" style="color:var(--sub);margin-top:6px">${esc(h.state?h.line||"":row.line||"")}</div>${bar(t)}${h.ai&&h.ai!=="-"?`<div class="s" style="color:var(--sub);font-size:13px;margin-top:6px">${tr("在做的 AI：")}${esc(h.ai)}</div>`:""}${t.checks>0?`<div class="s" style="color:var(--sub);font-size:13px;margin-top:4px">${tr("已查 {n} 次（要再查一次，说一声就行）",{n:t.checks})}</div>`:""}${t.checks_changed?`<div class="s" style="color:var(--sub);font-size:13px;margin-top:4px;overflow-wrap:anywhere">${t.checks_changed.length?`<b>${tr("这次动过检查：")}</b>${esc(t.checks_changed.join("、"))}`:tr("这次没动过检查（按文件名认，起了怪名字的认不出）")}</div>`:["planning","awaiting-approval","queued"].includes(h.state)?"":`<div class="s" style="color:var(--sub);font-size:13px;margin-top:4px">${tr("没查出这次动没动过检查：找不到这件任务的分支，或读不出它的历史")}</div>`}</div>`;
  const T=row,w=T.who;const live=OPEN(t);
  if(h.state==="paused")b+=`<button class="btn" data-tsay="${esc(tr("接着做任务「{t}」",{t:h._title||tid}))}">${tr("接着做")}</button>`;
  if(T.modules&&T.modules.length&&live)b+=`<button class="btn plain" id="tmap">${tr("在模块图上看这件任务改到哪")}</button>`;
  if(live)b+=workList(T);
  /* one chat per project: he talks to it only in 「对话」, where waiting and 「停下，先听这句」 already live; this page only says who is doing it */
  if(live){b+=`<div class="sec">${tr("谁在做")}</div><div class="group" style="padding:10px 12px">`+
    `<div class="s" style="margin-bottom:8px">${!w?tr("这件任务还没写是谁在做。"):w.board?tr("看板上的这个对话。"):w.id?tr("「{n}」，不是看板上现在的对话。点「换成它」，看板以后就跟它说（你在终端里说的也是它）。",{n:esc(w.name)}):tr("「{n}」，它已经不在你的对话列表里。看板上的对话会从任务记录接着做。",{n:esc(w.name)})}</div>`+
    `<div class="s" style="color:var(--sub);margin-bottom:8px">${tr("做到哪了就看上面的进度和下面每一步的记录，不用问它。要跟它说话去「对话」：它正在做事时，能插话的 AI 这一轮就读到你的话，其他的排队到这一轮做完；急的话点「停下，先听这句」。")}</div>`+
    (w&&!w.board&&w.id?`<button class="btn plain" id="tadopt" style="margin:0 0 8px;width:100%">${tr("换成它")}</button>`:"")+
    `<button class="btn" id="tgo" style="margin:0;width:100%">${w&&!w.board&&w.id?tr("换成它，去「对话」里说"):tr("去「对话」里说这件事")}</button></div>`}
  if(h["needs-him"]&&h["needs-him"]!=="-")b+=`<div class="needs"><b>${tr("需要你")}</b><div class="s">${esc(h["needs-him"])}</div></div>`;
  for(const [k,label] of [["handback",tr("验收（做完了什么、怎么试）")],["plan",tr("方案")],["summary",tr("总结")],["progress",tr("每一步的记录")],["asked",tr("你的原话")]])
    if(sec[k])b+=`<div class="sec">${label}</div><div class="doc md" data-part="${k}">${md(sec[k])}</div>`;
  sheet(h._title||tid,b,sh=>{
    const tm=$("#tmap",sh);if(tm)tm.onclick=()=>{closeSheet();showStructure({task:tid})};
    const ad=$("#tadopt",sh);if(ad)ad.onclick=async()=>{if(await adoptChat(w.id,w.name)){closeSheet();toast(tr("看板换成了「{n}」",{n:w.name}))}};
    /* to 「对话」 with a line ready for him to send: the chat doing it is not the board's → adopt it first, so he never talks to a second chat */
    const go=async text=>{if(w&&!w.board&&w.id&&!await adoptChat(w.id,w.name))return;
      await closeSheet();if(!WIDE.matches)await setTab("chat");fillBox(text)};
    const tg=$("#tgo",sh);if(tg)tg.onclick=()=>go(tr("（关于任务「{t}」）",{t:h._title||tid}));
    for(const x of sh.querySelectorAll("[data-tsay]"))x.onclick=()=>go(x.dataset.tsay)})}
