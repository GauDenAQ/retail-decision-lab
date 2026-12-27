/** Build from the repository root. See README.md for the isolated runtime. */
import { FileBlob, Presentation, PresentationFile, SpreadsheetFile } from '@oai/artifact-tool';
import sharp from 'sharp';
import JSZip from 'jszip';
import { readFile, writeFile, mkdir } from 'node:fs/promises';
import { execFileSync } from 'node:child_process';
import { pathToFileURL } from 'node:url';
import { join, resolve } from 'node:path';
import assert from 'node:assert/strict';
const root = process.cwd();
const { SKILL_DIR, TMP_DIR, RUNTIME_PYTHON } = process.env;
const lib = join(SKILL_DIR, 'container_tools');
const helper = name => import(pathToFileURL(join(lib, name)).href);
const { makeSpeakerNotesParagraphs, resolvePresentationFont, applyPresentationChartFont,
        finalizePresentation } = await helper('artifact_tool_utils.mjs');
const { defineLayoutSlot, fillLayoutSlot, addSlideNumber } = await helper('native_layout_slots.mjs');


const github='https://github.com/GauDenAQ/retail-decision-lab';
const demo='https://gaudenaq.github.io/retail-decision-lab/studio/';
const sandbox=demo+'sandbox/';
const proof='evidence/summary.json';
const csv='evidence/paired.csv';
const disclosure='Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận';
const groups=['capital','portfolio','queueing','retention','inventory','coordination'];
const checked=JSON.parse(execFileSync(process.env.LAB_PYTHON||RUNTIME_PYTHON,['reports/studio/slides/verify.py','--evidence'],
  {encoding:'utf8',maxBuffer:5000000}));
assert.equal(checked.disclaimer,disclosure);
const attempts=checked.rows;
const statistics=checked.studies;
const methodNames=['baseline','reference','candidate'];
const get=(key,mode='base')=>statistics[key].summary[mode];
const pair=(key,mode='base',m='reference')=>get(key,mode).paired[m];
const value=(key,mode,m,metric='score')=>{
  const x=get(key,mode).means[m][metric];
  assert.ok(Number.isFinite(x),'Missing '+[key,mode,m,metric].join('/'));
  return x;
};
const methodSeries=(key,mode,metric,scale=1)=>methodNames.map(m=>value(key,mode,m,metric)/scale);
const meanEffect=(key,mode,metric,comp='reference')=>
  value(key,mode,'candidate',metric)-value(key,mode,comp,metric);
const precision=(n,digits=0)=>Number(n.toFixed(digits));
const many=(x,d=0)=>x.map(v=>precision(v,d));
const rel=(key,detail='')=>proof+', studies.'+key+'.summary, '+detail;
const doc=key=>'studies/'+key+'/PROTOCOL.md';
const protocol='studies/CONTRACT.md, mục Thiết kế xác nhận.';
const foot=(code)=>'Nguồn từ Retail Decision Lab, kết quả xác nhận '+code+' trên 100 cặp mô phỏng cho mỗi điều kiện.';
const source=(key,metric='score')=>[rel(key,'base và shift, means theo chính sách, '+metric+'.'),doc(key)];
const money = (n,digits=0) => {
  assert.ok(Number.isFinite(n), 'Invalid evidence');
  return new Intl.NumberFormat('vi-VN', {maximumFractionDigits:digits,minimumFractionDigits:digits})
    .format(n).replace(/^-/, '−');
};
const signed = (n, digits=0) => (n>0?'+':'') + money(n,digits);
const palette = { navy:'#112C36', ink:'#112C36', green:'#006E64', muted:'#506970',
  grid:'#D6E1DE', mint:'#B0F2CD', amber:'#FFBF61', light:'#F1F6F4', white:'#FFFFFF',
  pale:'#DFEFE8', brown:'#984216', chartAmber:'#AD4B27', brand:'#132F3A' };
const { navy,ink,green,muted,mint,white,brown,grid } = palette;
const font = resolvePresentationFont({fontFamily:'Segoe UI'});
const ppt = Presentation.create({ slideSize:{width:1280,height:720} });
const tableOwners=[],chartOwners=[],chartSourcesByOwner=[];
const pos = (left, top, width, height) => ({left,top,width,height});
const style = (pt, color=ink, bold=false, props={}) => ({
  typeface:font, fontSize:pt+'pt', color, bold, alignment:'left',
  verticalAlignment:'top', insets:0, autoFit:'none', wrap:'square', ...props
});
function label(s,name,text,box,pt,color=ink,bold=false,props={}) {
  if(name==='Panel heading') assert.ok(!text.trim().endsWith('.'));
  const t=s.shapes.add({name,geometry:'textbox',position:box,fill:'none',line:{fill:'none',width:0}});
  t.text=text;
  t.text.style=style(pt,color,bold,props);
  return t;
}
function slot(layout,name,type,index,position,style) {
  return defineLayoutSlot(layout,{name,type,index,position,style});
}
const coverMaster=ppt.masters.add('Retail Decision Lab');
const coverLayout=ppt.layouts.add('Trang bìa');
coverLayout.setParentLayoutId(coverMaster.id);
const coverTitle=slot(coverLayout,'Title','title',0,pos(70,242,892,100),style(58,white,true));
const coverDeck=slot(coverLayout,'Subtitle','subtitle',1,pos(75,360,914,100),style(26,mint));
const bodyMaster=ppt.masters.add('Nội dung');
const bodyLayout=ppt.layouts.add('Kết quả thực nghiệm');
bodyLayout.setParentLayoutId(bodyMaster.id);
const titleSlot=slot(bodyLayout,'Title','title',0,pos(60,31,1160,65),style(31,navy,true));
const subSlot=slot(bodyLayout,'Subtitle','subtitle',1,pos(61,101,1158,53),style(18,muted));
const sourceSlot=slot(bodyLayout,'Evidence source','body',2,pos(61,636,1150,25),style(10.5,muted,false,{italic:true}));
const warningSlot=slot(bodyLayout,'Disclosure','body',3,pos(61,667,1104,26),style(11,green,false,{italic:true}));
addSlideNumber(bodyMaster,{position:pos(1152,663,65,31),style:style(12,muted,false,{alignment:'right'})});
const logo=await sharp(await readFile('docs/mark.svg'),{density:1200}).resize(560).png().toBuffer();
const notes=(s,cues,sources)=>{s.speakerNotes.text=makeSpeakerNotesParagraphs({cues,sources});};
function page(title,subtitle,source,cues,sources) {
  assert.ok(![title,subtitle].some(x=>x.trim().endsWith('.')));
  const s=ppt.slides.add({layoutId:bodyLayout.id});
  s.background.fill=white;
  for(const [slot,txt] of [[titleSlot,title],[subSlot,subtitle],[sourceSlot,source],[warningSlot,disclosure]]) {
    fillLayoutSlot(s,slot,txt);
  }
  notes(s,cues,sources);
  return s;
}
const slideNo=()=>ppt.slides.items.length;
function table(s,values,widths,options={}) {
  const {left=61,top=188,bodyPt=16.5,headerPt=15.5,header=60,row=74,
    numeric=[],highlight=[],negative=[],boldFirst=false}=options;
  const rows=values.length,columns=widths.length;
  const width=widths.reduce((a,b)=>a+b,0);
  const height=header+(rows-1)*row;
  assert.ok(width+left<=1220 && height+top<=624);
  assert.ok(values.every(r=>r.length===columns && r.every(v=>typeof v==='string')));
  const t=s.tables.add({rows,columns,left,top,width,height,values,columnWidths:widths});
  t.styleOptions={headerRow:false,totalRow:false,firstColumn:false,lastColumn:false,
    bandedRows:false,bandedColumns:false};
  t.cells.block({row:0,column:0,rowCount:rows,columnCount:columns}).assign({
    margins:{left:14,right:14,top:4,bottom:4},anchor:'center'
  });
  for(let i=0;i<rows;i++){
    t.rows[i].height=i?row:header;
    for(let j=0;j<columns;j++){
      const c=t.getCell(i,j),marked=highlight.includes(i);
      c.fill=i===0?navy:marked?palette.pale:i%2===0?palette.light:white;
      c.text.style={typeface:font,fontSize:(i?bodyPt:headerPt)*4/3,
        color:i===0?white:negative.includes(i)&&numeric.includes(j)?brown:marked?green:ink,
        bold:i===0||marked||(j===0&&boldFirst),alignment:numeric.includes(j)?'right':'left',
        verticalAlignment:'middle',autoFit:'none',wrap:'square'};
    }
  }
  t.borders.assign({style:'solid',fill:grid,width:1});
  if(!tableOwners.includes(slideNo())) tableOwners.push(slideNo());
}
function bars(s,categories,series,max,step,source,position=pos(56,190,702,384)) {
  const text=(pt,color=ink,bold=false)=>({typeface:font,fontSize:pt+'pt',fill:color,bold});
  const c=s.charts.add('bar',{position,categories,series,
    barOptions:{direction:'column',grouping:'clustered',gapWidth:series.length>1?62:94,overlap:0},
    hasLegend:series.length>1,legend:{position:'bottom',overlay:false,textStyle:text(14.5)},
    xAxis:{textStyle:text(14.5),line:{fill:muted,width:1,style:'solid'},majorGridlines:null},
    yAxis:{min:0,max,majorUnit:step,numberFormatCode:'0',textStyle:text(13,muted),
      majorGridlines:{fill:grid,width:1,style:'solid'}},
    dataLabels:{visible:true,position:'outEnd',showValue:true,showLegendKey:false,showSeriesName:false,
      showCategoryName:false,showPercent:false,showBubbleSize:false,numberFormatSourceLinked:false,
      numberFormatCode:'0',textStyle:text(15,navy,true)}
  });
  applyPresentationChartFont(c,{fontFamily:font});
  chartOwners.push(slideNo());
  chartSourcesByOwner.push({source,rows:categories.length+1,cols:series.length+1,series,categories});
}
function aside(s,y,heading,content,{color=green,x=815,w=398,h=128,pt=17}={}) {
  label(s,'Panel heading',heading,pos(x,y,w,44),20,color,true);
  label(s,'Commentary',content,pos(x,y+50,w,h),pt);
}
function closing(s,txt,y=548) {
  label(s,'Interpretation',txt,pos(61,y,1155,80),17,ink);
}


// 1. Dedicated cover using the supplied project mark and v1 visual system.
{
  const s=ppt.slides.add({layoutId:coverLayout.id});
  s.background.fill=palette.brand;
  fillLayoutSlot(s,coverTitle,'Decision Studio');
  fillLayoutSlot(s,coverDeck,'Sáu quyết định trong ngân hàng bán lẻ');
  s.images.add({blob:logo,contentType:'image/png',alt:'Biểu trưng Retail Decision Lab',
    position:pos(922,216,265,265),fit:'contain'});
  label(s,'Disclosure',disclosure,pos(74,654,1090,35),11,mint,false,{italic:true});
  notes(s,[
    'Khi nào việc đổi thuật toán giúp xử lý tốt hơn và khi nào một quy tắc đơn giản vẫn đủ?',
    'Mục tiêu buổi trao đổi là chọn bài toán cần kiểm chứng tiếp, chỉ ra trường hợp nên dừng và xác định ai chịu trách nhiệm.',
    'Các số liệu đến từ thử nghiệm có kiểm soát trên dữ liệu tổng hợp. Chưa có kết quả trên khách hàng thật.'
  ],[protocol,'Retail Decision Lab tại '+github,'Biểu trưng gốc trong docs/mark.svg.']);
}


// 2. Pairwise wins, never a sum of money across decisions.
const names=['P04  Vốn','P08  Danh mục','P09  Xếp ca','P10  Hỗ trợ','P13  Tiếp quỹ','P01 + P07'];
const modes=['base','shift'];
const condensed=(s,y,h,t)=>aside(s,y,h,t,{x:790,w:425,h:148,pt:17});
const clustered=(s,key,seriesName,metric,max,step,source,scale=1)=>{
  const values=modes.map((mode,i)=>({name:seriesName[i],
    values:many(methodSeries(key,mode,metric,scale)),fill:i?palette.chartAmber:green}));
  const methods={capital:['Không giữ đệm','Đệm 5%','Theo kịch bản'],retention:['Theo nguy cơ','Ba hồi quy','Hiệu chỉnh AIPW'],coordination:['Sửa lịch riêng','Chọn lịch tốt hơn','Giải liên thông']};
  bars(s,methods[key],values,max,step,source,pos(56,235,695,355));
};
{
  const confirmed=groups.filter(k=>statistics[k].holm_p<0.05 && pair(k).mean>0);
  assert.deepEqual(confirmed,['portfolio','retention','inventory']);
  assert.equal(groups.filter(k=>statistics[k].holm_p<0.05&&pair(k).mean<0).length,1);
  const s=page('Ba phương án tăng điểm ở điều kiện cơ sở',
    'Danh mục, hỗ trợ và tiếp quỹ vượt đối chứng chính sau hiệu chỉnh Holm ở ngưỡng 5%',
    'Nguồn từ Retail Decision Lab, số lần thắng trên 100 cặp theo từng quyết định và điều kiện.',
    ['Cột thể hiện số lần điểm đề xuất cao hơn điểm đối chứng chính với dung sai hòa 10⁻⁸. Tỷ lệ thắng không phản ánh độ lớn của chênh lệch.',
     'Kết luận ở tiêu đề dựa trên sáu phép kiểm định trung bình theo cặp ở điều kiện cơ sở. Kịch bản thay đổi chỉ mô tả độ nhạy.',
     'P09 kém đối chứng ở điều kiện cơ sở. P04 và bài liên thông chưa có đủ bằng chứng sau hiệu chỉnh. Cả ba phương án tăng điểm vẫn cần kiểm chứng thêm.'],
    [proof+', studies.*.summary.{base,shift}.paired.reference.wins và studies.*.holm_p.',
     csv+', số đếm từ delta dương. '+protocol]);
  label(s,'Panel heading','Số lần thắng trên 100 cặp',pos(61,176,720,45),19,navy,true);
  bars(s,['P04','P08','P09','P10','P13','P01+P07'],
    modes.map((m,i)=>({name:i?'Khi điều kiện thay đổi':'Cơ sở',
      values:groups.map(k=>pair(k,m).wins),fill:i?palette.chartAmber:green})),
    120,20,proof+', số lần thắng so với đối chứng chính trong từng nhóm 100 cặp.',
    pos(55,232,690,353));
  condensed(s,176,'Giờ cao điểm đến sớm',
    'P09 thua ở điều kiện cơ sở. Khi cao điểm đến sớm, lịch cho phép đổi ca thắng cả '+pair('queueing','shift').wins+' lần.');
  condensed(s,389,'Nhu cầu tiền mặt giảm',
    'P13 giảm từ '+pair('inventory').wins+' xuống '+pair('inventory','shift').wins+' lần thắng. Giữ thêm tiền để tránh thiếu có thể làm chi phí tồn quỹ tăng.');
}
// 3. Predeclared comparison and statistical unit.
{
  const {seeds,matched,changed}=checked.pairing;
  const s=page('Mỗi nghiên cứu dùng 100 hạt giống',
    'Mỗi hạt tạo một cặp tình huống. Sáu nghiên cứu dùng '+seeds+' hạt, tương ứng '+money(attempts.length)+' lượt chấm',
    'Nguồn từ Retail Decision Lab, giao thức xác nhận theo cặp và danh sách các lượt chấm.',
    ['Trong mỗi lượt, các chính sách nhận cùng thông tin và giới hạn. Ta so điểm đề xuất với đối chứng trên cùng lượt. Mỗi hạt ghép tình huống cơ sở với tình huống thay đổi.',
     'Có '+matched+' cặp trùng dấu đầu vào và '+changed+' cặp khác dấu. P09 thay giờ hồ sơ đến. P01 và P07 thay số chuyên viên từ 40 xuống 4.',
     'Hai tình huống cùng hạt phụ thuộc nhau. Mỗi nghiên cứu có 100 hạt riêng. Kiểm định chính dùng 100 hiệu giữa hai chính sách ở điều kiện cơ sở.',
     'Chỉ sáu phép so sánh chính ở điều kiện cơ sở được hiệu chỉnh Holm cho giá trị p hai phía. Khoảng t 95% của từng chênh lệch vẫn được báo riêng.',
     'Khi các hiệu đều giống nhau, không suy luận bằng kiểm định t. Nếu chỉ số được tính bằng chi phí, đổi dấu để điểm cao hơn luôn có lợi.'],
    [protocol,'evidence/confirmation-plan.json và studies/plan-v2.sha256.','workbench/statistics.py, paired và holm. '+csv+', các trường study, scenario, seed, input_hash và delta.',
     'studies/queueing/inputs.py, hàm day. studies/coordination/api.py, hàm run.']);
  table(s,[
    ['Bước kiểm tra','Cách thực hiện','Lỗi cần tránh'],
    ['Chốt mẫu','Ghi lại phiên bản mã và danh sách hạt giống trước khi chấm.','Coi hai tình huống cùng hạt là hai mẫu độc lập.'],
    ['Lập phương án','Chỉ dùng thông tin có sẵn tại thời điểm ra quyết định.','Dùng kết quả tương lai để xếp lịch.'],
    ['Tính chênh lệch','Trong mỗi lượt, lấy điểm đề xuất trừ điểm của đối chứng chính.','Cộng điểm khác đơn vị giữa các bài.'],
    ['Đánh giá độ chắc chắn','Tính khoảng t 95% cho hiệu trung bình và hiệu chỉnh Holm cho sáu giá trị p.','Coi mô phỏng là bằng chứng tác động thực tế.']
  ],[269,494,394],{top:177,header:55,row:94,bodyPt:16,boldFirst:true});
}


// 4. Primary statistical comparison in the units of each study.
const units=['nghìn đ/năm','triệu đ/năm','hồ sơ/ngày','nghìn đ/90 ngày','nghìn đ/14 ngày','nghìn đ/30 ngày'];
const digits=[2,3,2,2,2,3];
const interval=(p,d)=>p.ci95?p.ci95.map(v=>money(v,d)).join(' đến '):'—';
const pText=p=>p==null?'—':p<0.001?'< 0,001':money(p,4);
{
  const s=page('P09 có ít hơn '+money(-pair('queueing').mean,1)+' hồ sơ đúng hạn mỗi ngày',
    'Chênh lệch ở điều kiện cơ sở bằng điểm phương án mới trừ điểm đối chứng chính',
    'Nguồn từ Retail Decision Lab, chênh lệch trung bình, khoảng t theo cặp và p hai phía đã hiệu chỉnh.',
    ['P08 dùng triệu đồng quy đổi sau phạt rủi ro. P13 có điểm là số đối của chi phí. Chênh lệch dương ở P13 biểu thị tiết kiệm.',
     'Khoảng t 95% chưa hiệu chỉnh đồng thời. P04 có khoảng không chứa 0 nhưng p sau Holm lớn hơn 0,05. Không tuyên bố tăng điểm theo tiêu chuẩn đã chọn.',
     'Liên thông P01 và P07 chưa cho thấy lợi thế trung bình rõ ràng. Chưa thể suy ra hai phương án tương đương.',
     'Kiểm tra thêm độ lệch chuẩn, trung vị, phân vị 10%, cực trị, hòa và thua trong bảng kết quả đầy đủ.'],
    [proof+', studies.*.summary.base.paired.reference.{mean,ci95}, studies.*.holm_p.',
     'evidence/REPORT.md, các hàng Cơ sở so với reference. '+protocol]);
  table(s,[
    ['Quyết định','Đơn vị điểm','Chênh lệch','Khoảng 95%','p sau Holm'],
    ...groups.map((k,i)=>[names[i],units[i],signed(pair(k).mean,digits[i]),
      interval(pair(k),digits[i]),pText(statistics[k].holm_p)])
  ],[225,228,181,336,187],{top:166,header:51,row:53,bodyPt:16,numeric:[2,3,4],boldFirst:true,negative:[3]});
  closing(s,'Khoảng 95% áp dụng riêng từng bài. Với P04, giá trị p sau hiệu chỉnh vượt 0,05 dù khoảng riêng không chứa 0.',550);
}

// 5. Keep the simple and primary comparators distinct.
{
  const s=page('Chọn đối chứng khác có thể đổi kết luận',
    'Mỗi ô ghi chênh lệch điểm trung bình so với đối chứng của cột, theo đơn vị ở trang trước',
    'Nguồn từ Retail Decision Lab, so sánh theo cặp với hai đối chứng trong từng nghiên cứu.',
    ['Mốc đơn giản ở đây là phương án baseline đã chốt cho từng bài. Đôi khi đây vẫn là một thuật toán tối ưu hóa.',
     'Ở điều kiện cơ sở, P09 thắng lịch cố định nhưng thua lịch tối ưu theo dự báo. Đối chứng chính luôn giữ nguyên trong cả hai kịch bản.',
     'Trong kịch bản thay đổi, P04 tốt hơn phương án không giữ đệm nhưng kém phương án giữ đệm 5%. P13 kém cả hai mốc. Không cộng điểm khác đơn vị giữa các dòng.'],
    [proof+', studies.*.summary.{base,shift}.paired.{baseline,reference}.mean.',
     'studies/*/PROTOCOL.md, định nghĩa baseline và reference. '+csv+', kiểm chéo từng hiệu.']);
  const simple=['Không giữ đệm','Chia đều','Lịch cố định','Xếp theo rủi ro','Theo dự báo','Sửa lịch riêng'];
  table(s,[
    ['Quyết định','Mốc đơn giản','So với mốc'+ '\n' +'ở cơ sở','So với mốc'+ '\n' +'khi thay đổi','So với đối chứng chính'+ '\n' +'khi thay đổi'],
    ...groups.map((k,i)=>[names[i],simple[i],signed(pair(k,'base','baseline').mean,digits[i]),
      signed(pair(k,'shift','baseline').mean,digits[i]),signed(pair(k,'shift').mean,digits[i])])
  ],[211,206,185,194,361],{top:161,header:73,row:50,bodyPt:16,numeric:[2,3,4],boldFirst:true});
  closing(s,'P09 ở cơ sở xử lý đúng hạn nhiều hơn lịch cố định '+money(pair('queueing','base','baseline').mean,2)+' hồ sơ/ngày và ít hơn lịch tối ưu '+money(-pair('queueing').mean,2)+' hồ sơ/ngày.',552);
}

// 6. Distinguish hard planning checks from the later realization of capital use.
{
  const k='capital';
  const s=page('P04 vượt trần vốn nhiều hơn khi nhu cầu tăng',
    'Sau khi chốt mức dự phòng cho 3.000 hồ sơ, xác suất dùng vốn tăng 10% và tối đa bằng 1',
    foot('P04'),
    ['Mỗi hồ sơ có tối đa một hành động. Phương án mới dùng quy hoạch tuyến tính theo kịch bản, làm tròn và kiểm tra lại vốn theo vùng, vốn tổng và tổn thất kỳ vọng.',
     'Điểm là thu ròng sau tổn thất kỳ vọng, trừ 2% vốn giữ lại và trừ phần vượt. Phần vượt lấy giá trị lớn hơn giữa vượt tổng và tổng các phần vượt theo vùng.',
     'Biểu đồ đếm riêng số lần vượt trần tổng sau khi chốt. Đối chứng chính dành đệm 5% ở cả trần tổng lẫn trần vùng. Mốc đơn giản không áp đặt đệm.',
     'Bước cần thử là quy định ngưỡng vượt chấp nhận được từ trước và kiểm tra trên nhiều mức sử dụng. Không xem một kế hoạch khả thi là bảo đảm an toàn.'],
    source(k,'over_count, reserve_pct, penalty_k, score và paired.reference.mean'));
  label(s,'Panel heading','Số lần vượt trần vốn tổng trên 100 lượt',pos(61,176,720,45),19,navy,true);
  clustered(s,k,['Cơ sở','Xác suất tăng 10%'],'over_count',100,20,
    rel(k,'100 lần trung bình over_count, số lần vượt trần tổng trong 100 lượt.'),0.01);
  condensed(s,176,'Khi lập phương án',
    'Cả ba phương án đều đúng ràng buộc. Mô hình mới giữ lại '+money(value(k,'base','candidate','reserve_pct'),2)+'% vốn, thấp hơn mức '+money(value(k,'base','reference','reserve_pct'),2)+'% của đối chứng chính.');
  condensed(s,389,'Khi sử dụng vốn',
    'So với đệm 5%, tiền phạt cao hơn '+money(meanEffect(k,'shift','penalty_k'),0)+' nghìn đồng. Điểm giảm '+money(-pair(k,'shift').mean,0)+' nghìn đồng mỗi năm.');
}

// 7. Disaggregate profit after transaction fees and the risk preference.
{
  const k='portfolio';
  const s=page('P08 tăng điểm dù lợi nhuận giảm',
    'Điểm bằng lợi nhuận sau phí trừ 45% mức lỗ trung bình trong 5% tình huống xấu nhất (CVaR)',
    foot('P08'),
    ['Mỗi lượt dùng 800 kịch bản lịch sử để chốt 24 tỷ trọng, sau đó tính điểm trên 1.200 kịch bản ẩn. Phân bổ đều được sửa ít nhất theo khoảng cách L1 nếu cần.',
     'Đối chứng chính giải quy hoạch tuyến tính (LP) với rủi ro đuôi. Đề xuất dùng mô hình nhân tố, chọn phương án có lợi thế nhỏ nhất cao nhất so với chia đều trong hai cấu trúc rủi ro.',
     'CVaR 95% của phương án mới là '+money(value(k,'base','candidate','cvar'),2)+' triệu đồng ở điều kiện cơ sở. Phần phạt là cách lượng hóa mức ngại rủi ro, không phải tiền phải chi.',
     'Trong phép thử, tỷ trọng phương sai của cú sốc chung tăng từ 0,60 lên 0,90. Đây là giả định mô phỏng. Cần kiểm tra độ nhạy với phí và hệ số 0,45 trước khi diễn giải.'],
    source(k,'profit, penalty, cvar, score và paired.{baseline,reference}.mean'));
  label(s,'Panel heading','Điều kiện cơ sở, triệu đồng quy đổi mỗi năm',pos(61,176,720,45),19,navy,true);
  bars(s,['Chia đều','LP có phạt CVaR','Mô hình nhân tố'],[
    {name:'Lợi nhuận sau phí',values:many(methodSeries(k,'base','profit')),fill:green},
    {name:'Phạt rủi ro',values:many(methodSeries(k,'base','penalty')),fill:palette.chartAmber}
  ],600,150,rel(k,'base, profit và penalty, triệu đồng quy đổi mỗi năm, làm tròn.'),pos(56,235,695,355));
  condensed(s,176,'So với đối chứng chính',
    'Lợi nhuận giảm '+money(-meanEffect(k,'base','profit'),2)+' triệu đồng nhưng phần phạt giảm '+money(-meanEffect(k,'base','penalty'),2)+' triệu đồng. Điểm tăng '+money(pair(k).mean,2)+' triệu đồng quy đổi.');
  condensed(s,389,'Khi cú sốc chung mạnh hơn',
    'Đề xuất hơn đối chứng chính '+money(pair(k,'shift').mean,2)+' triệu đồng quy đổi. So với chia đều, lợi thế chỉ còn '+money(pair(k,'shift','baseline').mean,2)+' triệu đồng.');
}

// 8. Additional matched-rights control for interpreting adaptive work schedules.
{
  const k='queueing';
  const s=page('P09 giảm số hồ sơ chờ lâu khi cao điểm đến sớm',
    'Mỗi ngày có 750 hồ sơ và 68 người. Sau 30 phút, trưởng ca có thể chuyển tối đa 24 người vào sớm',
    foot('P09'),
    ['Đối chứng chính giữ lịch tối ưu ban đầu, ưu tiên hạn gần. Phương án mới điều chỉnh giờ vào ca theo số hồ sơ đã đến và ưu tiên việc chờ ít nhất 90 phút.',
     'Bảng đếm số hồ sơ mỗi ngày, lấy trung bình trên 100 ngày trong từng điều kiện. Chờ lâu là chờ cộng dồn trên 120 phút. Ca làm dài 360 phút ở mọi phương án.',
     'Ở cơ sở, không ai phải đổi ca. Số đúng hạn giảm so với lịch tối ưu. Phân vị 95% thời gian chờ tăng từ '+money(value(k,'base','reference','p95_wait_min'),1)+' lên '+money(value(k,'base','candidate','p95_wait_min'),1)+' phút.',
     'Khi hồ sơ đến sớm, lịch mới vượt đối chứng chính nhưng kém chính sách có cùng quyền đổi ca và ưu tiên hạn gần. Cần tính cả chi phí đổi ca và xác nhận quyền điều động.'],
    [...source(k,'on_time, long_wait_count, moved_staff, p95_wait_min, gồm cả adaptive_edf'),'studies/queueing/README.md, giả định giờ cao điểm.']);
  const policies=['baseline','reference','adaptive_edf','candidate'];
  const policyLabels=['Ca cố định, ưu tiên hạn gần','Ca tối ưu, ưu tiên hạn gần','Đổi ca, ưu tiên hạn gần','Đổi ca, ưu tiên chờ lâu'];
  table(s,[['Lịch và thứ tự xử lý','Cơ sở\nĐúng hạn','Cơ sở\nChờ lâu','Đến sớm\nĐúng hạn','Đến sớm\nChờ lâu'],
    ...policies.map((m,i)=>[policyLabels[i],
      ...modes.flatMap(sc=>['on_time','long_wait_count'].map(metric=>money(value(k,sc,m,metric),2)))])
  ],[403,189,176,207,182],{top:161,header:77,row:63,bodyPt:16,numeric:[1,2,3,4],highlight:[4]});
  closing(s,'Khi cao điểm đến sớm hai giờ, ưu tiên hồ sơ chờ lâu giúp tránh '+money(value(k,'shift','adaptive_edf','long_wait_count'),2)+' lượt chờ trên 120 phút mỗi ngày, nhưng giảm '+money(-pair(k,'shift','adaptive_edf').mean,2)+' hồ sơ đúng hạn so với đổi ca và ưu tiên hạn gần.',517);
}

// 9. A relative gain can coexist with a negative intervention value.
{
  const k='retention';
  const s=page('P10 có giá trị ròng âm khi hỗ trợ kém hiệu quả',
    'Mỗi phương án chọn 650 trong 5.000 hồ sơ. Một lần hỗ trợ tốn 5 nghìn đồng, theo dõi trong 90 ngày',
    foot('P10'),
    ['Mốc đơn giản chọn theo nguy cơ rời bỏ. Đối chứng chính so sánh xác suất từ ba hồi quy logistic. Đề xuất AIPW kết hợp dự báo với phần dư có trọng số theo xác suất phân nhóm thử nghiệm. Mô hình dự báo được khớp chéo qua năm phần lịch sử.',
     'Điểm là giá trị đóng góp kỳ vọng tăng thêm so với không hỗ trợ, trừ phí. Bộ mô phỏng cho biết phản thực. Khi triển khai, không thể đồng thời quan sát cả hai kết quả cho một khách.',
     'Kịch bản thay đổi hạ logarit của tỷ số xác suất thành công trên thất bại đi 0,8 với cả hai cách hỗ trợ. Đếm một lần không sinh lãi nếu đóng góp tăng thêm không vượt chi phí.',
     'Chênh lệch khi thay đổi chỉ là '+signed(pair(k,'shift').mean,2)+' nghìn đồng so với đối chứng chính. Khoảng 95% từ '+money(pair(k,'shift').ci95[0],2)+' đến '+money(pair(k,'shift').ci95[1],2)+' chứa 0. Cần một nhóm không hỗ trợ và ngưỡng dừng khi hiệu quả ròng âm.'],
    source(k,'unprofitable, treated, harmful, score và paired.reference.ci95'));
  label(s,'Panel heading','Số lượt không sinh lãi trong 650 lần hỗ trợ',pos(61,176,720,45),19,navy,true);
  clustered(s,k,['Cơ sở','Hiệu quả hỗ trợ giảm'],'unprofitable',800,200,
    rel(k,'unprofitable, trung bình mỗi lượt chấm, làm tròn tới một hồ sơ.'));
  condensed(s,176,'Giá trị ròng đổi dấu',
    'Giá trị ròng kỳ vọng của AIPW\ngiảm từ '+money(value(k,'base','candidate')/1000,2)+' triệu đồng xuống\n'+money(value(k,'shift','candidate')/1000,2)+' triệu đồng.');
  condensed(s,389,'Cần so với không hỗ trợ',
    'Cả ba phương án đều có giá trị ròng âm khi tác động giảm. Nên tạm dừng và đo lại hiệu quả trước khi tiếp tục.');
}

// 10. Separate service and cost. Display positive costs, unlike the signed score.
{
  const k='inventory';
  const s=page('P13 tốn thêm chi phí khi nhu cầu thấp',
    'Cùng lịch 14 ngày cho 180 máy giả lập. Khi nhu cầu giảm, cường độ rút còn 60% mức cơ sở',
    foot('P13'),
    ['Phương án mới mô phỏng 128 đường nhu cầu từ lịch sử có thể quan sát, so với lịch theo dự báo và lịch cộng hai bó. Mức 60% áp cho cường độ sinh nhu cầu.',
     'Bảng dùng chi phí dương, thấp hơn là tốt hơn. Tỷ lệ đáp ứng tính theo số bó đã cấp trên số bó có nhu cầu. Tổng gồm vận chuyển, giữ tồn, thiếu và hụt mục tiêu cuối kỳ.',
     'Khi nhu cầu giảm, chi phí giữ tồn tăng '+money(meanEffect(k,'shift','holding_k')/1000,2)+' triệu đồng so với đối chứng chính. Đề xuất giảm chi phí thiếu nhưng khoản tiết kiệm không bù được tồn tăng.',
     'Thử một quy tắc giảm mức dự trữ khi nhu cầu đổi hướng. Chốt ngưỡng dịch vụ và kiểm tra trên hạt mới trước khi thay lịch.'],
    source(k,'score, holding_k, shortage_cost_k, terminal_cost_k, fill_rate'));
  table(s,[['Cách lập lịch','Cơ sở\nChi phí','Cơ sở\nĐáp ứng','Nhu cầu thấp\nChi phí','Nhu cầu thấp\nĐáp ứng'],
    ...methodNames.map((m,i)=>[['Theo dự báo','Dự báo cộng hai bó','Theo 128 kịch bản'][i],
      ...modes.flatMap(sc=>[money(-value(k,sc,m)/1000,2),money(100*value(k,sc,m,'fill_rate'),2)+'%'])])
  ],[306,181,180,245,245],{top:161,header:77,row:73,bodyPt:16.5,numeric:[1,2,3,4],highlight:[3]});
  closing(s,'Chi phí tính bằng triệu đồng. Đề xuất tiết kiệm '+money(pair(k).mean/1000,2)+' triệu đồng so với lịch cộng hai bó ở cơ sở nhưng tốn thêm '+money(-pair(k,'shift').mean/1000,2)+' triệu đồng khi nhu cầu thấp, dù tỷ lệ đáp ứng cao hơn.',493);
}

// 11. Match contacts and human capacity. Report realized cash, never the training objective.
{
  const k='coordination';
  const s=page('Giải liên thông chưa có lợi thế rõ khi đủ người',
    'P01 và P07 cùng chọn đề nghị và người thực hiện cho 1.000 hồ sơ trong một kỳ 30 ngày',
    foot('P01 và P07'),
    ['Mốc đơn giản loại trùng và sửa lịch của các bộ phận. Đối chứng chính chọn lịch có dự báo tốt hơn giữa lịch sửa và lịch sau ba vòng phản hồi.',
     'Đề xuất giải quy hoạch nguyên và giữ phương án dự phòng. Mỗi người nhận nhiều nhất một đề nghị, cuộc gọi cần đúng kỹ năng và đủ thời gian. Số chuyên viên được biết trước.',
     'Chênh lệch dự báo ở cơ sở là '+signed(meanEffect(k,'base','forecast'),3)+' nghìn đồng. Sau khi tính kết quả theo nhiễu ẩn, chênh lệch chỉ còn '+signed(pair(k).mean,3)+' nghìn đồng. Các cột hiển thị số đã làm tròn.',
     'Phép thử chỉ còn một chuyên viên mỗi vùng là tình huống cực đoan. Cần đo thêm thời gian giải, phương án dự phòng và độ ổn định ở các mức công suất trung gian.'],
    source(k,'score, forecast, contacts, calls, conflicts và paired.reference.mean'));
  label(s,'Panel heading','Thu ròng trong 30 ngày, nghìn đồng',pos(61,176,720,45),19,navy,true);
  clustered(s,k,['40 chuyên viên','4 chuyên viên'],'score',2000,500,
    rel(k,'score, thu ròng mỗi kỳ 30 ngày, nghìn đồng, làm tròn.'));
  condensed(s,176,'Khi có 40 chuyên viên',
    'So với đối chứng chính, thu ròng chỉ tăng '+money(pair(k).mean,3)+' nghìn đồng. Khoảng 95% chứa 0 và p sau Holm bằng '+money(statistics[k].holm_p,3)+'.');
  condensed(s,389,'Khi chỉ còn 4 chuyên viên',
    'Đề xuất hơn đối chứng chính '+money(pair(k,'shift').mean,2)+' nghìn đồng. Kịch bản này chỉ dùng để thử mức thiếu người cực đoan.');
}

// 12. A reproducible diagnostic. Select the smallest shift delta in each listed study.
const worstShift=key=>attempts.filter(r=>r.study===key&&r.scenario==='shift')
  .reduce((x,r)=>Number(r.delta)<Number(x.delta)?r:x);
{
  const keys=['capital','retention','inventory'];
  const s=page('Ba trường hợp cần kiểm tra lại quyết định',
    'Mỗi dòng là lần thua lớn nhất của một bài khi điều kiện thay đổi, tính theo nghìn đồng',
    'Nguồn từ Retail Decision Lab, từng lượt chấm của P04, P10 và P13 trong điều kiện thay đổi.',
    ['Chọn dòng có chênh lệch nhỏ nhất trong từng nhóm, nếu hòa lấy dòng đầu trong bảng đã lưu. Đây là ca để chẩn đoán, không đại diện cho chi phí trung bình.',
     'Tìm theo mã bài, điều kiện shift và hạt giống. Đối chiếu chênh lệch với điểm mới trừ điểm đối chứng trước khi kiểm tra chi tiết quyết định.',
     'P13 hiển thị số đối chi phí, nên điểm âm hơn tương ứng chi nhiều hơn. P04 có kỳ 12 tháng, P10 có kỳ 90 ngày và P13 có kỳ 14 ngày. Không xếp hạng xuyên kỳ.',
     'Đặt giả thuyết về nguồn gây thua. Chỉ kết luận nguyên nhân sau khi xem chi phí từng thành phần trong bản ghi, thay đổi một yếu tố rồi thử trên dữ liệu mới.'],
    [csv+', lọc scenario=shift, lấy delta nhỏ nhất riêng từng study.',
     ...keys.map(key=>key+', seed='+worstShift(key).seed+', trường reference, candidate và delta.')]);
  table(s,[['Bài và kỳ','Hạt giống','Đối chứng chính','Đề xuất','Chênh lệch'],
    ...keys.map((key,i)=>{
      const r=worstShift(key);
      return [['P04, 12 tháng','P10, 90 ngày','P13, 14 ngày'][i],r.seed,
        ...['reference','candidate','delta'].map(f=>money(Number(r[f]),2))];
    })
  ],[242,201,253,228,233],{top:163,header:65,row:75,bodyPt:16.5,numeric:[1,2,3,4],boldFirst:true});
  closing(s,'Kiểm lại phần vượt vốn ở P04, hiệu quả hỗ trợ ở P10 và phí giữ tồn ở P13. Điểm P13 là số đối của chi phí. Đây là những ca cực trị trong từng nhóm.',485);
}

// 13. Reproducible audit boundaries, linked to the project CLI and release archive.
{
  const s=page('Kế hoạch hợp lệ vẫn có thể cho kết quả xấu',
    'Cả 1.200 lượt đều qua kiểm tra ràng buộc lúc lập kế hoạch. Hậu quả phát sinh cần được kiểm tra riêng',
    'Nguồn từ Retail Decision Lab, hồ sơ xác nhận, mã kiểm tra và hướng dẫn tái lập.',
    ['Đối chiếu kế hoạch với studies/plan-v2.sha256 và phiên bản mã với evidence/freeze.json. Tại thư mục gốc, dùng môi trường theo requirements.lock. Chạy python -m workbench.publication verify để tính lại bảng theo cặp và kiểm trang kết quả.',
     'Để kiểm từng quyết định, đặt tệp quyết định đúng phiên bản ở gốc và chạy python -m workbench.publication verify --archive decisions-1200.zip. Không cần giải nén.',
     'Kiểm tra độc lập đọc lại quyết định và tính điểm. Việc xác nhận khả thi không tự chứng minh tối ưu, không dự báo được nhu cầu thật và không đủ để phê duyệt triển khai.'],
    ['workbench/publication.py, verify và collect. workbench/runner.py, validate.',
     proof+', studies.*.summary.{base,shift}.violations. evidence/REPORT.md, mục Tái kiểm.']);
  table(s,[
    ['Câu hỏi','Bằng chứng cần mở','Lý do phải dừng'],
    ['Có đúng tập đã chốt?','Đối chiếu hạt giống và phiên bản mã với kế hoạch đã lưu.','Thiếu lượt chấm hoặc có thay đổi sau khi mở kết quả.'],
    ['Quyết định có hợp lệ?','Kiểm lại ngân sách, kỹ năng, số lần liên hệ và thời điểm biết dữ liệu.','Dùng nhãn tương lai hoặc có một vi phạm ràng buộc.'],
    ['Điểm có khớp?','Tính lại điểm từng phương án, lấy hiệu rồi đối chiếu bảng theo cặp.','Sai đơn vị, phí bị trừ hai lần hoặc bỏ sót phương án thua.'],
    ['Đủ cơ sở thử tiếp?','So sánh với cách đơn giản, đổi nhu cầu và đo hậu quả sau quyết định.','Chưa có người chịu trách nhiệm hoặc chưa chốt ngưỡng dừng.']
  ],[290,439,428],{top:164,header:55,row:97,bodyPt:15.5,boldFirst:true});
}
// 14. Assign ownership to build a reusable team capability.
{
  const s=page('Mỗi nhóm cần bàn giao bằng chứng gì?',
    'Đề xuất phân công cho một đợt kiểm tra nội bộ trước khi cân nhắc thử nghiệm thực tế',
    'Đề xuất tổ chức nhóm dựa trên quy trình lập phương án, kiểm chứng và tái chạy của Retail Decision Lab.',
    ['Đề nghị chọn một bài toán trước, chẳng hạn xếp lịch giả lập. Người vận hành cần mô tả được quy trình hiện hành và tình huống không thể đổi ca.',
     'Tách người xây mô hình khỏi người ký nhận kết quả. Yêu cầu người nhận tái tạo được ít nhất một ca tốt và một ca xấu từ cùng phiên bản.',
     'Trước mọi thử nghiệm trên dữ liệu thật, cần phê duyệt riêng về mục đích, phạm vi dữ liệu, quyền truy cập, trách nhiệm và điều kiện dừng.'],
    ['studies/CONTRACT.md, workbench/runner.py, workbench/publication.py và studies/verification/review_api.py.',
     'Vai trò và yêu cầu bàn giao là đề xuất của nhóm dự án, chưa phải cơ cấu nhân sự đã được phê duyệt.']);
  table(s,[
    ['Nhóm phụ trách','Sản phẩm bàn giao','Cách nhóm kế tiếp kiểm tra'],
    ['Nghiệp vụ','Mục tiêu, quy tắc đang dùng và tình huống buộc phải dừng.','Giải tay một ca, kiểm lại từng khoản phí.'],
    ['Dữ liệu','Định nghĩa biến, mốc ghi nhận và dữ liệu giả lập có thể tái tạo.','Đổi nhãn tương lai rồi kiểm tra quyết định đã chốt.'],
    ['Mô hình','Phương án mới, đối chứng và giới hạn của thuật toán.','Thử vét cạn hoặc kiểm tra cận tối ưu.'],
    ['Kiểm định','Bảng chênh lệch, sự cố và ca thua.','Tính lại điểm từ quyết định đã lưu và thử sửa một bản ghi.'],
    ['Vận hành','Quy trình chạy song song và phương án quay lại cách cũ.','Diễn tập lỗi dữ liệu và chỉ định người có quyền dừng thử nghiệm.']
  ],[238,445,474],{top:171,header:51,row:79,bodyPt:15.5,boldFirst:true});
}


// 15. Decision request and offline/online entry points.
{
  const s=page('Ưu tiên kiểm chứng P08 trên một tập dữ liệu mới',
    'Đề xuất nghiên cứu tiếp danh mục vì điểm sau phạt tốt hơn cả hai đối chứng trong hai điều kiện',
    'Căn cứ từ Retail Decision Lab, kết quả danh mục và các tình huống bất lợi trong năm bài còn lại.',
    ['P08 cần xác minh cách chọn trọng số rủi ro, độ nhạy với tương quan, phí giao dịch và mức giảm lợi nhuận chấp nhận được. Đây là đề xuất thử tiếp trên mô phỏng.',
     'Với P04, P09, P10 và P13, chốt thêm tiêu chí vượt vốn, chi phí chuyển ca, giá trị ròng và dịch vụ khi nhu cầu đổi. Với bài liên thông, kiểm tra các mức công suất trung gian.',
     'Người học có thể bắt đầu bằng bài xếp lịch trên trình duyệt, tái tạo một lượt thua từ mã nguồn rồi so sánh kết quả. Trang web có thể cần kết nối và bản phát hành tương ứng.'],
    [proof+', studies.portfolio.summary.{base,shift}.paired.{baseline,reference}.mean.',
     github,demo,sandbox]);
  label(s,'Panel heading','Giả thuyết cần thử',pos(61,195,517,50),22,green,true);
  label(s,'Next study','Lợi thế sau phạt còn giữ được khi thay đổi phí giao dịch, mức ngại rủi ro và tương quan giữa các khoản lỗ?',pos(61,264,510,169),21);
  label(s,'Panel heading','Điều kiện để đi tiếp',pos(652,195,550,50),22,green,true);
  label(s,'Next gate','Đặt ngưỡng lợi nhuận tối thiểu trước khi chấm. Dùng dữ liệu mới và giữ cách chia đều làm đối chứng.',pos(652,264,552,169),21);
  for (const [txt,x,w,url] of [['Xem mã nguồn',61,277,github],['Tra cứu kết quả',449,344,demo],['Thực hành xếp lịch',837,372,sandbox]]) {
    const run=label(s,'Project resource',txt,pos(x,536,w,50),18,green,true).text.get(txt);
    run.link={uri:url,isExternal:true};run.color=green;
  }
}
// Stage and validate a fresh package. Never replace an existing published deck.
const revision=process.argv[2];
assert.match(revision || '', /^[a-z0-9_-]{1,24}$/);
const staging=resolve(TMP_DIR,revision);
await mkdir(staging);
const candidatePath=join(staging,'candidate.pptx');
await mkdir(join(staging,'output'),{recursive:true});
const finalPath=join(staging,'output','Decision_Studio.pptx');
assert.equal(slideNo(),15);
assert.deepEqual(chartOwners,[2,6,7,9,11]);
assert.deepEqual(tableOwners,[3,4,5,8,10,12,13,14]);
// The presentation exporter already embeds an XLSX for each chart. Use the spreadsheet
// API to format those same workbooks and cite the source below every plotted range.
// No presentation, relationship, chart or worksheet XML is manually authored.
const base=join(staging,'presentation.pptx');
await (await PresentationFile.exportPptx(ppt)).save(base);
const pack=await JSZip.loadAsync(await readFile(base));
const workbooks=pack.file(/\/embeddings\/[^/]+\.xlsx$/).sort((a,b)=>a.name.localeCompare(b.name,'en',{numeric:true}));
assert.equal(workbooks.length,chartOwners.length);
for (const [i,entry] of workbooks.entries()) {
  const {source,rows,series,categories}=chartSourcesByOwner[i], cols=2*series.length;
  const book=await SpreadsheetFile.importXlsx(await entry.async('uint8array'));
  const sheet=book.worksheets.getItemAt(0), last=String.fromCharCode(64+cols);
  assert.deepEqual(sheet.getRange('A2:'+last+rows).values,
    categories.map((name,k)=>series.flatMap(ser=>[name,ser.values[k]])));
  for(const [j,ser] of series.entries()){
    const col=String.fromCharCode(65+2*j), valueCol=String.fromCharCode(66+2*j);
    sheet.getRange(col+'1').values=[[['Quyết định','Phương án vốn','Danh mục','Chính sách hỗ trợ','Nhân sự'][i]]];
    assert.equal(sheet.getRange(valueCol+'1').values[0][0],ser.name);
    sheet.getRange(valueCol+'2:'+valueCol+rows).setNumberFormat('0');
  }
  sheet.getRange('A1:'+last+'1').format={fill:navy,font:{name:font,bold:true,color:white,size:11},rowHeight:25};
  sheet.getRange('A2:'+last+rows).format={font:{name:font,size:11,color:ink},rowHeight:23};
  sheet.getRange('A1').format.columnWidth=33;
  sheet.getRange('B1:'+last+'1').format.columnWidth=42;
  const sourceCell=sheet.getRange('A'+(rows+2)+':'+last+(rows+2));
  sourceCell.merge();
  sourceCell.format={font:{name:font,size:11,color:muted},wrapText:true,rowHeight:100};
  sheet.getRange('A'+(rows+2)).values=[['Source. '+source+'\n'+disclosure]];
  const file=join(staging,'chart-'+(i+1)+'.xlsx');
  await (await SpreadsheetFile.exportXlsx(book)).save(file);
  pack.file(entry.name,await readFile(file));
}
await writeFile(candidatePath,await pack.generateAsync({type:'nodebuffer',compression:'DEFLATE'}));
const {receiptPath}=await finalizePresentation({
  maxTotalSlideCount:15,requiredNativeTableOwnerSlides:tableOwners,
  requiredNativeChartOwnerSlides:chartOwners,
  workspaceDir:resolve(TMP_DIR),candidatePath,finalPath,pythonExecutable:RUNTIME_PYTHON,
  sourcePresentationPath:join(root,'reports/studio/Decision_Studio.pptx'),
  integrityValidatorPath:join(lib,'inspect_presentation_package_integrity.py'),
  layoutValidatorPath:join(lib,'inspect_presentation_layout_geometry.py'),
  layoutArgs:['--cover-role','preserve','--expected-slide-size-emu','12192000,6858000','--validate-bullet-geometry',
    ...tableOwners.flatMap(n=>['--require-native-table-slide',String(n)])],
  fontPolicy:{basis:'design',families:[font]},verifyArtifactToolImport:true,
  receiptPath:join(staging,'validation.json')
});
console.log({finalPath,receiptPath,chartOwners,tableOwners});
const reopened=await PresentationFile.importPptx(await FileBlob.load(finalPath));
for(const [index,slide] of reopened.slides.items.entries()){
  const img=await reopened.export({slide,format:'png',scale:1});
  await writeFile(join(staging,'slide-'+String(index+1).padStart(2,'0')+'.png'),new Uint8Array(await img.arrayBuffer()));
}
