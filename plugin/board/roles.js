/* who does the project's work (module page-ais): which AI, which of its models, how hard it thinks. One part, openPick, wherever
   it is chosen: the name under the box he writes in, and the developer's and the reviewer's lines in the project's settings. */
import {api, esc, S} from "./core.js";
import {effortName, modelName, said, tr, withName} from "./words.js";
import {look, toast} from "./bits.js";
import {loadProject} from "./data.js";
import {isTop, sheet, whenRead} from "./sheet.js";
import {askChat, sayWhy} from "./say.js";
import {KINDS} from "./kinds.js";

/* 「功能对照表」: for each AI, each feature the board has, from /api/ais "can" (ais_models.can: counted from its entry) */
export function canTable(){const A=S.aiStates||{};const ks=Object.keys(A);if(!ks.length)return `<div class="explain">${tr("正在读…")}</div>`;
  const F={chat:tr("在看板上对话"),keep:tr("换 AI 时对话留着，换回来接着说"),quota:tr("额度圈"),model:tr("选模型"),effort:tr("选强度"),
    list:tr("列出你在终端开的对话，能「换成它」"),open:tr("在终端打开同一个对话"),interject:tr("它做事时插话")};
  const V={yes:tr("已有"),part:tr("部分有（没实测）"),no:tr("这家不提供"),todo:tr("还没做")};
  const C={yes:"var(--green)",part:"var(--orange)",no:"var(--gray)",todo:"var(--gray)"};
  /* what it sees of an attachment (ais.json reads), said as the kinds themselves; the rest reaches it only as a path */
  /* what can be attached for it (ais.json reads, named from KINDS); the rest cannot be picked */
  const canAttach=k=>{const r=A[k].reads||["text"];
    return `<div class="row"><div class="main"><div class="t" style="font-size:15px">${tr("能发的附件")}</div><div class="s">${tr("别的在选文件时是灰的，选不了")}</div></div><span style="flex:none;font-size:14px;color:var(--sub)">${r.map(x=>(KINDS()[x]||{}).name||x).join(tr("、"))}</span></div>`};
  return `<div class="explain" style="margin-top:0">${tr("每家 AI 在看板上能用哪些功能。「没实测」是接上了但这台电脑上没真跑过（例如还没登录；接口接入的，在选模型的地方点一次「检测」就算跑过）；「这家不提供」是那家自己没有；「还没做」是看板还没接上。")}</div>`+
    ks.map(k=>`<div class="sec">${esc(A[k].name)}</div><div class="group">`+Object.keys(F).map(f=>`<div class="row"><div class="main"><div class="t" style="font-size:15px">${F[f]}</div>${(A[k].why_not||{})[f]?`<div class="s">${esc(tr(A[k].why_not[f]))}</div>`:""}</div><span style="color:${C[(A[k].can||{})[f]]||"var(--gray)"};flex:none;font-size:14px">${V[(A[k].can||{})[f]]||"—"}</span></div>`).join("")+canAttach(k)+`</div>`).join("")}

const now=()=>{const P=S.proj;return {P,R:P.roles||{developer:P.ai,checker:""},M:P.models||{},E:P.efforts||{},AS:S.aiStates||{}}};
/* a sheet that needs to know which AIs can be used: asked first, then draw(page) draws it over the page that waits; what was known
   from the last time is shown at once, and drawn anew when the answer differs. over: that page, open already: only drawn anew */
export const withAIs=(title,draw,over,small)=>S.proj?asked(title,draw,over,small):whenRead(loadProject,()=>asked(title,draw,over,small));  /* tapped before the project was read */
async function asked(title,draw,over,small){
  if(over&&S.aiStates)return draw(over);
  const page=over||sheet(title,`<div class="empty">${tr("正在查每家 AI 能不能用…")}</div>`,null,{small}),was=S.aiStates;if(!isTop(page))return;
  if(was)draw(page);
  try{S.aiStates=(await api("/api/ais")).ais}catch(e){S.aiStates=was||{}}
  if(!was||JSON.stringify(was)!==JSON.stringify(S.aiStates)&&!page.querySelector("input:active"))draw(page)}
/* the one test of what may be picked: it can run here now */
const usable=a=>!!a?.ready;
/* what he must know of the AI in use, when something is wrong with it; "" when nothing is */
const wrong=a=>!a?tr("没问到它现在能不能用：过一会儿再打开这一页"):a.late?tr("问了一分钟没答完，不知道能不能用：过一会儿再打开这一页"):a.paid?(a.logged_in?"":tr("未填密钥：在看板设置 → AI 账号里填")):!a.installed?tr("未安装"):
  [a.logged_in!==false?"":a.afar?tr("对话能用，模型照样能选。但这台电脑上另有一份旧登录失效了，看板读到的是它。在这台电脑前登录一次，两边就用同一份。"):tr("未登录"),a.old?tr("版本过旧（最新 {v}），新模型可能列不出来：在终端里更新它",{v:a.latest}):""].filter(Boolean).join(" · ");
const probeOf=(a,m,e)=>(a?.probes||{})[`${m}|${e}`];
const pillOf=p=>!p?"":p.s==="ok"?`<span class="pill p-green">${tr("可用")}</span>`:p.s==="busy"?`<span class="pill p-orange">${tr("服务繁忙")}</span>`:`<span class="pill p-red">${tr("不可用")}</span>`;
const TITLE={developer:()=>tr("谁来开发"),checker:()=>tr("谁来做代码审查")};
/* how a role stands, in one line: the AI, its model, how hard it thinks */
export function whoLine(role){const {P,R,M,E,AS}=now(),k=R[role],D=AS[k]?.default||{};if(!k)return tr("还没选");
  const m=M[role]||D.model,e=E[role]||levels(AS[k],M[role]).de;
  return [withName(P.ais?.[k]||k,m),e&&effortName(e)].filter(Boolean).join(" · ")}
/* the same as the head of the part that changes it: how hard is a piece of its own, following the slider */
const whoHead=role=>{const {R,M,E,AS}=now(),k=R[role],e=E[role]||levels(AS[k],M[role]).de,w=whoLine(role),x=e?" · "+effortName(e):"";return x&&w.endsWith(x)?`${esc(w.slice(0,-x.length))}<span class="hard">${esc(x)}</span>`:esc(w)};
export const whoRow=role=>`<button class="row" data-who="${role}"><div class="main"><div class="t">${TITLE[role]()}</div><div class="s">${esc(whoLine(role))}</div></div><span class="chev">›</span></button>`;
/* the levels the model in use can be set to, and the one it has when none is chosen; no model chosen: those of its default */
function levels(a,m){const D=a?.default||{},x=(a?.models||[]).find(y=>y.id===(m||D.model))||{};return {lv:x.efforts||a?.efforts||[],de:(m?x.default_effort:D.effort)||""}}
const tick='<span class="ptick">✓</span>';
/* from the top: who it is now, how hard it thinks, which AI, which of its models; small (the panel over the chat): without the tests, a button leads to
   the whole page that has them */
function pickBody(role,small){const {P,R,M,E,AS}=now(),cur=R[role],a=AS[cur],m=M[role]||"",e=E[role]||"",D=a?.default||{};
  const names=Object.entries(P.ais||{}).filter(([k])=>k===cur||usable(AS[k])||AS[k]?.late),bad=cur?wrong(a):"";
  const all=(body,to)=>look({line:whoHead(role),body,to:to&&small?[tr("检测模型能不能用"),`data-whoall="${role}"`]:null});
  let h=names.length>1?`<div class="filters pais">`+names.map(([k,t])=>`<button class="fchip${k===cur?" on":""}" data-ai="${esc(k)}" aria-pressed="${k===cur}"${k===cur||usable(AS[k])?"":" disabled"}>${esc(t)}${AS[k]?.late&&k!==cur?" · "+tr("还没问到"):""}</button>`).join("")+`</div>`:"";
  if(bad)h+=`<div class="explain">${esc(bad)}${a&&!a.late&&a.logged_in===false?` <button class="linkbtn" data-act="accounts">${tr("去登录")}</button>`:""}</div>`;
  if(!usable(a)||!a.has_models)return all(h);
  const ms=a.models||[],row=(id,name,on,more="")=>`<div class="row"><button class="main" data-name="${esc(id)}" aria-pressed="${on}"><span class="t">${esc(name)}</span>${on?tick:""}</button>${more}</div>`;
  h+=`<div class="group pms">`+row("",D.model?tr("{m} · 默认",{m:modelName(D.model)}):tr("默认（它自己选）"),!m)+
    ms.map(x=>{const p=probeOf(a,x.id,m===x.id?e:"");return row(x.id,modelName(x.id),m===x.id,pillOf(p)+(small?"":`<button class="ptest" data-probe="${esc(x.id)}">${tr("检测")}</button>`))+(p&&p.s!=="ok"&&p.why?`<div class="explain">${esc(p.why)}</div>`:"")}).join("")+`</div>`;
  const note=[a.paid&&!small?tr("点「检测」会真发一句很短的话，会花一点钱，算在你设的每天上限里。"):"",a.paid&&!ms.length?tr("这次这家没列出模型（没有回应，或密钥不对）：先用默认，或过一会儿再打开这一页。"):"",a.unlisted&&!a.paid?tr("这次没问到它的模型，列的是上次问到的；过一分钟再打开这一页会重问。"):""].filter(Boolean).join(" ");
  if(note)h+=`<div class="explain">${note}</div>`;
  const {lv,de}=levels(a,m);
  if(!lv.length)return all(`<div class="explain" style="margin-top:0">${tr("强度：这家不提供，用它自己的默认。")}</div>`+h,true);
  if(lv.length<2)return all(h,true);
  const di=lv.indexOf(de),i=lv.indexOf(e||de),v=i<0?Math.floor(lv.length/2):i;
  return all(`<div class="peff" style="--p:${v/(lv.length-1)}"><div class="ph"><b>${tr("强度")}</b><span class="pv">${esc(levelName(lv[i],di,i))}</span>${e?`<button class="linkbtn" data-plain>${tr("用默认")}</button>`:""}</div>
    <div class="ptrack">${lv.map((_,n)=>`<i class="${n===di?"def":""}" style="--at:${n/(lv.length-1)}"></i>`).join("")}<input type="range" min="0" max="${lv.length-1}" step="1" value="${v}" aria-label="${tr("强度")}" aria-valuetext="${esc(levelName(lv[i],di,i))}"></div>
    <div class="pends"><span>${tr("快、省额度")}</span><span>${tr("想得深")}</span></div></div>`+h,true)}
const levelName=(x,di,i)=>x?(i===di?tr("{e} · 默认",{e:effortName(x)}):effortName(x)):tr("默认");
function aiWhy(why){return why==="not installed"?tr("这台电脑上没装它。"):why==="not logged in"?tr("还没登录。"):why==="model not offered"?tr("你的账号现在不能用这个模型。"):why||""}
/* why a role was not switched: the AI is answering, or the AI or model cannot run here */
function roleWhy(r,why){return r==="unavailable"?aiWhy(why):sayWhy(r)}
const nameOf=k=>(S.proj.ais||{})[k]||k,roleName=r=>r==="developer"?tr("开发"):tr("代码审查");
/* the one place a choice is sent; whatever the answer, again() draws what is so now (refused: the slider goes back) */
async function choose(role,ai,model,effort,done,again){try{const r=await askChat("/api/role",{role,ai,model,effort},{yes:tr("换"),open:tr("现在的对话正在你的终端里开着。换开发会把终端里的它关掉（内容都在，换回来还能接着说）。要换吗？"),background:tr("现在的对话在后台还有事在跑。换开发会先停掉这些事。要换吗？")});
    if(r.result!=="ok"&&r.result!=="declined")toast(roleWhy(r.result,r.why));
    if(r.result==="ok"){await loadProject();document.querySelectorAll(`.row[data-who="${role}"] .s`).forEach(x=>{x.textContent=whoLine(role)});toast(done)}}catch(e){toast(e.message)}
  again()}
async function probe(role,m,b,again){const {R,M,E}=now(),ai=R[role],e=M[role]===m?(E[role]||""):"";b.disabled=true;b.textContent=tr("检测中…");
  try{const r=await api("/api/probe",{ai,model:m,effort:e});
    if(r.s==="refused"){again();return toast(said(r.said))}  /* not started (his daily limit, Codex near its line): says why, the model keeps its last result */
    ((S.aiStates[ai]||{}).probes||(S.aiStates[ai].probes={}))[`${m}|${e}`]=r;again();
    toast(r.s==="ok"?tr("{m} 可用（{s} 秒）",{m,s:(r.ms/1000).toFixed(1)}):r.s==="busy"?tr("{m} 服务繁忙，过一会儿再试",{m}):tr("{m} 不可用",{m}))}catch(e){toast(e.message);again()}}
function bindPick(el,role,again){const {R,M,E,AS}=now(),cur=R[role],m=M[role]||"",e=E[role]||"";
  const go=(b,...a)=>{el.querySelector(".pad").classList.add("pwait");b?.classList.add("on");return choose(role,...a,again)};
  el.querySelectorAll("[data-ai]").forEach(b=>b.onclick=()=>b.dataset.ai!==cur&&go(b,b.dataset.ai,"","",tr("{r}改成 {v}",{r:roleName(role),v:nameOf(b.dataset.ai)})));
  el.querySelector(".pais .on")?.scrollIntoView({block:"nearest",inline:"center"});
  el.querySelectorAll("[data-name]").forEach(b=>b.onclick=()=>{const x=b.dataset.name;if(x===m)return;
    const {lv}=levels(AS[cur],x);
    go(null,cur,x,lv.includes(e)?e:"",tr("{r}用 {v}",{r:roleName(role),v:nameOf(cur)+" · "+(x?modelName(x):tr("默认"))}))});
  el.querySelectorAll("[data-probe]").forEach(b=>b.onclick=()=>probe(role,b.dataset.probe,b,again));
  const box=el.querySelector(".peff");if(!box)return;
  const r=box.querySelector("input"),{lv,de}=levels(AS[cur],m),di=lv.indexOf(de);
  r.oninput=()=>{const n=+r.value,t=levelName(lv[n],di,n);box.style.setProperty("--p",n/(lv.length-1));box.querySelector(".pv").textContent=t;const w=el.querySelector(".hard");if(w)w.textContent=" · "+effortName(lv[n]);r.setAttribute("aria-valuetext",t)};
  /* let go by a finger: sent at once; by the arrow keys: where they stop */
  let keys=false,t=0;r.onkeydown=()=>{keys=true};r.onpointerdown=()=>{keys=false};
  r.onchange=()=>{clearTimeout(t);t=setTimeout(()=>go(null,cur,m,lv[+r.value],tr("强度：{v}",{v:effortName(lv[+r.value])})),keys?600:0)};
  const d=box.querySelector("[data-plain]");if(d)d.onclick=()=>go(null,cur,m,"",tr("强度：{v}",{v:tr("默认")}))}
/* from: the button he tapped */
export function openPick(role,from){const title=TITLE[role](),draw=page=>{const small=page.classList.contains("sm"),on=page.contains(document.activeElement)&&document.activeElement.type==="range",el=sheet(title,pickBody(role,small),x=>bindPick(x,role,()=>draw(x)),{over:page});if(on)el.querySelector(".peff input")?.focus({preventScroll:true});
    /* the small one it was opened from, under it: it says the same when he goes back */
    const low=el.previousElementSibling;if(low?.querySelector(`[data-whoall="${role}"]`)){low.querySelector(".pad").innerHTML=pickBody(role,true);bindPick(low,role,()=>draw(low))}};
  return withAIs(title,draw,null,from)}
