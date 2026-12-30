/* what a tap does: one listener for the whole page, and the page following the keyboard */
import {$, draft, S, WIDE} from "./core.js";
import {openPage} from "./opening.js";
import {openPrinciple, openPrinciples} from "./principles.js";
import {tr} from "./words.js";
import {ask, copyFailed, copyText, toast} from "./bits.js";
import {render} from "./data.js";
import {closeSheet, SH} from "./sheet.js";
import {focusTask, go, setTab, showStructure} from "./nav.js";
import {openDoc, openFile} from "./docview.js";
import {openAccounts} from "./accounts.js";
import {openCls, openMod, pickTask} from "./cards.js";
import {handOver, openChatInfo, openLength, openTasks} from "./chatinfo.js";
import {dropAtt, dropChip, fillBox, goPlan, openPlus, openPut, pickSkill, placeSlash, sayFor, sayNow, send, slashAll, stopAI, unqueue, viewAtt, wrong} from "./compose.js";
import {setGuide} from "./connect.js";
import {answerFeedback, openFeedback} from "./feedback.js";
import {firstAI, openStart, startFresh} from "./firstrun.js";
import {answer, course, demo, HEALTH, openFeatures} from "./guide.js";
import {begin} from "./lesson.js";
import {openNotices} from "./notices.js";
import {openHealth} from "./health.js";
import {openKey, openVital} from "./longrun.js";
import {openBackup} from "./backup.js";
import {openCap} from "./paid.js";
import {openAdd} from "./add.js";
import {openPSettings, removeProject} from "./psettings.js";
import {openQuota} from "./quota.js";
import {openRemote, phoneLater} from "./remote.js";
import {openPick} from "./roles.js";
import {openSettings} from "./settings.js";
import {openLanguage} from "./language.js";
import {foldClass, foldClasses} from "./structure.js";
import {copyTurn, openAsks, openAsksAll} from "./talk.js";
import {openTask} from "./task.js";
import {openMove, openMoveIn, openMoveOut} from "./moving.js";
import {openUninstall} from "./uninstall.js";
import {openNews, openUpdate, rulerBack, seenUpdate} from "./update.js";

/* what stands in one text box, exactly */
async function copyBox(el){if(!await copyText(el.parentNode.querySelector("pre").textContent))return copyFailed();
  el.textContent=tr("已复制");setTimeout(()=>{el.textContent=tr("复制")},1500)}
const ACTS={home:()=>openPage(null),settings:()=>openSettings(),remote:openRemote,phlater:()=>{answer("phone","no");phoneLater()},accounts:()=>openAccounts(),feedback:()=>openFeedback(),update:()=>openUpdate(),rulerback:rulerBack,uninstall:()=>openUninstall(),language:()=>openLanguage(),move:()=>openMove(),movein:()=>openMoveIn(),moveout:()=>openMoveOut(),fresh:()=>{startFresh();render()},upseen:seenUpdate,news:openNews,fbyes:()=>answerFeedback(true),fbno:()=>answerFeedback(false),frai:()=>firstAI(),frgo:()=>openStart(),add:openAdd,psettings:openPSettings,send,stop:stopAI,handover:handOver,plus:openPlus,editp:()=>{S.editP=!S.editP;render()},slash:()=>closeSheet().then(()=>slashAll(true)),
  chatinfo:openChatInfo,notices:()=>openNotices(),asknotices:()=>openNotices(true),now:sayNow,bottom:()=>{const m=$("#msgs");m.scrollTo({top:m.scrollHeight,behavior:"smooth"})},closefull:()=>history.back(),tostructure:()=>{const F=focusTask();showStructure(F&&F.modules?.length?{task:F.id}:null)},tohealth:()=>{S.sview="health";return setTab("structure")},hintro:()=>openPrinciples(),backup:()=>openBackup(),features:openFeatures,demo:()=>{if(!draft.get().trim())fillBox(demo())},courseend:()=>course(false),courseon:()=>course(true).then(()=>toast(tr("好。到一个项目的对话里，看输入框上方"))),
  askhealth:async()=>{const h=HEALTH();return sayFor(h.text,[h.ask,h.ok])}};
/* a ring under the box he writes in, or its 「＋」: its small panel */
const LOOKS={length:openLength,health:openHealth,tasks:openTasks,add:openPut};
document.addEventListener("touchstart",()=>{},{passive:true});  /* lets :active show a press on iOS */
/* the page itself never zooms (Safari ignores the viewport's user-scalable=no): only the module map zooms, by itself */
document.addEventListener("gesturestart",e=>e.preventDefault());
/* one listener for the whole page, so a thing can be tapped wherever it shows, in any sheet, and a redraw changes no handler.
   What a tap on something carrying data-<name> does: (its value, all its data, the element). The list the page listens for
   is made of these names; something carrying two of them does the first */
const TAPS={
  back:()=>history.back(),close:()=>closeSheet(),
  cbcopy:(v,d,el)=>copyBox(el),copy:(v,d,el)=>copyTurn(+v,el),
  homeGuide:v=>setGuide(v).then(render,e=>toast(e.message)),
  act:v=>{if(!ACTS[v])throw new Error("no such action: "+v);return ACTS[v]()},
  tab:v=>setTab(v),
  open:(v,d)=>v===S.pid?d.task&&openTask(d.task):openPage(v,"overview",d.task),
  task:v=>openTask(v),mod:v=>openMod(v),cls:v=>openCls(v),doc:v=>openDoc(v),file:v=>openFile(v),quota:(v,d,el)=>openQuota(+v,el),who:(v,d,el)=>openPick(v,el),whoall:v=>openPick(v),look:(v,d,el)=>LOOKS[v](el),cap:v=>openCap(v),
  sv:v=>{S.sview=v;go()},lr:v=>openVital(v),lrk:v=>openKey(v),cf:v=>foldClass(v),cfall:v=>foldClasses(!v),
  hf:v=>{S.hfilter=v===S.hfilter?"":v;render()},pr:v=>openPrinciple(+v),
  go:v=>goPlan(v),wrong:v=>wrong(v),asks:v=>openAsks(v),asksall:v=>openAsksAll(v),show:v=>{S.show=v===S.show?"":v;render()},pick:(v,d,el)=>pickTask(v,el),
  lesson:v=>begin(v),
  skip:v=>answer(v,"no"),
  of:v=>{S.ofocus=v;S.show="";return SH.stack.length?closeSheet().then(go):go()},sf:v=>{const [k,x]=v.split(":");S.sfilter=k==="task"?{task:x}:null;S.show="";if(SH.stack.length)closeSheet();render()},
  unq:v=>unqueue(v),sk:(v,d,el)=>{if(el.closest(".sheet"))closeSheet();pickSkill(v)},
  rmp:v=>removeProject(v).then(ok=>{if(ok&&!(S.home?.projects||[]).length){S.editP=false;render()}}),
  unchip:()=>{dropChip();$("#say")?.focus()},rmatt:v=>dropAtt(+v),viewatt:v=>viewAtt(v)};
const TAPPED=Object.keys(TAPS).map(k=>`[data-${k.replace(/[A-Z]/g,c=>"-"+c.toLowerCase())}]`).join(",");
document.addEventListener("click",e=>{const el=e.target.closest(TAPPED);if(!el||el.closest(".zoom"))return;
  const k=Object.keys(TAPS).find(x=>x in el.dataset);return TAPS[k](el.dataset[k],el.dataset,el)});
/* the box stays above the keyboard: the page is as tall as what the keyboard leaves */
if(window.visualViewport&&!WIDE.matches){const vv=window.visualViewport;/* the keyboard shrinks and moves the visible area; the page follows it once Safari says so. A web page is told nothing
   before the keyboard moves (an app is told its height, time and curve), so guessing ahead made the page fly up a
   whole screen (lesson 57, twice): don't guess. Where Safari supports interactive-widget=resizes-content (the viewport
   tag above), Safari itself shrinks the page with the keyboard and this only follows. The visible area also moves while the whole
   page bounces at its top (no field being typed in, so no keyboard): following that moved the page against his finger */
const typing=()=>document.activeElement?.matches?.("input,textarea,[contenteditable]");
const fit=()=>{const a=$("#app");a.style.height=vv.height+"px";a.style.transform=vv.offsetTop&&typing()?`translateY(${vv.offsetTop}px)`:"";a.classList.toggle("kb",!!typing());
  document.documentElement.style.setProperty("--kbd",typing()?Math.max(0,innerHeight-vv.height)+"px":"0px")};  /* a page over it keeps its place: what the keyboard covers there can be scrolled up (sheet.css) */
vv.addEventListener("resize",fit);vv.addEventListener("scroll",fit)
/* typing starts or ends: the tab bar slides away or back with the keyboard (focus moving between two fields is not an end) */
document.addEventListener("focusin",fit);vv.addEventListener("resize",placeSlash);document.addEventListener("focusout",()=>setTimeout(fit,0))}
