/* markdown to what the page shows: small and safe, for his documents, the chat and the principles */
import {esc} from "./core.js";
import {tr} from "./words.js";

/* ---------- markdown (small, safe) ---------- */
/* No rule here reads html another rule made (an address inside a picture's name once became an onerror that ran as him). First
   what is shown as it is, `…` and pictures, is taken out whole and written, one mark (ATOM) left in its place; then bold, italic
   and links are read from left to right, every piece escaped as it is written out.
   A picture shows only when it is in the text itself (boarddata.with_pictures put it there) or on https */
const ATOM="\uE000",WHOLE=/`([^`]+)`|!\[([^\[\]]*)\]\((data:image\/[\w.+-]+;base64,[\w+/=]+|https:[^)\s]+)\)|\uE000/g;
const PIECE=/\uE000|\*\*([^*]+)\*\*|\[([^\]]+)\]\((https?:[^)\s\uE000]+)\)|\*(?=[^*\n]|\*\*[^*])((?:[^*\n]*\*\*[^*]+\*\*)*[^*\n]*)\*(?!\*)|\*{2,}/g;
function inline(line){
  const atoms=[];let next=0;
  const text=line.replace(WHOLE,(all,code,name,at)=>{atoms.push(code?`<code>${esc(code)}</code>`:at?`<img src="${esc(at)}" alt="${esc(name)}" style="max-width:100%">`:"");return ATOM});
  const read=s=>{let h="",at=0;
    for(const m of s.matchAll(PIECE)){const [all,bold,name,to,it]=m;h+=esc(s.slice(at,m.index));at=m.index+all.length;
      h+=all===ATOM?atoms[next++]:bold?`<b>${read(bold)}</b>`:to?`<a href="${esc(to)}" target="_blank" rel="noopener">${read(name)}</a>`:it?`<i>${read(it)}</i>`:esc(all)}
    return h+esc(s.slice(at))};
  return read(text)}
/* text between two lines of ``` (or ~~~): wrapped, never wider than the screen, with a copy button that gives exactly
   what stands between them. plain: without the button, where a tap cannot reach it (the viewer's canvas, a kept file) */
const boxed=(lines,plain)=>{const pre=`<pre><code>${esc(lines.join("\n"))}</code></pre>`;return plain?pre:`<div class="cbox"><button class="cbcopy" data-cbcopy>${tr("复制")}</button>${pre}</div>`};
export function md(src,plain){
  const L=String(src||"").replace(/\r/g,"").split("\n");let h="",i=0;
  while(i<L.length){const l=L[i];
    const f=l.match(/^(\s*)(`{3,}|~{3,})(?!.*`)/);  /* it ends at a line of the same marks, at least as many: text about ``` stays whole */
    if(f){const b=[],end=new RegExp(`^\\s*${f[2][0]}{${f[2].length},}\\s*$`),indent=new RegExp(`^\\s{0,${f[1].length}}`);i++;while(i<L.length&&!end.test(L[i]))b.push(L[i++].replace(indent,""));i++;h+=boxed(b,plain);continue}
    if(/^\s*(-{3,}|\*{3,}|_{3,})\s*$/.test(l)){h+="<hr>";i++;continue}
    let m=l.match(/^(#{1,4})\s+(.*)/);if(m){const n=Math.min(m[1].length+0,3);h+=`<h${n}>${inline(m[2])}</h${n}>`;i++;continue}
    if(/^\s*\|/.test(l)&&i+1<L.length&&/^\s*\|?\s*:?-{2,}/.test(L[i+1])){const row=r=>r.trim().replace(/^\||\|$/g,"").split("|").map(c=>c.trim());
      let t="<table><tr>"+row(l).map(c=>`<th>${inline(c)}</th>`).join("")+"</tr>";i+=2;
      while(i<L.length&&/^\s*\|/.test(L[i])){t+="<tr>"+row(L[i]).map(c=>`<td>${inline(c)}</td>`).join("")+"</tr>";i++}h+=t+"</table>";continue}
    if(/^\s*[-*]\s+/.test(l)){h+="<ul>";while(i<L.length&&/^\s*[-*]\s+/.test(L[i]))h+=`<li>${inline(L[i++].replace(/^\s*[-*]\s+/,""))}</li>`;h+="</ul>";continue}
    if(/^\s*\d+[.)]\s+/.test(l)){h+="<ol>";while(i<L.length&&/^\s*\d+[.)]\s+/.test(L[i]))h+=`<li>${inline(L[i++].replace(/^\s*\d+[.)]\s+/,""))}</li>`;h+="</ol>";continue}
    if(!l.trim()){i++;continue}
    let p=[];while(i<L.length&&L[i].trim()&&!/^(#|\s*(```|~~~)|\s*[-*]\s|\s*\d+[.)]\s|\s*\||\s*(-{3,}|\*{3,}|_{3,})\s*$)/.test(L[i]))p.push(L[i++]);
    if(!p.length)p.push(L[i++]);h+=`<p>${p.map(l=>inline(l)).join("<br>")}</p>`}
  return h}
