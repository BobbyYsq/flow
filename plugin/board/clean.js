/* The one gate a file's drawing passes before it stands on the page. The file may be anyone's, and whatever runs on the page
   runs as him, signed in: so nothing that runs comes through (a program, an on… of any element, a javascript: link), and a
   web page inside the file is shown sealed (no program runs in it). viewer.js draw() sends every kind through here; a kind
   drawn from written html (a sheet) must be cleaned before it is any page's html: its pictures' onerror would run at once. */
const RUNS="script,object,embed,base,meta,link,noscript,template,frame,frameset,portal",LINK=new Set(["href","xlink:href","action","formaction","src","data","poster"]);
const kind=v=>{try{return new URL(v,location.href).protocol}catch(e){return ""}};
export function clean(root){
  root.querySelectorAll(RUNS).forEach(e=>e.remove());
  for(const e of root.querySelectorAll("*")){
    for(const a of [...e.attributes]){const n=a.name.toLowerCase(),to=LINK.has(n)&&kind(a.value);
      if(n.startsWith("on")||to!==false&&!(/^(https?|mailto):$/.test(to)||n==="src"&&/^(blob:|data:)$/.test(to)))e.removeAttribute(a.name)}
    if(e.localName==="iframe"&&!(e.hasAttribute("sandbox")&&!e.sandbox.contains("allow-scripts")))e.setAttribute("sandbox","");
    if(/^(animate|set)/i.test(e.localName))e.remove()}  /* a moving drawing can put a javascript: address into a link afterwards */
  return root}
