/* the board's data on the page: reads the home page, a project and its chat from the board, and asks the page to draw itself again */
import {api, cut, pending, S, WIDE} from "./core.js";
import {openPage} from "./opening.js";

/* what is on screen: a phone shows one screen; a computer shows the project list, the chat and one right-hand tab together */
export const shows=x=>x==="home"?(WIDE.matches||S.view==="home"):x==="chat"?(S.view==="project"&&(WIDE.matches||S.tab==="chat")):(S.view==="project"&&S.tab===x);
/* what only the whole page can do is put in here by the page itself (page.js: onPage), so whatever reads or changes the
   data can ask for a redraw without knowing any page */
const PAGE={};
export const onPage=p=>Object.assign(PAGE,p);
export const render=force=>PAGE.draw(force);
/* reading: each of these says whether it got it; what went wrong is shown by cut */
async function readHome(){try{S.home=await api("/api/home");S.online=true;return true}catch(e){cut(e);return false}}
/* whether its AI is working: only the chat says (loadChat) */
async function readProject(){
  try{const p=await api(`/api/project?p=${encodeURIComponent(S.pid)}`);S.proj=p;S.online=true;return true}
  catch(e){if(e.message==="no such project")openPage(null);else cut(e);return false}}
export async function loadHome(){if(await readHome()&&!S.home.settings.chosen&&!S.home.projects.length)try{await PAGE.firstLanguage()}catch(e){cut(e)}if(shows("home"))render()}
export async function loadProject(){await Promise.all([readProject().then(()=>render()),loadChat(true)])}
/* the heartbeat: what is on screen read again. False: some of it did not come, so it is asked for again at the next beat */
export async function refresh(){let all=!shows("home")||await readHome();if(S.pid)all=await readProject()&&all;render();if(S.pid)all=await loadChat()&&all;return all}
/* a chat is read from its end: its last lines at once, those before them when he scrolls up to them (loadEarlier) */
const LAST=400,chatAt=x=>`/api/chat?${new URLSearchParams({p:S.pid,...x})}`;
export async function loadEarlier(){const n=S.earlier,of=S.chatN.split(".").slice(2).join();let r;try{r=await api(chatAt({since:0,first:n}))}catch(e){return false}
  if(n!==S.earlier||r.next.split(".").slice(2).join()!==of)return false;  /* another chat meanwhile */
  S.chat=r.entries.concat(S.chat);S.earlier=0;return true}
const left=l=>l?l.n+l.what:"";  /* what still runs behind the chat, without how long: that counts by itself (page.js) */
export async function loadChat(reset){
  if(!S.pid)return true;
  /* two reads can be on their way at once (the heartbeat, opening a chat): an answer counted from a place another one
     already moved past would add the same lines again, so it is dropped */
  const since=reset?0:S.chatN;let r;try{r=await api(chatAt({since,last:LAST,from:pending.get()?.t||""}))}catch(e){return false}
  if(!reset&&!r.reset&&since!==S.chatN)return true;
    if(reset||r.reset||!since){S.chat=r.entries;S.earlier=r.earlier;S.shown=null}else if(r.entries.length)S.chat=S.chat.concat(r.entries);S.chatN=r.next;const had=pending.get();PAGE.settle();
    const wch=JSON.stringify(r.with)!==JSON.stringify(S.with)||JSON.stringify(r.queue||[])!==JSON.stringify(S.queue);S.with=r.with;S.queue=r.queue||[];
    const changed=wch||r.reset||r.entries.length||S.running!==r.running||S.open!==r.open||S.handover!==r.handover||left(S.left)!==left(r.left)||had!==null&&!pending.get();S.running=r.running;S.began=Date.now()-(r.left||r).took*1000;S.left=r.left;S.open=r.open;S.handover=r.handover;
    if(S.view==="project"&&(reset||changed))render(reset);return true}
