/* the small things in the row under the box he writes in (module page-chat): who answers, that AI's quota, how full the chat
   is and how healthy the project is, each a tap from its own small panel (sheet.js). When something needs him
   (the chat is long enough to change, the quota is nearly gone) that ring turns orange. The numbers come in ready: the
   chat's length and advice from scripts/chatlength.py, the quota from quota.js, the health from
   health.js (hring). */
import {$, esc} from "./core.js";
import {tr} from "./words.js";
import {parts, ring} from "./bits.js";

/* a tap here opens a page over the chat: typing ends, or the phone's keyboard would cover it (the row's buttons do not
   take the focus by themselves, compose.js) */
document.addEventListener("click",e=>{if(e.target.closest(".st-who,.st-ring,.asks [data-task],.asks [data-asks],.asks .go,.tip .go"))$("#say")?.blur()},true);

/* a ring with its number inside (no room beside it on a phone), the whole of it said to who cannot see it */
const button=(act,share,what,warn)=>{const n=share==null?null:Math.round(share),says=[n==null?what:tr("{a}：{b}",{a:what,b:tr("用了 {p}%",{p:n})}),warn].filter(Boolean).join(" · ");
  return `<button class="st-ring" ${act} aria-label="${esc(says)}" title="${esc(says)}">${ring(n,32,3,n==null?"—":String(n),warn?"var(--orange)":"var(--blue)",11)}</button>`};

/* the project's health: a ring in the colours of the health page, a part for each as many as the modules it has; in the middle a
   heartbeat, or in red how many faults are to be repaired first, or a line when it was not measured */
const pulse=({segments,red,says})=>{const s=tr("{a}：{b}",{a:tr("项目健康"),b:says}),word=(t,col)=>`<text x="16" y="20" text-anchor="middle" font-size="11" ${col}>${t}</text>`;
  return `<button class="st-ring st-health" data-look="health" aria-label="${esc(s)}" title="${esc(s)}">${parts(segments,32,3,red?word(red,'font-weight="700" fill="var(--red)"'):!segments?word("—",'fill="currentColor"'):'<path d="M8.5 16.5h3.5l2-4.5 3.5 9 2-4.5h4" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/>')}</button>`};

/* name: who answers; quota: null or {i, pct, low (nearly gone)}; L: the chat's length (null or not known: a ring with a
   line, still the way to its panel); health: {segments, red, says}, or null: this project has none */
export const status=({name,quota:q,L,health:h})=>`<button class="st-who" data-who="developer" aria-label="${esc(tr("{a}：{b}",{a:tr("模型和强度"),b:name}))}">${esc(name.replace(/^Claude /,""))}</button>`+
  (q?button(`data-quota="${q.i}"`,q.pct,tr("额度"),q.low&&tr("额度快用完")):"")+
  button('data-look="length"',L?.known&&L.share!=null?L.share*100:null,tr("对话长度"),L?.level==="switch"&&tr("建议换对话"))+(h?pulse(h):"");
