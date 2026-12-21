/* the chat page's line on how long the board's chat is (module board-page; the numbers and the advice come from
   scripts/chatlength.py through the project's data) */
import {esc, said, tr} from "./core.js";

/* how long the board's chat is and whether to switch (scripts/chatlength.py draws the lines; this only shows them, in
   words: the state is written out, never only a colour). At "switch" the Handover button sits right there; a chat
   project has no handover, so it says to open a new chat with 「＋」. */
export function lengthBar(L,chatP){
  if(!L)return"";
  if(!L.known)return`<div class="withbar" style="font-size:12px">${esc(tr("对话长度"))}：${esc(said(L.why))}</div>`;
  const p=L.share==null?null:Math.round(L.share*100),wan=n=>Math.round(n/1e4);
  const age=L.days>=1?tr("开了 {d} 天",{d:Math.floor(L.days)}):tr("开了 {h} 小时",{h:Math.floor(L.days*24)});
  const level={ok:tr("正常"),fine:tr("还行"),switch:tr("建议换")}[L.level]||"";
  const last=L.last?" · "+tr("上次压缩 {t}",{t:new Date(L.last*1000).toLocaleString([], {month:"numeric",day:"numeric",hour:"2-digit",minute:"2-digit"})}):"";
  const size=p==null?tr("装了 {now} 万",{now:wan(L.now)}):tr("{now} 万 / {full} 万",{now:wan(L.now),full:wan(L.full)});
  let h=`<div class="withbar" style="font-size:12px;flex-wrap:wrap;row-gap:4px"><span style="flex:none">${esc(tr("对话长度"))}</span>`+
    (p==null?"":`<span aria-hidden="true" style="flex:none;width:56px;height:6px;border-radius:3px;background:var(--line);overflow:hidden"><i style="display:block;height:100%;width:${p}%;background:var(--sub)"></i></span><span style="flex:none">${p}%</span>`)+
    `<span style="flex:1;min-width:0">${esc([size,tr("压缩 {n} 次",{n:L.compactions}),age].join(" · ")+last)} · <b>${esc(level)}</b></span>`;
  if(L.level==="switch")h+=`<span style="flex-basis:100%">${esc(said(L.why))}${chatP?" "+esc(tr("点「＋」开一个新对话。")):""}</span>`+(chatP?"":`<button class="btn plain" style="width:auto;margin:0;padding:4px 10px" data-act="handover">${tr("交接")}</button>`);
  return h+`</div>`}
