/* the three small things in the row under the box he writes in (module page-chat): who answers, that AI's quota and how
   full the chat is, each a tap from its own page (the model, the quota, the chat's details). When something needs him
   (the chat is long enough to change, the quota is nearly gone) that ring turns orange. The numbers come in ready: the
   chat's length and advice from scripts/chatlength.py, the quota from quota.js. */
import {$, esc} from "./core.js";
import {tr} from "./words.js";
import {ring} from "./bits.js";

/* a tap here opens a page over the chat: typing ends, or the phone's keyboard would cover it (the row's buttons do not
   take the focus by themselves, compose.js) */
document.addEventListener("click",e=>{if(e.target.closest(".st-who,.st-ring"))$("#say")?.blur()},true);

/* a ring with its number inside (no room beside it on a phone), the whole of it said to who cannot see it */
const button=(act,share,what,warn)=>{const n=share==null?null:Math.round(share),says=[n==null?what:tr("{a}：{b}",{a:what,b:tr("用了 {p}%",{p:n})}),warn].filter(Boolean).join(" · ");
  return `<button class="st-ring" ${act} aria-label="${esc(says)}" title="${esc(says)}">${ring(n,32,3,n==null?"—":String(n),warn?"var(--orange)":"var(--blue)",11)}</button>`};

/* name: who answers; quota: null or {i, pct, low (nearly gone)}; L: the chat's length (null or not known: a ring with a
   line, still the way to the chat's details) */
export const status=({name,quota:q,L})=>`<button class="st-who" data-act="model" aria-label="${esc(tr("{a}：{b}",{a:tr("模型和强度"),b:name}))}">${esc(name.replace(/^Claude /,""))}</button>`+
  (q?button(`data-quota="${q.i}"`,q.pct,tr("额度"),q.low&&tr("额度快用完")):"")+
  button('data-act="chatinfo"',L?.known&&L.share!=null?L.share*100:null,tr("对话长度"),L?.level==="switch"&&tr("建议换对话"));
