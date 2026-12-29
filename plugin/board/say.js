/* his words to the project's chat from anywhere on the board (the chat page, a task, a document's 「翻成别的语言」): one
   way in, so every place sends and explains the same */
import {api, pending, S} from "./core.js";
import {openPage} from "./opening.js";
import {tr} from "./words.js";
import {ask} from "./bits.js";

/* anything that leaves the project's chat (a handover, another chat, another AI), and his words when they cannot go in beside
   what holds it, goes through here: held (conversation.HELD), he is asked first (like "use here" in a messaging app open in
   two places), and only his yes takes it. words: {open, background: the question for each, yes: the button}; waiting for his
   answer is asked the same everywhere. Back comes the board's answer; {result:"declined"} when he said no */
export async function askChat(path,body,words){const r=await api(path,{p:S.pid,...body});
  const q={asks:tr("它停下来等你点「允许」或选一个答案。继续的话，会停掉它手上这件事。要继续吗？"),open:words.open,background:words.background}[r.result];
  if(!q)return r;
  return await ask(q,words.yes)?api(path,{p:S.pid,...body,take:true}):{result:"declined"}}
/* the one way his words reach the chat, from the chat page or a task */
export async function sayTo(text,files=[]){
  return (await askChat("/api/say",{text,files,queue:true},{yes:tr("发送"),background:tr("它在后台还有事在跑。在这里发，会先停掉这些事。要发吗？"),
    open:tr("这个对话正在你的终端里开着。在这里发，会把终端里的它关掉（内容都在，之后在终端运行 {cmd} 能再打开）。要在这里发吗？",{cmd:S.with?.attach||""})})).result}
/* why his words, a handover or a change of chat did not go: the one place these answers of the board are put in words */
export function sayWhy(r){
  if(r==="busy")return tr("AI 还在做上一件事。等它做完，或先点红色按钮停下。");
  if(r==="gone")return tr("那个对话已经不在了");
  if(r==="unread")return tr("读不到 Claude 的对话列表，先没动。过一会儿再试一次。");
  if(r==="unsent")return tr("没发出去，原因写在对话里。");
  if(r==="open"||r==="background"||r==="asks")return tr("没停下来，还在占着：在终端里关掉它，或等后台的事做完");
  return tr("没成：")+r}
/* a project just added: its AI is asked to take it in (more: what else he said), and on to its chat; the words are kept until the chat shows them */
export const askSetup=(pid,more="")=>sayFirst(pid,tr("把这个项目接入 flow（用技能 setup）。")+more);
/* the first words to a project whose page is not open: they are sent, and its conversation opens */
export async function sayFirst(pid,text){await api("/api/say",{p:pid,text});pending.set({text,t:Date.now()/1000},pid);openPage(pid,"chat")}
