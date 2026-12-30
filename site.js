/* what every page of the website does by itself: the menu, the language somebody chose, copying, things coming in as one scrolls.
   Without it every page can still be read and every link works. */
(()=>{
const root=document.documentElement,$=s=>document.querySelector(s),all=s=>[...document.querySelectorAll(s)];
root.classList.add("js");
window.say=(zh,en)=>root.lang.startsWith("zh")?zh:en;

const head=$(".top"),open=$("#open"),groups=all("nav details");
const moved=()=>head.classList.toggle("moved",scrollY>8);addEventListener("scroll",moved,{passive:true});moved();
const small=matchMedia("(max-width:920px)");
const show=on=>{root.classList.toggle("shown",on);open.setAttribute("aria-expanded",on);if(!on)groups.forEach(g=>g.open=false)};
open.setAttribute("role","button");show(false);
open.onclick=e=>{e.preventDefault();show(!root.classList.contains("shown"))};
open.onkeydown=e=>{if(e.key===" "){e.preventDefault();open.click()}};
groups.forEach(g=>g.addEventListener("toggle",()=>{if(g.open)groups.forEach(o=>{if(o!==g)o.open=false})}));
document.addEventListener("click",e=>{if(!e.target.closest("nav details")&&!small.matches)groups.forEach(g=>g.open=false)});
addEventListener("keydown",e=>{if(e.key!=="Escape")return;const g=groups.find(g=>g.open);if(g){g.open=false;g.firstElementChild.focus()}else if(root.classList.contains("shown")){show(false);open.focus()}});
small.addEventListener("change",()=>show(false));
addEventListener("pageshow",e=>{if(e.persisted)show(false)});

/* only a tap on it is a choice; the head of each English page reads it */
const lang=$("#lang");
lang.addEventListener("click",()=>{try{localStorage.setItem("flow-lang",lang.hreflang)}catch{}lang.href=lang.href.split("#")[0]+location.hash});

/* where a browser keeps the clipboard to itself the line is left selected, so that one touch or key copies it */
all("[data-copy]").forEach(b=>b.addEventListener("click",()=>{
  const was=b.dataset.was||(b.dataset.was=b.textContent),line=b.parentElement.querySelector("code");
  const done=ok=>{b.textContent=ok?say("复制好了","Copied"):say("选好了，请复制","Selected, now copy");clearTimeout(b.t);b.t=setTimeout(()=>b.textContent=was,ok?1800:8000)};
  const older=()=>{getSelection().selectAllChildren(line);let ok=false;try{ok=document.execCommand("copy")}catch{}done(ok)};
  navigator.clipboard?navigator.clipboard.writeText(line.textContent).then(()=>done(true),older):older()}));

/* "watch it" plays it: one press, not two */
all('a[href="#film"]').forEach(a=>a.addEventListener("click",()=>$("#film video").play().catch(()=>{})));

const seen=new IntersectionObserver(l=>l.forEach(x=>{if(x.isIntersecting){x.target.classList.add("in");seen.unobserve(x.target)}}),{rootMargin:"0px 0px -8% 0px"});
all(".rise").forEach(e=>seen.observe(e));
})();
