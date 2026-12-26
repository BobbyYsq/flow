/* A PDF as one page (viewer.js DRAW): every page one under the other as wide as the window, each a picture of the page (pdf.js) with its words laid
   over it unseen, as Firefox's own reader does: those are what he selects. Only the pages near the window are drawn (a phone has memory
   for a few, not a hundred), and the ones far away are let go again, except where his selection stands. */
import {lib} from "./core.js";
import {clean} from "./clean.js";

const WIDE=800,MOST=500,AREA=16e6;  /* px: a page's width at most when opened; how many pages are drawn; the largest picture an iPhone draws */
/* words as he would type them: a PDF often names a character by a twin that looks the same (「⾥」 for 「里」), which no search finds.
   Unicode's own rule turns back the twins from U+2F00; for those from U+2E80 on it only has a list (EquivalentUnifiedIdeograph.txt 18.0), here in their order */
const TWINS=[..."⺀厂乛乚乙亻冂𠘨刀刂卜㔾小小兀尣尢𡯂巳幺彑𫜹忄心扌攵⺚旡日月歺母民氵氺灬爫爫丬牛犭王𤴔目示礻𥫗糹纟罓罒㓁冗𦉫羊𦍌𦍋耂肀聿肉𦥑艹艹艹虎衤覀西见角𧢲讠贝𧾷车辶辶辶邑钅長镸长门𨸏阝雨青韦页风飞食𩙿飠饣𩠐马骨鬼鱼鸟卤麦黄黾斉齐歯齿竜龙龜亀龟"];
const plain=(pdfjs,t)=>pdfjs.normalizeUnicode(t).replace(/[\u2e80-\u2ef3]/g,c=>TWINS[c.charCodeAt(0)-0x2e80]).replace(/[\u2f00-\u2fd5]/g,c=>c.normalize("NFKC"));

/* d: the empty element to fill; view: the window it is read in. Returns how many pages the file has and how many are shown */
export async function pdfPages(data,d,view){const pdfjs=await import(lib("pdf.js"));pdfjs.GlobalWorkerOptions.workerSrc=lib("pdf.worker.js");
  const pdf=await pdfjs.getDocument({data}).promise,n=Math.min(pdf.numPages,MOST),sharp=Math.max(2,devicePixelRatio||1);let k=1,near=new Set();
  const width=()=>Math.min(WIDE,view.clientWidth-16)*k,setWidth=()=>d.style.setProperty("--pw",width());
  setWidth();
  for(let i=1;i<=n;i++){const p=await pdf.getPage(i),v=p.getViewport({scale:1}),b=document.createElement("div");
    b.className="vpg";b.style.setProperty("--uw",v.width);b.style.setProperty("--uh",v.height);b._p=p;b._v=v;d.append(b)}
  const picture=async b=>{const w=Math.min(width()*sharp,Math.sqrt(AREA*b._v.width/b._v.height));
    if(b._w>=w*.99&&b._w<=w*2)return;  /* drawn sharp enough, and not far larger than is seen */
    b._task?.cancel();b._w=w;const vp=b._p.getViewport({scale:w/b._v.width}),c=document.createElement("canvas");c.width=Math.round(vp.width);c.height=Math.round(vp.height);
    const task=b._task=b._p.render({canvas:c,viewport:vp});
    try{await task.promise}catch(e){c.width=c.height=1;if(b._task===task)b._w=0;return}  /* stopped: another was asked for, or it is far away */
    if(b._task!==task)return;const old=b.querySelector("canvas");if(old){old.replaceWith(c);old.width=old.height=1}else b.prepend(c)};
  const words=async b=>{if(b._words)return;const t=b._words=document.createElement("div");t.className="textLayer";
    try{await new pdfjs.TextLayer({textContentSource:b._p.streamTextContent(),container:t,viewport:b._v}).render();if(b._words===t)b.append(clean(t))}catch(e){if(b._words===t)b._words=null}};
  const held=b=>{const s=getSelection();return !!b._words&&!s.isCollapsed&&s.containsNode(b._words,true)};
  const drop=b=>{b._task?.cancel();b._task=null;b._w=0;const c=b.querySelector("canvas");if(c){c.width=c.height=1;c.remove()}
    if(!held(b)){b._words?.remove();b._words=null}};
  const io=new IntersectionObserver(es=>{for(const e of es){const b=e.target;if(e.isIntersecting){near.add(b);picture(b);words(b)}else if(near.delete(b))drop(b)}},{root:view,rootMargin:"150% 0px"});
  for(const b of d.children)io.observe(b);
  d.addEventListener("copy",e=>{const t=String(getSelection());if(!t)return;e.clipboardData.setData("text/plain",plain(pdfjs,t));e.preventDefault()});
  d._pinch=true;d._size=x=>{k=x;setWidth()};d._rest=()=>near.forEach(picture);
  const turned=()=>{if(!view.isConnected)return removeEventListener("resize",turned);const at=view.scrollTop/view.scrollHeight;setWidth();view.scrollTop=at*view.scrollHeight;  /* the page he was on */d._rest()};addEventListener("resize",turned);
  return {all:pdf.numPages,shown:n}}
