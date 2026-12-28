/* how much of each AI's quota is used: the rings and the page behind one */
import {api, esc, S} from "./core.js";
import {ago, said, tr} from "./words.js";
import {look, mark, ring} from "./bits.js";
import {render} from "./data.js";
import {sheet} from "./sheet.js";

/* quota rings: one per AI, like Claude Code's; each shows the window closest to running out (a paid API: today against his limit) */
/* the windows an AI reports, [window, its name, its name in a sentence when that differs]; a paid API has one: today against his limit */
function windows(u){return (u.today?[[u.today,tr("今天")]]:[[u.five_hour,tr("5 小时")],[u.seven_day,tr("周"),tr("一周")],[u.limit,tr("最紧"),tr("用得最多的一项")]]).filter(x=>x[0]&&(u.today||x[0].used!=null))}
export function tightest(u){return windows(u).sort((a,b)=>b[0].used-a[0].used)[0]||[null,""]}
/* used so far that it is nearly gone: its ring turns red (quota.py LINE, sent with the numbers); where flow stops an AI is its own line (u.stops) */
export const low=p=>p!=null&&p>=(S.quotaLine??90);
const colour=p=>low(p)?"var(--red)":p>=70?"var(--orange)":"var(--blue)";
export function ringOf(u,i){const [w,name]=tightest(u);const p=w?.used;
  return `<button class="qring" data-quota="${i}" aria-label="${esc(u.name)}">${ring(p,44,5,p==null?"—":Math.round(p)+"%",colour(p))}<span>${esc(u.today?u.name:u.name.replace(/[（(].*/,"").trim())}${u.today?" · API":""}</span><span>${esc(name)}</span></button>`}
export function quotaStrip(){const U=S.usage;if(!U)return "";return `<div class="quota">`+U.map(ringOf).join("")+`</div>`}
/* what a daily limit does, in the one sentence every page says it with */
export const capRule=()=>tr("到了每天上限就停，正在做的也停，写出来的都留着，第二天恢复。一次回答的用量要等它答完才知道，所以可能超出一点；Gemini 格式的密钥要整轮做完才说用了多少，那一轮停不下来。花了多少钱以这家网站上的账单为准。");
/* from: the ring he tapped */
export function openQuota(i,from){const u=S.usage[i];
  const when=t=>t?new Date((typeof t==="number"?t*1000:Date.parse(t))).toLocaleString([], {month:"numeric",day:"numeric",hour:"2-digit",minute:"2-digit"}):"";
  const back=w=>w?.resets_at?tr("{t} 恢复",{t:when(w.resets_at)}):"",[w,short,long]=tightest(u),p=w?.used;
  const row=(name,w)=>w?`<div class="row"><div class="main"><div class="t">${name}</div>${back(w)?`<div class="s">${esc(back(w))}</div>`:""}<div class="bar"><i style="width:${Math.min(100,w.used)}%;background:${colour(w.used)}"></i></div></div><b>${Math.round(w.used)}%</b></div>`:"";
  sheet(u.name,look({art:mark("quota",{share:p,col:colour(p)}),line:p==null?tr("还不知道用了多少"):tr("{w}用了 {p}%",{w:long||short,p:Math.round(p)}),sub:u.today?tr("今天用了 {u} 字，上限 {c}",{u:u.today.tokens,c:u.today.cap||tr("没设")}):back(w),to:[tr("AI 账号和额度"),'data-act="accounts"'],body:`<div class="group">`+(u.today?`<button class="row more" data-cap="${esc(u.ai.slice(4))}">${tr("改上限")}</button>`:
    row(tr("5 小时"),u.five_hour)+row(tr("一周"),u.seven_day)+row(tr("用得最多的一项"),u.limit))+`</div>`+(u.today?`<div class="explain">${capRule()}</div>`:"")+(u.today||u.stops===undefined?"":`<div class="explain">${u.stops?tr("用到 {n}% 时，flow 不再开始新的一轮，免得花钱。",{n:u.stops}):tr("这一家用完时 flow 拦不住：不想多花钱，就别在它的账号里打开超额付费。")}</div>`)+(u.note?`<div class="explain">${esc(said(u.note))}</div>`:"")+(u.at?`<div class="explain">${tr("数字是 {t} 读到的。",{t:ago(u.at)})}</div>`:"")}),null,{small:from})}
export async function loadUsage(){try{const {rows,line}=await api("/api/usage");S.quotaLine=line;if(JSON.stringify(rows)!==JSON.stringify(S.usage)){S.usage=rows;render()}}catch(e){}}
