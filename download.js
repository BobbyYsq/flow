/* the download page's own program: which system, the address for a computer, and how an install goes, drawn as one scrolls past it.
   Without it the page shows every system's line one under the other, and the last picture */
(()=>{
const $=s=>document.querySelector(s),all=s=>[...document.querySelectorAll(s)];
const ua=navigator.userAgent,phone=/iPhone|iPad|Android|Mobile/i.test(ua)||/Mac/.test(ua)&&navigator.maxTouchPoints>1;
let os=/Windows/i.test(ua)?"windows":/Linux/i.test(ua)&&!phone?"linux":"mac";
const line=()=>$(`.steps .line[data-for~="${os}"] code`).textContent;
function system(o){os=o;all("[data-for]").forEach(e=>e.hidden=!e.dataset.for.split(" ").includes(o));all("[data-os]").forEach(b=>b.setAttribute("aria-pressed",b.dataset.os===o))}

/* what the two install programs print, word for word (tests/website_walk.py holds them side by side) */
const DONE=[["✓ 装好了。浏览器里打开的就是 flow","✓ Done. flow is open in your browser"]];
const SET=["→ 装好看板，接上你电脑里已有的 AI 工具","→ Setting up the board and the AI tools you already have"],GET=["→ 下载 flow","→ Downloading flow"],HI=["安装 flow，大约 5～10 分钟。","Installing flow, about 5 to 10 minutes."];
const PRINTS={unix:[HI,["✓ Git 和 Python 都有了","✓ Git and Python are here"],GET,SET,...DONE],windows:[HI,["✓ Git 有了","✓ Git is here"],["✓ Python 有了","✓ Python is here"],GET,SET,...DONE]};
/* p is how far down its track the page is, 0 to 1. The same p is always the same picture, so scrolling back runs it backwards;
   nothing moves by itself. Somebody who asked for no motion gets the last picture and no track */
const still=matchMedia("(prefers-reduced-motion:reduce)"),track=$("#track"),fig=track.firstElementChild;
function draw(p){
  const cap=(zh,en)=>{const t=say(zh,en);if($("#cap").textContent!==t)$("#cap").textContent=t},win=os==="windows",name=win?"PowerShell":say("终端","Terminal");
  const part=(a,b)=>Math.min(1,Math.max(0,(p-a)/(b-a))),cut=(text,k)=>text.slice(0,Math.round(text.length*k));
  const lines=PRINTS[win?"windows":"unix"].map(l=>say(...l));
  const at=p<.2?"find":p<.85?"term":"home";["find","term","home"].forEach(x=>$("#"+x).hidden=x!==at);
  $("#wname").textContent=name;$("#find").textContent=cut(name,part(.02,.15));
  $("#out").textContent=(win?"PS> ":"$ ")+cut(line(),part(.22,.4))+lines.slice(0,Math.floor(part(.42,.78)*lines.length)).map(l=>"\n"+l).join("");
  $("#out").scrollTop=1e6;  // as a terminal does: the newest line is always in sight
  if(at==="find")cap("① 找到「"+name+"」，打开","1. Find "+name+" and open it");
  else if(at==="home")cap("④ 浏览器打开 flow，点「没用过，全新开始」","4. It opens: press “No, start fresh”");
  else if(p<.42)cap("② 粘贴那一行，回车","2. Paste the line, press Enter");
  else cap("③ 等它走完","3. Wait while it works")}
function film(){
  if(still.matches){track.classList.remove("on");return draw(1)}
  track.style.setProperty("--h",fig.offsetHeight+"px");track.classList.add("on");
  const room=track.offsetHeight-fig.offsetHeight;  // how far the page scrolls while the film stands still
  draw(Math.min(1,Math.max(0,(fig.getBoundingClientRect().top-track.getBoundingClientRect().top)/room)))}
let due=0;const soon=()=>{due=due||requestAnimationFrame(()=>{due=0;film()})};
addEventListener("scroll",soon,{passive:true});addEventListener("resize",soon);still.addEventListener("change",soon);
all("[data-os]").forEach(b=>b.onclick=()=>{system(b.dataset.os);film()});
$("#phone").hidden=!phone;system(os);film();
})();
