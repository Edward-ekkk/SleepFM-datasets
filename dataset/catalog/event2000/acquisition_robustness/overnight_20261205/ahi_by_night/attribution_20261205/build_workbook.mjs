import fs from 'node:fs/promises';
import path from 'node:path';
import { Workbook, SpreadsheetFile } from '@oai/artifact-tool';

const root = path.dirname(new URL(import.meta.url).pathname.replace(/^\/([A-Za-z]:)/, '$1'));
const data = JSON.parse(await fs.readFile(path.join(root, 'report_inputs.json'), 'utf8'));
const wb = Workbook.create();
const sheets = Object.fromEntries(['结果总表','参考口径对照','标签链路对照','病例比例对照','睡眠分母对照','事件合并对照','质控单项对照','原因与核验','数值来源'].map(n=>[n,wb.worksheets.add(n)]));
const theme = {ink:'#233B50', line:'#D9E2EA', band:'#F2F2F2', warn:'#FFF2CC'};
function setup(s,title,last='J',lastRow=50) {
  s.showGridLines=false;
  s.getRange(`A1:${last}${lastRow}`).format.font={name:'Helvetica Neue',size:10,color:'#202020'};
  s.getRange(`A1:${last}${lastRow}`).format.verticalAlignment='center';
  s.getRange(`A1:${last}${lastRow}`).format.rowHeight=14;
  s.getRange('A1:A100').format.columnWidth=2.83203125;
  s.getRange('B2').values=[[title]];
  s.getRange(`B2:${last}2`).format.font={name:'Helvetica Neue',size:14,color:theme.ink};
  s.getRange(`B2:${last}2`).format.rowHeight=23;
  s.getRange(`B2:${last}2`).format.borders={bottom:{style:'thin',color:theme.line}};
  s.getRange('B3').values=[[s.name]];
}
function header(s,range,values) {
  s.getRange(range).values=[values];
  s.getRange(range).format.fill=theme.band;
  s.getRange(range).format.font.bold=true;
  s.getRange(range).format.horizontalAlignment='center';
  s.getRange(range).format.wrapText=true;
  s.getRange(range).format.rowHeight=30;
}
function widths(s,map) {for(const [col,w] of Object.entries(map)) s.getRange(`${col}1:${col}100`).format.columnWidth=w;}
function body(s,range) {s.getRange(range).format.wrapText=true;s.getRange(range).format.rowHeight=14;s.getRange(range).format.autofitRows();}

const raw=sheets['数值来源']; setup(raw,'各项指标的计数与原始汇总','N',Math.max(100,data.sources.length+10));
widths(raw,{B:24,C:40,D:20,E:12,F:12,G:12,H:14,I:14,J:14,K:14,L:13,M:3,N:60});
header(raw,'B6:L6',['数据集与输入','评估方法','观察范围','固定夜数','有输出夜数','分对夜数','ACC','AHI平均绝对误差','平衡ACC','多数类ACC','睡眠覆盖']);
raw.getRange('N6').values=[['证据文件']];
const index=new Map();
for(let i=0;i<data.sources.length;i++) {
  const d=data.sources[i], r=i+7; index.set(d.id,r);
  raw.getRange(`B${r}:L${r}`).values=[[d.dataset,d.method,d.scope,d.n,d.valid,d.correct,null,d.mae,d.balanced,d.majority,d.coverage]];
  raw.getRange(`H${r}`).formulas=[[d.correct===null?'="待核实"':`=IFERROR(G${r}/E${r},"n.a.")`]];
  raw.getRange(`N${r}`).values=[[d.source.split('/').at(-1)]];
}
const rawEnd=data.sources.length+6;
body(raw,`B7:N${rawEnd}`);
raw.getRange(`E7:L${rawEnd}`).format.horizontalAlignment='right';
raw.getRange(`E7:G${rawEnd}`).setNumberFormat('#,##0');
raw.getRange(`H7:H${rawEnd}`).setNumberFormat('0.00%');
raw.getRange(`I7:I${rawEnd}`).setNumberFormat('0.00');
raw.getRange(`J7:L${rawEnd}`).setNumberFormat('0.00%');
raw.freezePanes.freezeRows(6);raw.freezePanes.freezeColumns(2);

function link(s,cell,id,col='H') {
  if(id===null||id===undefined) {s.getRange(cell).values=[['待核实']];return;}
  if(!index.has(id)) throw Error('Unknown source '+id);
  s.getRange(cell).formulas=[[`='数值来源'!${col}${index.get(id)}`]];
}
const main=sheets['结果总表'];setup(main,'AHI 四分类 ACC 差距核查','J',60);
widths(main,{B:25,C:10,D:14,E:17,F:14,G:14,H:14,I:14,J:43});
main.getRange('B5').values=[[data.asof_note]];
main.getRange('B5').format.font.italic=true;
header(main,'B7:J7',['数据集与输入','夜数','全自动ACC','人工睡眠ACC','睡眠覆盖','多数类ACC','平衡ACC','AHI误差','评估身份与参考']);
for(let i=0;i<data.main.length;i++) {
  const d=data.main[i],r=i+8;
  main.getRange(`B${r}`).values=[[d.dataset]];
  link(main,`C${r}`,d.auto,'E');link(main,`D${r}`,d.auto);link(main,`E${r}`,d.manual);
  link(main,`F${r}`,d.manual,'L');link(main,`G${r}`,d.auto,'K');link(main,`H${r}`,d.auto,'J');
  link(main,`I${r}`,d.auto,'I');main.getRange(`J${r}`).values=[[d.note]];
}
const end=data.main.length+7;body(main,`B8:J${end}`);
main.getRange(`C8:I${end}`).format.horizontalAlignment='right';
main.getRange(`C8:C${end}`).setNumberFormat('#,##0');
main.getRange(`D8:H${end}`).setNumberFormat('0.00%');main.getRange(`I8:I${end}`).setNumberFormat('0.00');
let nr=end+3;
for(const note of data.main_notes) {main.getRange(`B${nr}`).values=[[note]];main.getRange(`B${nr}:J${nr}`).format.rowHeight=14;nr++;}
const mainLast=nr;

const refs=sheets['参考口径对照'];setup(refs,'同一份预测，仅更换 AHI 参考','H',40);
widths(refs,{B:25,C:27,D:12,E:17,F:17,G:20,H:22});
refs.getRange('B5').values=[['每一行固定患者、预测和事件合并规则，只有评价使用的参考AHI不同。']];
header(refs,'B7:H7',['数据集','预测方法','同批夜数','官方参考ACC','原XML参考ACC','变化（百分点）','原XML参考AHI误差']);
for(let i=0;i<data.reference_comparisons.length;i++) {
  const d=data.reference_comparisons[i],r=i+8;
  refs.getRange(`B${r}:C${r}`).values=[[d.dataset,d.method]];
  link(refs,`D${r}`,d.official,'E');link(refs,`E${r}`,d.official);link(refs,`F${r}`,d.raw);
  refs.getRange(`G${r}`).formulas=[[`=(F${r}-E${r})*100`]];link(refs,`H${r}`,d.raw,'I');
}
const re=data.reference_comparisons.length+7;
body(refs,`B8:H${re}`);refs.getRange(`D8:H${re}`).format.horizontalAlignment='right';
refs.getRange(`D8:D${re}`).setNumberFormat('#,##0');refs.getRange(`E8:F${re}`).setNumberFormat('0.00%');
refs.getRange(`G8:H${re}`).setNumberFormat('0.00');
refs.getRange(`B${re+3}`).values=[['原XML全命名A/H没有按官方降氧或觉醒口径重新资格判定，也不包括未命名为A/H的Unsure候选。']];
refs.getRange(`B${re+4}`).values=[['这项对照证明参考选择影响读数，不能据此替换官方终点或宣称某种参考更正确。']];

const chain=sheets['标签链路对照'];setup(chain,'人工标签本身与官方 AHI 的一致程度','I',50);
widths(chain,{B:25,C:35,D:12,E:16,F:16,G:30,H:4,I:53});
chain.getRange('B5').values=[['人工读出对照官方终点，属于标签链路诊断；这些百分比不代表模型性能。']];
header(chain,'B7:G7',['数据集','人工读出','夜数','对官方一致率','AHI误差','观察范围']);
chain.getRange('I7').values=[['解释范围']];
for(let i=0;i<data.label_chain.length;i++) {
  const d=data.label_chain[i],r=i+8;
  chain.getRange(`B${r}:C${r}`).values=[[d.dataset,d.method]];link(chain,`D${r}`,d.source,'E');link(chain,`E${r}`,d.source);link(chain,`F${r}`,d.source,'I');
  chain.getRange(`G${r}`).values=[[d.scope]];chain.getRange(`I${r}`).values=[[d.note]];
}
const ce=data.label_chain.length+7;
if(data.label_chain.length) {body(chain,`B8:I${ce}`);chain.getRange(`D8:F${ce}`).format.horizontalAlignment='right';chain.getRange(`D8:D${ce}`).setNumberFormat('#,##0');chain.getRange(`E8:E${ce}`).setNumberFormat('0.00%');chain.getRange(`F8:F${ce}`).setNumberFormat('0.00');}
chain.getRange(`B${ce+3}`).values=[['MESA同域对照固定观察范围；按相交事件计数到窗口读出包含窗口离散化和合并，边界计数方式也影响结果。']];
chain.getRange(`B${ce+4}`).values=[['原XML和调整后XML的全6,337夜精确事件重复检查通过；这不是跨记录或近似重复认证。']];
chain.getRange(`B${ce+5}`).values=[['完整事件表与窗口读出的时长范围不同，不能把全部差值称为纯合并损失；人工标签读出也不是性能上限。']];

const mix=sheets['病例比例对照'];setup(mix,'同一基准的两套参考，按相同病例构成加权','G',35);
widths(mix,{B:30,C:22,D:22,E:22,F:22,G:38});
mix.getRange('B5').values=[['描述性加权：原XML参考不是各中心统一的临床评分，不能据此宣布泛化差距消失。']];
header(mix,'B7:G7',['病例等级比例','基准参考','加权ACC','95%区间下界','95%区间上界','证据范围']);
const mixGroups=[['Athens_observed','雅典实际比例',18],['MGH_observed','MGH实际比例',19],['uniform_severity','四级等权',20]];
let mr=8;
for(const [key,label,wr] of mixGroups) for(const [ref,title,rr] of [['official','官方AHI',22],['raw','原XML重建',23]]) {
  const q=data.case_mix[ref][key];
  mix.getRange(`B${mr}:G${mr}`).values=[[label,title,null,q.cluster_bootstrap_95ci[0],q.cluster_bootstrap_95ci[1],'5,491夜历史MESA/MrOS']];
  mix.getRange(`D${mr}`).formulas=[[`=SUMPRODUCT(C${wr}:F${wr},C${rr}:F${rr})`]];
  mr++;
}
body(mix,'B8:G13');mix.getRange('D8:F13').format.horizontalAlignment='right';mix.getRange('D8:F13').setNumberFormat('0.00%');
header(mix,'B17:F17',['计算输入','正常','轻度','中度','重度']);
for(const [key,label,wr] of mixGroups) mix.getRange(`B${wr}:F${wr}`).values=[[label,...data.case_mix.official[key].weights]];
mix.getRange('B22:F23').values=[['官方参考各级召回率',...data.case_mix.official_recalls],['原XML参考各级召回率',...data.case_mix.raw_recalls]];
body(mix,'B18:F23');mix.getRange('C18:F23').format.horizontalAlignment='right';mix.getRange('C18:F23').setNumberFormat('0.00%');
mix.getRange('B26').values=[['区间按基准参与者聚类重采样，固定目标病例比例；不包含目标中心构成估计的不确定性。']];
mix.getRange('B27').values=[['原XML仅统计命名A/H，未重新按统一降氧/觉醒标准判定；加权读数接近不证明性能等价。']];
mix.getRange('B29').values=[['证据：benchmark_attribution.json']];

const sleep=sheets['睡眠分母对照'];setup(sleep,'保留同一批夜，逐项替换睡眠信息','I',45);
widths(sleep,{B:25,C:12,D:17,E:19,F:21,G:21,H:22,I:22});
sleep.getRange('B5').values=[['人工睡眠为诊断对照；各步骤存在交互，变化不能相加解释跨中心ACC差距。']];
header(sleep,'B7:I7',['数据集与输入','夜数','全自动ACC','限分期已知时段ACC','只替换睡眠分母ACC','人工睡眠门控ACC','仅分母变化（百分点）','门控后变化（百分点）']);
for(let i=0;i<data.sleep_comparisons.length;i++) {
  const d=data.sleep_comparisons[i],r=i+8;
  if(!d.known) throw Error('Missing matched-scope automatic control for '+d.dataset);
  sleep.getRange(`B${r}`).values=[[d.dataset]];link(sleep,`C${r}`,d.auto,'E');link(sleep,`D${r}`,d.auto);
  link(sleep,`E${r}`,d.known);link(sleep,`F${r}`,d.denominator);link(sleep,`G${r}`,d.manual);
  sleep.getRange(`H${r}:I${r}`).formulas=[[`=(F${r}-E${r})*100`,`=(G${r}-F${r})*100`]];
}
const se=data.sleep_comparisons.length+7;body(sleep,`B8:I${se}`);
sleep.getRange(`C8:I${se}`).format.horizontalAlignment='right';sleep.getRange(`C8:C${se}`).setNumberFormat('#,##0');
sleep.getRange(`D8:G${se}`).setNumberFormat('0.00%');sleep.getRange(`H8:I${se}`).setNumberFormat('0.00');
sleep.getRange(`B${se+3}`).values=[['只替换分母：先限于分期已知时段，保留该范围内模型事件数，改用同一时段内人工睡眠时长。']];
sleep.getRange(`B${se+4}`).values=[['人工睡眠门控：用人工睡眠选择模型阳性窗口，重新按原规则合并，再除以人工睡眠时长。']];

const ev=sheets['事件合并对照'];setup(ev,'同一观察时段的事件计数对照','J',70);
widths(ev,{B:25,C:12,D:17,E:17,F:17,G:16,H:3,I:42,J:40});
ev.getRange('B5').values=[['使用人工标签的列仅用于定位误差，不能作为模型性能或性能上限。']];
header(ev,'B7:G7',['数据集与输入','夜数','模型窗口ACC','人工窗口合并ACC','人工事件起点ACC','睡眠覆盖']);
ev.getRange('I7:J7').values=[['观察范围','参考定义']];
for(let i=0;i<data.oracles.length;i++) {
  const d=data.oracles[i],r=i+8;
  ev.getRange(`B${r}`).values=[[d.dataset]];link(ev,`C${r}`,d.model,'E');link(ev,`D${r}`,d.model);
  link(ev,`E${r}`,d.window);link(ev,`F${r}`,d.events);link(ev,`G${r}`,d.model,'L');
  ev.getRange(`I${r}:J${r}`).values=[[d.scope,d.reference]];
}
const oe=data.oracles.length+7;body(ev,`B8:J${oe}`);ev.getRange(`C8:G${oe}`).format.horizontalAlignment='right';
ev.getRange(`C8:C${oe}`).setNumberFormat('#,##0');ev.getRange(`D8:G${oe}`).setNumberFormat('0.00%');
nr=oe+3;for(const note of data.oracle_notes){ev.getRange(`B${nr}`).values=[[note]];ev.getRange(`B${nr}:J${nr}`).format.rowHeight=14;nr++;}

const reasons=sheets['原因与核验'];setup(reasons,'原因、证据及尚未解决的问题','G',Math.max(70,data.reasons.length+10));
widths(reasons,{B:12,C:24,D:17,E:64,F:60,G:54});
header(reasons,'B6:G6',['步骤','核查问题','完成状态','已得到的证据','能够支持的结论','解释限制']);
reasons.getRange(`B7:G${data.reasons.length+6}`).values=data.reasons;
body(reasons,`B7:G${data.reasons.length+6}`);
reasons.getRange(`B7:G${data.reasons.length+6}`).format.autofitRows();
reasons.freezePanes.freezeRows(6);reasons.freezePanes.freezeColumns(3);

const quality=sheets['质控单项对照'];setup(quality,'固定 249 夜，只改变鼻压短触顶处理','J',45);
widths(quality,{B:30,C:12,D:16,E:16,F:18,G:18,H:18,I:14,J:14});
quality.getRange('B5').values=[['仅放行不足1秒的同端点触顶，其余质控、标准化、原窗口概率、权重、阈值和合并规则固定。']];
header(quality,'B7:J7',['读出','固定夜数','原策略ACC','变化后ACC','变化（百分点）','配对95%下界','配对95%上界','原分对夜数','新分对夜数']);
if(data.quality?.full_roster_complete) {
  const q=data.quality.full_roster;
  [['auto_all','全自动模型'],['manual','人工睡眠＋模型事件'],['oracle_observed','可见人工事件起点诊断']].forEach(([k,title],i)=>{
    const r=8+i,x=q.stages[k];
    quality.getRange(`B${r}:J${r}`).values=[[title,q.n,null,null,null,...x.paired_night_bootstrap_95_percentile_points,x.original.correct,x.alternative.correct]];
    quality.getRange(`D${r}:F${r}`).formulas=[[`=IFERROR(I${r}/C${r},"n.a.")`,`=IFERROR(J${r}/C${r},"n.a.")`,`=(E${r}-D${r})*100`]];
  });
  body(quality,'B8:J10');quality.getRange('C8:J10').format.horizontalAlignment='right';quality.getRange('D8:E10').setNumberFormat('0.00%');quality.getRange('F8:H10').setNumberFormat('0.00');
  header(quality,'B14:F14',['覆盖核对','原有效秒数','新有效秒数','原覆盖','新覆盖']);
  quality.getRange('B15:D15').values=[['完整人工睡眠时长',q.coverage.source_manual_sleep_seconds,q.coverage.source_manual_sleep_seconds]];
  quality.getRange('B16:D16').values=[['保留的人工睡眠时长',q.coverage.original.exact_manual_sleep_seconds,q.coverage.alternative.exact_manual_sleep_seconds]];
  quality.getRange('E16:F16').formulas=[['=IFERROR(C16/C15,"n.a.")','=IFERROR(D16/D15,"n.a.")']];
  quality.getRange('B17:D17').values=[['有效10秒目标窗数量',q.coverage.original.observed_centers,q.coverage.alternative.observed_centers]];
  body(quality,'B15:F17');quality.getRange('C15:F17').format.horizontalAlignment='right';quality.getRange('C15:D17').setNumberFormat('#,##0');quality.getRange('E16:F16').setNumberFormat('0.00%');
  quality.getRange('B20').values=[[`原共同窗口的呼吸/睡眠判定均零变化；全自动改善${q.stages.auto_all.corrected}夜，变差${q.stages.auto_all.worsened}夜。`]];
  quality.getRange('B21').values=[['新增窗口可把原本分开的事件簇连起来；不能把全部事件计数变化解释成新增检出。']];
  quality.getRange('B22').values=[['人工事件起点是诊断对照；覆盖增加不保证波形可识别性提高，也没有新增原始夜。']];
  quality.getRange('B24').values=[['证据：quality_sensitivity/aggregate.json']];
} else quality.getRange('B9').values=[['全249夜尚未完成；不以已完成子集代替全名单结果。']];

wb.recalculate();
await fs.mkdir(path.join(root,'previews'),{recursive:true});
for(const [name,s] of Object.entries(sheets)) {
  const range=name==='结果总表'?`B2:J${mainLast}`:
              name==='参考口径对照'?`B2:H${re+4}`:
              name==='标签链路对照'?`B2:I${ce+5}`:
              name==='病例比例对照'?'B2:G29':
              name==='睡眠分母对照'?`B2:I${se+4}`:
              name==='事件合并对照'?`B2:J${oe+7}`:
              name==='质控单项对照'?'B2:J24':
              name==='原因与核验'?`B2:G${data.reasons.length+6}`:'B2:L18';
  const png=await wb.render({sheetName:name,range,scale:1.3,format:'png'});
  await fs.writeFile(path.join(root,'previews',name+'.png'),new Uint8Array(await png.arrayBuffer()));
}
const errors=await wb.inspect({kind:'match',searchTerm:'#REF!|#DIV/0!|#VALUE!|#NAME\\?|#NUM!|#NULL!|#SPILL!|#CALC!',options:{useRegex:true,maxResults:100},summary:'Formula errors'});
await fs.writeFile(path.join(root,'workbook_formula_scan.json'),errors.ndjson);
const summary=await wb.inspect({kind:'table',range:`结果总表!B7:J${end}`,include:'values,formulas',tableMaxRows:20,tableMaxCols:9});
await fs.writeFile(path.join(root,'workbook_values.json'),summary.ndjson);
const file=await SpreadsheetFile.exportXlsx(wb);
await file.save(path.join(root,'AHI_ACC差距核查.xlsx'));
await fs.writeFile(path.join(root,'workbook_hyperlinks.json'),JSON.stringify([...data.sources.map((d,i)=>({sheet:'数值来源',cell:`N${i+7}`,url:d.source})),{sheet:'病例比例对照',cell:'B29',url:data.case_mix.source},...(data.quality?.full_roster_complete?[{sheet:'质控单项对照',cell:'B24',url:data.case_mix.source.replace('benchmark/benchmark_attribution.json','quality_sensitivity/aggregate.json')}]:[])],null,2));
console.log(JSON.stringify({file:'AHI_ACC差距核查.xlsx',sources:data.sources.length,mainRows:data.main.length,oracleRows:data.oracles.length}));
