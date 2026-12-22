/* what his clicks, typing and attachments do */
import {viewFile} from "./viewer.js";
import {openDoc} from "./docview.js";
import {sayTo, sayWhy} from "./say.js";
import {$, S, UPLOADING, WIDE, api, ask, compose, copyFailed, copyText, draft, esc, openPage, pending, sameWords, toast, tr} from "./core.js";
import {COPY_ICON, TURNS, addr, focusTask, openCap, openChatInfo, openQuota} from "./overview.js";
import {closeFull, openPrinciple, openPrinciples} from "./structure.js";
import {SH, closeSheet, openAdd, openCls, openMod, openPSettings, openSettings, openTask, sheet, showStructure} from "./sheets.js";
import {openRemote, phoneLater} from "./remote.js";
import {openAccounts} from "./accounts.js";
import {toggleIsland} from "./island.js";
import {openModel} from "./roles.js";
import {answerFeedback, openFeedback} from "./feedback.js";
import {openUpdate, rulerBack, seenUpdate} from "./update.js";
import {setGuide} from "./connect.js";
import {firstAI, openStart} from "./firstrun.js";
import {openUninstall} from "./uninstall.js";
import {loadChat, removeProject, render} from "./page.js";

/* one AI turn's whole text to the clipboard: the icon turns into a tick for a moment when it worked */
async function copyTurn(text,el){if(text==null)return;if(!await copyText(text))return copyFailed();
  el.innerHTML=`<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path d="M5 12l5 5L20 7"/></svg>`;el.classList.add("done");setTimeout(()=>{el.innerHTML=COPY_ICON;el.classList.remove("done")},1500)}
/* what stands in one text box, exactly */
async function copyBox(el){if(!await copyText(el.parentNode.querySelector("pre").textContent))return copyFailed();
  el.textContent=tr("已复制");setTimeout(()=>{el.textContent=tr("复制")},1500)}
export function settle(){const p=pending.get();if(!p)return;const after=S.chat.filter(e=>(e.t||0)>=p.t-1);
  if(after.some(e=>e.who==="him"&&sameWords(e.text,p.text))){pending.set(null);return}
  /* an error, or the turn stopped at his asking, before his line showed: it did not get there */
  if(after.some(e=>e.who==="error")||(!S.running&&after.some(e=>e.stopped)))return giveBack(p,tr("没送到，你的话放回输入框了。"));
  /* what this waits for: a Claude chat's record and its state come from Claude's own files and list, which can lag
     behind its start, so "not answering and his line not there" is only final after a while; 120 s is far past that
     lag. It also settles a line whose answer the page never heard (reloaded while sending). Without it a line could
     wait forever and block the next one (one line on its way at a time). */
  if(!S.running&&Date.now()/1000-p.t>120)after.some(e=>e.who==="him")?pending.set(null):giveBack(p,tr("没送到，你的话放回输入框了。"))}
/* ---------- events ----------
   One listener for the whole page: whatever carries data-task, data-mod, data-cls or data-doc opens its details, on any
   page and inside any sheet (rule 1: a thing can be tapped wherever it shows). A redraw changes no handler. */
export function setTab(k){if(SH.stack.length)return closeSheet().then(()=>setTab(k));if(S.full)return closeFull().then(()=>setTab(k));S.tab=k;go()}
/* every page he stops at is one step in the browser's history, so going back (the browser's, Safari's swipe, the edge
   swipe of the home-screen board) returns to the page he was on before, not one level up. n: how many such steps this
   page has made (none after a reload: then going back leaves the project, as before) */
function go(){if(location.hash!==addr())history.pushState({sd:0,n:(history.state?.n||0)+1},"",addr());render()}
const ACTS={home:()=>openPage(null),settings:()=>openSettings(),remote:openRemote,phlater:phoneLater,accounts:()=>openAccounts(),feedback:()=>openFeedback(),update:()=>openUpdate(),rulerback:rulerBack,uninstall:()=>openUninstall(),upseen:()=>{seenUpdate();render()},fbyes:()=>answerFeedback(true),fbno:()=>answerFeedback(false),frai:()=>firstAI(),frgo:()=>openStart(),add:openAdd,psettings:openPSettings,send,stop:stopAI,handover:handOver,plus:openPlus,editp:()=>{S.editP=!S.editP;render()},slash:()=>slashAll(!S.slashAll),
  chatinfo:openChatInfo,model:openModel,island:toggleIsland,now:sayNow,bottom:()=>{const m=$("#msgs");m.scrollTo({top:m.scrollHeight,behavior:"smooth"})},closefull:()=>history.back(),tostructure:()=>{const F=focusTask();showStructure(F&&F.modules?.length?{task:F.id}:null)},tohealth:()=>{S.sview="health";return setTab("structure")},hintro:()=>openPrinciples()};
document.addEventListener("touchstart",()=>{},{passive:true});  /* lets :active show a press on iOS */
/* the page itself never zooms (Safari ignores the viewport's user-scalable=no): only the module map zooms, by itself */
document.addEventListener("gesturestart",e=>e.preventDefault());
document.addEventListener("click",e=>{const el=e.target.closest("[data-act],[data-hf],[data-pr],[data-tab],[data-open],[data-task],[data-mod],[data-cls],[data-doc],[data-quota],[data-sk],[data-rmp],[data-unchip],[data-rmatt],[data-viewatt],[data-sv],[data-sf],[data-of],[data-unq],[data-back],[data-close],[data-cap],[data-cf],[data-cfall],[data-copy],[data-cbcopy],[data-home-guide]");
  if(!el||el.closest(".zoom"))return;const d=el.dataset;
  if("back" in d)return history.back();
  if("close" in d)return closeSheet();
  if("cbcopy" in d)return copyBox(el);
  if("copy" in d)return copyTurn(TURNS[+d.copy],el);
  if(d.homeGuide)return setGuide(d.homeGuide).then(render,e=>toast(e.message));
  if(d.act)return (ACTS[d.act]||(()=>{}))();
  if(d.tab)return setTab(d.tab);
  if(d.open){if(d.open===S.pid&&d.task)return openTask(d.task);if(d.open!==S.pid)openPage(d.open,"overview",d.task);return}
  if(d.task)return openTask(d.task);
  if(d.mod)return openMod(d.mod);
  if(d.cls)return openCls(d.cls);
  if(d.doc)return openDoc(d.doc);
  if(d.quota)return openQuota(+d.quota);
  if(d.cap)return openCap(d.cap);
  if(d.sv){S.sview=d.sv;return go()}
  if(d.cf){const f=S.cfold.open;f.has(d.cf)?f.delete(d.cf):f.add(d.cf);return render()}  /* a branch of the class tree folds or opens */
  if(d.cfall!==undefined){S.cfold.open=new Set(d.cfall?(S.proj.classes||[]).map(c=>c.id):[]);return render()}
  if(d.hf!==undefined){S.hfilter=d.hf===S.hfilter?"":d.hf;return render()}
  if(d.pr)return openPrinciple(+d.pr);
  if(d.of!==undefined){S.ofocus=d.of;return go()}
  if(d.sf!==undefined){const [k,v]=d.sf.split(":");S.sfilter=k==="task"?{task:v}:null;return render()}
  if(d.unq!==undefined)return unqueue(d.unq);
  if(d.sk){if(el.closest(".sheet"))closeSheet();return pickSkill(d.sk)}
  if(d.rmp)return removeProject(d.rmp).then(ok=>{if(ok&&!(S.home?.projects||[]).length){S.editP=false;render()}});
  if("unchip" in d){const c=compose.get();c.chip="";compose.set(c);refreshCompose();return $("#say")?.focus()}
  if(d.rmatt!==undefined){const c=compose.get(),i=+d.rmatt;if(i<c.att.length){c.att.splice(i,1);compose.set(c)}return refreshCompose()}
  if(d.viewatt)return viewAtt(d.viewatt)});
/* the list the 「/」 button opened closes on a tap anywhere but the list and the button (like any popover) */
document.addEventListener("click",e=>{if(S.slashAll&&!e.target.closest("#slash,[data-act='slash']"))slashAll(false)},true);
/* the composer's buttons never take the focus from the box, as in any chat app: the keyboard stays, and nothing moves
   between pressing and lifting (the tab bar comes back when typing ends, which would move the button away) */
document.addEventListener("pointerdown",e=>{if(e.target.closest(".composer .acts button,.tobottom button,[data-copy],[data-cbcopy]")&&document.activeElement?.id==="say")e.preventDefault()});
document.addEventListener("input",e=>{if(e.target.id==="say"){draft.set(e.target.value);grow(e.target);slashMenu()}});
document.addEventListener("keydown",e=>{const t=e.target;if(t.id!=="say")return;if(e.key==="Enter"&&(e.metaKey||e.ctrlKey)){e.preventDefault();send()}
  if(e.key==="Backspace"&&!t.value&&compose.get().chip){const c=compose.get();c.chip="";compose.set(c);refreshCompose()}});  /* backspace in an empty box removes the tag, as in Slack */
document.addEventListener("error",e=>{const i=e.target;if(i.tagName==="IMG"&&i.closest(".att"))i.closest(".att").classList.add("gone")},true);
/* the box stays above the keyboard: the page is as tall as what the keyboard leaves */
if(window.visualViewport&&!WIDE.matches){const vv=window.visualViewport;/* the keyboard shrinks and moves the visible area; the page follows it once Safari says so. A web page is told nothing
   before the keyboard moves (an app is told its height, time and curve), so guessing ahead made the page fly up a
   whole screen (lesson 57, twice): don't guess. Where Safari supports interactive-widget=resizes-content (the viewport
   tag above), Safari itself shrinks the page with the keyboard and this only follows. The visible area also moves while the whole
   page bounces at its top (no field being typed in, so no keyboard): following that moved the page against his finger */
const typing=()=>document.activeElement?.matches?.("input,textarea,[contenteditable]");
const fit=()=>{const a=$("#app");a.style.height=vv.height+"px";a.style.transform=vv.offsetTop&&typing()?`translateY(${vv.offsetTop}px)`:"";a.classList.toggle("kb",!!typing())};vv.addEventListener("resize",fit);vv.addEventListener("scroll",fit)
/* typing starts or ends: the tab bar slides away or back with the keyboard (focus moving between two fields is not an end) */
document.addEventListener("focusin",fit);vv.addEventListener("resize",placeSlash);document.addEventListener("focusout",()=>setTimeout(fit,0))}
export function grow(t){t.style.height="auto";t.style.height=Math.min(t.scrollHeight,140)+"px"}
/* like any chat app: pressing send moves the words out of the box at once; if they are not accepted they come back in front of whatever he typed since */
function giveBack(p,why){pending.set(null);const d=draft.get(),w=p.words??p.text;draft.set(d&&w?w+"\n"+d:w||d);
  const c=compose.get();if(!c.chip&&p.chip)c.chip=p.chip;c.att=(p.att||[]).concat(c.att);compose.set(c);
  const t=$("#say");if(t){t.value=draft.get();grow(t)}refreshCompose();render();if(why)toast(why)}
/* slash commands, as in a terminal or Slack: typing "/" lists flow's skills; picking one only fills "/plan " in, he goes on writing and sends himself */
/* the skills, their short names and lines for him, and their groups come from the board (skills.json) */
const allSkills=()=>(S.proj?.skills||[]).flatMap(g=>g.skills);
const skillName=n=>{const k=allSkills().find(x=>x.id===n);return k?tr(k.name):n};
const skillDesc=n=>{const k=allSkills().find(x=>x.id===n);return k&&k.desc?tr(k.desc):""};
/* a skill he picked shows as a tag at the start of the box; what is sent is still "/plan <his words>" */
function pickSkill(n){slashAll(false);const c=compose.get();c.chip=n;compose.set(c);const t=$("#say");if(t&&/^\/[a-z-]*$/.test(t.value)){t.value="";draft.set("");grow(t)}$("#slash")&&($("#slash").hidden=true);refreshCompose();t?.focus()}
/* one skill list: typing "/x" lists the skills starting so (flat); the 「/」 button (S.slashAll) lists all of them in
   groups; anything else closes it. Recomputed after every render, so it never depends on what the page redrew. */
function slashAll(on){S.slashAll=on;$("[data-act='slash']")?.classList.toggle("on",on);slashMenu()}
export function slashMenu(){const t=$("#say"),box=$("#slash");if(!t||!box)return;const m=t.value.match(/^\/([a-z-]*)$/),skills=allSkills().map(k=>k.id);
  const row=n=>`<button class="row" data-sk="${n}"><div class="main"><div class="t">${esc(skillName(n))} <span style="color:var(--sub);font-weight:400">/${n}</span></div><div class="s">${esc(skillDesc(n))}</div></div></button>`;
  const list=m?skills.filter(n=>n.startsWith(m[1])):[];
  if(list.length)box.innerHTML=list.map(row).join("");
  else if(S.slashAll)box.innerHTML=(S.proj?.skills||[]).map(g=>(g.name?`<div class="sec">${esc(tr(g.name))}</div>`:"")+g.skills.map(k=>row(k.id)).join("")).join("");
  else{box.hidden=true;return}
  box.hidden=false;placeSlash()}
/* just above the composer card and as wide as it, within the space visible above it (the page follows the visible
   area while typing: #app's own box), so the list scrolls inside and the composer stays where it is */
function placeSlash(){const box=$("#slash"),c=$(".composer .box"),app=$("#app"),top=$(".isle")||$(".nav");if(!box||box.hidden||!c||!app)return;
  const A=app.getBoundingClientRect(),C=c.getBoundingClientRect(),T=top?top.getBoundingClientRect().bottom:A.top;
  box.style.left=(C.left-A.left)+"px";box.style.width=C.width+"px";box.style.bottom=(A.bottom-C.top+6)+"px";box.style.maxHeight=Math.max(120,Math.min(420,C.top-T-12))+"px"}
/* 「＋」 opens the phone's own picker at once (photo library, camera, files), as the ChatGPT and Claude web pages do; a
   sheet of our own before it only repeated the same choices (he: 「这样重复了」). It is told which kinds the developer
   AI can see (accepts), so the phone greys out the rest and turns library photos into a kind it can see */
function openPlus(){const i=document.createElement("input");i.type="file";i.multiple=true;i.accept=accepts();
  i.onchange=()=>addFiles([...i.files]);i.click()}
/* the rules for attachments are the board's (home.UPLOADS): how big, how many, how long kept, how a stored one is named, which are pictures */
const UP=()=>(S.proj&&S.proj.uploads)||{max:0,days:0,count:0,name:"^$",images:{}};
const ext=f=>(((f||"").match(/\.[^.\/]+$/)||[""])[0]).toLowerCase();
const isImg=f=>ext(f) in UP().images;
const shownName=f=>((f||"").match(new RegExp(UP().name))||[])[1]||f||"";
/* kept for a while on his computer (home.py), then gone: known from the date in the stored name */
const expired=f=>{const m=(f||"").match(/^(\d{4})(\d\d)(\d\d)-/);return !!m&&Date.now()-new Date(+m[1],m[2]-1,+m[3])>UP().days*86400e3};
export function tiles(list,rm){return `<div class="atts">`+list.map((a,i)=>{const u=a.f?`/api/file?p=${encodeURIComponent(S.pid)}&f=${encodeURIComponent(a.f)}`:"";
  const body=a.up?`<span class="spin"></span>`:isImg(a.f)?`<a data-viewatt="${esc(a.f)}"><img src="${u}" alt="${esc(shownName(a.f))}" loading="lazy"></a>`:`<a class="afile" data-viewatt="${esc(a.f)}"><b>${esc(((shownName(a.f).match(/\.([^.]+)$/)||[])[1]||"?").toUpperCase().slice(0,4))}</b><span>${esc(shownName(a.f))}</span></a>`;
  return `<span class="att${a.f&&expired(a.f)?" gone":""}" data-gone="${tr("已过期")}">${body}${rm?`<button class="x" data-rmatt="${i}" aria-label="${tr("拿掉")}">✕</button>`:""}</span>`}).join("")+`</div>`}
export function attsHTML(){const c=compose.get();const l=c.att.concat(UPLOADING);return l.length?tiles(l,true):""}
/* the kinds of attachment the page tells apart, the same words as ais.json's reads: each with its name for him and
   what the phone's picker is told for it. A file is of the kind its name says; text only when its ending or its type
   says text, so a Word file or an unknown one is no kind at all and can never be added (he: 「不支持的文件你就直接不要」) */
const TEXT_EXT="txt md markdown json jsonl py js mjs cjs ts tsx jsx html htm css scss less csv tsv yaml yml toml xml svg sh zsh bash fish log ini cfg conf env sql rb go rs java kt kts swift c h cc cpp hpp cs php lua r pl dart vue graphql proto gradle".split(" ");
export const KINDS=()=>({text:{name:tr("文字和代码"),accept:"text/*,"+TEXT_EXT.map(x=>"."+x).join(",")},pdf:{name:"PDF",accept:"application/pdf,.pdf"},
  image:{name:tr("图片"),accept:[...new Set(Object.values(UP().images))].join(",")},heic:{name:tr("HEIC 照片"),accept:"image/heic,image/heif,.heic,.heif"},
  sound:{name:tr("录音"),accept:"audio/*"},video:{name:tr("视频"),accept:"video/*"},archive:{name:tr("压缩包"),accept:".zip,.rar,.7z,.tar,.gz,.tgz,.bz2,.xz"}});
function fileKind(name,type){const x=(((name||"").match(/\.([^.\/]+)$/)||[])[1]||"").toLowerCase();
  return ("."+x) in UP().images?"image":x==="pdf"?"pdf":/^(heic|heif)$/.test(x)?"heic"
    :/^(mp3|m4a|wav|aac|flac|ogg|opus|aiff?|caf|amr)$/.test(x)?"sound":/^(mp4|mov|m4v|webm|avi|mkv|3gp)$/.test(x)?"video"
    :/^(zip|rar|7z|tar|gz|tgz|bz2|xz)$/.test(x)?"archive":TEXT_EXT.includes(x)||/^text\//.test(type||"")?"text":""}
/* what the developer AI can see (its entry's reads, from the board): the only list that decides */
const reads=()=>(S.proj&&S.proj.reads)||["text"];
const accepts=()=>reads().map(k=>(KINDS()[k]||{}).accept).filter(Boolean).join(",");
export function chipHTML(){const c=compose.get();return c.chip?`<span class="chip">${esc(skillName(c.chip))}<button data-unchip aria-label="${tr("不用这个技能")}">✕</button></span>`:""}
function refreshCompose(){const a=$("#catts"),c=$("#cchip");if(a)a.innerHTML=attsHTML();if(c)c.innerHTML=chipHTML()}
/* an attachment opens inside the board, like a picture in a chat app: a new window (the phone's home-screen board
   opens it in Safari) may not carry the board's sign-in and would show the token page instead */
function viewAtt(f){viewFile("file",f,shownName(f))}
async function addFiles(files){
  for(const file of files){
    if(compose.get().att.length+UPLOADING.length>=UP().count){toast(tr("一次最多 {n} 个附件。",{n:UP().count}));break}
    /* checked again: a computer's file window can switch to all files */
    if(!reads().includes(fileKind(file.name,file.type))){const P=S.proj||{};toast(tr("{ai} 看不了「{name}」这种文件，没加上。",{ai:(P.ais||{})[P.ai]||P.ai,name:file.name}));continue}
    if(file.size>UP().max){toast(tr("「{name}」超过 {mb}MB，没加上。",{name:file.name,mb:Math.round(UP().max/1048576)}));continue}
    const u={up:true};UPLOADING.push(u);refreshCompose();
    try{const r=await fetch(`/api/upload?p=${encodeURIComponent(S.pid)}&name=${encodeURIComponent(file.name)}`,{method:"POST",headers:{"X-Flow-Board":"1","Content-Type":"application/octet-stream"},body:file});
      if(r.status===401){location.reload();return}
      const j=await r.json().catch(()=>({}));if(!r.ok)throw new Error(j.key?tr(j.key,j.vars):j.error||("HTTP "+r.status));
      const c=compose.get();c.att.push({f:j.f});compose.set(c)}
    catch(e){toast(tr("没传上去：")+e.message)}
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
async function send(){
  const t=$("#say");const words=(t?.value||"").trim(),c=compose.get();if(!words&&!c.chip&&!c.att.length)return;
  if(UPLOADING.length)return toast(tr("附件还在上传，等它传完再发。"));
  if(pending.get())return toast(tr("上一句还在发送，等它出现在对话里再发。"));  /* one line on its way at a time, like the AI: one turn at a time */
  const text=c.chip?("/"+c.chip+(words?" "+words:"")):words;  /* as the chat will show it */
  const p={text,words,chip:c.chip,att:c.att,t:Date.now()/1000};
  pending.set(p);draft.set("");compose.set(null);t.value="";grow(t);refreshCompose();render(true);  /* his own line: go to the end, as chat apps do */
  try{const r=await sayTo(text,c.att.map(a=>a.f));
    if(r==="declined")return giveBack(p,"");
    if(r==="queued"){pending.set(null);await loadChat();return}
    if(r!=="ok"){giveBack(p,sayWhy(r));return loadChat()}
    S.running=true;render();await loadChat()}catch(e){giveBack(p,tr("没发出去：")+e.message)}}
async function unqueue(i){try{await api("/api/queue",{p:S.pid,drop:i});await loadChat()}catch(e){toast(e.message)}}
/* 「停下，先听这句」: stop this round; what is queued goes to it as soon as it has stopped */
async function sayNow(){try{const r=await api("/api/queue",{p:S.pid,now:true});toast(r.result==="not stopped"?tr("没停下来：Claude 还在做。过一会儿再点一次，或在终端里停它"):tr("正在停下，停好就把排队的话交给它"))}catch(e){toast(e.message)}}
/* 「交接」: the old chat ends and a new one continues from the project files at once (rules: Changing chats) */
async function handOver(){
  if(!await ask(tr("交接给一个新对话？它会先读项目文件，接着做没做完的任务；这个对话的内容都留着。"),tr("交接")))return;
  try{let r=await api("/api/handover",{p:S.pid});
    if(r.result==="open"||r.result==="background"){if(!await ask(r.result==="open"?tr("这个对话正在你的终端里开着。交接会把终端里的它关掉（内容都在）。要交接吗？"):tr("它在后台还有事在跑。交接会先停掉这些事。要交接吗？"),tr("交接")))return;r=await api("/api/handover",{p:S.pid,take:true})}
    if(r.result==="unsent"){closeSheet();await loadChat(true)}
    if(r.result!=="ok")return toast(sayWhy(r.result));
    closeSheet();await loadChat(true);toast(tr("已交接，新对话正在接手"))}catch(e){toast(e.message)}}
async function stopAI(){try{const r=await api("/api/stop",{p:S.pid});toast(r.result==="not stopped"?tr("没停下来：Claude 还在做。过一会儿再点一次，或在终端里停它"):tr("正在停下…"))}catch(e){toast(e.message)}}
