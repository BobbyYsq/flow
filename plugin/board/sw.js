/* On his phone, apart from the page: woken by the phone's maker, it asks the board what there is to say and shows it (module
   page-notices; what is said and when: scripts/notices.py). The maker's server is told nothing. The board cannot be reached
   (the computer sleeps, Tailscale is off): only that there is something. */
const SOMETHING=new URL(location).searchParams.get("w")||"flow";
addEventListener("install",()=>skipWaiting());
addEventListener("activate",e=>e.waitUntil(clients.claim()));
async function news(){
  try{const s=await registration.pushManager.getSubscription();
    const r=await fetch("/api/phone",{method:"POST",headers:{"Content-Type":"application/json","X-Flow-Board":"1"},body:JSON.stringify({do:"news",end:s.endpoint}),signal:AbortSignal.timeout(8000)});
    const j=await r.json();if(r.ok&&j.news.length)return j.news}catch(e){}
  return [{title:"flow",text:SOMETHING,tag:"flow",p:""}]}
addEventListener("push",e=>e.waitUntil(news().then(all=>Promise.all(all.map(x=>registration.showNotification(x.title,{body:x.text,tag:x.tag,icon:"/icon-180.png",data:{p:x.p}}))))));
addEventListener("notificationclick",e=>{e.notification.close();const p=e.notification.data?.p||"";
  e.waitUntil(clients.matchAll({type:"window",includeUncontrolled:true}).then(async all=>{
    if(!all.length)return clients.openWindow(p?`/p/${encodeURIComponent(p)}#chat`:"/");
    all[0].postMessage({open:p});await all[0].focus()}))});
