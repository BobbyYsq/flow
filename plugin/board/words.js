/* what the page says, in his language: sentences (tr), the names of states, tabs, documents, models and efforts, times */
import {api} from "./core.js";

/* words: tr() looks a label up; the Chinese text is the key; WORDS holds his language (empty for 中文) */
let WORDS={};
/* tr answers in Chinese until loadWords has come back (page.js asks for it before the first drawing), so ask for a
   sentence when it is drawn, inside a function: one taken while a file loads stays Chinese for whoever reads another
   language. English.json is not only this page's: the login page, the chats' names and the card every AI gets
   (scripts/words.py) take their sentences from it too, so look there before deleting one nobody here asks for */
export function tr(s,v){let r=WORDS[s]||s;if(v)for(const k in v)r=r.split("{"+k+"}").join(v[k]);return r}
/* a sentence a flow program wrote ({text, key, vars}, see scripts/msg.py): in his language when the key has a translation */
/* what a program said, in his language; a model and an effort among its values are shown by name, as everywhere */
export function said(m){if(!m)return "";if(!m.key)return m.text||"";const v={...(m.vars||{})};if(v.model)v.model=modelName(v.model);if(v.effort)v.effort=effortName(v.effort);return tr(m.key,v)}
/* a task or card the board shows in his language: one without a current translation is shown as written, marked so */
export function orig(x){return x&&x.src==="original"?`<span class="orig">${tr("原文")}</span>`:""}  /* put before the name: a long name is cut at its end */
export let STATE,MSTATE,TABS,DOCNAME;
function labels(){
STATE={planning:[tr("写方案中"),"p-blue"],"awaiting-approval":[tr("等你看方案"),"p-orange"],queued:[tr("排队中"),"p-gray"],"in-progress":[tr("进行中"),"p-blue"],paused:[tr("暂停了"),"p-gray"],stuck:[tr("等你处理"),"p-orange"],unreadable:[tr("读不出来"),"p-red"],"awaiting-acceptance":[tr("等你验收"),"p-orange"],done:[tr("完成"),"p-green"],stopped:[tr("停了"),"p-gray"]};
MSTATE={ok:[tr("可用"),"p-gray"],broken:[tr("有毛病"),"p-purple"],stale:[tr("说明过时"),"p-gray"]};
TABS=[["overview",tr("概览")],["chat",tr("对话")],["structure",tr("结构")],["docs",tr("文档")]];
DOCNAME={decisions:tr("决策记录"),lessons:tr("经验教训"),how:tr("开发规范"),overview:tr("项目总览"),"flow-rules":tr("flow 规则"),"flow-principles":tr("flow 原则解释"),"CHANGELOG.md":tr("版本历史")};}
labels();
/* a document's name for him: flow's own records by the board's word for them, the others by their own title in his
   language (translations.title), the file name only when a document has no title */
export function docName(d){return DOCNAME[d.id]||d.title||d.path.split("/").pop()}
/* the languages the board offers by name, each by the code a browser gives (any other can be typed in settings) */
export const LANG_OF={zh:"中文",en:"English",ja:"日本語",ko:"한국어",es:"Español",fr:"Français",de:"Deutsch"};  /* not shown to him: what the server calls it */
export const LANGS=Object.values(LANG_OF);
let LANG="";export function myLang(){return LANG}  /* his language, as the board names it (/api/words) */
/* a model id as its maker writes the name (claude-opus-5-5 → Claude Opus 5.5, gpt-6.3-astra → GPT-6.3-Astra); others as they are */
export const modelName=id=>{if(!id)return "";const w=id.split("-");if(w[0]==="claude"){const v=[],n=[];w.slice(1).forEach(x=>/^\d+$/.test(x)?v.push(x):n.push(x[0].toUpperCase()+x.slice(1)));return ["Claude",...n,v.join(".")].filter(Boolean).join(" ")}
  if(w[0]==="gpt")return "GPT-"+w.slice(1).map(x=>/^[a-z]/.test(x)?x[0].toUpperCase()+x.slice(1):x).join("-");return id};
/* without its maker, where there is little room: Opus 5.6, 6.3-Astra */
export const shortModel=id=>modelName(id).replace(/^(Claude |GPT-)/,"");
/* when something was last used, as a chat app says it: 刚刚, 3 分钟前, 2 小时前, then the day */
export function ago(t){if(!t)return "";const s=Date.now()/1000-t;if(s<90)return tr("刚刚");if(s<3600)return tr("{n} 分钟前",{n:Math.round(s/60)});
  if(s<86400)return tr("{n} 小时前",{n:Math.round(s/3600)});return new Date(t*1000).toLocaleDateString([], {month:"numeric",day:"numeric"})}
export const effortName=x=>({low:tr("低"),medium:tr("中"),high:tr("高"),xhigh:tr("更高"),max:tr("最高")})[x]||x;
export async function loadWords(){let r=null;try{r=await api("/api/words");WORDS=r.words||{};LANG=r.missing||r.language||"";document.documentElement.lang=r.code||"zh"}catch(e){WORDS={}}labels();return r}
/* "AI · model", the AI's name left out when the model's name already starts with it (Claude Opus 5.5, not Claude · Claude Opus 5.5) */
export const withName=(ai,m)=>{const n=m?modelName(m):tr("它自己的默认模型");return m&&n.split(" ")[0]===String(ai).split(" ")[0]?n:ai+" · "+n};
