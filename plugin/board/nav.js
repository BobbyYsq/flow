/* where he is: the tab, the page inside it and the task followed, kept in the address; and which tasks are open */
import {S} from "./core.js";
import {render} from "./data.js";
import {closeFull, closeSheet, moved, SH} from "./sheet.js";

export function setTab(k){if(SH.stack.length)return closeSheet().then(()=>setTab(k));if(S.full)return closeFull().then(()=>setTab(k));S.tab=k;go()}
/* every page he stops at is one step in the browser's history, so going back (the browser's, Safari's swipe, the edge
   swipe of the home-screen board) returns to the page he was on before, not one level up. n: how many such steps this
   page has made (none after a reload: then going back leaves the project, as before) */
export function go(){moved();if(location.hash!==addr())history.pushState({sd:0,n:(history.state?.n||0)+1},"",addr());render()}
export const OPEN=t=>t.open;  /* flowfiles.STATES decides */
/* the task the overview follows: the one he picked on the row of task buttons (S.ofocus, kept in the address as
   #overview@<task>), else the first open one; the board lists tasks in the order they are worked on (flowfiles.tasks),
   so the first is the one being built */
export function focusTask(){const T=(S.proj?.tasks||[]).filter(OPEN);return T.find(t=>t.id===S.ofocus)||T[0]||null}
/* the address of the page shown: the tab, the structure tab's page (#structure:health) and the task the overview
   follows (#overview@<task>) */
export function addr(){return `#${S.tab}${S.tab==="structure"&&S.sview!=="mods"?":"+S.sview:""}${S.tab==="overview"&&S.ofocus?"@"+encodeURIComponent(S.ofocus):""}`}
/* 「结构」 with a filter chosen: from a task (its modules) or from a module (it and its connections) */
export function showStructure(f){S.sfilter=f;S.sview="mods";return setTab("structure")}
