/* the documents tab: which drawers it has and what each holds (the list itself is files.js) */
import {S} from "./core.js";
import {tr} from "./words.js";
import {listPage, loadOthers, others, outputs, outRow} from "./files.js";

/* the documents page: five drawers of the one list (files.js), each says in one line what it holds; every file opens in
   the one viewer */
const drawers=()=>{const D=(S.proj.docs||[]).filter(d=>!d.of),of=g=>D.filter(d=>d.group===g);  /* a picture a document carries is seen inside it, not on its own */
  return [{id:"history",name:tr("项目版本"),why:tr("整个项目每一版改了什么。"),items:of("history")},
    {id:"output",name:tr("输出文件"),why:tr("AI 为你做的图、文档、报告。左滑（电脑上鼠标移上去）可以删，删了能找回。"),items:outputs(),row:outRow},
    {id:"agreed",name:tr("约定"),why:tr("AI 每次干活前都会读。要改，跟 AI 说一声。"),items:of("agreed")},
    {id:"outward",name:tr("对外文档"),why:tr("给别人看的说明、计划、手册。一份文档用到的图片在它里面。"),items:of("outward"),empty:tr("还没有。放在项目的 docs 文件夹里的文档会出现在这里。")},
    {id:"rest",name:tr("项目里的其他文档"),why:tr("项目里别的文档、表格、幻灯片，按所在的文件夹分。"),items:others(),folders:true}]};
export function docsView(){if(!(S.proj.docs||[]).length)return `<div class="empty">${tr("还没有。项目接入 flow 后会出现在这里。")}</div>`;
  loadOthers();return listPage("docs",drawers)}
