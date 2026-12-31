/* the principles: one principle's page, and all of them with why these */
import {esc, S} from "./core.js";
import {faultsOf, harmOf, HC, HM, isTold, LABELS, measured, pstate, whatOf} from "./health.js";
import {md} from "./md.js";
import {sheet} from "./sheet.js";
import {orig, tr} from "./words.js";

/* a principle's page: the line from the rules page, why it exists (principles.md), how it stands in this project */
export function openPrinciple(no){const H=S.proj.health,p=(H?.principles||[]).find(x=>x.n===no);if(!p)return;
  const by=Object.fromEntries(S.proj.modules.map(m=>[m.id,m])),C=Object.fromEntries((S.proj.classes||[]).map(c=>[c.id,c]));
  const ck=H.check;
  /* who breaks it: what each of them says of this principle, not everything known of it */
  const who=(ids,red)=>ids.map(i=>{const cls=i.startsWith("class:"),id=cls?i.slice(6):i,x=(cls?HC(id):HM(id))||{};
    const ps=faultsOf(x,cls?C[id]:by[id]).filter(q=>(q.principles||[]).includes(no)&&(!red||isTold(q))),ends=[...new Set(ps.flatMap(harmOf))].join(tr("、"));
    return `<button class="row" data-${cls?"cls":"mod"}="${esc(id)}"><div class="main"><div class="t">${esc((cls?C[id]:by[id])?.name||id)}</div><div class="s">${esc([...new Set(ps.map(whatOf))].join(tr("；")))}</div>${ends?`<div class="s">${tr("会导致：{e}",{e:esc(ends)})}</div>`:""}</div><span class="chev">›</span></button>`}).join("");
  const group=(ids,t,red)=>ids?.length?`<div class="sec">${t}</div><div class="group">${who(ids,red)}</div>`:"";
  const meas=(H.rulers||{})[no]?H.rulers[no].map(k=>measured(k,H.now)).join(tr("，")):"";
  const W=H.as_written||[],ow=d=>W.includes(d)?orig({src:"original"}):"";
  const b=`<div class="card"><div class="t">${pstate(p)} ${ow("flow-rules")}${esc(p.name)}</div>${p.says?`<div class="s" style="color:var(--text)">${esc(p.says)}</div>`:""}<div class="s">${tr("谁来查：{w}",{w:esc(p.by)})}</div>${meas?`<div class="s">${tr("尺子量到：{m}",{m:meas})}</div>`:""}<div class="s">${p.unjudged?tr("{n} 个模块和类现在的样子还没有独立 AI 查过（灰的，加上改过还没复查的红和黄），这一条对它们作不了准",{n:p.unjudged}):""}</div><div class="s">${ck?tr("最近一次检查{v} · {d}",{v:ck.verdict==="PASS"?tr("通过"):ck.verdict==="FAIL"?tr("不通过"):tr("（报告开头没写通过还是不通过）"),d:esc(ck.date)}):tr("还没有检查记录")}</div></div>
    ${group(p.red,LABELS.problem.w(),true)}${group(p.orange,LABELS.warn.w())}
    ${p.why?`<div class="sec">${tr("为什么")}</div><div class="doc md">${ow("flow-principles")}${md(p.why)}</div>`:`<div class="explain">${tr("这条还没有解释。")}</div>`}`;
  sheet(`${p.n}. ${p.name}`,b)}
/* why these principles at all, and all of them to open */
export function openPrinciples(){const H=S.proj.health,E=H?.explain||{};
  const b=`${E.intro?`<div class="doc md">${(H.as_written||[]).includes("flow-principles")?orig({src:"original"}):""}${md(E.intro)}</div>`:""}<div class="sec">${tr("{n} 条原则",{n:(H?.principles||[]).length})}</div><div class="group">`+(H?.principles||[]).map(p=>`<button class="row" data-pr="${p.n}"><div class="main"><div class="t">${p.n}. ${esc(p.name)}</div></div><span class="hcs">${pstate(p)}</span><span class="chev">›</span></button>`).join("")+`</div>`;
  sheet(E.title||tr("这些原则是什么、为什么这样选？"),b)}
