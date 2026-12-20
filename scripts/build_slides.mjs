import fs from 'node:fs/promises';
import path from 'node:path';
import { pathToFileURL } from 'node:url';
const runtimeModules = process.env.RUNTIME_NODE_MODULES;
if (!runtimeModules) throw new Error('Set RUNTIME_NODE_MODULES to the bundled dependency directory.');
const { Presentation, PresentationFile } = await import(pathToFileURL(path.join(runtimeModules,'@oai','artifact-tool','dist','artifact_tool.mjs')).href);

const repo = path.resolve(import.meta.dirname, '..');
const course = path.resolve(repo, '..');
const out = path.join(course, '报告', 'T4第8组_课程设计答辩_实机推理版.pptx');
const previewDir = path.join(repo, '.slide-preview');
await fs.mkdir(path.dirname(out), { recursive: true });
await fs.mkdir(previewDir, { recursive: true });

const W=1280,H=720, navy='#102B3D', teal='#19B4A5', aqua='#BCECE5', orange='#F1A84B';
const white='#F5F8FA', ink='#18374E', muted='#597080', pale='#EAF1F3', red='#D65D54';
const font='Arial';
const deck=Presentation.create({slideSize:{width:W,height:H}});

function box(slide,x,y,w,h,fill='none',stroke='none',sw=0){return slide.shapes.add({geometry:'rect',position:{left:x,top:y,width:w,height:h},fill,line:{style:'solid',fill:stroke,width:sw}})}
function txt(slide,text,x,y,w,h,size=22,color=ink,bold=false,align='left'){
  const s=slide.shapes.add({geometry:'textbox',position:{left:x,top:y,width:w,height:h},fill:'none',line:{style:'solid',fill:'none',width:0}});
  s.text=text; s.text.style={fontFamily:font,fontSize:`${size}pt`,color,bold,alignment:align,verticalAlignment:'middle',wrap:true}; return s;
}
function base(title,kicker='课程设计汇报'){
  const s=deck.slides.add(); s.background.fill=white;
  box(s,0,0,W,14,navy); txt(s,kicker,58,28,360,26,12,teal,true);
  txt(s,title,58,65,1160,58,29,navy,true);
  box(s,58,654,1164,1,'#D4E0E5'); txt(s,'T4 · 第8组',58,665,400,22,10,muted);
  txt(s,String(deck.slides.items.length).padStart(2,'0'),1175,661,45,26,11,muted,false,'right');
  return s;
}
function note(s, text){s.speakerNotes.text=text;}
async function addImage(s, file, x,y,w,h){
  const b=await fs.readFile(file); const blob=b.buffer.slice(b.byteOffset,b.byteOffset+b.byteLength);
  s.images.add({blob,contentType:'image/jpeg',alt:'课程视频证据帧',fit:'cover',position:{left:x,top:y,width:w,height:h}});
}
const frames=path.join(course,'数据','异常帧');

// 1 — Cover: supplied incident frame, clearly labeled as course footage.
{
  const s=deck.slides.add(); s.background.fill=navy;
  const f=path.join(frames,'03_76s_both_action.jpg'); await addImage(s,f,680,0,600,720);
  box(s,0,0,735,720,navy);
  txt(s,'深度学习课程设计  /  第8组',68,66,560,35,14,teal,true);
  txt(s,'基于视频的人体时序动作分析\n与门禁异常识别',68,165,600,160,35,white,true);
  box(s,70,365,68,5,teal);
  txt(s,'从玻璃反光过滤到事件级异常告警',70,397,540,42,19,'#C7D7DF');
  txt(s,'简俊腾 · 华科特 · 罗绍岭 · 韩朴 · 覃昀哲',70,570,570,30,13,'#DCE6EB');
  txt(s,'课程设计答辩',70,620,350,28,12,'#91A9B7');
  note(s,'开场：我们研究一段校园门禁监控视频，重点识别俯身探入和翻越护栏两类异常进入。汇报会先说明数据和难点，再展示识别流程、规则基线与评估边界。封面照片来自本项目素材。');
}
// 2 — Task.
{
 const s=base('门开不代表正常，关键是人怎样通过');
 txt(s,'两类行为需要不同证据',58,146,530,32,17,muted,true);
 box(s,58,196,550,360,'#E5F3F1'); box(s,632,196,590,360,'#F8EDE0');
 txt(s,'01  俯身探入',88,224,450,42,25,navy,true);
 txt(s,'门已开启',88,286,200,35,17,teal,true);
 txt(s,'遮挡配合，身体向闸机内侧探入',88,338,440,65,18,ink);
 txt(s,'证据：骨架动作 + 通行轨迹',88,454,460,34,15,muted);
 txt(s,'02  翻越护栏',662,224,480,42,25,navy,true);
 txt(s,'门未开启',662,286,200,35,17,red,true);
 txt(s,'踝点/膝点越过护栏，直接进入',662,338,460,65,18,ink);
 txt(s,'证据：护栏越线 + 门状态（可选）',662,454,490,34,15,muted);
 txt(s,'门开是必要的场景信息，但不能单独作为放行结论。',58,584,1160,40,18,navy,true);
 note(s,'说明任务定义：探入的三条异常都发生在门开启时；翻越护栏的四条都发生在门关闭时。因此门状态只对部分行为有帮助，动作证据仍是核心。');
}
// 3 — dataset.
{
 const s=base('一段 198 秒视频，6 个异常时点，拆成 7 条实例');
 txt(s,'25 fps  ·  4,950 帧  ·  01:16 左右两侧同时发生，按两条计',58,133,1150,34,16,muted);
 const y=300,x0=95,x1=1180; box(s,x0,y,x1-x0,5,'#CCD9DF');
 const data=[['00:30','左 · 探入',30,teal],['00:55','左 · 探入',55,teal],['01:16','左 · 探入',76,teal],['01:16','右 · 翻越',76,orange],['02:15','右 · 翻越',135,orange],['02:33','右 · 翻越',153,orange],['02:39','左 · 翻越',159,orange]];
 data.forEach((d,i)=>{const x=x0+(x1-x0)*d[2]/198; box(s,x-8,y-8,16,22,d[3]);
   if(i!==3){const tx=({5:x-102,6:x+8})[i]??x-48; const ty=({5:236,6:263})[i]??250; txt(s,i===2?'01:16 ×2':d[0],tx,ty,96,25,12,navy,true,'center');}
   const dx=({2:-96,3:20,5:-102,6:20})[i]??-70;
   txt(s,d[1],x+dx,336,140,28,12,muted,false,'center');
 });
 txt(s,'探入 3 条',110,425,280,42,22,teal,true); txt(s,'翻越 4 条',470,425,280,42,22,orange,true);
 txt(s,'异常实例一共只有 7 条，必须按事件留一评估，避免相邻片段同时进训练和测试。',58,520,1125,64,18,navy);
 note(s,'数据来自老师提供的固定摄像头片段。标注表列出七个事件。01:16 画面左右两侧行为并发，按左右两个实例分别评估。事件边界目前是初始标注窗，精确帧级边界还需要复核。');
}
// 4 — reflection.
{
 const s=base('先处理玻璃倒影，否则跟踪和人数都会错');
 const f=path.join(course,'数据','异常帧','01_30s_left_action.jpg'); await addImage(s,f,58,155,600,380);
 box(s,690,162,10,355,teal);
 txt(s,'第 750 帧案例',730,164,410,38,17,teal,true);
 txt(s,'原始检测框',730,232,240,32,16,muted); txt(s,'4',1065,212,90,70,38,red,true,'center');
 txt(s,'反光遮罩后',730,325,260,32,16,muted); txt(s,'2',1065,305,90,70,38,teal,true,'center');
 txt(s,'把倒影过滤放在跟踪之前',730,420,440,40,18,navy,true);
 txt(s,'归一化多边形遮罩 · 中心点/重叠比例两种模式',730,470,440,56,14,muted);
 txt(s,'单帧案例记录，不代表全片准确率。',58,570,1100,30,12,muted);
 note(s,'项目接口文档记录了第750帧的案例：检测器原始4个框，玻璃遮罩后保留2个真人框。遮罩逻辑已放在 src/common/masks.py。它减少虚假轨迹，但边界必须跟摄像机画面一起校准。');
}
// 5 — pipeline.
{
 const s=base('整条链路围绕“事件”组织，而不是逐帧孤立分类');
 const labels=[['视频','198 s'],['检测','YOLO 人体框'],['过滤','玻璃 ROI'],['事件','跟踪 / 越线'],['姿态','17 点 × 32 帧'],['判定','时序 + 规则']];
 const start=58,gap=18,bw=178,by=250;
 labels.forEach((v,i)=>{const x=start+i*(bw+gap); box(s,x,by,bw,130,i===5?'#DDF2EF':'#E8EEF1'); txt(s,v[0],x+14,by+20,bw-28,38,18,i===5?teal:navy,true,'center'); txt(s,v[1],x+10,by+72,bw-20,36,12,muted,false,'center'); if(i<5){txt(s,'→',x+bw+1,by+41,gap-2,40,21,teal,true,'center')}});
 txt(s,'统一输入',58,442,250,28,14,muted,true); txt(s,'events.csv · tracks.jsonl · skeletons/<event>.npz',58,476,900,38,18,navy,true);
 txt(s,'输出',58,542,200,28,14,muted,true); txt(s,'异常分数 + 触发证据 + 事件片段',58,574,900,34,18,teal,true);
 note(s,'按从左到右讲解：检测、遮罩、跟踪和事件切分，再把事件规范成骨架序列。最后由时序模型与显式规则综合给分。接口统一使模块可以独立开发和替换。当前交付跑通的是遮罩和规则评分接口，模型训练和视频端到端推理仍需完整数据与权重。');
}
// 6 — fusion logic.
{
 const s=base('规则把可解释证据写清楚，并对不可靠门状态降权');
 const ys=[170,300,430];
 const left=['门关闭 + 轨迹穿线','踝点越栏 + 等待 < 0.5 s','门开启 + 通过 + 骨架异常'];
 const right=['翻越强证据：分数 1.0','越栏动作规则：分数 0.9','探入动作：0.8 × 骨架分数'];
 const colors=[orange,teal,'#7091B5'];
 ys.forEach((y,i)=>{box(s,60,y,600,94,'#EAF1F3'); box(s,60,y,8,94,colors[i]); txt(s,left[i],90,y+13,530,30,18,navy,true); txt(s,right[i],90,y+51,530,28,14,muted);});
 box(s,720,170,500,354,navy); txt(s,'启用门状态强规则的前提',758,210,430,36,17,aqua,true);
 txt(s,'独立抽检准确率 ≥ 80%',758,275,430,48,24,white,true);
 box(s,758,352,420,1,'#406072');
 txt(s,'未达到门槛：门状态不作判据',758,382,420,46,17,'#DCE6EB');
 txt(s,'门开 ≠ 正常',758,454,420,37,19,orange,true);
 txt(s,'低置信度、证据缺失时保留人工复核。',60,570,1120,35,16,muted);
 note(s,'规则基线采用三条证据。特别强调：门关闭强规则只在门状态抽检达标后启用。默认配置是关闭该门槛，因此不会把 CSV 中的门状态未经核验直接当强证据。门开启也不能直接判正常，因为探入案例恰好门是开着的。');
}
// 7 — evaluation.
{
 const s=base('7 折 LOAO：每次留出一条异常实例');
 txt(s,'Fold 1',70,177,150,30,15,teal,true); txt(s,'E001 测试',70,218,180,32,18,navy,true);
 for(let i=0;i<7;i++){const x=270+i*112; box(s,x,208,78,62,i===0?'#F8E4D8':'#DDEEEB'); txt(s,`E00${i+1}`,x+2,222,74,28,13,i===0?red:navy,true,'center');}
 txt(s,'其余 6 条异常用于训练/开发；下一折轮换测试事件。',270,295,850,38,16,muted);
 box(s,58,384,530,170,'#E8EEF1'); txt(s,'主要报告',90,410,200,28,15,muted,true); txt(s,'逐实例检出数',90,456,410,38,23,navy,true); txt(s,'例如：检出 6 / 7 条',90,504,430,26,14,muted);
 box(s,632,384,590,170,'#E7F3F1'); txt(s,'正常事件完整标注后再报告',664,410,450,28,15,muted,true); txt(s,'误报次数 / 10 分钟',664,456,475,38,23,teal,true); txt(s,'当前 normal_* 清单为空，暂不可计算。',664,504,500,26,14,muted);
 txt(s,'不报 accuracy / F1：正例少且负例集尚不完整。',58,586,1140,35,16,navy,true);
 note(s,'评估计划按实例留一，共七折。需要注意计划和结果的差异：当前 split 文件已列七折，但 normal_train、normal_val、normal_test 都为空。没有正常事件不能测误报率，也不能声称已经完成模型对比。因此本次汇报呈现协议和缺项，不填造分数。');
}
// 8 — full-video model output with an explicit ground-truth label caveat.
{
 const s=base('真实视频推理已输出行人框和 17 点姿态');
 txt(s,'输入 198 秒原视频 · 495 帧实际推理 · 原时长输出 198 秒',58,132,1140,32,15,muted);
 const output=path.join(repo,'results','video_demo','snapshots','E005.jpg');
 await addImage(s,output,58,177,700,394);
 txt(s,'累计结果',804,178,360,34,17,teal,true);
 txt(s,'2,110',804,230,190,48,25,navy,true); txt(s,'原始检测框',1005,240,195,30,14,muted);
 txt(s,'1,577',804,301,190,48,25,teal,true); txt(s,'遮罩后保留框',1005,311,195,30,14,muted);
 txt(s,'模型',804,383,100,25,13,muted,true); txt(s,'官方预训练 YOLO11n-pose',804,411,392,31,15,navy,true);
 txt(s,'图中姿态框/关键点来自模型推理。',804,466,385,28,13,ink);
 txt(s,'事件文字来自 events.csv 人工标注，\n不是动作分类器的预测。',804,499,400,53,13,red,true);
 txt(s,'当前未在本项目数据上训练异常动作分类器，累计框数不代表识别准确率。',58,596,1160,32,13,muted);
 note(s,'这是程序实际读取完整 198 秒视频后的模型输出截图。YOLO11n-pose 是官方预训练姿态模型，不是本项目训练的异常动作分类器。数字是 495 张采样帧上的检测框累计数，经过玻璃遮罩前后分别 2110 和 1577，不是独立人数，也不是准确率。图上的 E005 climb right 文字来自人工事件标注 CSV，只用于对照。');
}
// 9 — close and contribution.
{
 const s=base('从可解释基线开始，把完整评估补在真实证据上');
 txt(s,'下一步按优先级',58,158,400,34,17,teal,true);
 const steps=[['1','补齐并双人复核正常事件'],['2','抽检门状态与骨架序列质量'],['3','完成 7 折比较并逐条归因误报/漏报']];
 steps.forEach((a,i)=>{const y=223+i*86; txt(s,a[0],58,y,52,42,23,teal,true); txt(s,a[1],123,y,810,42,19,navy,true);});
 box(s,966,158,256,340,navy); txt(s,'小组分工',994,184,200,30,16,aqua,true);
 txt(s,'简俊腾  数据 / 统稿\n华科特  检测 / 骨架\n罗绍岭  时序模型\n韩朴      评估 / 复现\n覃昀哲  规则 / 演示',994,238,205,215,13,white);
 txt(s,'谢谢老师，欢迎提问',58,560,820,45,25,navy,true);
 note(s,'收尾概括：项目把检测误差、动作证据、可解释规则和评估协议放在一条可检查的链路中。现阶段交付是基线和复现脚手架；补齐正常标注与模型结果后再给性能结论。请老师提问。');
}

for (let i=0;i<deck.slides.items.length;i++) {
  const blob=await deck.export({slide:deck.slides.items[i],format:'png',scale:0.75});
  await fs.writeFile(path.join(previewDir,`slide-${String(i+1).padStart(2,'0')}.png`),new Uint8Array(await blob.arrayBuffer()));
}
const pptx=await PresentationFile.exportPptx(deck);
await pptx.save(out);
console.log(`Created ${out} (${deck.slides.items.length} slides)`);
