/* the chat page: his words, the AI's, what it is doing now */
import {$, esc, pending, S} from "./core.js";
import {orig, said, tr} from "./words.js";
import {copyFailed, copyText} from "./bits.js";
import {loadEarlier, render} from "./data.js";
import {chatBones} from "./opening.js";
import {md} from "./md.js";
import {outputTiles} from "./files.js";
import {tiles} from "./kinds.js";
import {attsHTML, chipHTML, givenNow, going} from "./compose.js";
import {route, tip} from "./guide.js";
import {sheet} from "./sheet.js";
import {status} from "./status.js";
import {workShare} from "./nav.js";
import {hring} from "./health.js";
import {low, tightest} from "./quota.js";

/* one AI turn's whole text to the clipboard: the icon turns into a tick for a moment when it worked */
export async function copyTurn(n,el){if(!n&&S.earlier&&!await loadEarlier())return copyFailed();  /* the first turn here may have begun before it */
  const text=TURNS[n]?.();if(text==null)return;if(!await copyText(text))return copyFailed();
  el.innerHTML=`<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path d="M5 12l5 5L20 7"/></svg>`;el.classList.add("done");setTimeout(()=>{el.innerHTML=COPY_ICON;el.classList.remove("done")},1500)}

/* ---------- the chat, drawn ---------- */
/* each finished AI turn's whole text (its answers joined) when asked, for its copy button: filled at every render of the chat */
export const TURNS=[];
const COPY_ICON='<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="9" y="9" width="12" height="12" rx="2"/><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/></svg>';
/* how long it has been at it, so a long wait does not look like a standstill */
export const took=()=>{const s=Math.max(0,Math.round((Date.now()-(S.began||Date.now()))/1000));return s<60?tr("已经 {n} 秒",{n:s}):tr("已经 {n} 分钟",{n:Math.floor(s/60)})};
/* it has answered and work it started runs on: which, for how long, and that he need not wait (he twice took it for stopped, 2026-12-27) */
const behind=()=>{const l=S.left;if(!l?.what)return tr("回答完了。后台还有事在跑，不用你等，跑完它会自己接着说。");const v={n:l.n,took:`<span id="took" style="white-space:nowrap">${took()}</span>`,t:esc(l.what)};
  return l.n>1?tr("回答完了。后台还在跑：{t} 等 {n} 件（{took}）。不用你等，跑完它会自己接着说。",v):tr("回答完了。后台还在跑：{t}（{took}）。不用你等，跑完它会自己接着说。",v)};
/* above the box, what waits for his word: a plan for his yes (he once took one for work already done, 2026-12-26; some steps done already: a plan written anew on the
   way), and what is built, for him to try. Its button says the word it waits for (goText in compose.js); while that is on its way, or the AI is at it, the button is gone.
   Two or more of a kind are one line, and a page with each (openAsks) */
const WAITS={plans:{is:t=>t.state==="awaiting-approval"||t.open&&t.wishes>0,all:n=>tr("{n} 份方案在等你",{n})},done:{is:t=>t.state==="awaiting-acceptance"&&!t.wishes,all:n=>tr("{n} 件做完了，等你试",{n})}};
const waiting=k=>(S.proj.tasks||[]).filter(WAITS[k].is).sort((a,b)=>(a.queue||1e6)-(b.queue||1e6)||(a.updated||"").localeCompare(b.updated||""));
const together=t=>{const ts=waiting(t.state==="awaiting-acceptance"&&!t.wishes?"done":"plans"),noted=ts.filter(x=>x.wishes);return noted.length?noted:ts};
const word=t=>t.wishes?tr("记下了 {n} 条，还没写进方案",{n:t.wishes}):t.state==="awaiting-acceptance"?tr("做完了，等你试"):t.done?tr("方案改了，等你看"):tr("方案等你看，还没动手");
/* for one, or for all of a kind (all). Those whose words are on their way are no longer in it, and with none left it is gone; not there before the chat is read, which says so */
const button=(of,all)=>{const ts=S.chatN?of.filter(t=>!going(t)):[];return !ts.length?"":`<button class="go" data-go="${esc(ts.map(t=>t.id).join(","))}">${ts[0].wishes?all?tr("全部更新"):tr("说完了，更新方案"):ts[0].state==="awaiting-acceptance"?all?tr("全部收下"):tr("没问题，收下"):all?tr("全部开工"):tr("开工")}</button>`};
const both=t=>button([t])+(t.state==="awaiting-acceptance"?`<button class="no" data-wrong="${esc(t.id)}">${tr("有地方不对")}</button>`:"");
/* the same on the task's own page (task.js), "" when it waits for no word of his */
export const answers=t=>Object.values(WAITS).some(w=>w.is(t))?both(t):"";
const asks=()=>Object.keys(WAITS).map(k=>{const ts=waiting(k);if(!ts.length)return "";
  if(ts.length===1)return `<div class="asks${k==="done"?" two":""}"><button data-task="${esc(ts[0].id)}"><b>${word(ts[0])}</b><span>${orig(ts[0])}${esc(ts[0].title)}</span><i class="chev">›</i></button>${both(ts[0])}</div>`;
  return `<div class="asks"><button data-asks="${k}"><b>${WAITS[k].all(ts.length)}</b><span>${esc(ts.map(t=>t.title).join(tr("、")))}</span><i class="chev">›</i></button>${button(together(ts[0]),true)}</div>`}).join("");
/* what needs him, on the overview and on the list of projects (there each with its project, p): one of a kind as it is, two or more as one line that opens to each */
export function needsList(its,m=16){const kind=t=>Object.keys(WAITS).find(k=>WAITS[k].is(t)),at=`margin:${m/2}px ${m}px`;
  const one=({p,t})=>`<button class="needs" style="display:block;width:calc(100% - ${2*m}px);${at};text-align:left" ${p?`data-open="${esc(p.id)}" `:""}data-task="${esc(t.id)}"><b>${orig(t)}${p?esc(p.name)+" · ":""}${esc(t.title)}</b><div class="s">${esc(t.needs)}</div></button>`;
  return its.filter(x=>!kind(x.t)).map(one).join("")+Object.keys(WAITS).map(k=>{const a=its.filter(x=>kind(x.t)===k),p=a[0]?.p;
    return a.length<2?a.map(one).join(""):`<div class="asks" style="${at}"><button data-${p?"asksall":"asks"}="${k}"><b>${WAITS[k].all(a.length)}</b><span>${esc([...new Set(a.map(x=>x.p?.name||x.t.title))].join(tr("、")))}</span><i class="chev">›</i></button>${p?"":button(together(a[0].t),true)}</div>`}).join("")}
/* the same line of the list of projects, opened: of every project */
export const openAsksAll=k=>{const its=S.home.projects.flatMap(p=>p.needs.filter(WAITS[k].is).map(t=>({p,t})));
  return sheet(WAITS[k].all(its.length),`<div class="group">${its.map(({p,t})=>`<button class="row" data-open="${esc(p.id)}" data-task="${esc(t.id)}"><div class="main"><div class="t wrap">${orig(t)}${esc(t.title)}</div><div class="s">${esc(p.name)} · ${word(t)}</div></div><span class="chev">›</span></button>`).join("")}</div>`)};
export const openAsks=k=>{const ts=waiting(k);const all=ts.length>1&&button(together(ts[0]),true);return sheet(WAITS[k].all(ts.length),(all?`<div class="askb all">${all}</div>`:"")+ts.map(t=>`<div class="group" style="margin-bottom:12px"><button class="row" data-task="${esc(t.id)}"><div class="main"><div class="t wrap">${orig(t)}${esc(t.title)}</div><div class="s">${word(t)}</div></div><span class="chev">›</span></button><div class="row askb">${both(t)}</div></div>`).join(""))};
/* A long chat is drawn from its end (thousands of lines took a phone longer than his patience, 2026-12-28): its last PART pieces, a piece being a
   message or a run of steps; as he comes near the top, the PART before them, and what he is reading stays where it is */
const PART=60;
const piecesBack=(i,k)=>{for(;i>0;i--){if(S.chat[i-1].who!=="tool"||S.chat[i]?.who!=="tool")if(!k--)break}return i};
export const tail=()=>{S.shown=null};
/* only while the chat rests: on its way (his finger on it, or gliding after it) an iPhone does not take a place set by a program, and would stand at the top
   and add part after part. So early enough that he seldom meets the top: four screens before it */
let adding=false,finger=false,moved=0,rest=0;
const resting=()=>!finger&&performance.now()-moved>100;
export const older=()=>{moved=performance.now();clearTimeout(rest);rest=setTimeout(add,120)};
for(const [n,on] of [["touchstart",true],["touchend",false],["touchcancel",false]])addEventListener(n,e=>{finger=on||e.touches.length>0;if(!finger)older()},{passive:true,capture:true});
async function add(){if(adding)return;adding=true;  /* one part at a time */
  try{for(let m;resting()&&!S.waits&&(m=$("#msgs"))&&m.scrollTop<m.clientHeight*4&&S.shown!==null;){
    if(S.shown===S.earlier){if(!S.earlier||!await loadEarlier())return;continue}
    const top=m.getBoundingClientRect().top,read=[...m.children].find(x=>x.id&&x.getBoundingClientRect().bottom>top),at=read?.getBoundingClientRect().top;
    S.shown=S.earlier+piecesBack(S.shown-S.earlier,PART);render();
    const now=read&&document.getElementById(read.id);if(now)m.scrollTop+=now.getBoundingClientRect().top-at}}
  finally{adding=false}}
export function chatView(){
  const ai=(S.proj.ais||{})[S.proj.ai]||S.proj.ai;
  const chatP=S.proj.kind==="chat";  /* a chat project (his decision 38): only chatting, no skills, no handover */
  /* for the row under the box (status.js): who the board talks to, that AI's quota, how long the chat is */
  const W=S.with||{},qi=(S.usage||[]).findIndex(u=>u.ai===S.proj.ai),q=qi>=0?S.usage[qi]:null,used=q&&tightest(q)[0]?.used;
  let h=`<div class="chat"><div class="msgs" id="msgs">`;
  if(!S.chatN||S.waits)h+=chatBones;
  else if(!S.chat.length)h+=`<div class="msg note">${chatP?tr("在这里直接和 {ai} 聊。它会先读这个项目的指令和记忆；花钱、对外发送、删不回来的事会先问你。",{ai}):tr("在这里直接对 {ai} 说你要做什么。它会自己出方案、做、做代码审查，遇到问题自己找根本原因去修；只有花钱、对外发布、删不回来的事才会问你。",{ai})}</div>`;
  if(S.shown===null)S.shown=S.earlier+piecesBack(S.chat.length,PART);
  let tools=[],n=S.earlier,turn=[],first=0,last=0;TURNS.length=0;  /* n: the line, counted from the start of the chat, so what is drawn keeps its name when more comes before; first: where this run of steps began, last: this turn's last words */
  if(S.shown&&!S.waits)h+=`<div class="msg note">${tr("载入中…")}</div>`;
  if(!S.waits){  /* on its way in: only the shape */
  /* the end of one AI turn (his next words, or the end while it is not answering): one small copy button under it, like a chat app */
  const endTurn=()=>{if(last>S.shown){const said=turn;TURNS.push(()=>said.join("\n\n"));h+=`<div class="copyrow"><button class="copy" data-copy="${TURNS.length-1}" aria-label="${tr("复制")}">${COPY_ICON}</button></div>`}turn=[];last=0};
  const flush=()=>{if(tools.length&&first>S.shown){h+=`<details class="tools" id="tl-${first}"><summary>› ${tr("做了 {n} 个操作：",{n:tools.length})}${esc(tools[tools.length-1])}</summary>${tools.map(t=>`<div>${esc(t)}</div>`).join("")}</details>`}tools=[]};
  for(const e of S.chat){n++;
    if(e.who==="tool"){if(!tools.length)first=n;tools.push(said(e));continue}
    flush();
    if(e.who==="him")endTurn();
    if(e.who==="ai"&&e.text){turn.push(e.text);last=n}
    if(n<=S.shown)continue;const id=`id="m-${n}"`;
    if(e.who==="him")h+=(e.text?`<div class="msg him" ${id}>${esc(e.text)}</div>`:"")+(e.files?.length?`<div class="msg him-files">${tiles(e.files.map(f=>({f})))}</div>`:"");
    else if(e.who==="ai")h+=`<div class="msg ai md" ${id}>${md(e.text)}</div>`+outputTiles(e.text);
    else if(e.who==="error")h+=`<div class="msg err" ${id}>${esc(said(e))}${e.fix?.cap?`<button class="btn plain" style="margin:8px 0 0" data-cap="${esc(e.fix.cap)}">${tr("改上限")}</button>`:""}</div>`;
    else if(e.who==="note")h+=`<div class="msg note" ${id}>${esc(said(e))}</div>`;
  }
  flush();if(!S.running)endTurn();
  const gave=givenNow();if(gave.length)h+=gave.map(g=>(g.text?`<div class="msg him">${esc(g.text)}</div>`:"")+(g.files.length?`<div class="msg him-files">${tiles(g.files.map(f=>({f})))}</div>`:"")).join("")+`<div class="msg note" style="text-align:right">${S.running||Date.now()/1000-gave.at(-1).t<60?tr("送进去了，它做完手上这一步就读到"):tr("送进去了，但它停下之前没读到。要它看，请再发一次。")}</div>`;
  const p=pending.get();if(p)h+=`<div style="opacity:.55">${p.text?`<div class="msg him">${esc(p.text)}</div>`:""}${p.att?.length?`<div class="msg him-files">${tiles(p.att)}</div>`:""}</div><div class="msg note" style="text-align:right">${tr("发送中…")}</div>`;
  /* thinking (dots, stop button) only while it is really answering; held in his terminal or with work still running in
     the background, it is done answering: what he sends goes in beside that */
  if(S.running)h+=`<div class="working"><span class="dots"><i></i><i></i><i></i></span><span class="what">${tr("{ai} 正在做，可以先离开",{ai})}</span><span id="took">${took()}</span></div>`;
  else if(S.open==="open")h+=`<div class="msg note">${S.handover?tr("照你说的交接给新对话：等你在终端里退出这个对话就交接；或点输入框下面的气泡圈，再点「交接」现在就交。"):tr("这个对话也在你的终端里开着。可以在终端里接着说，也可以在这里发。")}</div>`;
  else if(S.open==="background")h+=`<div class="msg note">${S.handover?tr("照你说的交接给新对话：等它后台的事跑完就交接；或点输入框下面的气泡圈，再点「交接」现在就交。"):behind()}</div>`;
  else if(S.open==="asks")h+=`<div class="msg note">${tr("它停下来等你点「允许」或选一个答案：在终端里运行 {cmd} 打开它来回答。",{cmd:W.attach||""})}</div>`;
  /* what he sent and could not go at once: kept by the board and handed over together as soon as it can; why it waits is the board's answer (conversation.waits) */
  const why={working:tr("排队中，这一轮做完就发"),open:tr("排队中，等终端里的它空出来就发"),background:tr("排队中，等它后台的事做完就发"),asks:tr("排队中，等你回答了它问的就发"),unknown:tr("排队中，读不到 Claude 的对话列表，读到了就发")}[W.waits]||tr("排队中，马上就发");
  if(S.queue.length)h+=`<div class="queue">`+S.queue.map((q,i)=>`${q.text?`<div class="msg him">${esc(q.text)}</div>`:""}${q.files?.length?`<div class="msg him-files">${tiles(q.files.map(f=>({f})))}</div>`:""}<div class="qline"><span>${q.lost?tr("发到一半断了，不知道它收到没有；它没提到这句的话，点「撤回」再发一次"):why}</span><button data-unq="${esc(q.id)}">${tr("撤回")}</button></div>`).join("")+
    (S.queue.every(q=>q.lost)?"":S.running||W.waits==="asks"?`<button class="qnow" data-act="now">${tr("停下，先听这句")}</button>`:S.open&&W.waits?`<div class="msg note">${tr("不想等：点「撤回」，再在这里重新发，它会先问你要不要停掉占着它的事。")}</div>`:"")+`</div>`;
  }
  h+=`</div><div class="tobottom"><button data-act="bottom" aria-label="${tr("回到最底部")}"><svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 5v14M6 13l6 6 6-6"/></svg></button></div><div class="slash" id="slash" hidden></div>
  <div class="composer">${route()}${asks()||tip()}<div class="box"><div id="catts">${attsHTML()}</div><div id="cchip">${chipHTML()}</div><textarea id="say" rows="1" placeholder="${S.running?((S.with||{}).interject?tr("说点什么，它这一轮就读到"):tr("说点什么，这一轮做完就交给它")):tr("对 {ai} 说…",{ai})}" aria-label="${tr("输入要说的话")}"></textarea>
  <div class="acts"><button class="plus" ${chatP?`data-act="plus" aria-label="${tr("添加照片或文件")}"`:`data-look="add" aria-label="${tr("添加")}"`}><svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"><path d="M12 5v14M5 12h14"/></svg></button><span class="grow">${status({who:{ai:W.ai||ai,model:W.model,effort:W.effort,levels:W.takes_effort},quota:q&&{i:qi,pct:used,low:low(used)},L:S.proj.length,health:chatP?null:hring(),work:chatP?null:workShare()})}</span>
  ${S.running?`<button class="send stop" data-act="stop" aria-label="${tr("停下")}"><svg width="12" height="12" viewBox="0 0 14 14"><rect width="14" height="14" rx="2" fill="#fff"/></svg></button>`:""}
  <button class="send" data-act="send" aria-label="${S.running?((S.with||{}).interject?tr("插话"):tr("排队发送")):tr("发送")}"><svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="#fff" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"><path d="M12 19V5M5 12l7-7 7 7"/></svg></button></div></div></div></div>`;
  return h}
