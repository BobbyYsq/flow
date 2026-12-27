/* How he learns flow: the course (his first task, five steps, always the one he is on) and the features, each shown once when
   it is of use. FEATURES is the one list: the tips above the box, the page 「功能一览」 and 「试一次」 of a version's
   notes (plugin/versions) all read it, so a new feature is one entry here. What he did with each, and how many tasks he
   has accepted, is the board's (scripts/learn.py). */
import {api, esc, S} from "./core.js";
import {tr} from "./words.js";
import {pill, toast} from "./bits.js";
import {render} from "./data.js";
import {sheet} from "./sheet.js";
import {low, tightest} from "./quota.js";
import {phoneState} from "./remote.js";
import {canNotice, noticesOn} from "./notices.js";

const L=()=>S.proj?.learn||S.home?.learn||{tips:{},accepted:0,course:null};
const got=l=>{for(const x of [S.proj,S.home])if(x)x.learn={...x.learn,...l};render()};
const tell=body=>api("/api/learn",body).then(got,e=>toast(e.message));
export const answer=(id,how)=>tell({do:how,feature:id});
export const course=on=>tell({do:"course",on});

/* ---------- the health check: when one is worth asking for ---------- */
const FIRST=3,EVERY=10;  /* tasks accepted in this project: a first guess, 2026-12-27, to be set by how new users fare */
/* "" : not now; "first": nobody independent ever looked; "again": EVERY more were accepted since the last look, and something was changed */
export function healthDue(){const H=S.proj?.health;if(!H?.now)return "";
  const all=[...Object.values(H.modules),...Object.values(H.classes)],day=all.map(x=>x.judged?.day||"").sort().pop(),done=(S.proj.tasks||[]).filter(t=>t.state==="done");
  if(!day)return done.length>=FIRST?"first":"";
  return done.filter(t=>(t.updated||"").slice(0,10)>day).length>=EVERY&&all.some(x=>x.unjudged)?"again":""}
/* on the health page: what a check is, and the way to one */
export function healthAsk(){const due=healthDue(),n=(S.proj.tasks||[]).filter(t=>t.state==="done").length;
  return `<div class="card hask"><b>${due==="first"?tr("收下 {n} 件了，还没请 AI 查过：可以查一次",{n}):due?tr("上次查过后又收下不少，可以再查一次"):tr("请 AI 查一次健康")}</b><div class="s">${tr("健康就是请一个没参与的 AI 看一遍：以后接着改这个项目，会不会越改越乱。它不是找毛病，不查也不影响现在用。")}</div><div class="s">${tr("什么时候查：收下 {a} 件时查第一次，以后每 {b} 件查一次，正式发布之前也查。查完没有红的，就不用做什么；有红的，AI 先写修复方案给你看。",{a:FIRST,b:EVERY})}</div><button class="btn${due?"":" plain"}" data-act="askhealth">${tr("请 AI 查一次")}</button></div>`}
export const HEALTH=()=>({text:tr("查健康：请没参与的 AI 查一次。先写方案给我看：查哪些、大概多久、用多少额度。"),ask:tr("AI 会先写一份方案，说清查哪些、大概多久、用多少额度。你点「开工」它才开始查。"),ok:tr("让它写方案")});

/* ---------- the features ----------
   level: must (the course) | often (a tip, once, when due) | more (only in 「功能一览」). go: what a tap does (events.js TAPS), [name, value].
   here: it needs no project open. yes: its button on the tip, when 「试一次」 says too little. due: is it of use to him now; now: it is about this very moment, so it does not wait its turn.
   set: he has it already */
const mine=()=>(S.usage||[]).findIndex(u=>u.ai===S.proj?.ai),used=()=>tightest(S.usage?.[mine()]||{})[0]?.used;
const chat=()=>S.proj?.kind==="chat";
export const FEATURES=[
  {id:"notices",level:"often",here:true,name:()=>tr("提醒"),what:()=>tr("做完了要不要提醒你？AI 做完，或者在等你时，弹一条，不用一直盯着。电脑和手机各开各的。"),when:()=>tr("AI 要做一阵，你去忙别的时候"),where:()=>tr("看板设置 → 提醒"),yes:()=>tr("要"),go:["act","asknotices"],now:true,set:noticesOn,due:()=>canNotice()&&(S.proj?.tasks||[]).some(t=>t.state==="in-progress")},
  {id:"phone",level:"often",here:true,name:()=>tr("在手机上用"),what:()=>tr("出门在外，用手机就能看 AI 做到哪、跟它说话。电脑开着就行。"),when:()=>tr("AI 要做一阵，你想离开电脑的时候"),where:()=>tr("看板设置 → 在手机上用"),go:["act","remote"],set:()=>phoneState()==="on",due:()=>phoneState()==="off"&&(S.proj?.tasks||[]).some(t=>t.state==="in-progress")},
  {id:"versions",level:"often",name:()=>tr("退回以前的版本"),what:()=>tr("每收下一件，AI 就记一个版本。不满意，跟它说「退回到某个版本」就行，退回去还能再回来。"),when:()=>tr("改坏了，或者想看看以前改过什么的时候"),where:()=>tr("概览 → 版本"),go:()=>S.proj?.release?["doc","CHANGELOG.md"]:null,due:()=>!!S.proj?.release&&L().accepted>=1},
  {id:"backup",level:"often",name:()=>tr("备份"),what:()=>tr("你的代码现在只在这台电脑上。多放一份在别处，电脑坏了、丢了，还能拿回来。"),when:()=>tr("项目有了你舍不得丢的东西的时候"),where:()=>tr("项目设置 → 备份"),go:["act","backup"],set:()=>S.proj?.learn?.backed===true,due:()=>L().accepted>=2&&S.proj?.learn?.backed===false},
  {id:"health",level:"often",name:()=>tr("健康"),what:()=>tr("请一个没参与的 AI 看一遍：以后接着改这个项目，会不会越改越乱。"),when:()=>tr("收下 {a} 件时查第一次，以后每 {b} 件，正式发布之前也查",{a:FIRST,b:EVERY}),where:()=>tr("结构 → 健康"),go:["act","tohealth"],again:()=>healthDue()==="again",due:()=>!!healthDue()},
  {id:"quota",level:"often",name:()=>tr("看额度，换 AI 或模型"),what:()=>tr("你的 AI 套餐有额度，用完要等它恢复。这里看还剩多少；也可以换一家 AI，或者换省一点的模型。"),when:()=>tr("额度用掉一大半的时候"),where:()=>tr("输入框下面的圆圈"),go:()=>mine()<0?null:["quota",String(mine())],now:true,due:()=>used()>=60&&!low(used())},
  {id:"length",level:"often",name:()=>tr("换新对话"),what:()=>tr("对话太长，AI 会变慢、记不清前面的事。换一个新的，它先读项目里的记录再接着做，你不用重说。"),when:()=>tr("对话快装满的时候"),where:()=>tr("输入框下面的长度圈"),go:["look","length"],now:true,due:()=>S.proj?.length?.level==="switch"},
  {id:"feedback",level:"often",here:true,name:()=>tr("告诉 flow 的作者哪里不对"),what:()=>tr("flow 自己出了毛病，写一句发给作者就行，不用你去修。"),when:()=>tr("看板或对话里报错、卡住的时候"),where:()=>tr("看板设置 → 反馈"),go:["act","feedback"],now:true,due:()=>S.chat.slice(-12).some(e=>e.who==="error")},
  {id:"map",level:"more",name:()=>tr("架构图"),what:()=>tr("一张图看项目由哪几块组成、谁用到谁、这次改到哪。"),when:()=>tr("想知道项目里面长什么样的时候"),where:()=>tr("结构 → 模块"),go:["act","tostructure"]},
  {id:"skills",level:"more",name:()=>tr("快捷技能"),what:()=>tr("点输入框里的「/」，直接挑 AI 用哪套做法，例如查进度、整理记录。不挑也行，它会自己挑。"),when:()=>tr("你清楚想让它怎么做的时候"),where:()=>tr("对话 → 输入框里的「/」"),go:["tab","chat"]},
  {id:"keys",level:"more",here:true,name:()=>tr("付费密钥"),what:()=>tr("用按量付费的 AI 接口。每一把都有你设的每天上限，到了就停。"),when:()=>tr("没有套餐，或者套餐不够用的时候"),where:()=>tr("看板设置 → AI 账号"),go:["act","accounts"]},
  {id:"chats",level:"more",here:true,name:()=>tr("聊天项目"),what:()=>tr("只聊天、不写程序的项目，有自己的说明、文件和记忆。"),when:()=>tr("想问问题、写东西，而不是做软件的时候"),where:()=>tr("项目列表 → 添加项目"),go:["act","add"]},
  {id:"move",level:"more",here:true,name:()=>tr("搬到新电脑"),what:()=>tr("项目、聊天记录和设置直接传到新电脑，不用 U 盘，搬完接着做。"),when:()=>tr("换电脑的时候"),where:()=>tr("看板设置 → 换电脑"),go:["act","moveout"]},
  {id:"languages",level:"more",name:()=>tr("翻译文档"),what:()=>tr("项目里的文档可以翻成别的语言，看的时候随时切换。"),when:()=>tr("要给说别的语言的人看的时候"),where:()=>tr("文档 → 打开一份 → 翻成别的语言"),go:["tab","docs"]}];
const at=id=>FEATURES.find(f=>f.id===id);
/* what a tap on a feature does; null: it needs a project and none is open, or what it shows is not there yet */
export const goOf=id=>{const f=at(id);return !f||!f.here&&(!S.proj||chat()&&!["quota","length"].includes(id))?null:typeof f.go==="function"?f.go():f.go};
/* at most one tip, none while a task waits for something from him. Those about this moment do not wait; the others come one for each task he accepts, or one a day: who had flow long before
   it had tips is not shown five in a row */
function next(){const l=L();if(!l.tips||(S.proj?.tasks||[]).some(t=>t.state==="stuck"))return null;const last=Object.entries(l.tips).filter(([id])=>!at(id)?.now).map(([,t])=>t).sort((a,b)=>b.t-a.t)[0],turn=!last||l.accepted>last.n||Date.now()/1000-last.t>86400;
  return FEATURES.find(f=>f.level==="often"&&(f.now||turn)&&(!l.tips[f.id]||l.tips[f.id].how==="tried"&&f.again?.()&&l.accepted-l.tips[f.id].n>=EVERY)&&!f.set?.()&&f.due()&&goOf(f.id))}
export function tip(){const f=next();return f?`<div class="tip"><div><b>${f.name()}</b> <span>${f.what()}</span></div><div class="tipb"><button data-learn="${f.id}" class="go">${f.yes?.()||tr("试一次")}</button><button data-skip="${f.id}">${tr("不用了")}</button></div></div>`:""}

/* ---------- the course ---------- */
const GATES=[
  {name:()=>tr("说想法"),say:()=>tr("用大白话说你想做什么，像跟人说话一样。AI 会先问几个问题，再写一份方案给你看。")},
  {name:()=>tr("看方案"),say:()=>tr("边看边说：想到一条说一条，AI 先记下。都说完了，点「说完了，更新方案」；没有要改的，就点「开工」。")},
  {name:()=>tr("开工"),say:()=>tr("AI 在做了。你可以离开，做完回来看；中途想到什么，直接说。")},
  {name:()=>tr("试一试"),say:()=>tr("照 AI 写的几步亲手试。好用就点「没问题，收下」；不对就点「有地方不对」，说哪里不对，它改完再给你试，这很正常。")},
  {name:()=>tr("收下"),say:()=>tr("第一个任务完成！以后每件事都是这样走。")}];
/* the step he is on, by what his open tasks wait for: a plan before what is built, what is built before what is being built */
export function gate(){const l=L(),T=(S.proj.tasks||[]).filter(t=>t.open),is=(...a)=>T.some(t=>a.includes(t.state));
  return l.accepted>l.course?5:is("awaiting-approval","planning")||T.some(t=>t.wishes)?2:is("awaiting-acceptance")?4:T.length?3:1}
export const demo=()=>tr("做一个家里用的购物清单网页：能加东西、打勾、删掉，手机上也好看。");
export function route(){const l=L();if(!S.proj||chat()||l.course==null)return "";const n=gate(),stuck=n===3&&S.proj.tasks.find(t=>t.state==="stuck");
  return `<div class="course" role="group" aria-label="${tr("新手关")}"><div class="cgs">${GATES.map((g,i)=>`<span class="${i+1<n?"past":i+1===n?"on":""}"${i+1===n?' aria-current="step"':""}>${i+1<n?"✓":i+1} ${g.name()}</span>`).join("")}${n<5?`<button class="cx" data-act="courseend" aria-label="${tr("不用教了")}">✕</button>`:""}</div>${l.brief&&n<5?"":`<div class="s">${stuck?tr("AI 停下来等你：{w}",{w:esc(stuck.needs)}):GATES[n-1].say()}</div>`}${n===1&&!S.running&&!S.chat.some(e=>e.who==="him"&&!/setup/.test(e.text||""))?`<button data-act="demo">${tr("没想好？先做个购物清单练手")}</button>`:n===5?`<button data-act="courseend">${tr("知道了")}</button>`:""}</div>`}

/* ---------- 「功能一览」 ---------- */
const LEVELS=[["often",()=>tr("常用：用得上时，flow 会提示你一次")],["more",()=>tr("进阶：想学时再看")]];
export const openFeatures=()=>sheet(tr("功能一览"),`<div class="sec">${tr("必学：做一件事的五步")}</div><div class="group">${GATES.map((g,i)=>`<div class="row"><div class="main"><div class="t">${i+1}. ${g.name()}</div><div class="s wrap">${g.say()}</div></div></div>`).join("")}</div><button class="btn plain" data-act="courseon">${tr("再教我一遍")}</button><div class="explain">${tr("点了以后，在一个项目的对话里，输入框上方会一步一步带着你走，直到你又收下一件。")}</div>`+
  LEVELS.map(([v,t])=>`<div class="sec">${t()}</div><div class="group">${FEATURES.filter(f=>f.level===v).map(row).join("")}</div>`).join(""));
function row(f){const how=L().tips?.[f.id]?.how;
  return `<div class="row feat"><div class="main"><div class="t">${f.name()}</div><div class="s wrap">${f.what()}</div><div class="s wrap">${tr("什么时候用：{w}",{w:f.when()})}</div><div class="s wrap">${tr("在哪：{w}",{w:f.where()})}</div></div><div class="featb">${f.set?.()?pill("x",{x:[tr("设好了"),"p-green"]}):how==="tried"?pill("x",{x:[tr("试过"),"p-green"]}):pill("x",{x:[tr("没试过"),"p-gray"]})}${goOf(f.id)?`<button class="go" data-learn="${f.id}">${tr("试一次")}</button>`:""}</div></div>`}
