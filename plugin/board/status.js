/* the small things in the row under the box he writes in (module page-chat): who answers and how hard it thinks, in words; then four
   rings, each with the picture of what it is about: that AI's quota, how full the chat is and how often it was compacted, how healthy the project is, how far its
   work got. Each is a tap from its own small panel (sheet.js, bits.js look). When something needs him (the chat is long enough to
   change, the quota is nearly gone, a task waits for him) that ring turns orange. The numbers come in ready: the chat's length and
   advice from scripts/chatlength.py, the quota from quota.js, the health from health.js (hring), the tasks from nav.js (workShare). */
import {$, esc} from "./core.js";
import {effortName, shortModel, tr} from "./words.js";
import {mark} from "./bits.js";

/* a tap here opens a page over the chat: typing ends, or the phone's keyboard would cover it (the row's buttons do not
   take the focus by themselves, compose.js) */
document.addEventListener("click",e=>{if(e.target.closest(".st-who,.st-ring,.plus[data-look],.asks [data-task],.asks [data-asks],.asks .go,.tip .go"))$("#say")?.blur()},true);

/* the only number beside a ring is how often the chat was compacted (lengthMark): the whole of each is said to who cannot see it */
const button=(name,act,what,says,draw)=>{const s=[tr("{a}：{b}",{a:what,b:says[0]}),says[1]].filter(Boolean).join(" · ");return `<button class="st-ring st-${name}" ${act} aria-label="${esc(s)}" title="${esc(s)}">${mark(name,draw)}</button>`};
const used=p=>p==null?tr("还不知道"):tr("用了 {p}%",{p:Math.round(p)});
/* the model without its maker, as there is little room: Opus 5.6 (words.js shortModel); the AI's name while its model is not known */
const who=({ai,model,effort,levels})=>{const m=model?shortModel(model):ai,e=effort?effortName(effort):levels?tr("默认"):"";
  return `<button class="st-who" data-who="developer" aria-label="${esc(tr("{a}：{b}",{a:tr("模型和强度"),b:[m,e].filter(Boolean).join(" · ")}))}"><b>${esc(m)}</b>${e?`<span>${esc(tr("强度 {e}",{e}))}</span>`:""}</button>`};

/* the chat's length as its ring draws it, here and in its panel (chatinfo.js): how full it is now, and at the corner how many times it was
   compacted; one colour for both, orange from where a new chat is advised (scripts/chatlength.py). Never compacted, or not known: no number */
export const lengthMark=L=>{const change=L?.level==="switch",col=change?"var(--orange)":"var(--purple)";
  return {share:L?.known&&L.share!=null?L.share*100:null,col,badge:L?.known&&L.compactions?{n:L.compactions,col,ink:change?"#000":"#fff"}:null}};

/* W: who answers {ai, model, effort, levels: it has any}; quota: null or {i, pct, low (nearly gone)}; L: the chat's length (null or not
   known: an empty ring, still the way to its panel); health: hring(), work: {share, col, says}; null: this project has none */
export const status=({who:W,quota:q,L,health:h,work:w})=>{const len=lengthMark(L);
  return who(W)+(q?button("quota",`data-quota="${q.i}"`,tr("额度"),[used(q.pct),q.low&&tr("额度快用完")],{share:q.pct,col:q.low?"var(--orange)":"var(--blue)"}):"")+
  button("length",'data-look="length"',tr("对话长度"),[used(len.share),[len.badge&&tr("压缩过 {n} 次",{n:L.compactions}),L?.level==="switch"&&tr("建议换对话")].filter(Boolean).join(" · ")],len)+
  (h?button("health",'data-look="health"',tr("项目健康"),[h.says,h.due&&tr("该查一次健康了")],{segments:h.segments,num:h.red,badge:h.due?{col:"var(--blue)"}:null}):"")+(w?button("tasks",'data-look="tasks"',tr("任务进度"),[w.says],w):"")};
