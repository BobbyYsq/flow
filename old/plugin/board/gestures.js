import {EDGE, STANDALONE} from "./sheet.js";

/* dragging and pinching a picture (the module map, an image he opens), as map and photo apps do. Only the drawn picture moves (one transform on its wrapper): nothing is
   laid out or drawn again while a finger moves, so it keeps up with the finger (a map stuttered when it was
   recomputed during a drag). coop (a map inside a page that scrolls: the overview and 「结构」, not full screen): one finger scrolls the page, two fingers
   move and zoom the map, a mouse wheel zooms only with ctrl or a trackpad pinch, as maps embedded in web pages do.
   Otherwise one finger drags, two pinch, the wheel zooms (wheel:"pan": the wheel moves it, as a document reader does;
   ctrl or a trackpad pinch zooms). clamp(t): where it may go (the viewer keeps a page from being dragged off).
   onT(t) runs after each frame drawn.
   size(k), for a drawing far larger than the window: draws it at k, so what stands on the page is as large as what he sees, and only that is moved. (The
   map is some 8000 px wide, shown at a fifteenth: Safari got all of it ready each time a finger began or stopped.) Asked when it comes to rest, and on the
   way once it has grown by half or shrunk to half, so it never stays blurred. */
export function gestures(view,inner,o){let t={...o.t},base=1,raf=0,start=null,moved=false,last=null,vel={x:0,y:0},fl=0;
  /* while a finger or the wheel moves, the picture is one layer moved as a whole, so it keeps up; when it stops it is
     an ordinary picture again, drawn anew at its size (Safari never redraws a layer it scaled: the text stayed blurry) */
  const draw=()=>{raf=0;if(t.k>base*1.5||t.k<base*.5)fresh();inner.style.transform=`translate(${t.x}px,${t.y}px) scale(${t.k/base})`;o.onT&&o.onT(t)};
  const fresh=()=>{if(!o.size||base===t.k)return false;base=t.k;o.size(base);return true},rest=()=>{if(fresh())draw()};
  const moving=()=>inner.classList.add("moving");
  const finish=()=>{inner.classList.remove("moving");rest();o.onEnd&&o.onEnd(t)};
  const set=n=>{t=o.clamp?o.clamp(n):n;if(!raf)raf=requestAnimationFrame(draw)};
  const ck=k=>Math.max(o.min,Math.min(o.max,k));
  const zoomAt=(px,py,k)=>{k=ck(k);const wx=(px-t.x)/t.k,wy=(py-t.y)/t.k;set({x:px-wx*k,y:py-wy*k,k})};
  const rel=(cx,cy)=>{const r=view.getBoundingClientRect();return [cx-r.left,cy-r.top]};
  const mid=ts=>{const [a,b]=[ts[0],ts[1]];return [...rel((a.clientX+b.clientX)/2,(a.clientY+b.clientY)/2),Math.hypot(a.clientX-b.clientX,a.clientY-b.clientY)]};
  const begin=ts=>{cancelAnimationFrame(fl);moving();
    if(ts.length>=2){const [mx,my,d]=mid(ts);start={pinch:true,mx,my,d:Math.max(d,1),t:{...t}}}
    else if(!o.coop&&ts.length===1){const [x,y]=rel(ts[0].clientX,ts[0].clientY);start={x,y,t:{...t}};last={x,y,at:performance.now()};vel={x:0,y:0}}
    else start=null};
  const fling=()=>{let v={...vel};const step=()=>{v={x:v.x*.94,y:v.y*.94};if(Math.hypot(v.x,v.y)<.02)return finish();set({x:t.x+v.x*16,y:t.y+v.y*16,k:t.k});fl=requestAnimationFrame(step)};fl=requestAnimationFrame(step)};
  view.addEventListener("touchstart",e=>{if(STANDALONE&&e.touches.length===1&&e.touches[0].clientX<=EDGE)return;/* the left edge is going back (edgeSwipe), as on iOS */if(e.touches.length===1)moved=false;begin(e.touches)},{passive:true});
  view.addEventListener("touchmove",e=>{if(!start)return;e.preventDefault();const ts=e.touches;
    if(start.pinch&&ts.length>=2){const [mx,my,d]=mid(ts);const k=ck(start.t.k*d/start.d);const wx=(start.mx-start.t.x)/start.t.k,wy=(start.my-start.t.y)/start.t.k;set({x:mx-wx*k,y:my-wy*k,k});moved=true}
    else if(!start.pinch){const [x,y]=rel(ts[0].clientX,ts[0].clientY);if(Math.abs(x-start.x)+Math.abs(y-start.y)>6)moved=true;
      const now=performance.now(),dt=Math.max(1,now-last.at);vel={x:(x-last.x)/dt,y:(y-last.y)/dt};last={x,y,at:now};set({x:start.t.x+x-start.x,y:start.t.y+y-start.y,k:t.k})}},{passive:false});
  const end=e=>{if(e.touches.length){begin(e.touches);return}
    if(start&&!start.pinch&&moved&&performance.now()-last.at<80)fling();else finish();start=null};
  view.addEventListener("touchend",end);view.addEventListener("touchcancel",end);
  view.addEventListener("mousedown",e=>{if(e.button!==0)return;moved=false;cancelAnimationFrame(fl);moving();const s={x:e.clientX,y:e.clientY,t:{...t}};
    const mv=ev=>{if(Math.abs(ev.clientX-s.x)+Math.abs(ev.clientY-s.y)>4)moved=true;set({x:s.t.x+ev.clientX-s.x,y:s.t.y+ev.clientY-s.y,k:t.k})};
    const up=()=>{removeEventListener("mousemove",mv);removeEventListener("mouseup",up);finish()};
    addEventListener("mousemove",mv);addEventListener("mouseup",up)});
  view.addEventListener("wheel",e=>{if(o.coop&&!e.ctrlKey)return;e.preventDefault();const [x,y]=rel(e.clientX,e.clientY);
    if(o.wheel==="pan"&&!e.ctrlKey){moving();set({x:t.x-e.deltaX,y:t.y-e.deltaY,k:t.k});clearTimeout(view._we);view._we=setTimeout(finish,200);return}
    moving();zoomAt(x,y,t.k*Math.exp(-Math.max(-60,Math.min(60,e.deltaY))*(e.ctrlKey?.01:.002)));clearTimeout(view._we);view._we=setTimeout(finish,200)},{passive:false});
  view.addEventListener("click",e=>{if(moved){e.stopPropagation();e.preventDefault();moved=false}},true);  /* a drag is not a tap */
  draw();rest();
  return {zoomAt:(...a)=>{zoomAt(...a);rest()},set:n=>{cancelAnimationFrame(fl);set(n);rest();o.onEnd&&o.onEnd(n)},get:()=>t}}
