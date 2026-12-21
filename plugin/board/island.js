/* the island: the one small bar on top of the chat (module board-page). Folded, one line: who answers, that AI's quota,
   how full the chat is. A tap unfolds the details under it, in place, never over the chat. When something needs him
   (the chat is long enough to change, the quota is nearly gone) it says so in words, turns orange and unfolds by itself
   once per chat and reason. The numbers come in ready: the chat's length and advice from scripts/chatlength.py, the quota
   rows from overview.js. */
import {S, esc, said, tr} from "./core.js";
import {render} from "./page.js";

const KEY="flow3-island",QUOTA_LINE=90;  /* the same 90% at which a quota ring turns red */
const load=()=>{try{return JSON.parse(localStorage.getItem(KEY))||{}}catch(e){return {}}};
const keep=v=>{try{localStorage.setItem(KEY,JSON.stringify(v))}catch(e){}};
export function toggleIsland(){const v=load();keep({...v,open:!v.open});render()}

/* unfolded by itself once for each new reason (a full quota window is known by the hour it comes back: the seconds
   differ from one reading to the next); what was already shown is remembered on this device (the last 60) */
function openNow(reasons){const v=load(),seen=v.seen||[],fresh=reasons.filter(r=>!seen.includes(r));
  if(!fresh.length)return !!v.open;
  keep({open:true,seen:[...seen,...fresh].slice(-60)});return true}

const wan=n=>Math.round(n/1e4);
const ms=t=>typeof t==="number"?t*1000:Date.parse(t),when=t=>new Date(ms(t)).toLocaleString([], {month:"numeric",day:"numeric",hour:"2-digit",minute:"2-digit"});
const meter=p=>`<i class="meter" aria-hidden="true"><i style="width:${p}%"></i></i>`;

/* who: the name shown and the chat's own start; quota: null or {i, name, ring, pct, rows:[[window, used, resets_at]]};
   L: the chat's length (null when there is none); chatP: a chat project has no handover, a new chat is its 「＋」 */
export function island({name,started,quota:q,L,chatP}){
  const full=L?.known&&L.share!=null?Math.round(L.share*100):null,change=L?.level==="switch",low=q?.pct>=QUOTA_LINE;
  const at=[S.pid,started||""].join("@"),open=openNow([...(change?[at+":length"]:[]),...(low?q.rows.filter(r=>r[1]>=QUOTA_LINE).map(([w,,back])=>[S.pid,q.name,w,back?Math.round(ms(back)/36e5):""].join("@")):[])]);
  const alert=[change?tr("建议换对话"):"",low?tr("额度快用完"):""].filter(Boolean).join(" · ");
  const head=`<button class="ihead" data-act="island" aria-expanded="${open}" aria-label="${esc(tr("模型、额度和对话长度"))}"><span class="who">${esc(name.replace(/^Claude /,""))}</span>`+
    (q?`<span class="bit">${q.ring}${q.pct==null?"—":Math.round(q.pct)+"%"}</span>`:"")+
    (L?.known?`<span class="bit">${full==null?tr("{n} 万字",{n:wan(L.now)}):meter(full)+full+"%"}</span>`:"")+
    (alert?`<b class="due">${esc(alert)}</b>`:"")+`<span class="chev" aria-hidden="true">›</span></button>`;
  const quota=!q?"":`<button class="irow" data-quota="${q.i}"><span class="k">${tr("额度")}</span><span class="v">${q.rows.length?q.rows.map(([w,used,back])=>`<span>${esc(used==null?w+"：—":tr("{a}：{b}",{a:w,b:tr("用了 {p}%",{p:Math.round(used)})}))}${back?`<small>${esc(tr("{t} 恢复",{t:when(back)}))}</small>`:""}</span>`).join(""):`<span>—</span>`}</span><span class="chev">›</span></button>`;
  return `<div class="island${open?" open":""}${alert?" warn":""}">${head}<div class="fold"${open?"":" inert"}><div><button class="irow" data-act="chatinfo"><span class="k">${tr("模型")}</span><span class="v"><span>${esc(name)}</span></span><span class="chev">›</span></button>${quota}${L?lengthRow(L,full,chatP):""}</div></div></div>`}

function lengthRow(L,full,chatP){
  const k=`<span class="k">${tr("对话长度")}</span>`;
  if(!L.known)return `<div class="irow">${k}<span class="v"><small>${esc(said(L.why))}</small></span></div>`;
  const age=L.days>=1?tr("开了 {d} 天",{d:Math.floor(L.days)}):tr("开了 {h} 小时",{h:Math.floor(L.days*24)});
  const size=full==null?tr("装了 {now} 万",{now:wan(L.now)}):`${full}% · `+tr("{now} 万 / {full} 万",{now:wan(L.now),full:wan(L.full)});
  const level={ok:tr("正常"),fine:tr("还行"),switch:tr("建议换")}[L.level]||"";
  const more=[tr("压缩 {n} 次",{n:L.compactions}),L.last?tr("上次压缩 {t}",{t:when(L.last)}):"",age].filter(Boolean).join(" · ");
  return `<div class="irow">${k}<span class="v"><span>${esc(size)} · <b>${esc(level)}</b></span><small>${esc(more)}</small>`+
    (L.level==="switch"?`<small>${esc(said(L.why))}${chatP?" "+esc(tr("点「＋」开一个新对话。")):""}</small>`:"")+`</span>`+
    (L.level==="switch"&&!chatP?`<button class="btn plain" data-act="handover">${tr("交接")}</button>`:"")+`</div>`}
