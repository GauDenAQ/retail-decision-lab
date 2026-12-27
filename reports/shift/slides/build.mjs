/** Build from the repository root. See README.md for the isolated runtime. */
import { createRequire } from 'node:module';
const use=createRequire(join(process.env.RUNTIME_NODE_MODULES,'..','bootstrap.cjs'));
const { FileBlob, Presentation, PresentationFile, SpreadsheetFile }=await import(pathToFileURL(use.resolve('@oai/artifact-tool')).href);
const sharp=use('sharp'),JSZip=use('jszip');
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


const revision=process.argv[2];
assert.match(revision || '', /^[a-z0-9_-]{1,24}$/);
const staging=resolve(TMP_DIR,revision);
await mkdir(staging,{recursive:false});
const E=JSON.parse(execFileSync(process.env.LAB_PYTHON || '.venv/Scripts/python.exe',
 ['-B','-X','utf8','reports/shift/slides/evidence.py'],{encoding:'utf8'}));
const disclosure=E.notice;
const money=(n,d=0)=>new Intl.NumberFormat('vi-VN',{minimumFractionDigits:d,maximumFractionDigits:d}).format(n).replace(/^-/, '−');
const signed=(n,d=0)=>(n>0?'+':'')+money(n,d);
const coverArt='docs/mark.svg';
const checks=[],content=[],labels=[];
const palette = { navy:'#102F37', ink:'#143239', green:'#007158', muted:'#506970',
  grid:'#D6E1DE', mint:'#B0F2CD', amber:'#FFBF61', light:'#F1F6F4', white:'#FFFFFF',
  pale:'#DFEFE8', brown:'#984216', chartAmber:'#C2671F', brand:'#132F3A' };
const { navy,ink,green,muted,mint,white,brown,grid } = palette;
const font = resolvePresentationFont({fontFamily:'Segoe UI'});
const fontPolicy={basis:'design',families:[font]};
const ppt = Presentation.create({ slideSize:{width:1280,height:720} });
const tableOwners=[],chartOwners=[],chartSourcesByOwner=[];
const pos = (left, top, width, height) => ({left,top,width,height});
const style = (pt, color=ink, bold=false, props={}) => ({
  typeface:font, fontSize:pt+'pt', color, bold, alignment:'left',
  verticalAlignment:'top', insets:0, autoFit:'none', wrap:'square', ...props
});
function label(s,name,text,box,pt,color=ink,bold=false,props={}) {
  if(['Panel heading','Title','Subtitle'].includes(name)) assert.ok(!text.trim().endsWith('.'));
  const t=s.shapes.add({name,geometry:'textbox',position:box,fill:'none',line:{fill:'none',width:0}});
  labels.push({page:ppt.slides.items.length,name,text}); t.text=text;
  t.text.style=style(pt,color,bold,props);
  return t;
}
function slot(layout,name,type,index,position,style) {
  return defineLayoutSlot(layout,{name,type,index,position,style});
}
const coverMaster=ppt.masters.add('Retail Decision Lab');
const coverLayout=ppt.layouts.add('Trang bìa');
coverLayout.setParentLayoutId(coverMaster.id);
const coverTitle=slot(coverLayout,'Title','title',0,pos(65,196,851,207),style(46,white,true));
const coverDeck=slot(coverLayout,'Subtitle','subtitle',1,pos(68,435,872,122),style(21,mint));
const bodyMaster=ppt.masters.add('Nội dung');
const bodyLayout=ppt.layouts.add('Kết quả thực nghiệm');
bodyLayout.setParentLayoutId(bodyMaster.id);
const titleSlot=slot(bodyLayout,'Title','title',0,pos(60,31,1160,65),style(32,navy,true));
const subSlot=slot(bodyLayout,'Subtitle','subtitle',1,pos(61,101,1158,72),style(18,muted));
const sourceSlot=slot(bodyLayout,'Evidence source','body',2,pos(61,636,1150,25),style(10.5,muted,false,{italic:true}));
const warningSlot=slot(bodyLayout,'Disclosure','body',3,pos(61,667,1104,26),style(10.5,green,false,{italic:true}));
addSlideNumber(bodyMaster,{position:pos(1152,663,65,31),style:style(12,muted,false,{alignment:'right'})});
const logo=await sharp(await readFile(coverArt),{density:1200}).resize(560).png().toBuffer();
const notes=(s,cues,sources)=>{content.push({cues,sources});s.speakerNotes.text=makeSpeakerNotesParagraphs({cues,sources});};
function page(title,subtitle,source,cues,sources) {
  assert.ok(![title,subtitle].some(x=>x.trim().endsWith('.')));
  const s=ppt.slides.add({layoutId:bodyLayout.id});
  s.background.fill=white;
  for(const [slot,txt] of [[titleSlot,title],[subSlot,subtitle],[sourceSlot,source],[warningSlot,disclosure]]) {
    fillLayoutSlot(s,slot,txt);
  }
  notes(s,cues,sources);
  Object.assign(content.at(-1),{title,subtitle,source});
  return s;
}
const slideNo=()=>ppt.slides.items.length;
function table(s,values,widths,options={}) {
  const {left=61,top=188,bodyPt=16.5,headerPt=15.5,header=60,row=74,
    numeric=[],highlight=[],negative=[],boldFirst=false}=options;
  checks.push({page:slideNo(),values});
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
function bars(s,categories,series,max,step,source,position=pos(56,190,702,384),axis="Danh mục") {
  const text=(pt,color=ink,bold=false)=>({typeface:font,fontSize:pt+'pt',fill:color,bold});
  const c=s.charts.add('bar',{position,categories,series,
    barOptions:{direction:'column',grouping:'clustered',gapWidth:series.length>1?62:94,overlap:0},
    hasLegend:series.length>1,legend:{position:'bottom',overlay:false,textStyle:text(14.5)},
    xAxis:{textStyle:text(14.5),line:{fill:muted,width:1,style:'solid'},majorGridlines:null},
    yAxis:{min:0,max,majorUnit:step,numberFormatCode:'0',textStyle:text(13,muted),
      majorGridlines:{fill:grid,width:1,style:'solid'}},
    dataLabels:{visible:true,position:'outEnd',showValue:true,showLegendKey:false,showSeriesName:false,
      showCategoryName:false,showPercent:false,showBubbleSize:false,numberFormatSourceLinked:false,
      numberFormatCode:slideNo()===5?'0.0':'0',textStyle:text(15,navy,true)}
  });
  applyPresentationChartFont(c,{fontFamily:font});
  chartOwners.push(slideNo());
  chartSourcesByOwner.push({axis,source,rows:categories.length+1,cols:series.length+1,series,categories});
}
function aside(s,y,heading,content,{color=navy,x=815,w=398,h=128,pt=17}={}) {
  label(s,'Panel heading',heading,pos(x,y,w,44),20,color,true);
  label(s,'Commentary',content,pos(x,y+50,w,h),pt);
}
function closing(s,txt,y=548) {
  label(s,'Interpretation',txt,pos(61,y,1155,80),17,ink);
}


function hero(s,x,y,w,num,caption,detail,color=green,pt=45) {
  label(s,'Key value',num,pos(x,y,w,96),pt,color,true);
  label(s,'Panel heading',caption,pos(x,y+107,w,66),20,navy,true);
  label(s,'Explanation',detail,pos(x,y+191,w,207),17.5,ink);
}
function paragraph(s,x,y,w,title,copy,h=118) {
  label(s,'Panel heading',title,pos(x,y,w,47),19,navy,true);
  label(s,'Text',copy,pos(x,y+52,w,h),17.5,ink);
}


function point(s,txt,y=543,color=green,pt=19) {
 label(s,'Finding',txt,pos(61,y,1159,86),pt,color,true);
}
const src='Nghiên cứu P07, sổ phát triển và kiểm chéo lịch giữa ca';
const review='Kiểm chéo P07, phân tích sau quan sát trên lịch đã lưu';
const R='research/shift_assignment/', Q='quality/shift_review/', D=R+'development/';
const obs=D+'observations.csv', find=Q+'findings.json', arch=D+'records.zip';
const {paired,delay,appointment:ap,main:M}=E, A=paired.absence;
const delta=(k)=>E.mean.candidate-E.mean[k];
const span=(p,d=0)=>p.descriptive_ci95.map(v=>signed(v,d)).join(' đến ');
const n=money,sg=signed;
const bar=(name,values,fill)=>({name,values,fill});
{
 const s=ppt.slides.add({layoutId:coverLayout.id});
 s.background.fill=palette.brand;
 const title='Đổi lịch khi có người\nnghỉ giữa ca';
 const subtitle='P07   Xếp lại hồ sơ ở phút 125\nvà đánh giá cả ca 360 phút';
 fillLayoutSlot(s,coverTitle,title);
 fillLayoutSlot(s,coverDeck,subtitle);
 label(s,'Product','Retail Decision Lab',pos(69,87,800,50),20,mint,true);
 s.images.add({blob:logo,contentType:'image/png',alt:'Biểu trưng Retail Decision Lab',position:pos(917,202,291,291),fit:'contain'});
 label(s,'Disclosure',disclosure,pos(68,657,1136,30),11,mint,false,{italic:true});
 notes(s,['Giả sử chuyên viên vừa xin nghỉ và còn một hồ sơ đang xử lý. Trưởng ca được phép thay đổi phần nào của lịch?',
 'Tôi sẽ so hai cách xếp trên cùng ca giả lập, rồi kiểm xem phần điểm tăng thêm có đi kèm nhiều cuộc hẹn bị ảnh hưởng hơn hay không.'],
 [R+'PROTOCOL.md, câu hỏi và tình huống chính.','docs/shift/index.html, tên hai phương án. Biểu trưng từ docs/mark.svg.']);
 Object.assign(content.at(-1),{title,subtitle});
}

{
 const s=page('Chưa đủ căn cứ đổi cách xếp lịch',
 'So với lịch theo hạn hẹn, lịch theo thời lượng tăng điểm trung bình nhưng có thêm 46 hẹn bị ảnh hưởng',
 src+' và hậu kiểm giờ hẹn',
 ['Hỏi người nghe sẽ chọn lịch nào nếu chỉ biết điểm bình quân. Sau đó chỉ vào khoảng mô tả chứa số 0 và tám ca thua.',
 'Thước đo chính là chênh lệch điểm toàn ca khi mỗi vùng có một người nghỉ. Cả 30 ca chỉ tăng tổng cộng một hồ sơ hoàn tất đúng hạn.',
 'Chỉ tiêu giữ hẹn được tính sau khi đã xem kết quả. Đây là cảnh báo cho thử nghiệm tiếp theo, chưa phải tiêu chí đã chốt trước.'],
 [R+'PROTOCOL.md, mục so sánh chính. '+find+', scenarios.absence.paired.',
 Q+'appointments.json, extra. '+obs+', tổng on_time chênh 1.']);
 hero(s,61,195,590,'+'+n(A.mean,2)+' đ/ca','Điểm ròng mô phỏng tăng',
 'Khoảng t 95% mô tả chênh lệch từ '+n(A.descriptive_ci95[0],2)+' đến '+sg(A.descriptive_ci95[1],2)+' đồng/ca. Khoảng này chứa 0.',green,39);
 hero(s,684,195,524,'14 thắng, 8 hòa, 8 thua','Kết quả trên 30 ca có người nghỉ',
 'Mỗi ca gồm 144 hồ sơ và 12 chuyên viên ở 4 vùng. Cùng một ca, hai lịch chịu cùng thời lượng thực của từng việc.',navy,29);
 point(s,'Nên giữ lịch theo hạn hẹn làm mốc so sánh trong thử nghiệm tiếp theo.',539);
}
{
 const s=page('Phút 125, trưởng ca còn được đổi việc nào?',
 'Ca kéo dài 360 phút. Mỗi vùng có một người xin nghỉ sau khi làm nốt hồ sơ đang xử lý',
 'Quy tắc P07 về thời điểm chốt lịch, ví dụ ca 19727 có người nghỉ',
 ['Mở ca 19727. Nhân viên 3 đã nhận hồ sơ 122 từ phút 115. Ở phút 125, người điều phối chưa biết giờ kết thúc. Cả người lẫn giờ bắt đầu đều bị khóa.',
 'Giả sử một việc danh nghĩa 20 phút đã chạy 15 phút mà chưa xong. Sau khi loại khả năng 15 phút, xác suất kéo dài 20 và 25 phút là 3/4 và 1/4.',
 'Nếu nhân viên phải bỏ dở ngay, quy tắc làm nốt mất hiệu lực. Trưởng ca cần một quy trình bàn giao riêng.'],
 [R+'METHODS.md §2 và CONTRACT.md, problem.locked. '+arch+', small-19727-absence.json, nhân viên 3.']);
 table(s,[['Tình trạng khi chốt','Trưởng ca xử lý thế nào?'],
 ['Đã xong, kể cả đúng phút 125','Giữ nguyên người và giờ thực hiện.'],
 ['Đang làm từ trước phút 125','Để người cũ làm nốt. Người xin nghỉ sẽ dừng sau đó.'],
 ['Chưa bắt đầu','Đổi thứ tự, giao người cùng vùng đủ kỹ năng hoặc để chờ.']],
 [414,744],{row:82,boldFirst:true,bodyPt:16.5});
 point(s,'Nhân viên 3 nhận hồ sơ 122 từ phút 115 nên phải xử lý xong hồ sơ này trước khi nghỉ.',521,green,18);
}
{
 const s=page('Hai lịch xử lý thời lượng chưa biết như thế nào?',
 'Cả hai lịch cùng xét hạn hoàn tất và chi phí. Sau khi chốt, cả hai dùng cùng quy tắc chấm',
 'P07, phương pháp lập lịch và quy ước tên trên trang thực hành',
 ['Trên giao diện, “Theo hạn hẹn” là reference. Đây là mô hình nguyên chọn người và các việc kịp hạn với thời lượng danh nghĩa, có so lại lịch sẵn có theo vùng. Nó không đơn thuần xếp mọi việc theo hạn.',
 '“Theo thời lượng” là candidate. Lịch này ghép theo vùng từ ba nguồn gồm vá lịch, P07 gốc và lịch danh nghĩa. Sau đó thử rút, chèn, đổi thứ tự hoặc đổi người.',
 'Mỗi vùng tối đa bốn lượt, mỗi lượt thử tối đa 2.000 cách. Chỉ giữ bước tăng kỳ vọng. Không có chứng minh tối ưu kỳ vọng toàn cục.'],
 ['docs/shift/model.js, methods. '+R+'METHODS.md §3 và §5. '+R+'plan.py và search.py.']);
 table(s,[['Cách xếp','Theo hạn hẹn','Theo thời lượng'],
 ['Thời gian xử lý','Dùng số phút dự kiến cho mỗi việc.','Xét lệch −5, 0 hoặc +5 phút với xác suất lần lượt 20%, 60% và 20%.'],
 ['Cách chọn','Tìm người và thứ tự để tăng điểm theo số phút dự kiến.','Ghép lịch theo vùng, rồi thử đổi người hoặc thứ tự để tăng kỳ vọng.'],
 ['Điều phải kiểm','Khi đến lượt, phải còn đủ phút cho trường hợp dài nhất.','Cùng điều kiện nhận việc và cùng mức phí.']],
 [221,445,492],{row:91,header:57,boldFirst:true,bodyPt:16});
 point(s,'Một việc dự kiến 20 phút chỉ được bắt đầu khi còn ít nhất 25 phút trong ca.',551,green,18);
}
{
 const s=page('Lịch có kỳ vọng cao hơn vẫn có thể thua',
 'Ví dụ spill trong ca 60 phút. Việc A dự kiến 25 phút, hạn 60. Việc B dự kiến 30 phút, hạn 55',
 'Bài tập P07, hai việc trong ca ngắn. Đơn vị của biểu đồ là nghìn đồng',
 ['Đề cho A trị giá 100 nghìn và B 50 nghìn. Chỉ tính phạt trễ 40%. Mỗi việc lệch −5, 0 hoặc +5 phút với xác suất 1/5, 3/5 và 1/5.',
 'Làm B trước có xác suất 1/5 phải bỏ A, kỳ vọng 150 − 100/5 = 130 nghìn. Làm A trước có thể mất B hoặc bị phạt trễ, kỳ vọng 150 − 50/5 − 20 × 3/25 = 137,6 nghìn.',
 'Hỏi vì sao không cho làm B khi còn 30 phút. Trước lúc nhận, nhân viên phải dự phòng 35 phút. Chỉ sau khi quyết định mới được xem thời lượng B thực ra là 25 phút.'],
 ['docs/shift/cases.js, spill.problem, decisions và methods. '+R+'ANSWERS.md, ví dụ spill.','Kiểm tay cả 25 cặp đồng xác suất có lặp theo trọng số 1, 3, 1.']);
 bars(s,['Kỳ vọng','Khi A mất 30 phút, B mất 25 phút'],
 [bar('B trước, theo hạn hẹn (nghìn đồng)',[130,150],navy),bar('A trước, theo thời lượng (nghìn đồng)',[137.6,100],green)],
 180,30,'docs/shift/cases.js, spill. Điểm chia 1.000.',pos(56,181,691,414),'Phép đo');
 aside(s,192,'Nếu làm A trước','A kết thúc ở phút 30. Ca còn 30 phút, trong khi B cần dự phòng 35 phút nên phải chờ.',{x:791,w:416});
 aside(s,391,'Nếu làm B trước','B xong ở phút 25. A có đủ thời gian và xong ở phút 55. Cả hai việc đều kịp hạn.',{x:791,w:416});
}
{
 const s=page('Cận danh nghĩa chỉ áp dụng cho việc chưa bắt đầu',
 'Trong 30 ca có người nghỉ, lấy điểm lịch theo thời lượng trừ điểm lịch theo hạn hẹn',
 'P07, 30 ca có người nghỉ. Kiểm chéo tính kỳ vọng trước khi làm tròn từng lịch',
 ['Cận danh nghĩa xuất phát từ điểm nếu để tất cả việc còn lại chờ. Tách từng người, trừ giá không âm cho việc họ nhận rồi cộng lại giá của mỗi việc đúng một lần. Nới ràng buộc dùng mỗi việc một lần tạo ra cận trên.',
 'Với giá tính bằng phần nghìn đồng, cận là B + floor((Σ pᵢ + Σ Vⱼ) / 1.000). Vⱼ là điểm tăng tốt nhất của người j sau khi trừ giá, cùng đơn vị với pᵢ. B tính bằng đồng.',  'Trong 30 ca có người nghỉ, hai dòng reference và screen ở ca 19730 cùng chạm cận 2.037.058 đồng. Hai dòng ghi đúng một lịch trùng nhau, kể cả thứ tự và hàng chờ. Lịch theo thời lượng không chạm cận ở ca nào.',
 'Phản ví dụ một việc 20 phút, hạn 15, giá 100.000 đồng, ca 25 phút. Điểm danh nghĩa tối đa 60.000 đồng. Có xác suất 1/5 xong đúng hạn nên kỳ vọng 68.000 đồng.'],
 [Q+'bound.py và README.md, mục Kiểm cận và Đối chứng nhỏ. '+obs+', 19730 absence. '+arch+', small-19730-absence.json, decisions.reference và diagnostics.screen.',find+', scenarios.absence, nominal_delta, expected_delta và paired.mean. '+R+'METHODS.md §4–5.']);
 table(s,[['Phép đo','Phạm vi tính','Bình quân (đồng/ca)'],
 ['Điểm danh nghĩa','Việc chưa bắt đầu, mỗi việc mất đúng số phút dự kiến.',sg(M.nominal_delta,2)],
 ['Kỳ vọng mô hình','Việc chưa bắt đầu, lấy trung bình theo xác suất thời lượng độc lập.',sg(M.expected_delta,2)],
 ['Điểm sau thực hiện','Toàn ca, kể cả việc đã khóa và hồ sơ tồn.',sg(A.mean,2)]],
 [280,558,320],{row:86,boldFirst:true,numeric:[2],highlight:[3],negative:[1]});
 point(s,'Một việc có thể xong sớm hơn dự kiến. Khi đó kỳ vọng có thể vượt cả cận danh nghĩa.',535,green,18);
}
{
 const s=page('Khoản tăng 596.444 đồng đến từ đâu?',
 'Cộng cả 30 ca có người nghỉ. Dấu dương làm tăng lợi thế của lịch theo thời lượng',
 'P07, sổ phát triển, đối chiếu từng khoản thu và phí trong cùng ca',
 ['Phí trễ bằng 40% giá trị hồ sơ, làm tròn xuống đồng. Mỗi lần phục vụ khác chủ quan hệ cũ tốn 18.000 đồng, khác với thay nhân viên đã hẹn.',
 'Một hẹn bị hủy hoặc đổi người tốn 6.000 đồng một lần. Mỗi hồ sơ tồn tốn 8.000 đồng. Cả 30 ca có thêm bốn lần cập nhật hẹn và giảm ba hồ sơ tồn.',
 'Đổi giờ nhưng vẫn cùng người chưa phát sinh phí đổi hẹn. Khoản bất tiện này sẽ được xét riêng ở phần hậu kiểm.'],
 [obs+', absence, candidate trừ reference. Các cột gross, late_fee, owner_fee, change_fee, queue_fee và score.',R+'PROTOCOL.md, hạch toán. '+R+'scoring.py.']);
 table(s,[['Khoản thay đổi','Tác động (đồng)'],...['Giá trị hồ sơ đã hoàn tất','Phạt hoàn tất trễ hạn','Phí đổi chủ quan hệ','Phí đổi hoặc hủy hẹn','Chi phí hồ sơ tồn'].map((x,j)=>[x,sg(E.money[j])]),['Chênh lệch ròng',sg(E.change)]],
 [414,256],{top:184,header:51,row:59,bodyPt:16,highlight:[6],negative:[2,4],numeric:[1]});
 aside(s,201,'Bình quân mỗi ca','596.444 đồng chia cho 30 ca cho mức tăng 19.881,47 đồng/ca.',{x:788,w:420,pt:18});
 aside(s,383,'Điều điểm ròng bỏ sót','Dời giờ mà vẫn giữ nguyên nhân viên có thể khiến khách chờ lâu hơn mà lịch không chịu phí đổi hẹn.',{x:788,w:422,pt:17});
}
{
 const s=page('Mức tăng phụ thuộc vào lịch dùng để so sánh',
 'Mức tăng của lịch theo thời lượng so với từng đối chứng, bình quân 30 ca có người nghỉ (đồng/ca)',
 src,
 ['Cách vá lịch giữ các hẹn còn khả thi trước. P07 gốc phân lại phần chưa bắt đầu theo giá trị sau phí tiếp quản rồi xếp theo hạn. Lịch theo hạn hẹn là đối chứng chính đã chọn trước.',
 'Từ lịch theo hạn hẹn, riêng bước ghép vùng tăng 4.160,17 đồng/ca sau chấm. Tìm kiếm tiếp tăng thêm 15.721,30 đồng/ca. Hai hiệu cộng lại thành chênh lệch chính.',
 'Nếu chỉ dẫn mức tăng so với cách vá, người nghe sẽ đánh giá quá cao phần đóng góp của mô hình thời lượng.'],
 [obs+', scenario=absence. Điểm của từng phương pháp lấy trung bình score trên 30 hạt.',find+', scenarios.absence.mean_minus và from_screening.']);
 bars(s,['Vá lịch cũ','P07 gốc','Theo hạn hẹn','Chỉ ghép vùng'],
 [bar('Điểm tăng so với từng lịch (đồng/ca)',['baseline','p07','reference','screen'].map(k=>Math.round(delta(k))),green)],
 750000,150000,obs+', absence. Trung bình candidate trừ từng đối chứng, làm tròn đến đồng.',pos(60,190,710,391),'Đối chứng');
 aside(s,192,'Cùng một lịch ứng viên','Lịch theo thời lượng đạt 6.644.154 đồng/ca. So với cách vá lịch cũ, mức tăng là 654.266 đồng/ca.',{x:803,w:414});
 aside(s,396,'Đối chứng chính','So với lịch theo hạn hẹn, mức tăng còn 19.881,47 đồng/ca. Hai lịch đều xét hạn hoàn tất và chi phí.',{x:803,w:411});
}

{
 const s=page('Một hồ sơ giải thích cả khoản thua 71.727 đồng',
 'Ca 19727 có người nghỉ. Cả hai lịch đều chuyển hồ sơ 26 từ nhân viên 3 sang nhân viên 11',
 'Kiểm chéo P07, ca 19727. Giờ tính bằng phút kể từ đầu ca',
 ['Hồ sơ 26 vốn hẹn ở phút 230. Cả hai lịch có cùng dự báo danh nghĩa phần còn lại 2.991.365 đồng. Lịch theo thời lượng hơn 9.420,54 đồng về kỳ vọng trước khi làm tròn.',
 'Hồ sơ 29 của nhân viên 11 dự kiến xong ở phút 335 nhưng thực tế xong ở phút 340. Tới lượt hồ sơ 26, chỉ còn 20 phút. Công việc danh nghĩa 20 phút có thể kéo dài 25 phút.',
 'Lịch theo hạn hẹn thu 63.727 đồng rồi trừ 6.000 đồng phí đổi người. Lịch kia chịu thêm phí tồn 8.000 đồng và mất toàn bộ giá trị. So 143 hồ sơ còn lại cho thấy ròng từng hồ sơ đều bằng nhau.'],
 [arch+', small-19727-absence.json, methods.reference và methods.candidate, items 26, 29.',Q+'README.md, Ca thua 19727. Kiểm bằng python -B -m quality.shift_review --case 19727 absence']);
 table(s,[['Hồ sơ 26','Theo hạn hẹn','Theo thời lượng'],
 ['Dự kiến xử lý','Phút 200–220','Phút 335–355'],
 ['Khi đến lượt','Làm từ phút 200 đến 220.','Phút 340 mới rảnh. Còn 20 phút, cần ít nhất 25 phút.'],
 ['Kết quả','Hoàn tất đúng hạn','Để lại hàng chờ'],
 ['Ròng của hồ sơ','+57.727 đồng','−14.000 đồng']],
 [293,395,470],{header:51,row:72,top:177,boldFirst:true,highlight:[4]});
 point(s,'Cả hai lịch đều hợp lệ. Lịch xếp hồ sơ 26 cuối ca chịu rủi ro từ các việc phía trước.',546,green,18);
}
{
 const s=page('Trong 1.959 hẹn, số hẹn bất lợi tăng từ 775 lên 821',
 'Hậu kiểm 30 ca có người nghỉ. Tính một lần cho mỗi hẹn bị hủy hoặc bắt đầu muộn quá 30 phút',
 review,
 ['Chỉ lấy những hẹn có từ đầu ca và chưa bắt đầu lúc chốt. Nếu trễ đúng 30 phút thì chưa tính. Một khách có thể bắt đầu trễ hẹn nhưng vẫn hoàn tất đúng hạn nghiệp vụ.',
 'Cùng 697 hẹn bất lợi ở cả hai lịch. Lịch theo thời lượng khắc phục 78 hẹn nhưng phát sinh 124 hẹn bất lợi mới. Chênh 46 trên mẫu gộp 1.959 hẹn là 2,35 điểm phần trăm.',
 'Trong 14 ca thắng về tiền có 10 ca tăng số hẹn bất lợi. Không coi từng hẹn là một phép thử độc lập.'],
 [Q+'appointments.json, counts và rows. '+R+'posthoc/appointments.csv, absence.','docs/shift/model.js, hàm tính hẹn bất lợi theo ngưỡng.']);
 bars(s,['Hủy hẹn','Bắt đầu trễ trên 30 phút','Tổng hẹn bất lợi'],
 [bar('Theo hạn hẹn (số hẹn)',delay.reference.slice(1),navy),bar('Theo thời lượng (số hẹn)',delay.candidate.slice(1),green)],
 1000,200,R+'posthoc/appointments.csv, cộng 30 ca absence, cancelled và delayed_over_30.',pos(58,187,717,397),'Tình trạng hẹn');
 aside(s,194,'Thêm 46 hẹn bất lợi','Lịch theo thời lượng giảm 3 hẹn hủy nhưng tăng 49 hẹn bắt đầu trễ trên 30 phút.',{x:808,w:403});
 aside(s,386,'Đổi giờ và trễ hạn','Một hồ sơ vẫn có thể hoàn tất đúng hạn nghiệp vụ dù khách phải chờ quá giờ hẹn.',{x:808,w:404});
}
{
 const s=page('Mức bù nào làm mất lợi thế về điểm?',
 'Hậu kiểm trên lịch giữ nguyên. Mỗi cách tính áp dụng cùng một mức bù cho cả hai lịch',
 review+' và phân tích độ nhạy chi phí hẹn',
 ['Gọi c là chi phí bổ sung mỗi hẹn. Nếu tính cả hủy, lợi thế gộp còn 596.444 − 46c đồng. Nếu chỉ bù những hẹn đã phục vụ muộn trên 30 phút, còn 596.444 − 49c đồng.',
 'Mức hòa làm tròn tới hai chữ số thập phân. Cột cuối là mức nguyên đầu tiên khiến chênh lệch âm. Với 13.000 đồng mỗi hẹn bất lợi, tổng chênh lệch âm 1.556 đồng.',
 'Vì sao số hẹn tăng chỉ là 46 trong cách thứ nhất? Giảm ba lượt hủy bù lại một phần của 49 lượt bắt đầu muộn tăng thêm. Không cộng hai mức bù này.'],
 [Q+'appointments.json, counts.score_gain, extra, penalty_per_extra. '+R+'posthoc/README.md, phân tích chi phí bắt đầu muộn.',
 'Lấy 596.444 chia cho chênh lệch số hẹn. Lấy phần nguyên rồi cộng 1 để tìm mức đảo dấu.']);
 table(s,[['Những hẹn nhận bù','Tăng thêm','Mức hòa (đồng/hẹn)','Bắt đầu thua (đồng/hẹn)'],
 ...[['Hủy hoặc trễ trên 30 phút',46],['Đã phục vụ nhưng bắt đầu trễ trên 30 phút',49]].map(([x,k])=>[x,k+' hẹn',n(E.change/k,2),n(Math.floor(E.change/k)+1)])],
 [363,171,285,339],{header:70,row:93,numeric:[1,2,3],highlight:[1],bodyPt:16.5,headerPt:15});
 point(s,'Hai giả định khác nhau cho hai mức hòa. Đây là phép thử độ nhạy, chưa có dữ liệu để định giá thời gian chờ của khách.',494,green,18);
}
{
 const s=page('Bốn tình huống trên cùng 30 ca phát triển',
 'Chênh lệch dương khi lịch theo thời lượng đạt điểm cao hơn lịch theo hạn hẹn',
 src+' theo từng tình huống',
 ['Từng dòng dùng cùng 30 hạt từ 19701 đến 19730. Không gộp thành 120 ca độc lập. Tình huống nghỉ đột xuất được chọn làm câu hỏi chính trước khi đo.',
 'Khoảng t 95% mô tả bằng trung bình chênh lệch từng cặp cộng trừ hệ số t nhân độ lệch chuẩn mẫu chia căn 30. Với 29 bậc tự do, hệ số t xấp xỉ 2,04523. Khi tính dùng đủ 2,045229642132703. Các khoảng chưa hiệu chỉnh nhiều phép so sánh và không xác nhận lợi ích ngoài mẫu.',
 'Trong hai dòng chậm, từng việc chưa nhận có thêm 5 phút dự kiến. Chỉ cơ chế nhiễu thay đổi. Các quyết định giống nhau giữa hai dòng.'],
 [R+'PROTOCOL.md, kịch bản và đơn vị quan sát. '+R+'analysis.py, contrast. '+find+', scenarios.*.paired.']);
 table(s,[['Tình huống','Chênh (đồng/ca)','Khoảng t 95% (đồng/ca)','Thắng / hòa / thua'],
 ...[['Nghỉ đột xuất','absence'],['Thông thường','base'],['Chậm độc lập theo việc','slowdown'],['Chậm chung theo vùng','cluster']].map(([name,key])=>{const p=paired[key];return [name,sg(p.mean,2),span(p),[p.wins,p.ties,p.losses].join(' / ')];})],
 [317,228,350,263],{header:61,row:69,numeric:[1,2,3],highlight:[1],bodyPt:16,headerPt:15});
 point(s,'Khoảng t 95% dùng hệ số xấp xỉ 2,04523. Chỉ khoảng của ca nghỉ đột xuất chứa 0.',540,green,18);
}
{
 const c=E.common;
 const s=page('Khi cả vùng cùng chậm, kỳ vọng có thể đảo dấu',
 'Hậu kiểm ca 19721. Giữ nguyên hai lịch, thay giả định về tương quan thời lượng trong vùng',
 review+' theo hai mô hình thời lượng',
 ['Mỗi việc vẫn có xác suất 1/5, 3/5, 1/5 cho sai lệch −5, 0, +5 phút. Nếu cùng một vùng nhận một lần rút chung, nhiều việc có thể cùng kéo dài, làm trễ cả hàng phía sau.',
 'Giữ nguyên phân phối có điều kiện của việc đang dở. Dưới nhiễu chung, xác suất lịch theo thời lượng thua ở ca 19721 bằng 77,04576%. Đây là xác suất theo mô hình riêng cho ca này.',
 'Ba ca đảo dấu kỳ vọng là 19712, 19721 và 19730. Không suy ra xác suất thua của ca mới từ một ca đã chọn để minh họa.'],
 [Q+'cluster.csv, dòng 19721. '+R+'posthoc/summary.json, correlated.flip_seeds. '+Q+'README.md, mục Nhiễu vùng.']);
 table(s,[['Thước đo ở ca 19721','Chênh lệch (đồng)'],
 ['Kỳ vọng khi từng việc biến động độc lập',sg(+c.independent_mean,2)],
 ['Kỳ vọng khi cả vùng cùng biến động',sg(+c.common_mean,2)],
 ['Một lần thực hiện đã lưu với nhiễu vùng',sg(+c.cluster_realized)]],
 [480,265],{top:193,header:61,row:94,negative:[2,3],numeric:[1],bodyPt:16});
 aside(s,202,'Vì sao đảo dấu?','Nhiều việc trong vùng có thể cùng kéo dài. Rủi ro chậm dồn vào cuối hàng tăng lên.',{x:845,w:369,pt:16.5});
 aside(s,413,'Ba ca đảo dấu','Trong 30 ca, kỳ vọng đổi dấu ở các ca 19712, 19721 và 19730.',{x:845,w:369,pt:16.5});
}
{
 const s=page('Kiểm xem lịch có dùng thông tin tương lai hay không',
 'Trước khi giao việc, bộ xếp chỉ biết phần đã quan sát và cảnh báo mà trưởng ca nhận được',
 'P07, kiểm thử thời điểm chốt và đối chiếu các cặp lịch theo hai cơ chế nhiễu',
 ['Thử thêm hạt hoặc dãy thời lượng tương lai vào đầu vào quyết định. Bộ kiểm phải từ chối. Thử thay giờ kết thúc chưa biết của việc đang dở, giữ mọi quan sát ban đầu như cũ.',
 'Trong 32 cặp chậm độc lập và chậm theo vùng, gồm 30 ca chính và hai ca đo cỡ, bộ kiểm đối chiếu đầu vào, quyết định, cận và nhật ký trước khi chấm.',
 'Tái kiểm 128 bản ghi, trong đó 96 lần lập lịch và 32 lượt dùng lại. Có 600 dòng của năm phương pháp trên 120 tình huống chính. Bộ kiểm viết riêng nhưng dùng chung bộ sinh dữ liệu.'],
 [R+'test_shift.py, kiểm giờ kết thúc ẩn và test_guard_does_not_consult_hidden_duration_and_accepts_exact_end.',
 R+'validation.py và trial.py. '+Q+'audit.py, ledger.py. '+find+', counts và archive_timings.']);
 paragraph(s,61,191,531,'Thay giờ kết thúc chưa biết','Trong ví dụ chốt ở phút 15, cho việc dở kết thúc ở phút 20 hoặc 25. Lịch lúc chốt phải giữ nguyên.',165);
 paragraph(s,650,191,568,'So 32 cặp có cùng đầu vào','Khi đổi cách mô phỏng độ chậm, thứ tự công việc, cận và nhật ký tìm kiếm phải giữ nguyên.',165);
 point(s,'Bộ kiểm đã đối chiếu 128 bản ghi. Cả 600 dòng kết quả chính đều đáp ứng giới hạn giờ làm và các ràng buộc khác.',450,green,19);
}
{
 const s=page('Giải lại làm mức thua tăng thêm 119.723 đồng',
 'Hậu kiểm ca 19701 có 288 hồ sơ khi chậm độc lập. Điểm danh nghĩa từng lịch và cận đều giữ nguyên',
 'P07, kiểm lặp sau quan sát. Sổ gốc và lần giải mới thứ tư, đơn vị đồng mô phỏng',
 ['Sau hai ca từng dừng ở giới hạn tính toán, nhóm thử lại năm lần cho mỗi ca. Ở ca 288 hồ sơ, lần thứ tư đổi hồ sơ 77 từ người 11 sang 3 và hồ sơ 252 theo chiều ngược lại trong cả hai lịch.',
 'Cận danh nghĩa phần còn lại là 10.038.402 đồng. Điểm danh nghĩa lần lượt 9.918.559 và 9.879.942 đồng, đều còn cách cận. Chưa tách được tác động của thời gian dừng và cách phá hòa giữa các nghiệm cùng điểm.',
 'Sau chấm, lịch theo hạn hẹn tăng 165.443 đồng còn lịch theo thời lượng tăng 45.720 đồng. Hiệu thay đổi 45.720 − 165.443 = −119.723 đồng. Khi cả vùng cùng nhiễu, chênh vẫn là +134.657 đồng trong cả hai lần.',
 'Giữ nguyên lịch gốc để phản biện. Muốn tái lập bằng giải mới phải chốt cách dừng và phá hòa rồi đo lại trên một giao thức khác.'],
 [R+'reliability/README.md và evidence.json, standard, 19701, round 4. '+arch+', standard-19701-slowdown.json.',R+'reliability/study.py, chấm lại nguyên lịch và đối chiếu decisions_hash.']);
 const [[r1,c1],[r2,c2]]=E.scores;
 table(s,[['Điểm toàn ca (đồng)','Sổ gốc','Lần giải thứ tư','Thay đổi'],
 ['Theo hạn hẹn',n(r1),n(r2),sg(r2-r1)],['Theo thời lượng',n(c1),n(c2),sg(c2-c1)],
 ['Chênh giữa hai lịch',sg(c1-r1),sg(c2-r2),sg(c2-r2-c1+r1)]],
 [378,245,275,260],{row:71,header:59,numeric:[1,2,3],highlight:[3],negative:[3]});
 point(s,'Hai hồ sơ 77 và 252 đổi chỗ giữa nhân viên 3 và 11. Muốn kiểm đúng quyết định ban đầu, phải lưu cả lịch gốc cùng với hạt.',495,green,18);
}
{
 const s=page('Điều kiện để thử lại trước khi đổi quy tắc',
 'Đây là kết quả phát triển trên dữ liệu giả lập. Hạt 19701 đã xuất hiện trong lần chạy thử trước đo',
 'Đề xuất nghiên cứu tiếp dựa trên giao thức P07 và phân tích sau quan sát',
 ['Nếu người phỏng vấn hỏi điều gì có thể đổi kết luận, hãy yêu cầu một tập ca mới và một tiêu chí giữ hẹn định trước, bên cạnh điểm ròng và tỷ lệ đúng hạn.',
 'Mở trang thực hành tại docs/shift/index.html và chọn spill. Đề nghị người nghe chốt thứ tự hai việc trước khi xem điểm sau thực hiện. Trang thực hành dùng ca chính 19701, không phải 19727.',
 'Để mở ca thua, dùng python -B -m quality.shift_review --case 19727 absence. Để kiểm lặp, dùng python -B -m research.shift_assignment.reliability.study. Cả hai lệnh đọc bằng chứng đã lưu.',
 'Không tự động điều phối hồ sơ thật. Nếu thời lượng vượt miền dự kiến hoặc người nghỉ phải dừng ngay, cần quy trình riêng do trưởng ca quyết định.'],
 [R+'PROTOCOL.md, giới hạn phát triển. '+R+'README.md, Điều kiện để nghiên cứu tiếp.',Q+'README.md, cách xem ca. docs/shift/index.html và cases.js.']);
 paragraph(s,61,192,530,'Trước khi đo trên ca mới','Chốt mức chấp nhận hủy hẹn và bắt đầu muộn. Đo cùng điểm ròng, số hồ sơ đúng hạn và số còn chờ.',166);
 paragraph(s,657,192,553,'Trước khi tin vào lịch','Kiểm xem khách có thể đến sớm, người xin nghỉ có thể làm nốt và mỗi việc có thể kéo dài quá dự kiến hơn 5 phút hay không.',166);
 point(s,'Giữ lịch theo hạn hẹn làm đối chứng. Chỉ cân nhắc thay khi kết quả trên ca mới đáp ứng cả mục tiêu về điểm và giữ hẹn.',453,green,19);
}
// Stage and validate a fresh package. Never replace an existing published deck.
const candidatePath=join(staging,'candidate.pptx');
await mkdir(join(staging,'output'),{recursive:true});
const finalPath=join(staging,'output','Shift_Brief.pptx');
assert.equal(slideNo(),16);
assert.deepEqual(chartOwners,[5,8,10]);
assert.deepEqual(tableOwners,[3,4,6,7,9,11,12,13,15]);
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
    sheet.getRange(col+'1').values=[[chartSourcesByOwner[i].axis]];
    assert.equal(sheet.getRange(valueCol+'1').values[0][0],ser.name);
  }
  sheet.getRange('A1:'+last+'1').format={fill:navy,font:{name:font,bold:true,color:white,size:11},rowHeight:25};
  sheet.getRange('A2:'+last+rows).format={font:{name:font,size:11,color:ink},rowHeight:23};
  sheet.getRange('A1').format.columnWidth=33;
  sheet.getRange('B1:'+last+'1').format.columnWidth=42;
  const sourceCell=sheet.getRange('A'+(rows+2)+':'+last+(rows+2));
  sourceCell.merge();
  sourceCell.format={font:{name:font,size:11,color:muted},wrapText:true,rowHeight:100};
  sheet.getRange('A'+(rows+2)).values=[['Nguồn từ '+source+'\n'+disclosure]];
  const file=join(staging,'chart-'+(i+1)+'.xlsx');
  await (await SpreadsheetFile.exportXlsx(book)).save(file);
  pack.file(entry.name,await readFile(file));
}
await writeFile(candidatePath,await pack.generateAsync({type:'nodebuffer',compression:'DEFLATE'}));
const {receiptPath}=await finalizePresentation({
  maxTotalSlideCount:16,nativeChartContracts:[],requiredNativeTableOwnerSlides:tableOwners,
  requiredNativeChartOwnerSlides:chartOwners,
  workspaceDir:root,candidatePath,finalPath,pythonExecutable:RUNTIME_PYTHON,
  integrityValidatorPath:join(lib,'inspect_presentation_package_integrity.py'),
  layoutValidatorPath:join(lib,'inspect_presentation_layout_geometry.py'),
  layoutArgs:['--expected-slide-size-emu','12192000,6858000','--validate-bullet-geometry',
    ...tableOwners.flatMap(n=>['--require-native-table-slide',String(n)])],
  fontPolicy,verifyArtifactToolImport:true,
  receiptPath:join(staging,'validation.json')
});
console.log({finalPath,receiptPath,chartOwners,tableOwners});
await writeFile(join(staging,'content.json'),JSON.stringify({disclosure,content,labels,checks,chartSourcesByOwner,chartOwners},null,2));

const mapping=content.map(({title,subtitle,sources},i)=>({page:i+1,title,subtitle,sources, annotations:labels.filter(x=>x.page===i+1).map(x=>x.text),
 tables:checks.filter(t=>t.page===i+1).map(t=>t.values),charts:chartSourcesByOwner.filter((_,j)=>chartOwners[j]===i+1)}));
await writeFile(join(staging,'output','manifest.json'),JSON.stringify({notice:disclosure,
 units:'Đồng mô phỏng, phút tính từ đầu ca. Riêng trang 5 dùng nghìn đồng.',
 fingerprints:'SHA-256 chuẩn hóa LF cho tệp văn bản, giữ byte ZIP', ...E, slides:mapping},null,2)+'\n');
