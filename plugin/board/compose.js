/* the box he writes in: words, a skill, attachments, sending, stopping, and what waits in the queue */
import {$, api, compose, draft, esc, pending, S, sameWords, UPLOADING, WIDE} from "./core.js";
import {tr} from "./words.js";
import {allSkills, ask, skillName, toast} from "./bits.js";
import {closeSheet, sheet} from "./sheet.js";
import {loadChat, refresh, render} from "./data.js";
import {sayTo, sayWhy} from "./say.js";
import {setTab} from "./nav.js";
import {viewFile} from "./viewer.js";
import {fileKind, KINDS, shownName, tiles, UP} from "./kinds.js";

/* what the board put into a chat at work and the chat does not show yet: its AI writes his words down where it reads them, after
   the step at hand. They are there, so they hold up nothing: he can send the next */
export const givenNow=()=>(S.with?.given||[]).filter(g=>!S.chat.some(e=>e.who==="him"&&(e.t||0)>=g.t-1&&sameWords(e.text||"",g.text)));
/* a button's words (goPlan) never were in the box, so they do not go back there */
const lost=p=>p.words===""&&!p.chip&&!p.att?.length?tr("没送到，请再点一次按钮。"):tr("没送到，你的话放回输入框了。");
export function settle(){const p=pending.get();if(!p)return;const after=S.chat.filter(e=>(e.t||0)>=p.t-1);
  if(givenNow().some(g=>sameWords(g.text,p.text))||after.some(e=>e.who==="him"&&sameWords(e.text,p.text))){pending.set(null);return}
  /* an error, or the turn stopped at his asking, before his line showed: it did not get there */
  if(after.some(e=>e.who==="error")||(!S.running&&after.some(e=>e.stopped)))return giveBack(p,lost(p));
  /* what this waits for: a Claude chat's record and its state come from Claude's own files and list, which can lag
     behind its start, so "not answering and his line not there" is only final after a while; 120 s is far past that
     lag. It also settles a line whose answer the page never heard (reloaded while sending). Without it a line could
     wait forever and block the next one (one line on its way at a time). */
  if(!S.running&&Date.now()/1000-p.t>120)after.some(e=>e.who==="him")?pending.set(null):giveBack(p,lost(p))}
/* the whole list of skills (「＋」 → 「技能」) closes on a tap anywhere but the list (like any popover) */
document.addEventListener("click",e=>{if(S.slashAll&&!e.target.closest("#slash"))slashAll(false)},true);
/* the composer's buttons never take the focus from the box, as in any chat app: the keyboard stays, and nothing moves
   between pressing and lifting (the tab bar comes back when typing ends, which would move the button away) */
document.addEventListener("pointerdown",e=>{if(e.target.closest(".composer .acts button,.asks,.tip,.course,.tobottom button,[data-copy],[data-cbcopy]")&&document.activeElement?.id==="say")e.preventDefault()});
document.addEventListener("input",e=>{if(e.target.id==="say"){draft.set(e.target.value);grow(e.target);slashMenu()}});
document.addEventListener("keydown",e=>{const t=e.target;if(t.id!=="say")return;if(e.key==="Enter"&&(e.metaKey||e.ctrlKey)){e.preventDefault();send()}
  if(e.key==="Backspace"&&!t.value&&compose.get().chip){dropChip()}});  /* backspace in an empty box removes the tag, as in Slack */
export function grow(t){t.style.height="auto";t.style.height=Math.min(t.scrollHeight,140)+"px"}
/* like any chat app: pressing send moves the words out of the box at once; if they are not accepted they come back in front of whatever he typed since */
function giveBack(p,why){pending.set(null);const d=draft.get(),w=p.words??p.text;draft.set(d&&w?w+"\n"+d:w||d);
  const c=compose.get();if(!c.chip&&p.chip)c.chip=p.chip;c.att=(p.att||[]).concat(c.att);compose.set(c);
  const t=$("#say");if(t){t.value=draft.get();grow(t)}refreshCompose();render();if(why)toast(why)}
/* another page puts a line in the box for him to go on writing (a task's 「去对话里说这件事」): in front of what he had begun, never over it.
   On a phone the box is not entered for him: an iPhone opens no keyboard for a program, and the page would make room for one that never comes */
export function fillBox(text){const t=$("#say");if(!t)return;const d=t.value.trim();t.value=d?text+"\n"+t.value:text;draft.set(t.value);grow(t);if(WIDE.matches)t.focus()}
/* slash commands, as in a terminal or Slack: typing "/" lists flow's skills; picking one only fills "/plan " in, he goes on writing and sends himself */
/* the skills, their short names and lines for him, and their groups come from the board (skills.json) */
const skillDesc=n=>{const k=allSkills().find(x=>x.id===n);return k&&k.desc?tr(k.desc):""};
/* a skill he picked shows as a tag above his words; what is sent is still "/plan <his words>" */
export function pickSkill(n){slashAll(false);const c=compose.get();c.chip=n;compose.set(c);const t=$("#say");if(t&&/^\/[a-z-]*$/.test(t.value)){t.value="";draft.set("");grow(t)}$("#slash")&&($("#slash").hidden=true);refreshCompose();t?.focus()}
/* one skill list: typing "/x" lists the skills starting so (flat); 「＋」 → 「技能」 (S.slashAll) lists all of them in
   groups; anything else closes it. Recomputed after every render, so it never depends on what the page redrew. */
export function slashAll(on){S.slashAll=on;slashMenu()}
export function slashMenu(){const t=$("#say"),box=$("#slash");if(!t||!box)return;const m=t.value.match(/^\/([a-z-]*)$/),skills=allSkills().map(k=>k.id);
  const row=n=>`<button class="row" data-sk="${n}"><div class="main"><div class="t">${esc(skillName(n))} <span style="color:var(--sub);font-weight:400">/${n}</span></div><div class="s">${esc(skillDesc(n))}</div></div></button>`;
  const list=m?skills.filter(n=>n.startsWith(m[1])):[];
  if(list.length)box.innerHTML=list.map(row).join("");
  else if(S.slashAll)box.innerHTML=(S.proj?.skills||[]).map(g=>(g.name?`<div class="sec">${esc(tr(g.name))}</div>`:"")+g.skills.map(k=>row(k.id)).join("")).join("");
  else{box.hidden=true;return}
  box.hidden=false;placeSlash()}
/* just above the composer card and as wide as it, within the space visible above it (the page follows the visible
   area while typing: #app's own box), so the list scrolls inside and the composer stays where it is */
export function placeSlash(){const box=$("#slash"),c=$(".composer .box"),app=$("#app"),top=$(".chat");if(!box||box.hidden||!c||!app)return;
  const A=app.getBoundingClientRect(),C=c.getBoundingClientRect(),T=top?top.getBoundingClientRect().top:A.top;
  box.style.left=(C.left-A.left)+"px";box.style.width=C.width+"px";box.style.bottom=(A.bottom-C.top+6)+"px";box.style.maxHeight=Math.max(120,Math.min(420,C.top-T-12))+"px"}
/* 「＋」: what can go with his words, a photo or file or one of flow's skills (a chat project has no skills: there 「＋」 is openPlus itself). Photos last, right above 「＋」: the phone's own menu opens where his finger was */
export const openPut=from=>sheet(tr("添加"),`<div class="group">${[["slash",tr("技能"),tr("挑一套做法，例如查进度；打「/」也会列出来")],["plus",tr("照片或文件"),tr("和你的话一起发给它")]].map(([a,t,s])=>`<button class="row" data-act="${a}"><div class="main"><div class="t">${t}</div><div class="s">${s}</div></div><span class="chev">›</span></button>`).join("")}</div>`,null,{small:from});
/* the phone's own picker at once (photo library, camera, files), as the ChatGPT and Claude web pages do: straight from his tap, or an
   iPhone does not open it. got(files): what he picked. One control for every place, always in the page: one that nothing holds on to is
   cleared by an iPhone while he is still picking, and what he picked is lost without a word (tests/iphone_walk.py) */
const PICK=document.createElement("input");PICK.type="file";PICK.multiple=true;PICK.hidden=true;PICK.id="pick";document.body.append(PICK);
export function pickFiles(accept,got){PICK.accept=accept;PICK.value="";PICK.onchange=()=>got([...PICK.files]);PICK.click()}
/* with his words: told which kinds the developer AI can see (accepts), so the phone greys out the rest and turns library photos into a kind it can see */
export function openPlus(){pickFiles(accepts(),addFiles);closeSheet()}
export function attsHTML(){const c=compose.get();const l=c.att.concat(UPLOADING);return l.length?tiles(l,true):""}
/* what the developer AI can see (its entry's reads, from the board): the only list that decides */
const reads=()=>(S.proj&&S.proj.reads)||["text"];
const accepts=()=>reads().map(k=>(KINDS()[k]||{}).accept).filter(Boolean).join(",");
export function dropChip(){const c=compose.get();c.chip="";compose.set(c);refreshCompose()}
export function dropAtt(i){const c=compose.get();if(i<c.att.length){c.att.splice(i,1);compose.set(c)}refreshCompose()}
export function chipHTML(){const c=compose.get();return c.chip?`<span class="chip">${esc(skillName(c.chip))}<button data-unchip aria-label="${tr("不用这个技能")}">✕</button></span>`:""}
export function refreshCompose(){const a=$("#catts"),c=$("#cchip");if(a)a.innerHTML=attsHTML();if(c)c.innerHTML=chipHTML()}
/* an attachment opens inside the board, like a picture in a chat app: a new window (the phone's home-screen board
   opens it in Safari) may not carry the board's sign-in and would show the token page instead */
export function viewAtt(f){viewFile("file",f,shownName(f))}
/* may this file be given to the project's AI: its kind (checked again: a computer's file window can switch to all files)
   and its size; if not, he is told. anyKind: what he puts into a chat project is not held to the kinds (flow/overview.md) */
export function fits(file,anyKind){const P=S.proj||{},no=t=>{toast(t);return false};
  if(!anyKind&&!reads().includes(fileKind(file.name,file.type)))return no(tr("{ai} 看不了「{name}」这种文件，没加上。",{ai:(P.ais||{})[P.ai]||P.ai,name:file.name}));
  return file.size<=UP().max||no(tr("「{name}」超过 {mb}MB，没加上。",{name:file.name,mb:Math.round(UP().max/1048576)}))}
/* the one way a file of his goes to the board: what it answered, or null (he was told why) */
export async function sendFile(path,file){
  try{const r=await fetch(`${path}?p=${encodeURIComponent(S.pid)}&name=${encodeURIComponent(file.name)}`,{method:"POST",headers:{"X-Flow-Board":"1","Content-Type":"application/octet-stream"},body:file});
    if(r.status===401){location.reload();return null}
    const j=await r.json().catch(()=>({}));if(!r.ok)throw new Error(j.key?tr(j.key,j.vars):j.error||("HTTP "+r.status));return j}
  catch(e){toast(tr("没传上去：")+e.message);return null}}
async function addFiles(files){
  for(const file of files){
    if(compose.get().att.length+UPLOADING.length>=UP().count){toast(tr("一次最多 {n} 个附件。",{n:UP().count}));break}
    /* checked again: a computer's file window can switch to all files */
    if(!fits(file))continue;
    const u={up:true};UPLOADING.push(u);refreshCompose();
    try{const j=await sendFile("/api/upload",file);if(j){const c=compose.get();c.att.push({f:j.f});compose.set(c)}}
    finally{UPLOADING.splice(UPLOADING.indexOf(u),1);refreshCompose()}}}
/* a file or a picture dragged from the computer onto the chat is added as an attachment, the same way as 「＋」 (same
   kinds, size and count); a pasted one too (⌘V a screenshot into the box), as the ChatGPT and Claude web pages do.
   A file dropped anywhere else is ignored, never opened in place of the board. */
const hasFiles=e=>[...(e.dataTransfer?.types||[])].includes("Files");
const dropZone=e=>$("#say")?e.target.closest?.(".dmid,.chat"):null;
/* the 「松手就加进来」 cover sits on the page itself, over the chat: the chat is redrawn while he drags and would lose a mark put on it */
let over=null,mask=null;
const overZone=z=>{if(z===over)return;over=z;if(!z)return mask?.remove(),mask=null;
  if(!mask){mask=document.createElement("div");mask.className="dropmask";mask.textContent=tr("松手就加进来");document.body.append(mask)}
  const r=z.getBoundingClientRect();Object.assign(mask.style,{left:r.left+"px",top:r.top+"px",width:r.width+"px",height:r.height+"px"})};
document.addEventListener("dragover",e=>{if(!hasFiles(e))return;e.preventDefault();const z=dropZone(e);e.dataTransfer.dropEffect=z?"copy":"none";overZone(z)});
document.addEventListener("dragleave",e=>{if(over&&!e.relatedTarget)overZone(null)});  /* none: the drag left the window */
document.addEventListener("drop",e=>{if(!hasFiles(e))return;e.preventDefault();const z=dropZone(e);overZone(null);if(z)addFiles([...e.dataTransfer.files])});
document.addEventListener("paste",e=>{const fs=[...(e.clipboardData?.files||[])];if(!fs.length||!e.target.closest?.(".composer"))return;e.preventDefault();addFiles(fs)});
/* send works while it answers too: then the board keeps his words and hands them over when this round ends, the way
   Claude Code queues what he types while it works */
export async function send(){
  const t=$("#say");const words=(t?.value||"").trim(),c=compose.get();if(!words&&!c.chip&&!c.att.length)return;
  if(UPLOADING.length)return toast(tr("附件还在上传，等它传完再发。"));
  if(pending.get())return toast(tr("上一句还在发送，等它出现在对话里再发。"));  /* one line on its way at a time, like the AI: one turn at a time */
  const text=c.chip?("/"+c.chip+(words?" "+words:"")):words;  /* as the chat will show it */
  const p={text,words,chip:c.chip,att:c.att,t:Date.now()/1000};
  draft.set("");compose.set(null);t.value="";grow(t);refreshCompose();return deliver(p)}
/* one line of his on its way: shown at once, given back when it did not get there. Then the project is read before the chat: his line in the chat ends the wait,
   and a button whose words it was would stand there again for a moment, by what the task was before */
async function deliver(p){pending.set(p);render(true);  /* his own line: go to the end, as chat apps do */
  try{const r=await sayTo(p.text,p.att.map(a=>a.f));
    if(r==="declined")return giveBack(p,"");
    if(r==="queued"){pending.set(null);await loadChat();return}
    if(r!=="ok"){giveBack(p,sayWhy(r));return loadChat()}
    S.running=true;render();await refresh()}catch(e){giveBack(p,tr("没发出去：")+e.message)}}
/* what the button beside what waits for him says for him: the words the rules know (RULES.md, the rows of skills do and plan; skill done). One task or
   several of one kind, named in the order they are to be built. What he has begun to write stays in the box */
export const goText=ts=>{const t=ts.map(x=>x.title).join(tr("」「"));return ts[0].wishes?tr("说完了，更新方案：「{t}」",{t}):ts[0].state==="awaiting-acceptance"?tr("收：「{t}」",{t}):tr("开工：「{t}」",{t})};
/* on its way, or in the round being answered now, whatever he said after it (5 s: the round is seen a moment after his words) */
const under=()=>[pending.get(),...S.queue,...givenNow(),...(S.running?S.chat.filter(e=>e.who==="him"&&(e.t||0)*1000>=S.began-5000):[])].filter(Boolean).map(e=>e.text||"");
const onItsWay=x=>under().some(y=>sameWords(y,x));
/* a button's words for this task are, sent for it alone or with others */
export const going=t=>{const [head,tail]=goText([{...t,title:"\n"}]).split("\n");
  return under().map(x=>x.trim()).some(x=>x.startsWith(head)&&x.endsWith(tail)&&x.slice(head.length,x.length-tail.length).split(tr("」「")).some(y=>sameWords(y,t.title)))};
const listed=ts=>ts.map((x,i)=>`\n${i+1}. ${x.title}`).join("");
export function goPlan(ids){const ts=ids.split(",").map(i=>S.proj.tasks.find(x=>x.id===i)).filter(Boolean);if(!ts.length)return;const [t]=ts;
  return sayFor(goText(ts),t.wishes?null:t.state==="awaiting-acceptance"?ts.length>1?[tr("{n} 件都收下？没试过的也会一起收，以后还能退回：",{n:ts.length})+listed(ts),tr("全部收下")]:[tr("收下「{t}」？AI 会把它合进主线，记一个版本；以后还能退回。",{t:t.title}),tr("收下")]:
    ts.length>1?[tr("{n} 份都开工？照这个先后，一件做完再做下一件：",{n:ts.length})+listed(ts),tr("全部开工")]:[tr("照现在这份方案开工？「{t}」",{t:t.title}),tr("开工")])}
/* to where he talks, whatever page or sheet he is on: on a phone the chat is a page of its own, else it stands beside */
export const toChat=()=>WIDE.matches?closeSheet():setTab("chat");
/* a button's words, sent for him: after his yes (q: the question, its button) when there is one to ask */
export async function sayFor(text,q){if(q&&!await ask(...q))return;
  if(pending.get())return toast(tr("上一句还在发送，等它出现在对话里再发。"));
  await toChat();if(!onItsWay(text))return deliver({text,words:"",att:[],t:Date.now()/1000})}
/* 「有地方不对」: which task it is stands in the box, what is wrong he writes himself */
export async function wrong(id){const t=S.proj.tasks.find(x=>x.id===id);if(!t)return;await toChat();fillBox(tr("「{t}」有地方不对：",{t:t.title}));toast(tr("写哪里不对，再发出去。它会先写好怎么改，你看过再开工。"))}
export async function unqueue(i){const q=S.queue.find(x=>x.id===i);  /* back into the box, to change or send again */
  try{const r=await api("/api/queue",{p:S.pid,drop:i});if(r.result==="gone")toast(tr("已经交给它了，撤不回来"));else if(q)giveBack({text:q.text,att:(q.files||[]).map(f=>({f}))},"");await loadChat()}catch(e){toast(e.message)}}
/* 「停下，先听这句」: stop this round; what is queued goes to it as soon as it has stopped */
export async function sayNow(){try{const r=await api("/api/queue",{p:S.pid,now:true});toast(r.result==="not stopped"?tr("没停下来：Claude 还在做。过一会儿再点一次，或在终端里停它"):tr("正在停下，停好就把排队的话交给它"))}catch(e){toast(e.message)}}
export async function stopAI(){try{const r=await api("/api/stop",{p:S.pid});toast(r.result==="not stopped"?tr("没停下来：Claude 还在做。过一会儿再点一次，或在终端里停它"):tr("正在停下…"))}catch(e){toast(e.message)}}
