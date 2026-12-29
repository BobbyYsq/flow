/* what every file of the page stands on: the data (S), asking the board (api), what he typed and attached, his address.
   Beside it: words.js (his language), bits.js (small drawn pieces), md.js (markdown) */
import {tr} from "./words.js";

export const $=(s,r=document)=>r.querySelector(s);
export const esc=s=>String(s??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
export const ICON={
 overview:'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><rect x="3" y="3" width="8" height="8" rx="2"/><rect x="13" y="3" width="8" height="5" rx="2"/><rect x="13" y="10" width="8" height="11" rx="2"/><rect x="3" y="13" width="8" height="8" rx="2"/></svg>',
 chat:'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M4 5h16v11H9l-5 4z" stroke-linejoin="round"/></svg>',
 structure:'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><rect x="3" y="3" width="7" height="6" rx="1.5"/><rect x="14" y="15" width="7" height="6" rx="1.5"/><rect x="14" y="3" width="7" height="6" rx="1.5"/><path d="M10 6h4M17.5 9v6"/></svg>',
 docs:'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M6 3h9l4 4v14H6z" stroke-linejoin="round"/><path d="M9 11h7M9 15h7"/></svg>'};
/* one page shows one project: its address is /p/<project>#<tab>; another project is another page load, so nothing late from one project can land in another */
const PAGE_PID=(location.pathname.match(/^\/p\/([^/]+)/)||[])[1];
/* S: what the page knows now, one object every file reads. The whole list, and who may change each: a new name goes in here
   first, and what belongs to one file is changed through a function of that file.
   where he is     view (home | project), pid; tab, sview (the page inside 「结构」), ofocus (the task followed), sfilter, show (the tag lit on the maps), waits (the page he asked for is on its way in, not drawn yet): nav.js, page.js, events.js
   from the board  home, proj, chat + chatN (how far it was read; 0: not yet) + earlier (how many lines came before those here), with (who answers), queue, open, handover, running, began,
                   ver, page: data.js and page.js; running also by compose.js as he sends or stops
                   usage, quotaLine: quota.js · aiStates: roles.js
   the connection  online, trouble (cut, below), ticking
   what is open    shown (the first line of the chat that is drawn, counted from its start; null: the last part): talk.js, page.js
                   full (the map over the whole screen): sheet.js, map.js · editP, hfilter: events.js
                   slashAll: compose.js · cfold: structure.js · lists, files: files.js · cpHidden: chat.js
   how it was left sp (each page's scroll), gh (each map's height), pz (each map's place and zoom) */
export let S={view:PAGE_PID?"project":"home",pid:PAGE_PID?decodeURIComponent(PAGE_PID):null,tab:"overview",sview:"mods",waits:false,sfilter:null,home:null,proj:null,chat:[],chatN:0,earlier:0,shown:null,queue:[],running:false,ver:"",online:true,trouble:"",sp:{},gh:{}};
export const draft={get:()=>localStorage.getItem("flow3-draft:"+S.pid)||"",set:(v,pid=S.pid)=>v?localStorage.setItem("flow3-draft:"+pid,v):localStorage.removeItem("flow3-draft:"+pid)};
/* what goes with his next words: a skill picked from 「/」 or by typing it (shown as a tag above his words) and
   the files he attached (stored names from /api/upload; up: still uploading). Kept in the browser like the draft. */
export const compose={get:()=>{const c=JSON.parse(localStorage.getItem("flow3-compose:"+S.pid)||"null")||{};return {chip:c.chip||"",att:(c.att||[]).filter(a=>a.f)}},
  set:c=>c&&(c.chip||c.att?.length)?localStorage.setItem("flow3-compose:"+S.pid,JSON.stringify(c)):localStorage.removeItem("flow3-compose:"+S.pid)};
export const UPLOADING=[];  /* files on their way up (not kept: a reload drops them) */
/* what he sent stays his until the chat shows it: greyed while on its way; back in the box if an error comes first (kept in the browser, survives a reload) */
export const pending={get:()=>JSON.parse(localStorage.getItem("flow3-pending:"+S.pid)||"null"),set:(v,pid=S.pid)=>v?localStorage.setItem("flow3-pending:"+pid,JSON.stringify(v)):localStorage.removeItem("flow3-pending:"+pid)};
/* the chat shows his words as the AI's record keeps them: spacing folded, a skill command as /plan (never /flow:plan) */
export const sameWords=(a,b)=>{const n=s=>s.replace(/^\s*\/flow:/,"/").replace(/\s+/g," ").trim();return n(a)===n(b)};
/* once what was just changed is on the screen: heavy work waits for it, so a tap is answered first (a page in the background draws nothing: 200 ms) */
export const painted=()=>new Promise(r=>{requestAnimationFrame(()=>setTimeout(r));setTimeout(r,200)});
/* reads give up after 15 s (a lost network must not freeze the page); writes are never cut off, or a message could be sent twice */
export async function api(path,body){
  const opt=body?{method:"POST",headers:{"Content-Type":"application/json","X-Flow-Board":"1"},body:JSON.stringify(body)}:{signal:AbortSignal.timeout(15000)};
  const r=await fetch(path,opt);
  if(r.status===401){location.reload();throw new Error("auth")}
  const j=await r.json().catch(e=>{if(r.ok)throw e;return {}});/* a good answer cut off on its way is no answer, not an empty one */
  if(!r.ok)throw Object.assign(new Error(j.key?tr(j.key,j.vars):j.error||("HTTP "+r.status)),{said:!!j.key});/* said: the board answered, and this is what it has to say */
  return j;
}
/* the page has no new data: the board cannot be reached, or it answered what is wrong */
export const cut=e=>{S.online=false;S.trouble=e.said?e.message:""};
/* ---------- drawing the page ----------
   Every read (every 1–2 s while the AI works, the quota every minute) calls render(). render() describes the whole page
   and idiomorph changes only what differs from what is on screen: what he is reading keeps its scroll position, the box
   he is typing in keeps its text and cursor, an open list stays open. A map (data-keep) is never touched by it: drawGraph
   redraws a map only when what it shows changed. */
/* a computer (three panes) or a phone (one page): the one width that decides. The styles ask for it as .wide, never with a width of their own */
export const WIDE=matchMedia("(min-width:1000px)");
const wide=()=>document.documentElement.classList.toggle("wide",WIDE.matches);wide();WIDE.addEventListener("change",wide);
/* one of the ready-made programs in vendor/: the browser keeps it for a year, so its address says which one it is (server.py libs) */
export const lib=name=>`/${name}?v=${document.documentElement.dataset.libs}`;
