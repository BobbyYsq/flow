/* 「备份」: a copy of this project's saves somewhere else, only if he wants one (module backup). */
import {$, api, ask, esc, S, said, toast, tr, ago} from "./core.js";
import {sheet} from "./sheets.js";
export async function openBackup(){
  const title=tr("备份"),url="/api/backup?p="+encodeURIComponent(S.pid);let d;
  try{d=await api(url)}catch(e){return toast(e.message)}
  const draw=first=>sheet(title,body(d),bind,first?{}:{replace:true});
  /* one thing he pressed: what came of it is said in a line, and the page shows where things stand now */
  const act=async(b,x,done,back)=>{const was=b.textContent;b.disabled=true;b.textContent=tr("请稍等…");
    try{d=await api("/api/backup",{p:S.pid,...x});if(d.said){b.disabled=false;b.textContent=was;return toast(said(d.said))}
      if(back){addEventListener("popstate",()=>draw(),{once:true});history.back()}else draw();toast(done)}catch(e){b.disabled=false;b.textContent=was;toast(e.message)}};
  const bind=el=>{
    const on=(id,f)=>{const b=$(id,el);if(b)b.onclick=()=>f(b)};
    on("#bknow",b=>act(b,{do:"push"},tr("备份好了")));
    on("#bkoff",async b=>{if(await ask(tr("以后不再往那里备份。已经在那里的不会删。"),tr("停止备份"),true))act(b,{do:"off"},tr("已停止备份"))});
    on("#bkfolder",b=>act(b,{do:"folder",where:$("#bkwhere",el).value},tr("备份好了")));
    el.querySelectorAll("[data-place]").forEach(b=>b.onclick=()=>{$("#bkwhere",el).value=b.dataset.place});
    el.querySelectorAll("[data-host]").forEach(b=>b.onclick=()=>openHost(d.hosts.find(h=>h.id===b.dataset.host),(btn,key)=>act(btn,{do:b.dataset.host,key},tr("备份好了"),true)))};
  draw(true)}
function body(d){
  const now=d.where?`<div class="group"><div class="row"><div class="main"><div class="t" style="overflow-wrap:anywhere">${esc(d.where)}</div><div class="s">${d.why?esc(said(d.why)):d.behind?tr("还有 {n} 次存档没备份",{n:d.behind}):tr("最新的都在那里了")}${d.t?" · "+tr("上次 {t}",{t:esc(ago(d.t))}):""}</div></div><span class="pill ${d.why?"p-red":d.behind?"p-orange":"p-green"}">${d.why?tr("没成"):d.behind?tr("该备份了"):tr("好了")}</span></div></div>
    <button class="btn" id="bknow">${tr("现在备份")}</button>${d.own?`<button class="btn plain" id="bkoff">${tr("停止备份")}</button>`:""}
    <div class="explain">${tr("设好以后，AI 每次存档都会自己备份，不用你点。")}</div>`:"";
  const pick=`<div class="sec">${tr("放进一个文件夹")}</div><div class="explain" style="margin-top:0">${tr("移动硬盘，或网盘会自动同步的文件夹。")}</div>
    <div class="group"><div class="row"><input class="field" id="bkwhere" placeholder="${tr("文件夹的位置")}" autocomplete="off" autocapitalize="off"></div>${d.places.map(([n,f])=>`<button class="row" data-place="${esc(f)}"><div class="main"><div class="t" style="color:var(--blue)">${esc(n)}</div></div></button>`).join("")}</div><button class="btn plain" id="bkfolder">${tr("备份到这个文件夹")}</button>
    <div class="sec">${tr("放到代码网站上")}</div><div class="explain" style="margin-top:0">${tr("flow 在你的账号下建一个只有你看得到的仓库。国内用 Gitee 最顺。")}</div>
    <div class="group">${d.hosts.map(h=>`<button class="row" data-host="${h.id}"><div class="main"><div class="t">${esc(h.name)}</div>${h.user?`<div class="s">${esc(h.user)}</div>`:""}</div><span class="chev">›</span></button>`).join("")}</div>`;
  return `<div class="explain" style="margin-top:0">${tr("你的代码和每一次存档都在这台电脑上，不备份也能用。备份是多放一份在别处：电脑坏了、丢了，还能拿回来。")}</div>`+
    (d.where?now+`<details class="more"><summary><div class="sec"><span>${tr("换个地方备份")}</span><span class="chev">›</span></div></summary>${pick}</details>`:pick)}
function openHost(h,go){
  const how={github:tr("页面打开后，什么都不用改，拉到最下面点绿色的「Generate token」，复制出来的那一串。"),gitlab:tr("页面打开后，什么都不用改，点「Create」或「Generate token」，复制出来的那一串。"),
    gitee:tr("点「生成新令牌」，勾上 user_info 和 projects，提交，复制出来的那一串。")}[h.id];
  sheet(h.name,`<div class="explain" style="margin-top:0">${tr("1. 打开下面的页面，没有账号就先注册一个（免费）。")}</div><a class="btn plain" style="text-align:center;text-decoration:none" href="${esc(h.page)}" target="_blank" rel="noopener">${tr("打开 {h} 的钥匙页",{h:esc(h.name)})}</a>
    <div class="explain">2. ${how}</div><div class="explain">${tr("3. 贴在这里：")}</div><div class="group"><div class="row"><input class="field" id="bkkey" type="password" autocomplete="off" placeholder="${h.user?tr("已经有一把了，留空就用它"):tr("粘贴")}"></div></div>
    <button class="btn" id="bkgo">${tr("建仓库并备份")}</button><div class="explain">${tr("钥匙只存在这台电脑上，只用来备份。")}</div>`,
    el=>{const b=$("#bkgo",el);b.onclick=()=>{const key=$("#bkkey",el).value.trim();if(!key&&!h.user)return toast(tr("先把钥匙贴进来"));go(b,key)}})}
