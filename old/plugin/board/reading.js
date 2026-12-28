/* The window a file is read in (viewer.js show): everything but a picture. It scrolls as any web page does, by the browser itself,
   so a finger held on the words selects them, as everywhere on his phone (he: 「它会到处滑动导致无法拖选文字内容」: on the map's canvas
   one finger drags, and nothing can be selected). Nothing here takes a finger or the mouse; two fingers only on a page that asks for it.
   ＋ and －: how large. A page says itself what that means, as page._size(k); without one its words grow and fold again to the
   window. page._pinch: a page whose layout is fixed (a PDF), also sized with two fingers, around the place they hold. */
const WORDS={min:.6,max:3,step:1.2},FIXED={min:.5,max:6,step:1.4};
export function reading(view,page){const lim=page._pinch?FIXED:WORDS;let k=1,raf=0,want=null,two=null,rest=0;
  view.classList.add("vread");
  const size=page._size||(n=>{page.style.zoom=n===1?"":n});
  /* the place at (x,y) in the window stays there: a fixed page grows evenly; words fold anew, so the share of the way down is kept */
  const put=(n,x,y)=>{n=Math.max(lim.min,Math.min(lim.max,n));if(n===k)return;
    const w=view.scrollWidth,h=view.scrollHeight,l=view.scrollLeft,t=view.scrollTop;size(n);k=n;
    view.scrollTop=(t+y)*view.scrollHeight/h-y;view.scrollLeft=(l+x)*view.scrollWidth/w-x;
    clearTimeout(rest);rest=setTimeout(()=>page._rest?.(),200)};  /* it stopped changing: drawn sharp at this size */
  /* one change a frame, however often the fingers or the wheel report */
  const soon=(...a)=>{want=a;raf||=requestAnimationFrame(()=>{raf=0;put(...want)})};
  const at=(x,y)=>{const r=view.getBoundingClientRect();return [x-r.left,y-r.top]};
  const hold=ts=>[...at((ts[0].clientX+ts[1].clientX)/2,(ts[0].clientY+ts[1].clientY)/2),Math.hypot(ts[0].clientX-ts[1].clientX,ts[0].clientY-ts[1].clientY)||1];
  if(page._pinch){
    view.addEventListener("touchstart",e=>{two=null;if(e.touches.length!==2)return;e.preventDefault();two={d:hold(e.touches)[2],k}},{passive:false});
    view.addEventListener("touchmove",e=>{if(!two||e.touches.length!==2)return;e.preventDefault();const [x,y,d]=hold(e.touches);soon(two.k*d/two.d,x,y)},{passive:false});
    for(const n of ["touchend","touchcancel"])view.addEventListener(n,e=>{if(e.touches.length<2)two=null})}
  view.addEventListener("wheel",e=>{if(!e.ctrlKey)return;e.preventDefault();  /* a trackpad's pinch */
    soon((raf?want[0]:k)*Math.exp(-Math.max(-60,Math.min(60,e.deltaY))*.01),...at(e.clientX,e.clientY))},{passive:false});
  return {step:up=>put(k*(up?lim.step:1/lim.step),view.clientWidth/2,0),fit:()=>put(1,view.clientWidth/2,0)}}
