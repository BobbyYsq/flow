/* how much of each AI's quota is used: the rings and the page behind one */
import {api, esc, S} from "./core.js";
import {ago, said, tr} from "./words.js";
import {ring} from "./bits.js";
import {render} from "./data.js";
import {sheet} from "./sheet.js";

/* quota rings: one per AI, like Claude Code's; each shows the window closest to running out (a paid API: today against his limit) */
/* the windows an AI reports, [window, its name]; a paid API has one: today against his limit */
function windows(u){return (u.today?[[u.today,tr("今天")]]:[[u.five_hour,tr("5 小时")],[u.seven_day,tr("周")],[u.limit,tr("最紧")]]).filter(x=>x[0]&&(u.today||x[0].used!=null))}
export function tightest(u){return windows(u).sort((a,b)=>b[0].used-a[0].used)[0]||[null,""]}
/* used so far that it is nearly gone: the board stops Codex there and the ring under the box he writes in says so (quota.py LINE, sent with the numbers) */
export const low=p=>p!=null&&p>=(S.quotaLine??90);
const colour=p=>low(p)?"var(--red)":p>=70?"var(--orange)":"var(--blue)";
export function ringOf(u,i){const [w,name]=tightest(u);const p=w?.used;
  return `<button class="qring" data-quota="${i}" aria-label="${esc(u.name)}">${ring(p,44,5,p==null?"—":Math.round(p)+"%",colour(p))}<span>${esc(u.today?u.name:u.name.replace(/[（(].*/,"").trim())}${u.today?" · API":""}</span><span>${esc(name)}</span></button>`}
export function quotaStrip(){const U=S.usage;if(!U)return "";return `<div class="quota">`+U.map(ringOf).join("")+`</div>`}
/* what a daily limit does, in the one sentence every page says it with */
export const capRule=()=>tr("到了每天上限就不再开始新的一轮，第二天恢复；正在做的那一轮会做完，所以可能超过上限，超多少要看那一轮做了多少。花了多少钱以这家网站上的账单为准。");
export function openQuota(i){const u=S.usage[i];
  const when=t=>t?new Date((typeof t==="number"?t*1000:Date.parse(t))).toLocaleString([], {month:"numeric",day:"numeric",hour:"2-digit",minute:"2-digit"}):"";
  const row=(name,w)=>w?`<div class="row"><div class="main"><div class="t">${tr("{a}：{b}",{a:name,b:tr("用了 {p}%",{p:Math.round(w.used)})})}</div>${w.resets_at?`<div class="s">${tr("{t} 恢复",{t:when(w.resets_at)})}</div>`:""}</div></div>`:"";
  sheet(u.name,`<div class="group">`+(u.today?`<div class="row"><div class="main"><div class="t">${tr("今天用了 {u} 字，上限 {c}",{u:u.today.tokens,c:u.today.cap||tr("没设")})}</div><div class="s">${capRule()}</div></div></div><button class="btn plain" data-cap="${esc(u.ai.slice(4))}">${tr("改上限")}</button>`:
    row(tr("5 小时"),u.five_hour)+row(tr("一周"),u.seven_day)+row(tr("用得最多的一项"),u.limit))+`</div>`+(u.today?"":`<div class="explain">${tr("圈上显示用得最多的那一格。")}</div>`)+(u.note?`<div class="explain">${esc(said(u.note))}</div>`:"")+(u.at?`<div class="explain">${tr("数字是 {t} 读到的。",{t:ago(u.at)})}</div>`:""))}
export async function loadUsage(){try{const {rows,line}=await api("/api/usage");S.quotaLine=line;if(JSON.stringify(rows)!==JSON.stringify(S.usage)){S.usage=rows;render()}}catch(e){}}
