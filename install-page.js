/* the install page's own program (index.html): which system, the film of an install, copy buttons */
const $=s=>document.querySelector(s),RAW="https://raw.githubusercontent.com/BobbyYsq/flow/main/";
const CMD={mac:`curl -fsSL ${RAW}install.sh | bash`,linux:`curl -fsSL ${RAW}install.sh | bash`,win:`irm ${RAW}install.ps1 | iex`};
const ua=navigator.userAgent,phone=/iPhone|iPad|Android|Mobile/i.test(ua)||/Mac/.test(ua)&&navigator.maxTouchPoints>1;
const say=(zh,en)=>document.documentElement.lang==="zh"?zh:en;
let os=/Windows/i.test(ua)?"win":/Linux/i.test(ua)&&!phone?"linux":"mac";
function language(l){document.documentElement.lang=l;document.title=say("安装 flow","Install flow");$("#wname").textContent=os==="win"?"PowerShell":say("终端","Terminal")}
function system(o){os=o;document.querySelectorAll("[data-for]").forEach(e=>e.hidden=e.dataset.for!==o);
  document.querySelectorAll("[data-os]").forEach(b=>b.setAttribute("aria-pressed",b.dataset.os===o));$("#cmd").textContent=CMD[o];
  document.querySelectorAll(".un").forEach(e=>e.textContent=o==="win"?'python3 "$HOME\\.flow3\\plugin\\install.py" remove all':"python3 ~/.flow3/plugin/install.py remove all");language(document.documentElement.lang)}
/* how an install goes, drawn: one letter or line at a time; somebody who asked for no motion sees the last picture */
let run=0;const wait=ms=>new Promise(r=>setTimeout(r,ms));
async function film(){
  const me=++run,show=id=>["find","term","home"].forEach(x=>$("#"+x).hidden=x!==id),cap=(zh,en)=>$("#cap").textContent=say(zh,en);
  $("#home").src=say("home-zh.png","home-en.png");
  const end=()=>{show("home");cap("④ 浏览器自动打开 flow","4. flow opens in your browser")};
  if(matchMedia("(prefers-reduced-motion:reduce)").matches)return end();
  const type=async(el,text,ms,step=1)=>{for(let i=step;i<text.length+step;i+=step){if(me!==run)return;el.textContent=text.slice(0,i);await wait(ms)}};
  const out=$("#out"),lines=say(["安装 flow，大约 5～10 分钟。","✓ Git 有了","✓ Python 有了","→ 下载 flow","→ 装好看板，接上你电脑里已有的 AI 工具","✓ 装好了。浏览器里打开的就是 flow。"],
    ["Installing flow, about 5 to 10 minutes.","✓ Git is here","✓ Python is here","→ Downloading flow","→ Setting up the board and the AI tools you already have","✓ Done. flow is open in your browser."]);
  show("find");cap("① 找到「"+(os==="win"?"PowerShell":"终端")+"」，打开","1. Find "+(os==="win"?"PowerShell":"Terminal")+" and open it");
  await type($("#find"),os==="win"?"PowerShell":say("终端","Terminal"),180);await wait(900);if(me!==run)return;
  show("term");out.textContent="";cap("② 粘贴那一行，回车","2. Paste the line, press Enter");await wait(900);if(me!==run)return;
  out.textContent=(os==="win"?"PS> ":"$ ")+CMD[os];await wait(1800);if(me!==run)return;
  cap("③ 等它走完（这里快放）","3. Wait while it works (sped up here)");
  for(const l of lines){if(me!==run)return;out.textContent+="\n"+l;await wait(850)}
  await wait(700);if(me===run)end()}
function copy(text,b){const done=ok=>{const was=b.innerHTML;b.textContent=ok?say("复制好了","Copied"):say("没复制上，请自己选中","Please select it yourself");setTimeout(()=>b.innerHTML=was,1800)};
  navigator.clipboard?navigator.clipboard.writeText(text).then(()=>done(true),()=>done(false)):done(false)}
$("#lang").onclick=()=>{language(say("en","zh"));film()};$("#again").onclick=film;$("#copy").onclick=e=>copy(CMD[os],e.currentTarget);$("#send").onclick=e=>copy(location.href,e.currentTarget);
document.querySelectorAll("[data-os]").forEach(b=>b.onclick=()=>{system(b.dataset.os);film()});
$("#phone").hidden=!phone;document.documentElement.lang=/^zh/i.test(navigator.language)?"zh":"en";system(os);film();
