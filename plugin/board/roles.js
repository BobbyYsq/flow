/* who does the project's work (module page-ais): which AI, which of its models, how hard it thinks. Shown twice, from
   the one copy here: for the developer and the reviewer in the project's settings (psettings.js), and for the developer alone
   when he taps the model under the box he writes in. An AI he is not signed in to shows only that, with the way to sign in. */
import {api, esc, S} from "./core.js";
import {effortName, modelName, said, tr} from "./words.js";
import {toast} from "./bits.js";
import {loadProject} from "./data.js";
import {sheet, whenRead} from "./sheet.js";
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
  return `<div class="explain" style="margin-top:0">${tr("每家 AI 在看板上能用哪些功能。「没实测」是接上了但这台电脑上没真跑过（例如还没登录；接口接入的，在上面点一次「检测」就算跑过）；「这家不提供」是那家自己没有；「还没做」是看板还没接上。")}</div>`+
    ks.map(k=>`<div class="sec">${esc(A[k].name)}</div><div class="group">`+Object.keys(F).map(f=>`<div class="row"><div class="main"><div class="t" style="font-size:15px">${F[f]}</div>${(A[k].why_not||{})[f]?`<div class="s">${esc(tr(A[k].why_not[f]))}</div>`:""}</div><span style="color:${C[(A[k].can||{})[f]]||"var(--gray)"};flex:none;font-size:14px">${V[(A[k].can||{})[f]]||"—"}</span></div>`).join("")+canAttach(k)+`</div>`).join("")}

const now=()=>{const P=S.proj;return {P,R:P.roles||{developer:P.ai,checker:""},M:P.models||{},E:P.efforts||{},AS:S.aiStates||{}}};
/* a sheet that needs to know which AIs can be used: asked first, then draw(page) draws it over the page that waits.
   over: that page, open already: only drawn anew */
export const withAIs=(title,draw,over)=>S.proj?asked(title,draw,over):whenRead(loadProject,()=>asked(title,draw,over));  /* tapped before the project was read */
async function asked(title,draw,over){
  const page=over||sheet(title,`<div class="empty">${tr("正在查每家 AI 能不能用…")}</div>`);
  if(!S.aiStates||!over)try{S.aiStates=(await api("/api/ais")).ais}catch(e){S.aiStates={}}
  draw(page)}
const state=a=>!a?"":a.late?tr("问了一分钟没答完，不知道能不能用：过一会儿再打开这一页"):a.paid?(a.logged_in?tr("已填密钥 · 按量付费"):tr("未填密钥：在看板设置 → AI 账号里填")):!a.installed?tr("未安装"):a.logged_in===false?(a.afar?tr("对话能用，模型照样能选。但这台电脑上另有一份旧登录失效了，看板读到的是它。在这台电脑前登录一次，两边就用同一份。"):tr("未登录")):
  [tr("已安装"),a.logged_in?tr("已登录"):"",a.version?tr("版本 {v}",{v:esc(a.version)}):""].filter(Boolean).join(" · ")+(a.old?" · "+tr("版本过旧（最新 {v}），新模型可能列不出来：在终端里更新它",{v:esc(a.latest)}):"");
const ok=a=>a&&a.ready;
const probeOf=(a,m,e)=>(a?.probes||{})[`${m}|${e}`];
const pillOf=p=>!p?`<span class="pill p-gray">${tr("未检测")}</span>`:p.s==="ok"?`<span class="pill p-green">${tr("可用")}</span>`:p.s==="busy"?`<span class="pill p-orange">${tr("服务繁忙")}</span>`:`<span class="pill p-red">${tr("不可用")}</span>`;
export function rolePick(role,title,explain){const {P,R,M,E,AS}=now();
  const cur=R[role],a=AS[cur]||{};const m=M[role]||"",e=E[role]||"";const D=a.default||{};
  let h=`<div class="sec">${title}</div><div class="explain" style="margin-top:0">${explain}</div><div class="group">`+
    Object.entries(P.ais||{}).map(([k,t])=>{const st=AS[k];const out=st&&st.installed&&!st.paid&&!st.ready,two=st&&st.afar;const can=ok(st)||k===cur;
      return `<button class="row" ${out?`data-act="accounts"`:`data-role="${role}" data-ai="${k}"${can?"":" disabled style=\"opacity:.45\""}`}><div class="main"><div class="t">${esc(t)}</div><div class="s" style="overflow-wrap:anywhere${out||two?";-webkit-line-clamp:none":""}">${state(st)}</div></div>${out?`<span style="color:var(--blue);flex:none">${tr("去登录")}</span>`:""}${cur===k?'<span style="color:var(--blue)">✓</span>':""}</button>${two?`<button class="row" data-act="accounts"><div class="main"><div class="t" style="color:var(--blue)">${tr("去登录")}</div></div></button>`:""}`}).join("")+`</div>`;
  if(a.has_models&&ok(a)){const ms=a.models||[];
    h+=`<div class="explain" style="margin:10px 20px 6px">${a.paid?tr("{ai} 用哪个模型。列的是这家现在对你的密钥开放的；点「检测」会真发一句很短的话，会花一点钱，算在你设的每天上限里。",{ai:esc(a.name)})+(ms.length?"":" "+tr("这次这家没列出模型（没有回应，或密钥不对）：先用默认，或过一会儿再打开这一页。")):tr("{ai} 用哪个模型。列的是你的账号现在能用的；点「检测」会真发一句很短的话（用订阅额度，不花钱）。",{ai:esc(a.name)})+(a.unlisted?" "+tr("这次没问到它的模型，列的是上次问到的；过一分钟再打开这一页会重问。"):"")}</div><div class="group">`+
      `<button class="row" data-model="${role}" data-name=""><div class="main"><div class="t">${D.model?tr("{m} · 默认",{m:esc(modelName(D.model))}):tr("默认（它自己选）")}</div>${D.model?`<div class="s">${tr("不选的话就用它；它变了这里跟着变")}</div>`:""}</div>${!m?'<span style="color:var(--blue)">✓</span>':""}</button>`+
      ms.map(x=>{const p=probeOf(a,x.id,m===x.id?e:"");return `<div class="row" style="padding-right:12px"><button class="main" style="text-align:left" data-model="${role}" data-name="${esc(x.id)}"><div class="t" style="overflow-wrap:anywhere">${esc(modelName(x.id))}</div>${modelName(x.id)!==x.id?`<div class="s" style="overflow-wrap:anywhere">${esc(x.id)}</div>`:""}${p&&p.s!=="ok"&&p.why?`<div class="s" style="overflow-wrap:anywhere">${esc(p.why)}</div>`:""}</button>${pillOf(p)}<button class="btn plain" style="width:auto;flex:none;margin:0;padding:6px 10px" data-probe="${role}" data-name="${esc(x.id)}">${tr("检测")}</button>${m===x.id?'<span style="color:var(--blue)">✓</span>':""}</div>`}).join("")+`</div>`;
    const lv=(ms.find(x=>x.id===m)||{}).efforts||a.efforts||[];const de=m?(ms.find(x=>x.id===m)||{}).default_effort:D.effort;
    if(lv.length)h+=`<div class="explain" style="margin:10px 20px 6px">${tr("强度：越高想得越深、越慢，也越费额度。")}</div><div class="filters" style="flex-wrap:wrap;padding:0 16px">`+
      [""].concat(lv).map(x=>`<button class="fchip${e===x?" on":""}" data-effort="${role}" data-name="${esc(x)}">${x?effortName(x):de?tr("{e} · 默认",{e:effortName(de)}):tr("默认")}</button>`).join("")+`</div>`;
    else h+=`<div class="explain" style="margin:10px 20px 6px">${tr("强度：这家不提供，用它自己的默认。")}</div>`}
  return h}
function aiWhy(why){return why==="not installed"?tr("这台电脑上没装它。"):why==="not logged in"?tr("还没登录。"):why==="model not offered"?tr("你的账号现在不能用这个模型。"):why||""}
/* why a role was not switched: the AI is answering, or the AI or model cannot run here */
function roleWhy(r,why){return r==="unavailable"?aiWhy(why):sayWhy(r)}
/* its buttons; again(): draws the sheet they are on anew */
export function bindRoles(sh,again){const {P,R,M,E,AS}=now();
  const set=async(role,ai,model,effort,said)=>{try{const r=await askChat("/api/role",{role,ai,model,effort},{yes:tr("换"),open:tr("现在的对话正在你的终端里开着。换开发会把终端里的它关掉（内容都在，换回来还能接着说）。要换吗？"),background:tr("现在的对话在后台还有事在跑。换开发会先停掉这些事。要换吗？")});
    if(r.result==="declined")return;
    if(r.result!=="ok")return toast(roleWhy(r.result,r.why));await loadProject();again();toast(said)}catch(e){toast(e.message)}};
  const nameOf=k=>(P.ais||{})[k]||k,roleName=r=>r==="developer"?tr("开发"):tr("代码审查");
  sh.querySelectorAll("[data-role]").forEach(b=>b.onclick=()=>{const role=b.dataset.role,ai=b.dataset.ai;if(R[role]===ai)return;
    set(role,ai,"","",tr("{r}改成 {v}",{r:roleName(role),v:nameOf(ai)}))});
  sh.querySelectorAll("[data-model]").forEach(b=>b.onclick=()=>{const role=b.dataset.model,m=b.dataset.name;if((M[role]||"")===m)return;
    const lv=(((AS[R[role]]||{}).models||[]).find(x=>x.id===m)||{}).efforts||[];const e=lv.includes(E[role])?E[role]:"";
    set(role,R[role],m,e,tr("{r}用 {v}",{r:roleName(role),v:nameOf(R[role])+" · "+(m||tr("默认"))}))});
  sh.querySelectorAll("[data-effort]").forEach(b=>b.onclick=()=>{const role=b.dataset.effort,e=b.dataset.name;if((E[role]||"")===e)return;
    set(role,R[role],M[role]||"",e,tr("强度：{v}",{v:e?effortName(e):tr("默认")}))});
  sh.querySelectorAll("[data-probe]").forEach(b=>b.onclick=async()=>{const role=b.dataset.probe,m=b.dataset.name,ai=R[role];
    b.disabled=true;b.textContent=tr("检测中…");try{const r=await api("/api/probe",{ai,model:m,effort:M[role]===m?(E[role]||""):""});
      if(r.s==="refused"){again();return toast(said(r.said))}  /* not started (his daily limit, Codex near its line): says why, the model keeps its last result */
      ((S.aiStates[ai]||{}).probes||(S.aiStates[ai].probes={}))[`${m}|${M[role]===m?(E[role]||""):""}`]=r;again();
      toast(r.s==="ok"?tr("{m} 可用（{s} 秒）",{m,s:(r.ms/1000).toFixed(1)}):r.s==="busy"?tr("{m} 服务繁忙，过一会儿再试",{m}):tr("{m} 不可用",{m}))}catch(e){toast(e.message);again()}})}
/* the developer's model and effort alone: from the row under the box he writes in */
export function openModel(){const draw=page=>sheet(tr("模型和强度"),rolePick("developer",tr("谁来开发"),tr("和你对话、出方案、写代码的 AI。")),sh=>bindRoles(sh,()=>draw(page)),{over:page});
  return withAIs(tr("模型和强度"),draw)}
