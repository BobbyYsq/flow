/* what kind of file a name says it is (the one table: filekinds.js): how the viewer draws it, its name for him, whether it
   can be sent to an AI; and the attachments of a chat drawn as tiles */
import {esc, S} from "./core.js";
import {tr} from "./words.js";
import {FILE_KINDS} from "./filekinds.js";

const OF=Object.fromEntries(FILE_KINDS.flatMap(k=>k.ext.split(" ").map(x=>["."+x,k])));
/* how a file is drawn: a key of DRAW in viewer.js, or "other" */
export const kindOf=name=>OF[ext(name)]?.draw||"other";
const KIND_NAME={image:()=>tr("图片"),pdf:()=>"PDF",table:()=>tr("表格"),word:()=>"Word",page:()=>tr("网页"),md:()=>tr("文档"),plain:()=>tr("文字"),audio:()=>tr("录音"),video:()=>tr("视频")};
export const kindName=name=>(KIND_NAME[kindOf(name)]||(()=>tr("文件")))();

document.addEventListener("error",e=>{const i=e.target;if(i.tagName==="IMG"&&i.closest(".att"))i.closest(".att").classList.add("gone")},true);
/* the rules for attachments are the board's (uploads.UPLOADS): how big, how many, how long kept, how a stored one is named, which are pictures */
export const UP=()=>(S.proj&&S.proj.uploads)||{max:0,days:0,count:0,name:"^$",images:{}};
const ext=f=>(((f||"").match(/\.[^.\/]+$/)||[""])[0]).toLowerCase();
const isImg=f=>ext(f) in UP().images;
export const shownName=f=>((f||"").match(new RegExp(UP().name))||[])[1]||f||"";
/* kept for a while on his computer (uploads.py), then gone: known from the date in the stored name */
const expired=f=>{const m=(f||"").match(/^(\d{4})(\d\d)(\d\d)-/);return !!m&&Date.now()-new Date(+m[1],m[2]-1,+m[3])>UP().days*86400e3};
export function tiles(list,rm){return `<div class="atts">`+list.map((a,i)=>{const u=a.f?`/api/file?p=${encodeURIComponent(S.pid)}&f=${encodeURIComponent(a.f)}`:"";
  const body=a.up?`<span class="spin"></span>`:isImg(a.f)?`<a data-viewatt="${esc(a.f)}"><img src="${u}" alt="${esc(shownName(a.f))}" loading="lazy"></a>`:`<a class="afile" data-viewatt="${esc(a.f)}"><b>${esc(((shownName(a.f).match(/\.([^.]+)$/)||[])[1]||"?").toUpperCase().slice(0,4))}</b><span>${esc(shownName(a.f))}</span></a>`;
  return `<span class="att${a.f&&expired(a.f)?" gone":""}" data-gone="${tr("已过期")}">${body}${rm?`<button class="x" data-rmatt="${i}" aria-label="${tr("拿掉")}">✕</button>`:""}</span>`}).join("")+`</div>`}
/* the kinds of attachment the page tells apart, the same words as ais.json's reads: each with its name for him and
   what the phone's picker is told for it. A file is of the kind its name says; text only when its ending or its type
   says text, so a Word file or an unknown one is no kind at all and can never be added (he: 「不支持的文件你就直接不要」) */
const ends=attach=>FILE_KINDS.filter(k=>k.attach===attach).flatMap(k=>k.ext.split(" ").map(x=>"."+x)).join(",");
export const KINDS=()=>({text:{name:tr("文字和代码"),accept:"text/*,"+ends("text")},pdf:{name:"PDF",accept:"application/pdf,"+ends("pdf")},
  image:{name:tr("图片"),accept:[...new Set(Object.values(UP().images))].join(",")},heic:{name:tr("HEIC 照片"),accept:"image/heic,image/heif,"+ends("heic")},
  sound:{name:tr("录音"),accept:"audio/*"},video:{name:tr("视频"),accept:"video/*"},archive:{name:tr("压缩包"),accept:ends("archive")}});
export const fileKind=(name,type)=>OF[ext(name)]?.attach||(!OF[ext(name)]&&/^text\//.test(type||"")?"text":"");
