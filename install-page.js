/* the install page's own program (index.html): which system, the film of an install (it follows the scrolling), copy buttons */
const $=s=>document.querySelector(s),RAW="https://raw.githubusercontent.com/BobbyYsq/flow/main/";
const CMD={mac:`curl -fsSL ${RAW}install.sh | bash`,linux:`curl -fsSL ${RAW}install.sh | bash`,win:`irm ${RAW}install.ps1 | iex`};
const ua=navigator.userAgent,phone=/iPhone|iPad|Android|Mobile/i.test(ua)||/Mac/.test(ua)&&navigator.maxTouchPoints>1;
const say=(zh,en)=>document.documentElement.lang==="zh"?zh:en;
let os=/Windows/i.test(ua)?"win":/Linux/i.test(ua)&&!phone?"linux":"mac";
function language(l){document.documentElement.lang=l;document.title=say("安装 flow","Install flow");$("#wname").textContent=os==="win"?"PowerShell":say("终端","Terminal")}
function system(o){os=o;document.querySelectorAll("[data-for]").forEach(e=>e.hidden=e.dataset.for!==o);
  document.querySelectorAll("[data-os]").forEach(b=>b.setAttribute("aria-pressed",b.dataset.os===o));$("#cmd").textContent=CMD[o];
  document.querySelectorAll(".un").forEach(e=>e.textContent=o==="win"?'python3 "$HOME\\.flow3\\plugin\\install.py" remove':"python3 ~/.flow3/plugin/install.py remove");language(document.documentElement.lang)}
/* how an install goes, drawn: p is how far down its track the page is, 0 to 1. The same p is always the same picture, so scrolling
   back runs it backwards; nothing moves by itself. Somebody who asked for no motion gets the last picture and no track */
const still=matchMedia("(prefers-reduced-motion:reduce)"),track=$("#track"),fig=track.firstElementChild;
function draw(p){
  const cap=(zh,en)=>$("#cap").textContent=say(zh,en),win=os==="win",name=win?"PowerShell":say("终端","Terminal");
  const part=(a,b)=>Math.min(1,Math.max(0,(p-a)/(b-a))),cut=(text,k)=>text.slice(0,Math.round(text.length*k));
  const lines=say(["安装 flow，大约 5～10 分钟。","✓ Git 有了","✓ Python 有了","→ 下载 flow","→ 装好看板，接上你电脑里已有的 AI 工具","✓ 装好了。浏览器里打开的就是 flow。"],
    ["Installing flow, about 5 to 10 minutes.","✓ Git is here","✓ Python is here","→ Downloading flow","→ Setting up the board and the AI tools you already have","✓ Done. flow is open in your browser."]);
  const at=p<.2?"find":p<.85?"term":"home";["find","term","home"].forEach(x=>$("#"+x).hidden=x!==at);
  $("#find").textContent=cut(name,part(.02,.15));
  $("#out").textContent=(win?"PS> ":"$ ")+cut(CMD[os],part(.22,.4))+lines.slice(0,Math.floor(part(.42,.78)*lines.length)).map(l=>"\n"+l).join("");
  $("#out").scrollTop=1e6;  // as a terminal does: the newest line is always in sight
  if(at==="find")cap("① 找到「"+name+"」，打开","1. Find "+name+" and open it");
  else if(at==="home")cap("④ 浏览器自动打开 flow","4. flow opens in your browser");
  else if(p<.42)cap("② 粘贴那一行，回车","2. Paste the line, press Enter");
  else cap("③ 等它走完","3. Wait while it works")}
function film(){
  const src=say("home-zh.png","home-en.png");if($("#home").getAttribute("src")!==src)$("#home").src=src;
  if(still.matches){track.classList.remove("on");return draw(1)}
  track.style.setProperty("--h",fig.offsetHeight+"px");track.classList.add("on");
  const room=track.offsetHeight-fig.offsetHeight;  // how far the page scrolls while the film stands still
  draw(Math.min(1,Math.max(0,(fig.getBoundingClientRect().top-track.getBoundingClientRect().top)/room)))}
let due=0;const soon=()=>{due=due||requestAnimationFrame(()=>{due=0;film()})};
addEventListener("scroll",soon,{passive:true});addEventListener("resize",soon);still.addEventListener("change",soon);
function copy(text,b){const done=ok=>{const was=b.innerHTML;b.textContent=ok?say("复制好了","Copied"):say("没复制上，请自己选中","Please select it yourself");setTimeout(()=>b.innerHTML=was,1800)};
  navigator.clipboard?navigator.clipboard.writeText(text).then(()=>done(true),()=>done(false)):done(false)}
$("#lang").onclick=()=>{language(say("en","zh"));film()};$("#copy").onclick=e=>copy(CMD[os],e.currentTarget);$("#send").onclick=e=>copy(location.href,e.currentTarget);
document.querySelectorAll("[data-os]").forEach(b=>b.onclick=()=>{system(b.dataset.os);film()});
$("#phone").hidden=!phone;document.documentElement.lang=/^zh/i.test(navigator.language)?"zh":"en";system(os);film();
