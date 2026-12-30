/* How he learns flow: the course (his first task, five steps, always the one he is on) and the features, each shown once when
   it is of use. FEATURES is the one list: the tips above the box, the page 「学着用 flow」 and 「带我走一遍」 of a version's
   notes (plugin/versions) all read it, so a new feature is one entry here. What he did with each, and how many tasks he
   has accepted, is the board's (scripts/learn.py). */
import {api, esc, S} from "./core.js";
import {tr} from "./words.js";
import {fold, pill, toast} from "./bits.js";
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
/* a lesson begun: its tip is answered, whether or not he goes to its end */
export const begun=id=>{if(!L().tips?.[id])answer(id,"tried")};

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
   level: often (a tip, once, when due) | more (only in 「学着用 flow」). Each has its lesson (lessons.js, by the same id). on: the tabs it is used on; here: on the project list, no project open.
   yes: [what the tip's button does (events.js ACTS), its words], where he can have it at once. due: is it of use to him now; now: it is about this very moment, so it does not wait its turn.
   tell: what he can say to the AI instead of tapping, as he would write it (tried with the real AI); none: only he can do it, with the button. set: he has it already */
const mine=()=>(S.usage||[]).findIndex(u=>u.ai===S.proj?.ai),used=()=>tightest(S.usage?.[mine()]||{})[0]?.used;
const learnt=id=>L().tips?.[id]?.how==="learned";
const chat=()=>S.proj?.kind==="chat",practising=()=>S.proj?.kind==="practice";
export const FEATURES=[
  {id:"notices",level:"often",here:true,name:()=>tr("提醒"),what:()=>tr("做完了要不要提醒你？AI 做完，或者在等你时，弹一条，不用一直盯着。电脑和手机各开各的。"),when:()=>tr("AI 要做一阵，你去忙别的时候"),where:()=>tr("看板设置 → 提醒"),yes:["asknotices",()=>tr("要")],now:true,set:noticesOn,due:()=>canNotice()&&(S.proj?.tasks||[]).some(t=>t.state==="in-progress")},
  {id:"phone",level:"often",here:true,name:()=>tr("在手机上用"),what:()=>tr("出门在外，用手机就能看 AI 做到哪、跟它说话。电脑开着就行。"),when:()=>tr("AI 要做一阵，你想离开电脑的时候"),where:()=>tr("看板设置 → 在手机上用"),set:()=>phoneState()==="on",due:()=>phoneState()==="off"&&(S.proj?.tasks||[]).some(t=>t.state==="in-progress")},
  {id:"versions",on:["overview"],level:"often",name:()=>tr("退回以前的版本"),what:()=>tr("每收下一件，AI 就记一个版本。不满意，跟它说「退回到某个版本」就行，退回去还能再回来。"),when:()=>tr("改坏了，或者想看看以前改过什么的时候"),where:()=>tr("概览 → 版本"),tell:()=>tr("退回到 0.1.0"),due:()=>!!S.proj?.release&&L().accepted>=1},
  {id:"backup",on:["overview"],level:"often",name:()=>tr("备份"),what:()=>tr("你的代码现在只在这台电脑上。多放一份在别处，电脑坏了、丢了，还能拿回来。"),when:()=>tr("项目有了你舍不得丢的东西的时候"),where:()=>tr("项目设置 → 备份"),set:()=>S.proj?.learn?.backed===true,due:()=>L().accepted>=2&&S.proj?.learn?.backed===false},
  {id:"health",on:["structure"],level:"often",name:()=>tr("健康"),what:()=>tr("请一个没参与的 AI 看一遍：以后接着改这个项目，会不会越改越乱。"),when:()=>tr("收下 {a} 件时查第一次，以后每 {b} 件，正式发布之前也查",{a:FIRST,b:EVERY}),where:()=>tr("结构 → 健康"),tell:()=>tr("查一下健康"),again:()=>healthDue()==="again",due:()=>!!healthDue()},
  {id:"quota",on:["chat"],level:"often",name:()=>tr("看额度，换 AI 或模型"),what:()=>tr("你的 AI 套餐有额度，用完要等它恢复。这里看还剩多少；也可以换一家 AI，或者换省一点的模型。"),when:()=>tr("额度用掉一大半的时候"),where:()=>tr("输入框下面的闪电圈"),tell:()=>tr("换成省一点的模型来做"),now:true,due:()=>used()>=60&&!low(used())},
  {id:"length",on:["chat"],level:"often",name:()=>tr("换新对话"),what:()=>tr("对话太长，AI 会变慢、记不清前面的事。换一个新的，它先读项目里的记录再接着做，你不用重说。"),when:()=>tr("对话快装满的时候"),where:()=>tr("输入框下面的气泡圈"),tell:()=>tr("可以交接"),now:true,due:()=>S.proj?.length?.level==="switch"},
  {id:"feedback",level:"often",here:true,name:()=>tr("告诉作者哪里不对"),what:()=>tr("flow 自己出了毛病，写一句发给作者就行，不用你去修。"),when:()=>tr("看板或对话里报错、卡住的时候"),where:()=>tr("看板设置 → 告诉作者哪里不对"),tell:()=>tr("flow 有个地方不对，帮我记下来：导出点了没反应"),now:true,due:()=>S.chat.slice(-12).some(e=>e.who==="error")},
  {id:"tasks",on:["chat","overview"],level:"more",name:()=>tr("任务进度"),what:()=>tr("看每件任务做到第几步，哪几件在等你。"),when:()=>tr("AI 在做，你想知道还差多少的时候"),where:()=>tr("输入框下面打勾的圈"),tell:()=>tr("现在做到哪了")},
  {id:"attach",on:["chat"],level:"more",name:()=>tr("传图片和文件"),what:()=>tr("截图、照片、文档都能和你的话一起发给 AI，比用文字描述快。"),when:()=>tr("说不清楚、想直接给它看的时候"),where:()=>tr("对话 → 输入框左边的「＋」→ 照片或文件")},
  {id:"map",on:["structure"],level:"more",name:()=>tr("架构图"),what:()=>tr("一张图看项目由哪几块组成、谁用到谁、这次改到哪。"),when:()=>tr("想知道项目里面长什么样的时候"),where:()=>tr("结构 → 模块"),tell:()=>tr("这个项目由哪几块组成")},
  {id:"skills",on:["chat"],level:"more",name:()=>tr("快捷技能"),what:()=>tr("点输入框下面的「＋」，再点「技能」，直接挑 AI 用哪套做法，例如查进度、整理记录。不挑也行，它会自己挑。"),when:()=>tr("你清楚想让它怎么做的时候"),where:()=>tr("对话 → 输入框下面的「＋」→ 技能"),tell:()=>tr("把记录整理一下")},
  {id:"keys",level:"more",here:true,name:()=>tr("付费密钥"),what:()=>tr("用按量付费的 AI 接口。每一把都有你设的每天上限，到了就停。"),when:()=>tr("没有套餐，或者套餐不够用的时候"),where:()=>tr("看板设置 → AI 账号")},
  {id:"chats",level:"more",here:true,name:()=>tr("聊天项目"),what:()=>tr("只聊天、不写程序的项目，有自己的说明、文件和记忆。"),when:()=>tr("想问问题、写东西，而不是做软件的时候"),where:()=>tr("项目列表 → 添加项目")},
  {id:"bring",level:"more",here:true,name:()=>tr("把 Lovable 上的项目接过来"),what:()=>tr("项目放在 GitHub 上，就能下载一份到这台电脑接着改，改好再送回去。Lovable 的先连上 GitHub 就行。"),when:()=>tr("在 Lovable 这类工具上改不动了的时候"),where:()=>tr("项目列表 → 添加项目 → 从 GitHub 拿")},
  {id:"move",level:"more",here:true,name:()=>tr("搬到新电脑"),what:()=>tr("项目、聊天记录和设置直接传到新电脑，不用 U 盘，搬完接着做。"),when:()=>tr("换电脑的时候"),where:()=>tr("看板设置 → 换电脑")},
  {id:"languages",on:["docs"],level:"more",name:()=>tr("翻译文档"),what:()=>tr("项目里的文档可以翻成别的语言，看的时候随时切换。"),when:()=>tr("要给说别的语言的人看的时候"),where:()=>tr("文档 → 打开一份 → 翻成别的语言"),tell:()=>tr("把 README 翻成英文")},
  {id:"export",on:["docs"],level:"more",name:()=>tr("把文档存成 PDF"),what:()=>tr("项目里的文档可以存成 PDF 或网页，发给没有 flow 的人。"),when:()=>tr("要把文档发给别人、打印的时候"),where:()=>tr("文档 → 打开一份 → 右上角的「存下来」")},
  {id:"long",on:["structure"],level:"more",name:()=>tr("长期"),what:()=>tr("用数字看这个项目一路开发得怎么样：有没有越做越慢、越改越坏。"),when:()=>tr("做了一阵，想知道是在变好还是变差的时候"),where:()=>tr("结构 → 长期"),tell:()=>tr("把「长期」那一页的数讲给我听")},
  {id:"oldchat",on:["chat"],level:"more",name:()=>tr("找回以前的对话"),what:()=>tr("换过新对话以后，以前的都还在，随时能换回去接着说。"),when:()=>tr("想接着以前那个对话说的时候"),where:()=>tr("输入框下面的气泡圈 → 对话详情和其他对话")},
  {id:"who",on:["overview"],level:"more",name:()=>tr("谁来开发，谁来审查"),what:()=>tr("一家 AI 动手做，另一家来挑毛病，更不容易看漏。"),when:()=>tr("你有两家以上的 AI 账号的时候"),where:()=>tr("项目设置 → 谁来做")}];
const at=id=>FEATURES.find(f=>f.id===id);
/* the whole round, in three parts (lessons.js, by the same ids) */
const PARTS={practice:{name:()=>tr("第 1 段：说想法，改方案"),tell:()=>tr("熟了以后不用点按钮：说「说完了」，它就更新方案；整句只说「开工」，它就开始做。")},
  practicefix:{name:()=>tr("第 2 段：不对，退回去改"),tell:()=>tr("熟了以后不用点按钮：直接说哪里不对，它就写怎么改；说「收」，就是收下。")},
  practicemore:{name:()=>tr("第 3 段：收下以后，再加新的"),tell:()=>tr("按钮是帮你认路的。熟了以后，整件事都能在对话里直接说。")}};
/* the part he has not gone through yet, "" when he knows them all */
export const partLeft=()=>Object.keys(PARTS).find(id=>!learnt(id))||"";
export const nameOf=id=>at(id)?.name()||PARTS[id]?.name()||"";
/* said when a lesson is learnt: the words that do without the buttons it has just shown, or that there are none */
export const tellOf=id=>PARTS[id]?.tell()||(at(id)?.tell?tr("熟了以后不用点按钮，直接跟 AI 说「{w}」就行。",{w:at(id).tell()}):at(id)?tr("这个要自己点，记住在哪就行：{w}",{w:at(id).where()}):"");
/* at most one tip, none while a task waits for something from him. Those about this moment do not wait; the others come one for each task he accepts, or one a day: who had flow long before
   it had tips is not shown five in a row */
function next(){const l=L();if(!l.tips||(S.proj?.tasks||[]).some(t=>t.state==="stuck"))return null;const last=Object.entries(l.tips).filter(([id])=>!at(id)?.now).map(([,t])=>t).sort((a,b)=>b.t-a.t)[0],turn=!last||l.accepted>last.n||Date.now()/1000-last.t>86400;
  return FEATURES.find(f=>f.level==="often"&&(f.now||turn)&&(!l.tips[f.id]||l.tips[f.id].how!=="no"&&f.again?.()&&l.accepted-l.tips[f.id].n>=EVERY)&&!f.set?.()&&f.due()&&(f.here||S.proj&&(!chat()||["quota","length"].includes(f.id))))}
export function tip(){const f=!practising()&&next();return f?`<div class="tip"><div><b>${f.name()}</b> <span>${f.what()}</span></div><div class="tipb">${f.yes?`<button data-act="${f.yes[0]}" class="go">${f.yes[1]()}</button>`:""}<button data-lesson="${f.id}"${f.yes?"":' class="go"'}>${tr("带我走一遍")}</button><button data-skip="${f.id}">${tr("不用了")}</button></div></div>`:""}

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
export function route(){const l=L();if(!S.proj||chat()||practising()||l.course==null)return "";const n=gate(),stuck=n===3&&S.proj.tasks.find(t=>t.state==="stuck");
  return `<div class="course" role="group" aria-label="${tr("新手关")}"><div class="cgs">${GATES.map((g,i)=>`<span class="${i+1<n?"past":i+1===n?"on":""}"${i+1===n?' aria-current="step"':""}>${i+1<n?"✓":i+1} ${g.name()}</span>`).join("")}${n<5?`<button class="cx" data-act="courseend" aria-label="${tr("不用教了")}">✕</button>`:""}</div>${l.brief&&n<5?"":`<div class="s">${stuck?tr("AI 停下来等你：{w}",{w:esc(stuck.needs)}):GATES[n-1].say()}</div>`}${n===1&&!S.running&&!S.chat.some(e=>e.who==="him"&&!/setup/.test(e.text||""))?`<button data-act="demo">${tr("没想好？先做个购物清单练手")}</button>`:n===5?`<button data-act="courseend">${tr("知道了")}</button>`:""}</div>`}

/* ---------- 「学着用 flow」, behind the 「？」 of every page: the practice, the lessons of the page he is on, then all others ---------- */
const LEVELS=[["often",()=>tr("常用")],["more",()=>tr("进阶：想学时再看")]];
export const helpBtn=()=>`<button class="navbtn help" data-act="features" aria-label="${tr("学着用 flow")}"><span>?</span></button>`;
/* how to read a page that shows no words of explanation itself: the map, the class tree */
const ABOUT={mods:()=>tr("项目由哪些模块组成。灰色大框是一组，框里每个方块是一个模块，颜色和「健康」页是同一套；角上的小标签写别的事：任务做到哪、有没有毛病；箭头从用的一方指向被用的一方。点一个模块，看它负责什么、用别的模块做什么。两指拖动、放大，看每个模块由哪些类组成。"),classes:()=>tr("项目里最基本的几种「东西」（母类），以及从它们派生出来的东西：点 ▸ 展开它的子类，左边的竖线连着同一个母类。派生的东西保留母类的全部规矩，只能再加，不能删。「抽象」的类只是一份定义，自己不装东西，下面至少派生一个具体的；「具体」的类下面是项目里真有的东西。蓝色的 ↔ 是另一种关系：不是「是一种」，而是「由谁来当」「用到谁」。右边的标签和「健康」页一样：要先修、不急着修、改过还没复查、从没查过、没发现问题；点开看差在哪（改要你批）。")};
const about=()=>{const a=S.proj&&(S.tab==="overview"?"mods":S.tab==="structure"&&S.sview);return ABOUT[a]?`<div class="sec">${a==="mods"?tr("架构图"):tr("类图")}</div><div class="explain">${ABOUT[a]()} ${tr("图下面的标签写着每种有几个，点一下只亮这些，再点一下恢复。")}</div>`:""};
export function openFeatures(){const list=(t,F)=>F.length?`<div class="sec">${t}</div><div class="group">${F.map(row).join("")}</div>`:"",tab=S.pid?S.tab:"",near=FEATURES.filter(f=>tab?f.on?.includes(tab):f.here&&f.level==="often"),rest=v=>FEATURES.filter(f=>f.level===v&&!near.includes(f));
  return sheet(tr("学着用 flow"),`<div class="explain">${tr("按钮和教程是帮你认路的。熟了以后，多数事直接在对话里跟 AI 说就行；要自己点的，下面都写明了。")}</div><div class="group"><div class="row feat"><div class="main"><div class="t">${tr("完整走一遍")}</div><div class="s wrap">${tr("在一个练习项目里，亲手走一遍：边看方案边提、不对就退回去改、收下以后再加新的。分三段，每段一两分钟，可以分开走。不用 AI，不花额度，也不会动你的项目。")}</div>${Object.entries(PARTS).map(([id,p])=>`<div class="s wrap">${learnt(id)?"✓ ":""}${p.name()}</div>`).join("")}</div>${side(partLeft()||"practice",false,Object.keys(PARTS).filter(learnt).length)}</div></div>`+
    about()+list(tr("这一页能学的"),near)+LEVELS.map(([v,t])=>list(t(),rest(v))).join("")+
    fold(tr("做一件事的五步"),`<div class="group">${GATES.map((g,i)=>`<div class="row"><div class="main"><div class="t">${i+1}. ${g.name()}</div><div class="s wrap">${g.say()}</div></div></div>`).join("")}</div><button class="btn plain" data-act="courseon">${tr("再教我一遍")}</button><div class="explain">${tr("点了以后，在一个项目的对话里，输入框上方会一步一步带着你走，直到你又收下一件。")}</div>`))}
/* n: how many parts of the practice he knows */
const side=(id,set,n=0)=>`<div class="featb">${n&&partLeft()?pill("x",{x:[tr("学会了 {n} 段",{n}),"p-gray"]}):set?pill("x",{x:[tr("设好了"),"p-green"]}):learnt(id)?pill("x",{x:[tr("学会了"),"p-green"]}):pill("x",{x:[tr("没学过"),"p-gray"]})}<button class="go" data-lesson="${id}">${n&&partLeft()?tr("接着走"):tr("带我走一遍")}</button></div>`;
const row=f=>`<div class="row feat"><div class="main"><div class="t">${f.name()}</div><div class="s wrap">${f.what()}</div><div class="s wrap">${tr("什么时候用：{w}",{w:f.when()})}</div><div class="s wrap">${tr("在哪：{w}",{w:f.where()})}</div><div class="s wrap">${f.tell?tr("也可以直接跟 AI 说：「{w}」",{w:f.tell()}):tr("这个要自己点")}</div></div>${side(f.id,f.set?.())}</div>`;
