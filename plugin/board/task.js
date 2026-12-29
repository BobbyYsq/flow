/* the page of one task: first what he can do with it now, then what he may want to know, folded */
import {$, api, esc, S} from "./core.js";
import {orig, tr} from "./words.js";
import {bar, fold, pill, stepList, toast} from "./bits.js";
import {md} from "./md.js";
import {closeSheet, sheet, whenRead} from "./sheet.js";
import {OPEN, showStructure} from "./nav.js";
import {workList} from "./cards.js";
import {adoptChat} from "./chatinfo.js";
import {fillBox, toChat} from "./compose.js";
import {answers} from "./talk.js";

/* details open the same way wherever their name appears: a page pushed in a sheet that is open, else a new sheet */
export const openTask=tid=>whenRead(()=>api(`/api/task?p=${encodeURIComponent(S.pid)}&t=${encodeURIComponent(tid)}`),t=>draw(tid,t),e=>tr("打不开：")+e.message);
const small=(t,more="")=>`<div class="s" style="color:var(--sub);font-size:13px;margin-top:4px${more}">${t}</div>`;
/* how he tries it: what to do, then what he should see, after the last arrow (skill done; the ones before it are a way through menus); written any other way, as it stands */
function tryList(text){const L=text.split("\n").filter(x=>x.trim()),rows=L.map(x=>x.match(/^\d+[.、]\s*(.+)$/)?.[1].split(/\s*→\s*(?!.*→)/));
  if(!rows.length||rows.some(r=>!r))return `<div class="doc md">${md(text)}</div>`;
  return `<div class="group trys">${rows.map(([what,see],i)=>`<div class="stp cur"><span class="n">${i+1}</span><div class="main"><div class="md">${md(what)}</div>${see?`<div class="s md">${md(tr("应该看到：")+see)}</div>`:""}</div></div>`).join("")}</div>`}
/* which chat is doing it. One chat per project: he talks to it only in 「对话」, where waiting and 「停下，先听这句」 already live */
function whoDoes(w){const other=w&&!w.board&&w.id;
  return `<div class="s" style="margin-bottom:8px">${!w?tr("这件任务还没写是谁在做。"):w.board?tr("看板上的这个对话。"):w.id?tr("「{n}」，不是看板上现在的对话。点「换成它」，看板以后就跟它说（你在终端里说的也是它）。",{n:esc(w.name)}):tr("「{n}」，它已经不在你的对话列表里。看板上的对话会从任务记录接着做。",{n:esc(w.name)})}</div>`+
    `<div class="s" style="color:var(--sub);margin-bottom:8px">${tr("做到哪了就看上面的进度和下面每一步的记录，不用问它。要跟它说话去「对话」：它正在做事时，能插话的 AI 这一轮就读到你的话，其他的排队到这一轮做完；急的话点「停下，先听这句」。")}</div>`+
    (other?`<button class="btn plain" id="tadopt" style="margin:0 0 8px;width:100%">${tr("换成它")}</button>`:"")+
    `<button class="btn" id="tgo" style="margin:0;width:100%">${other?tr("换成它，去「对话」里说"):tr("去「对话」里说这件事")}</button>`}
/* who made it, how often it was checked, which checks it touched */
const facts=(t,h)=>(h.ai&&h.ai!=="-"?small(tr("在做的 AI：")+esc(h.ai)):"")+(t.checks>0?small(tr("已查 {n} 次（要再查一次，说一声就行）",{n:t.checks})):"")+(t.looks>0?small(tr("画面走过 {n} 次",{n:t.looks})):"")+
  (t.checks_changed?small(t.checks_changed.length?`<b>${tr("这次动过检查：")}</b>${esc(t.checks_changed.join("、"))}`:tr("这次没动过检查（按文件名认，起了怪名字的认不出）"),";overflow-wrap:anywhere"):
    ["planning","awaiting-approval","queued"].includes(h.state)?"":small(tr("没查出这次动没动过检查：找不到这件任务的分支，或读不出它的历史")));
function draw(tid,t){const h=t.header,sec=t.sections,row=(S.proj.tasks||[]).find(x=>x.id===tid)||{};  /* row: as the lists show it, also when its file cannot be read as a task */
  const live=OPEN(t),st=h.state||row.state,w=row.who,needs=h["needs-him"]&&h["needs-him"]!=="-"?h["needs-him"]:"",his=answers(row);
  const doc=(k,more="")=>sec[k]?`<div class="doc md" data-part="${k}">${more}${md(sec[k])}</div>`:"",titled=(label,b)=>b?`<div class="sec">${label}</div>`+b:"",steps=stepList(row);
  const boxed=b=>b?`<div class="group" style="padding:10px 16px">${b}</div>`:"",buttons=his?(needs?`<div class="legend">${esc(needs)}</div>`:"")+(st==="awaiting-acceptance"?`<div class="legend">${tr("没做对，就点「有地方不对」；想要新的，先收下再说。")}</div>`:"")+`<div class="askb big">${his}</div>`:"";
  /* what stands first, by where the task is. shown: the parts it takes, which are then not folded below */
  const shown=new Set(),part=(k,b)=>{if(b)shown.add(k);return b},DID=tr("做了什么、查过什么"),PLAN=tr("方案"),TRY=tr("怎么试");
  const tries=()=>part("try",titled(TRY,sec.try&&tryList(sec.try))),did=()=>part("handback",titled(DID,doc("handback"))),stepped=()=>part("steps",titled(live&&!row.started?tr("要做的步骤"):tr("做到哪了"),boxed(steps)));
  const first=st==="awaiting-acceptance"?sec.try?tries()+buttons:buttons+did():
    st==="awaiting-approval"?buttons+part("plan",titled(PLAN,doc("plan")))+stepped():
    live?buttons+(st==="paused"?`<button class="btn" data-tsay="${esc(tr("接着做任务「{t}」",{t:h._title||tid}))}">${tr("接着做")}</button>`:"")+stepped():did()||tries();
  /* the rest, a line each: a tap opens it */
  const about=facts(t,h),more=[
    shown.has("handback")||!sec.handback?"":fold(DID,doc("handback")),shown.has("try")||!sec.try?"":fold(TRY,tryList(sec.try)),
    shown.has("steps")||!steps?"":fold(row.done>=row.total?tr("{n} 步，都做完了",{n:row.steps.length}):tr("做到哪了"),boxed(steps)),
    shown.has("plan")||!sec.plan?"":fold(PLAN,doc("plan")),
    ...[["summary",tr("总结")],["progress",tr("每一步的记录")],["asked",tr("你的原话")]].map(([k,label])=>sec[k]?fold(label,doc(k)):""),
    live&&(row.modules?.length||row.classes?.length)?fold(tr("改到的模块和类"),(row.modules?.length?`<button class="btn plain" id="tmap">${tr("在模块图上看这件任务改到哪")}</button>`:"")+workList(row)):"",
    live?fold(tr("谁在做"),boxed(whoDoes(w)+about)):about?fold(tr("谁做的、查过几次"),boxed(about)):""].join("");
  const b=`<div class="group" style="padding:12px 16px"><div style="display:flex;justify-content:space-between;align-items:center;gap:8px"><b>${orig(t)}${esc(h._title||tid)}</b>${pill(st)}</div><div class="s" style="color:var(--sub);margin-top:6px">${esc(h.state?h.line||"":row.line||"")}</div>${bar(t)}</div>`+
    (needs&&!his?`<div class="needs"><b>${tr("需要你")}</b><div class="s">${esc(needs)}</div></div>`:"")+first+(more?`<div class="folds">${more}</div>`:"");
  sheet(h._title||tid,b,sh=>{
    const tm=$("#tmap",sh);if(tm)tm.onclick=()=>{closeSheet();showStructure({task:tid})};
    const ad=$("#tadopt",sh);if(ad)ad.onclick=async()=>{if(await adoptChat(w.id,w.name)){closeSheet();toast(tr("看板换成了「{n}」",{n:w.name}))}};
    /* to 「对话」 with a line ready for him to send: the chat doing it is not the board's → adopt it first, so he never talks to a second chat */
    const go=async text=>{if(w&&!w.board&&w.id&&!await adoptChat(w.id,w.name))return;await toChat();fillBox(text)};
    const tg=$("#tgo",sh);if(tg)tg.onclick=()=>go(tr("（关于任务「{t}」）",{t:h._title||tid}));
    for(const x of sh.querySelectorAll("[data-tsay]"))x.onclick=()=>go(x.dataset.tsay)})}
