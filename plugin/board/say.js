/* his words to the project's chat from anywhere on the board (the chat page, a task, a document's 「翻成别的语言」): one
   way in, so every place sends and explains the same */
import {S, api, ask, openPage, pending, tr} from "./core.js";

/* the one way his words reach the chat, from the chat page or a task: when he has the chat open in his terminal, or it
   still has work running in the background, he is asked first (like "use here" in a messaging app open in two places) */
export async function sayTo(text,files=[]){
  let r=await api("/api/say",{p:S.pid,text,files,queue:true});
  if(r.result==="open"||r.result==="background"){
    const q=r.result==="open"?tr("这个对话正在你的终端里开着。在这里发，会把终端里的它关掉（内容都在，之后在终端运行 {cmd} 能再打开）。要在这里发吗？",{cmd:S.with?.attach||""}):tr("它在后台还有事在跑。在这里发，会先停掉这些事。要发吗？");
    if(!await ask(q,tr("发送")))return "declined";
    r=await api("/api/say",{p:S.pid,text,files,take:true,queue:true})}
  return r.result}
/* what a result of sayTo means to him; every place that sends uses this, so a new result is explained everywhere at once */
/* why his words (or a handover) did not go: the one place these answers of the board are put in words */
export function sayWhy(r){
  if(r==="busy")return tr("AI 还在做上一件事。等它做完，或先点红色按钮停下。");
  if(r==="unread")return tr("读不到 Claude 的对话列表，先没动。过一会儿再试一次。");
  if(r==="unsent")return tr("没发出去，原因写在对话里。");
  if(r==="open"||r==="background")return tr("没停下来，还在占着：在终端里关掉它，或等后台的事做完");
  return tr("没成：")+r}
/* the first words to a project just added, and on to its chat: kept until the chat shows them */
export async function sayFirst(pid,text){await api("/api/say",{p:pid,text});pending.set({text,t:Date.now()/1000},pid);openPage(pid,"chat")}
