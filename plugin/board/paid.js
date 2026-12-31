/* an API key: adding one, and its daily limit */
import {$, api, esc, S} from "./core.js";
import {said, tr} from "./words.js";
import {ask, toast} from "./bits.js";
import {loadHome} from "./data.js";
import {backTo, closeSheet, SH, sheet, whenRead} from "./sheet.js";
import {capRule, loadUsage} from "./quota.js";

/* a saved key deleted, wherever he does it: his yes, then everything the page shows of it read again. True when it is gone */
export async function dropKey(id){if(!await ask(tr("删除这条 API 密钥？保存的密钥也一起删掉。"),tr("删除"),true))return false;
  try{await api("/api/apikey",{delete:id});await loadHome();loadUsage();return true}catch(err){toast(err.message);return false}}
/* a plan's card where nobody but him can tell what he pasted (ais.unsure): his switch, the same on the key's own page and beside its limit */
export const monthly=e=>e.unsure?`<div class="group" style="margin-top:12px"><label class="row"><div class="main"><div class="t">${tr("这是包月的")}</div><div class="s wrap">${e.monthly?tr("没有每天上限。它要是用多少付多少的，关掉这个，就有上限了。"):tr("flow 分不出这把是包月的，还是用多少付多少的，所以先设了每天上限：{c} 字。确定是包月的，打开它，上限就没了。",{c:Number(e.daily_tokens||0).toLocaleString()})}</div></div><input type="checkbox" class="sw" id="bymonth"${e.monthly?" checked":""}></label></div>`:"";
export const sayMonthly=async(id,on)=>{const r=await api("/api/cap",{id,monthly:on});await loadHome();loadUsage();return r.entry};
export function bindMonthly(el,id,then){const b=$("#bymonth",el);if(b)b.onchange=async()=>{b.disabled=true;try{then(await sayMonthly(id,b.checked))}catch(e){b.checked=!b.checked;b.disabled=false;toast(e.message)}}}
/* his daily limit for one paid entry: one sheet, reached from the API key list, a paid quota ring and a refusal in the chat */
export const openCap=id=>whenRead(loadHome,()=>cap(id));  /* read fresh: the project page has no home data, and today's use moves */
function cap(id){const e=(S.home?.paid||[]).find(x=>x.id===id);if(!e)return toast(tr("这条 API 密钥已经不在了"));
  sheet(tr("每天上限"),`<div class="sec">${esc(e.name)}</div><div class="group"><div class="row"><div class="main"><div class="t">${tr("今天用了 {u} 字，上限 {c}",{u:Number(e.used_today||0).toLocaleString(),c:e.daily_tokens?Number(e.daily_tokens).toLocaleString():tr("没设")})}</div>${e.turns?`<div class="s">${tr("按这台电脑最近的用量，这个上限每天大约够 {n} 句话",{n:e.turns})}</div>`:""}</div></div></div>
    <div class="sec">${tr("每天最多用多少字（token）")}</div><div class="group"><div class="row"><input class="field" id="capv" type="number" min="1" inputmode="numeric" value="${esc(e.daily_tokens||"")}" autocomplete="off"></div></div>${monthly(e)}
    <div class="explain">${tr("单位是字（token）：AI 新读的、写的都算；它重复读的缓存不算（价钱约百分之一）。存了马上生效：用量低于新上限就能接着用。花了多少钱以这家网站上的账单为准。")}</div><button class="btn" id="capsave">${tr("保存")}</button><button class="btn plain" id="capdel" style="color:var(--red)">${tr("删除这条 API 密钥")}</button>`,sh=>{
    bindMonthly(sh,id,()=>{closeSheet();toast(tr("记下了：包月的，没有每天上限"))});
    $("#capdel",sh).onclick=async()=>{if(await dropKey(id))closeSheet()};
    $("#capsave",sh).onclick=async()=>{try{await api("/api/cap",{id,daily_tokens:$("#capv",sh).value});await loadHome();loadUsage();closeSheet();toast(tr("上限改好了"))}catch(err){toast(err.message)}}})}
/* back: what to do on the page he came from once it is saved; this puts that page before him, however many it opened itself (from) */
export const openPaid=(vendor,back,from=SH.stack.length)=>S.home?add(vendor,back,from):whenRead(loadHome,()=>add(vendor,back,from));
function add(vendor,back,from){
  /* the vendors and their names come from the vendor table (ais.PRESETS), the one place a vendor is described; the
     home data carries it, not yet loaded when the board was opened straight on a project */
  const P=S.home?.presets||{};const V=k=>said((P[k]||{}).name)||k;
  if(!vendor){sheet(tr("加一个 API 密钥"),`<div class="explain" style="margin-top:0">${tr("选是哪一家的接口。选好只要贴密钥、写每天上限；用哪个模型到项目设置里从它列出的里面选。")}</div><div class="group">`+Object.keys(P).filter(k=>!P[k].plan).map(k=>`<button class="row" data-v="${k}"><div class="main"><div class="t">${esc(V(k))}</div></div><span class="chev">›</span></button>`).join("")+`</div>`,sh=>sh.querySelectorAll("[data-v]").forEach(b=>b.onclick=()=>openPaid(b.dataset.v,back,from)));return}
  const pre=P[vendor]||{};const other=vendor==="other";
  const f=(id,label,val,ph,type)=>`<div class="sec">${label}</div><div class="group"><div class="row"><input class="field" id="${id}" type="${type||"text"}" value="${esc(val||"")}" placeholder="${esc(ph||"")}" autocomplete="off"></div></div>`;
  sheet(V(vendor),(other?f("pname",tr("名字"),"",tr("例如 Kimi")):"")+
    (other?f("purl",tr("地址"),"","https://…"):"")+
    (other?`<div class="sec">${tr("它和哪家的格式一样")}</div><div class="group">${["anthropic","openai"].map(x=>`<label class="row"><input type="radio" name="pfmt" value="${x}" ${x==="openai"?"checked":""}><div class="main"><div class="t">${x==="anthropic"?tr("和 Anthropic 一样（由 Claude Code 来跑）"):tr("和 OpenAI 一样（由 Codex 来跑）")}</div></div></label>`).join("")}</div>`:"")+
    f("pkey",tr("密钥"),"","sk-…","password")+(other?f("pmodel",tr("模型（不填就用默认）"),"",""):"")+f("pcap",tr("每天最多用多少字（token）"),"",tr("不填：新加的每天 {n}；已经有的照原样",{n:S.home?.new_cap?.toLocaleString()}),"number")+
    `<div class="explain">${tr("密钥只存在这台电脑上一个只有你这个电脑用户能读的文件里，页面上只显示最后四位，不发到别处；看板开的 AI 不会自动拿到它，但 AI 也是用你这个用户在跑，它若故意去读这个文件是挡不住的。")} ${capRule()}</div><button class="btn" id="psave">${tr("保存")}</button>`,sh=>{
    $("#psave",sh).onclick=async ev=>{const b=ev.currentTarget,v=x=>($("#"+x,sh)||{}).value||"";const fmt=other?(sh.querySelector("[name=pfmt]:checked")||{}).value:"";
      b.disabled=true;b.textContent=tr("请稍等…");  /* another key where he has one is tried first */
      try{await api("/api/apikey",{vendor,name:other?v("pname"):"",url:v("purl"),format:fmt,key:v("pkey"),model:v("pmodel"),...(v("pcap").trim()?{daily_tokens:v("pcap")}:{})});await loadHome();if(back)backTo(from,back);else closeSheet();toast(tr("已保存。在项目设置里就能选它。"))}catch(e){toast(e.message);b.disabled=false;b.textContent=tr("保存")}}})}
