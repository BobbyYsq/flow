/* 「卸载 flow」: what goes and what stays, his yes, and a last page that needs no board (module uninstall). */
import {$, api, esc} from "./core.js";
import {said, tr} from "./words.js";
import {ask, toast} from "./bits.js";
import {sheet, whenRead} from "./sheet.js";

const list=(items,none)=>items.length?items.map(x=>`<div class="row"><div class="main"><div class="t" style="font-size:15px;overflow-wrap:anywhere;display:block">${esc(x)}</div></div></div>`).join(""):`<div class="row"><div class="main"><div class="s">${none}</div></div></div>`;
export const openUninstall=()=>whenRead(()=>api("/api/uninstall"),open);
function open(d){
  sheet(tr("卸载 flow"),`<div class="sec">${tr("会删掉")}</div><div class="group">${list([tr("flow 的程序、桌面图标、开机启动"),tr("你的设置和填过的密钥，还有：{x}（都在 {h}）",{x:d.his.map(said).join(tr("、")),h:d.home})])}</div>
    <div class="group" style="margin-top:12px"><label class="row"><div class="main"><div class="t">${tr("留着我的设置和密钥")}</div><div class="s">${tr("以后再装 flow，项目列表和设置都还在")}</div></div><input type="checkbox" class="sw" id="unkeep"></label></div>
    <div class="sec">${tr("不会动：你的项目")}</div><div class="group">${list(d.projects,tr("还没有项目"))}</div>
    ${d.own.length?`<div class="sec">${tr("不会动：你自己放进 flow 文件夹的")}</div><div class="group">${list(d.own)}</div>`:""}
    <div class="sec">${tr("不会动：这些程序，别的地方可能在用")}</div><div class="group">${list(d.programs.length?[d.programs.join("、")]:[],tr("没有"))}</div>
    ${d.stuck?`<div class="sec">${tr("要你自己删")}</div><div class="group"><div class="row"><code style="user-select:all;overflow-wrap:anywhere">${esc(d.stuck)}</code></div></div><div class="explain">${tr("这台电脑不让 flow 删这个文件，可能是安全软件拦的。卸载后请你自己删掉它，不然开机时可能弹出报错。")}</div>`:""}
    <button class="btn danger" id="ungo">${tr("卸载 flow")}</button>`,el=>{
    const b=$("#ungo",el);b.onclick=async()=>{const keep=$("#unkeep",el).checked;
      if(!await ask(keep?tr("卸载 flow？你的设置、密钥和项目都留着。"):tr("卸载 flow，并删掉你的设置和密钥？删了就找不回来。你的项目不会动。"),tr("卸载"),true))return;
      b.disabled=true;b.textContent=tr("请稍等…");
      try{const r=await api("/api/uninstall",{all:!keep});if(r.said){b.disabled=false;b.textContent=tr("卸载 flow");return toast(said(r.said))}goodbye(d,keep)}
      catch(e){toast(e.message);b.disabled=false;b.textContent=tr("卸载 flow")}}})}
/* the board goes away while this page is open: it says so itself, over everything */
async function goodbye(d,keep){const p=document.createElement("div");p.id="goodbye";p.style.cssText="position:fixed;inset:0;z-index:999;background:var(--bg);display:flex;flex-direction:column;align-items:center;justify-content:center;padding:24px;text-align:center;gap:10px";
  const say=(t,s)=>p.innerHTML=`<div style="font-size:22px;font-weight:600">${t}</div><div class="explain" style="max-width:460px;overflow-wrap:anywhere">${s}</div>`;
  say(tr("正在卸载…"),tr("大约半分钟，先别关这个页面。"));document.body.append(p);
  for(let i=0,gone=0;i<60;i++){await new Promise(r=>setTimeout(r,1500));
    gone=await fetch("/icon-180.png?"+i,{cache:"no-store"}).then(()=>0,()=>gone+1);
    if(gone>1)return say(tr("flow 已经停了"),tr("最后的文件正在删，一分钟内删完。有删不掉的，桌面上会多出一个文件「flow 没删干净」，写着是哪些。你的项目都还在原来的文件夹里。这个页面可以关了。")+(d.stuck?`<br>${tr("还剩一个文件要你自己删：")}<br><code style="user-select:all">${esc(d.stuck)}</code>`:""))}
  say(tr("没卸成"),tr("flow 还开着。在电脑的终端（Windows 是 PowerShell）里运行这一行：")+`<br><code style="user-select:all">${esc(d.commands[keep?0:1])}</code>`)}
