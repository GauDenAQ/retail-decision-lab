/** Build from the repository root. See README.md for the isolated runtime. */
import { FileBlob, Presentation, PresentationFile, SpreadsheetFile } from '@oai/artifact-tool';
import sharp from 'sharp';
import JSZip from 'jszip';
import { readFile, writeFile, mkdir } from 'node:fs/promises';
import { execFileSync } from 'node:child_process';
import { pathToFileURL } from 'node:url';
import { join, resolve } from 'node:path';
import { createRequire } from 'node:module';
import assert from 'node:assert/strict';
const root = process.cwd();
const { SKILL_DIR, TMP_DIR, RUNTIME_PYTHON } = process.env;
const lib = join(SKILL_DIR, 'container_tools');
const helper = name => import(pathToFileURL(join(lib, name)).href);
const { makeSpeakerNotesParagraphs, resolvePresentationFont, applyPresentationChartFont,
        finalizePresentation } = await helper('artifact_tool_utils.mjs');
const { defineLayoutSlot, fillLayoutSlot, addSlideNumber } = await helper('native_layout_slots.mjs');

const proof = JSON.parse(execFileSync(process.env.LAB_PYTHON||'.venv/Scripts/python.exe',
  ['-B','-X','utf8','reports/impact/slides/verify.py','--data'],{encoding:'utf8'}));
const {notice:disclosure,m,measures:metrics,pair,demo,calibration:cal}=proof;
const solver=createRequire(join(root,'docs/impact/index.js'))('./solver.js');
const data=JSON.parse(await readFile('docs/impact/examples/8801.json','utf8'));
const schedules=solver.solveAll(data,data.budget);
const outcomes=JSON.parse(await readFile('docs/impact/examples/8801-outcomes.json','utf8'));
for (const [key,p] of Object.entries(schedules)){
  assert.equal(p.projection,demo[key].projection);
  assert.equal(p.spend,demo[key].cost);
  const scores=solver.score(data,outcomes,p);
  for(const sc of solver.scenes) assert.ok(Math.abs(scores[sc].score/1000-demo[key].score[sc])<1e-6);
}
const money=(n,d=0)=>new Intl.NumberFormat('vi-VN',{minimumFractionDigits:d,maximumFractionDigits:d}).format(n).replace(/^-/, '−');
const signed=(n,d=0)=>(n>0?'+':'')+money(n,d);
const coverArt='docs/mark.svg';
const checks=[],content=[];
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
const coverTitle=slot(coverLayout,'Title','title',0,pos(65,194,851,220),style(45,white,true));
const coverDeck=slot(coverLayout,'Subtitle','subtitle',1,pos(68,435,872,122),style(21,mint));
const bodyMaster=ppt.masters.add('Nội dung');
const bodyLayout=ppt.layouts.add('Kết quả thực nghiệm');
bodyLayout.setParentLayoutId(bodyMaster.id);
const titleSlot=slot(bodyLayout,'Title','title',0,pos(60,31,1160,65),style(32,navy,true));
const subSlot=slot(bodyLayout,'Subtitle','subtitle',1,pos(61,101,1158,53),style(18,muted));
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
      numberFormatCode:slideNo()===9?'0.00':'0',textStyle:text(15,navy,true)}
  });
  applyPresentationChartFont(c,{fontFamily:font});
  chartOwners.push(slideNo());
  chartSourcesByOwner.push({axis,source,rows:categories.length+1,cols:series.length+1,series,categories});
}
function aside(s,y,heading,content,{color=green,x=815,w=398,h=128,pt=17}={}) {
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

const report='research/uplift/confirmation.csv';
const protocol='research/uplift/PROTOCOL.md';
const review='quality/uplift_confirmation/README.md';
const results='quality/uplift_confirmation/results.json';
const ui='docs/impact/index.html';
const sample='docs/impact/examples/8801.json';
const source='Nguồn từ Retail Decision Lab, nghiên cứu giữ chân P10 và kiểm tra độc lập trên 100 danh mục xác nhận';
const design='Nguồn từ Retail Decision Lab, giao thức giữ chân P10 với hai hình thức hỗ trợ';
const lab='Nguồn từ Retail Decision Lab, bài thực hành giữ chân P10, danh mục phát triển 8801';
const methods=['none','risk','ratio','T','R'];
const names={none:'Không hỗ trợ',risk:'Ưu tiên nguy cơ',ratio:'Lãi trên phí',T:'T · ba hồi quy',R:'R · phần dư'};
const f=m.future, primary=metrics.score_k;
const fmt=x=>money(x,2);
const span=z=>'['+signed(z.low,2)+' đến '+signed(z.high,2)+']';
const titleText='Chi phí giữ chân\nkhách hàng';
{
  const s=ppt.slides.add({layoutId:coverLayout.id});
  s.background.fill=palette.brand;
  const subtitle='Ai có khả năng duy trì hoạt động nhờ hỗ trợ,\nvà lợi ích có đủ bù phí trong 90 ngày?';
  fillLayoutSlot(s,coverTitle,titleText);
  fillLayoutSlot(s,coverDeck,subtitle);
  label(s,'Product','Retail Decision Lab     /     P10',pos(69,87,800,50),20,mint,true);
  s.images.add({blob:logo,contentType:'image/png',alt:'Biểu trưng Retail Decision Lab',position:pos(917,202,291,291),fit:'contain'});
  label(s,'Disclosure',disclosure,pos(68,657,1136,30),11,mint,false,{italic:true});
  notes(s,[
    'Hội đồng cần quyết định có nên thay cách chọn người được hỗ trợ trong vòng nghiên cứu tiếp theo. Chúng ta có hai kênh với chi phí chênh nhau ba lần.',
    'Tôi sẽ so sánh hai cách học tác động trên cùng ngân sách, diễn tập một danh mục và chỉ ra phần nào chỉ biết được trong mô phỏng.',
    'Toàn bộ dữ liệu, phản ứng và chi phí là giả định. Các kết quả này không đo hiệu quả tại một ngân hàng.'],
    [protocol+', câu hỏi chính và kỳ 90 ngày.','Bài thực hành trong '+ui+'. Biểu trưng dự án trong '+coverArt+'.']);
  Object.assign(content.at(-1),{title:titleText,subtitle});
}
// 2
{
  const s=page('Đề xuất giữ T làm đối chứng cho vòng tiếp theo',
    'Trên 100 danh mục xác nhận, mô hình phần dư R có giá trị sau phí thấp hơn mô hình T dùng ba hồi quy',source,[
      'T dự báo riêng từng lựa chọn. R học trực tiếp phần chênh lệch. Cả hai dùng cùng bộ phân bổ. Hiệu đã chọn trước là R trừ T trong kịch bản cơ sở.',
      'Mỗi danh mục là một quan sát ghép cặp. Tính hiệu trước khi làm tròn. Khoảng t hai phía 95% cho trung bình nằm hoàn toàn dưới 0 theo xác suất ẩn.',
      'Dữ liệu quan sát chỉ cung cấp một nhãn mỗi người. Với thông tin đó, hai khoảng ước lượng từ nhật ký đều chứa 0. Đề xuất chỉ áp dụng cho bước nghiên cứu tiếp.'],
      [protocol+', đối chiếu chính R trừ T.',report+', future, score_k. '+results+', primary và regimes.future.pilot_estimates.']);
  hero(s,61,197,364,signed(primary.mean,2),'nghìn đồng mỗi kỳ','Chênh lệch R − T trên cả danh mục trong 90 ngày, tính từ xác suất ẩn.',brown);
  hero(s,462,197,337,primary.losses+' / 100','danh mục R thua T','R thắng ở '+primary.wins+' danh mục còn lại. Không có trường hợp hòa.',navy);
  hero(s,856,197,350,'95%','khoảng tin cậy','Từ '+fmt(primary.low)+' đến '+fmt(primary.high)+' nghìn đồng cho chênh lệch trung bình trong mô phỏng.',green);
  closing(s,'Khi chỉ dùng nhật ký phân công ngẫu nhiên, chưa phân biệt được T và R ở mức tin cậy này.',561);
}
// 3
{
  const s=page('Một cuộc hẹn tốn bằng ba lượt hướng dẫn số',
    'Quỹ 3.072.000 đồng cho một danh mục. Mỗi người nhận tối đa một hình thức hỗ trợ',design,[
      'Một người đạt mục tiêu nếu còn hoạt động ở cả ngày 60 và ngày 90. Với mỗi lựa chọn, so xác suất đạt mục tiêu với khi chính người đó không được hỗ trợ.',
      'Giá trị tăng thêm bằng lãi đóng góp nhân chênh lệch xác suất, sau đó trừ phí đúng một lần, kể cả khi hỗ trợ không thành công.',
      'Đơn vị tính trong nghiên cứu là nghìn đồng. Lãi đóng góp bằng 70 cộng 0,9% chi tiêu tháng, phần cộng tối đa 200. Đây là giả định của bộ sinh.',
      'Quỹ mô phỏng bằng 0,75 nghìn đồng nhân 4.096 hồ sơ trước lọc. Có thể để dư. Hai mức tối đa không cộng với nhau.'],
      [protocol+', Lịch và dữ liệu được phép, So sánh.','docs/impact/solver.js, fees, validateBudget và exact.']);
  table(s,[['Lựa chọn','Thời điểm','Phí mỗi người','Tối đa nếu dùng riêng'],
      ['Không hỗ trợ','Cả kỳ','0 đồng','Toàn danh mục'],
      ['Hướng dẫn số','Ngày 1','4.000 đồng',money(data.budget/solver.fees[1])+' người'],
      ['Hẹn hỗ trợ','Ngày 7','12.000 đồng',money(data.budget/solver.fees[2])+' người']],
      [315,230,245,366],{top:173,row:66,header:54,numeric:[2,3],highlight:[2],boldFirst:true});
  label(s,'Equation','Giá trị tăng thêm = Lãi đóng góp × Mức tăng xác suất − Phí',pos(61,462,1155,56),23,green,true);
  closing(s,'Xác suất cần đo là khả năng còn hoạt động ở cả ngày 60 và ngày 90. Phí phát sinh dù kết quả ra sao.',542);
}
// 4
{
  const s=page('Nguy cơ rời đi cao có đủ để ưu tiên hỗ trợ?',
    'Hai hồ sơ trong danh mục 8801 cho thấy nguy cơ ban đầu và tác động dự báo có thể đi ngược nhau',lab,[
      'Tôi lấy hai trường hợp cực trị theo dự báo T trước khi xem kết quả. Hồ sơ A có nguy cơ cao nhất. Hồ sơ B có giá trị dự báo sau phí hướng dẫn số cao nhất.',
      'Nguy cơ bằng một trừ xác suất duy trì hoạt động nếu không hỗ trợ. Tác động của hướng dẫn số là xác suất khi được hướng dẫn trừ xác suất khi không hỗ trợ.',
      'Dòng B có lãi đóng góp 270.000 đồng. Lấy mức tăng xác suất chưa làm tròn nhân 270.000 rồi trừ 4.000 được 47.430 đồng khi làm tròn đến đồng.',
      'Đây là hai ví dụ mô tả dự báo, không phải bằng chứng về tác động cá nhân hay tỷ lệ trong toàn bộ dân số.'],
      [sample+', chọn min T[0] và max t[0].','docs/impact/app.js, risk, và docs/impact/solver.js, checkInput, exact.']);
  table(s,[['Theo dự báo T','Hồ sơ A','Hồ sơ B'],
    ['Nguy cơ nếu không hỗ trợ',...pair.map(p=>fmt(p.risk)+'%')],
    ['Tác động của hướng dẫn số',...pair.map(p=>signed(p.lift,2)+' điểm %')],
    ['Giá trị sau phí hướng dẫn số',...pair.map(p=>signed(p.net)+' đồng')],
    ['Quyết định của T','Không hỗ trợ','Hướng dẫn số']],
    [510,323,323],{top:181,header:55,row:65,numeric:[1,2],highlight:[3]});
  closing(s,'Hồ sơ A có nguy cơ cao hơn. Với hồ sơ B, mô hình dự báo hướng dẫn số sẽ đem lại mức tăng đủ bù phí.',541);
}
// 5
{
  const s=page('Ba kỳ tách riêng việc học, chọn mô hình và chấm',
    'Mỗi kỳ dùng một nhóm người khác nhau. Kết quả chỉ có sau 90–95 ngày',design,[
      'Trước khi đưa vào học, chỉ giữ người đồng ý, có ít hơn hai lần tiếp cận gần nhất, mức hoạt động không quá 0,65 và giảm ít nhất 0,08.',
      'Nhật ký ghi nhánh phân công ngẫu nhiên và một kết quả mỗi người. Khoảng cách 120 ngày giúp nhãn của kỳ trước đủ hạn. Mức phạt được chọn trên kỳ giữa bằng cách ước lượng giá trị từ nhật ký.',
      'Tại ngày 0, không học lại. Không đưa kết quả, phân công tương lai hay kịch bản chấm vào bộ chọn danh sách.',
      'Ba kỳ lặp lại cho từng danh mục. Mẫu phát triển có 32 danh mục. Sau khi khóa cách làm mới đánh giá 100 danh mục khác.'],
      [protocol+', Lịch và dữ liệu được phép, Đo lường và khóa.',results+', overlap.test_log, cohort.']);
  table(s,[['Ngày chốt','Hồ sơ trước lọc','Việc được phép làm'],
    ['−240','32.768','Học từ các nhánh đã phân công ngẫu nhiên'],
    ['−120','8.192','Chọn mức phạt cho mỗi mô hình'],
    ['0','4.096','Chốt danh sách trước khi xem kết quả']],
    [229,260,667],{top:176,header:56,row:74,numeric:[1],highlight:[3]});
  closing(s,'Sau lọc, trung bình '+fmt(f.T.n)+' hồ sơ đủ điều kiện trên mỗi danh mục xác nhận. Mỗi người chỉ có một nhãn quan sát.',511);
}
// 6
{
  const s=page('T và R khác nhau ở cách dự báo tác động',
    'Cả hai cùng tối đa hóa giá trị dự báo sau phí dưới một hạn mức chung',design,[
      'T học ba hồi quy logistic có phạt. Lấy dự báo từng kênh trừ dự báo không hỗ trợ. R dùng xác suất phân công có sẵn và dự báo phụ từ năm phần dữ liệu tách chéo để hồi quy đồng thời hai hiệu.',
      'R cộng hiệu vào dự báo không hỗ trợ và chặn xác suất trong đoạn từ 0 đến 1. Cả hai mô hình chọn mức phạt ở kỳ trước. So sánh giữ nguyên thuật toán phân bổ.',
      'Bộ giải làm tròn giá trị từng lựa chọn đến đồng, dùng quỹ theo đơn vị 4.000 đồng. Ở mỗi hồ sơ, giữ phương án cũ hoặc lấy phương án trước đó với quỹ giảm một hay ba đơn vị rồi cộng giá trị mới.',
      'Điểm tối ưu chỉ áp dụng cho dự báo đã làm tròn. Sai số mô hình vẫn có thể đảo thứ tự sau khi chấm.'],
      ['research/uplift/learn.py, ước lượng T và R. '+protocol+', lựa chọn mức phạt.','research/uplift/allocate.py và docs/impact/solver.js, phân bổ chính xác.']);
  paragraph(s,61,185,539,'T học ba xác suất riêng','Dự báo khả năng duy trì hoạt động khi không hỗ trợ, khi hướng dẫn số và khi hẹn hỗ trợ. Trừ xác suất đầu khỏi hai xác suất sau.',175);
  paragraph(s,664,185,535,'R học hai chênh lệch','Dùng phần dư của kết quả và phân công để ước lượng trực tiếp tác động của từng kênh so với không hỗ trợ.',175);
  label(s,'Optimization heading','Bộ phân bổ so ba lựa chọn cho từng người',pos(61,432,1150,55),24,green,true);
  closing(s,'Quy hoạch động xét quỹ còn lại sau mỗi lựa chọn. Một cuộc hẹn phải đem lại đủ giá trị để bù cho các lượt hướng dẫn số bị thay thế.',509);
}

// 7
{
  const s=page('Bạn sẽ chốt danh sách nào cho ca 8801?',
    'Bài thực hành có '+money(proof.n)+' hồ sơ đủ điều kiện và quỹ '+money(data.budget)+' đồng. Bảng chỉ dùng dự báo',lab,[
      'Mở mục Thử nghiệm giữ chân, chọn danh mục 8801 rồi bấm Về quỹ gốc. Mời hội đồng chọn một chính sách và ghi lý do. Chưa bấm Chốt và xem kết quả.',
      'T và R tự dự báo cho danh sách của mình. Cách xếp theo nguy cơ và lãi trên phí dùng dự báo T. Các con số của hai mô hình khác nhau chưa phải căn cứ để tuyên bố bên nào thắng.',
      'Ở T, nhân số lượt hướng dẫn với 4.000 và số cuộc hẹn với 12.000 để kiểm quỹ. Giá trị dự báo trong bài thực hành là tổng sau khi làm tròn từng dòng đến đồng.',
      'Để kiểm lập luận, hỏi liệu có nên chọn chính sách tiếp cận nhiều người nhất hay để quỹ chưa sử dụng. Chỉ mở trang kế sau khi có câu trả lời.'],
      [ui+', phần Chọn chính sách. '+sample+', ngân sách và dự báo.','docs/impact/solver.js, solveAll. research/uplift/development.jsonl, danh mục 8801, actions.']);
  table(s,[['Chính sách','Hướng dẫn số','Hẹn hỗ trợ','Chi phí (đồng)','Dự báo ròng (đồng)'],
    ...methods.map(k=>[names[k],...[demo[k].online,demo[k].assisted,demo[k].cost,demo[k].projection].map(x=>money(x))])],
    [255,191,163,238,309],{top:163,header:54,row:60,numeric:[1,2,3,4],highlight:[4]});
  closing(s,'Ghi lại quyết định trước khi bấm “Chốt và xem kết quả”. Bạn dựa vào dự báo nào và chấp nhận rủi ro gì?',546);
}
// 8
{
  const s=page('Ca 8801 cho kết quả khác khi hỗ trợ yếu đi',
    'Giá trị kỳ vọng sau phí theo xác suất ẩn, tính bằng nghìn đồng cho cả danh mục trong 90 ngày',lab,[
      'Bây giờ bấm Chốt và xem kết quả. Chuyển lần lượt giữa Cơ sở, Hiệu quả giảm và Không tác động. Giữ nguyên danh sách và quỹ khi đổi giả định.',
      'Ở cơ sở, T cao hơn R '+fmt(demo.T.score.future-demo.R.score.future)+' nghìn đồng. Nếu tác động giảm, cả hai thấp hơn không hỗ trợ. Không có tác động thì khoản âm đúng bằng phí.',
      'Các giá trị này dùng xác suất ẩn của từng hành động. Một lượt phát sinh nhãn nhị phân có thể cho số khác, còn trong nhật ký chỉ nhìn thấy một nhánh.',
      'Danh mục phát triển 8801 giúp diễn tập. Không cộng nó vào 100 danh mục xác nhận.'],
      ['docs/impact/examples/8801-outcomes.json, ba trường future, shock, null.','docs/impact/solver.js, score. research/uplift/development.jsonl, kiểm điểm ca 8801.']);
  table(s,[['Chính sách','Cơ sở','Hiệu quả giảm','Không tác động'],
    ...methods.map(k=>[names[k],...solver.scenes.map(z=>fmt(demo[k].score[z]))])],
    [351,236,269,300],{top:164,header:53,row:59,numeric:[1,2,3],highlight:[4]});
  closing(s,'Ở cơ sở, T đem lại giá trị cao nhất. Khi hiệu quả giảm, không hỗ trợ đem lại giá trị cao nhất.',545);
}
// 9
{
  const s=page('Ưu tiên nguy cơ cao chưa đủ bù phí',
    'Trung bình trên 100 danh mục xác nhận ở kịch bản cơ sở, so với không hỗ trợ',source,[
      'Biểu đồ tính số người duy trì hoạt động tăng thêm theo kỳ vọng. Ba mức sau khi làm tròn đến hai chữ số thập phân lần lượt là '+[f.risk,f.T,f.R].map(z=>fmt(z.expected_durable)).join(', ')+'.',
      'Xếp theo nguy cơ chỉ dùng hướng dẫn số. Mức đóng góp tăng trước phí là '+fmt(f.risk.score_k+f.risk.cost_k)+' nghìn đồng, thấp hơn mức chi 3.072 nghìn. Lượng người tăng thêm dương vẫn có thể đi kèm giá trị ròng âm.',
      'Nguy cơ là khả năng không duy trì hoạt động nếu không có hỗ trợ. Chính sách theo tác động quan tâm phần xác suất có thể thay đổi và giá trị của phần đó.',
      'Các số người là tổng chênh lệch xác suất trong mô phỏng. Không thể từ đó chỉ đích danh ai được giữ lại.'],
      [report+', future, expected_durable, cost_k và score_k.',results+', regimes.future.methods.']);
  label(s,'Axis summary','Số người duy trì hoạt động tăng thêm mỗi kỳ',pos(61,177,724,50),18,navy,true);
  bars(s,['Nguy cơ cao','T','R'],[{name:'Người tăng thêm (kỳ vọng)',values:['risk','T','R'].map(k=>Number(f[k].expected_durable.toFixed(2))),fill:green}],
    120,30,report+', future, trung bình expected_durable theo phương pháp, hai chữ số thập phân.',pos(51,235,669,345),'Chính sách');
  paragraph(s,773,173,437,'Theo nguy cơ cao','Giá trị tăng trước phí là '+fmt(f.risk.score_k+f.risk.cost_k)+' nghìn đồng. Chi phí là '+money(f.risk.cost_k)+' nghìn đồng.',135);
  label(s,'Loss',fmt(f.risk.score_k),pos(772,387,428,92),40,brown,true);
  label(s,'Loss definition','nghìn đồng sau phí trên mỗi danh mục 90 ngày',pos(777,483,422,111),18,ink);
}
// 10
{
  const s=page('R thua T ở '+primary.losses+' trong 100 danh mục xác nhận',
    'Mỗi danh mục đóng góp một hiệu R − T trong 90 ngày. Giá trị âm cho biết R thấp hơn T',source,[
      'Đây là tiêu chí xác nhận duy nhất. Phân nhóm theo hiệu R trừ T trước khi làm tròn, lấy đầu trái và loại đầu phải. Ba cột bên trái cộng thành 70, hai cột còn lại cộng thành 30.',
      'T đạt '+fmt(f.T.score_k)+' và R đạt '+fmt(f.R.score_k)+' nghìn đồng. Lấy hiệu trên từng cặp chưa làm tròn rồi mới tính trung bình cho '+fmt(primary.mean)+' nghìn đồng. Trừ hai số hiển thị có thể lệch 0,01.',
      'Hai phương pháp đều tối ưu theo dự báo của riêng mình. Mẫu này không chứng minh hồi quy phần dư luôn kém trên mọi bài toán.',
      'Nếu giữ mô hình T, cách xếp tham lam theo lãi trên phí đạt '+fmt(f.ratio.score_k)+' nghìn đồng. Phân bổ chính xác hơn '+fmt(f.T.score_k-f.ratio.score_k)+' nghìn theo kỳ vọng ẩn trên mẫu này.'],
      [report+', future, ghép theo danh mục, cột score_k.',results+', primary. '+review+', kết quả chính.']);
  label(s,'Axis summary','Số danh mục theo mức chênh lệch (nghìn đồng)',pos(61,182,751,44),17.5,navy,true);
  bars(s,['Dưới −200','−200 tới −100','−100 tới 0','0 tới 100','Từ 100'],[{name:'Số danh mục',values:proof.hist,fill:palette.chartAmber}],
    50,10,report+', future, R − T theo score_k. Nhận đầu trái, không nhận đầu phải.',pos(47,233,773,350),'Hiệu R − T (nghìn đồng)');
  paragraph(s,858,175,346,'Giá trị sau phí','T đạt '+fmt(f.T.score_k)+' và R đạt '+fmt(f.R.score_k)+' nghìn đồng mỗi danh mục.',139);
  paragraph(s,858,399,350,'Chênh lệch trung bình',signed(primary.mean,2)+' nghìn đồng, tương đương mức giảm '+fmt(-100*primary.mean/f.T.score_k)+'% so với T.',147);
}
// 11
{
  const s=page('Hai danh sách khác nhau ở '+fmt(100*proof.changed/proof.total)+'% hồ sơ',
    'Mỗi ô đếm số người nhận một cặp quyết định. Hàng là lựa chọn của T, cột là lựa chọn của R',source,[
      'Cộng các ô ngoài đường chéo được '+money(proof.changed)+' hồ sơ. Mẫu số gồm '+money(proof.total)+' hồ sơ đủ điều kiện trên 100 danh mục. Đây là tỷ lệ gộp trên hồ sơ.',
      'Khi hai chính sách chọn cùng hành động thì cả giá trị, chi phí và nhiễu đo của dòng đó triệt tiêu trong phép trừ cặp. Đọc ô T không hỗ trợ, R hướng dẫn số để thấy một nguồn tạo chênh lệch.',
      'Số người đổi hành động không tự xác định dấu của hiệu. Cần biết tác động và lãi đóng góp từng người, kể cả mức phí giữa hai kênh.'],
      ['research/uplift/confirmation.jsonl, actions.T và actions.R theo đúng thứ tự hồ sơ.',results+', policy_counts_T_rows_R_columns.']);
  const labels=['Không hỗ trợ','Hướng dẫn số','Hẹn hỗ trợ'];
  const mat=proof.matrix, sum=a=>a.reduce((s,v)=>s+v,0);
  table(s,[['T theo hàng, R theo cột',...labels,'Tổng T'],
    ...mat.map((r,i)=>[labels[i],...r.map(v=>money(v)),money(sum(r))]),
    ['Tổng R',...mat[0].map((_,i)=>money(sum(mat.map(r=>r[i])))),money(proof.total)]],
    [306,222,216,200,212],{top:182,header:57,row:64,numeric:[1,2,3,4],highlight:[4]});
  closing(s,'Có '+money(proof.changed)+' hồ sơ ngoài đường chéo. Với '+money(proof.total-proof.changed)+' hồ sơ còn lại, hai chính sách chọn giống nhau nên hiệu bằng 0.',533);
}

// 12
{
  const s=page('Nhật ký chưa cho biết T hay R tốt hơn',
    'Hiệu R − T trong 90 ngày, nghìn đồng mỗi danh mục. Hai khoảng ước lượng từ nhật ký đều chứa 0',source,[
      'Một người chỉ có nhãn ở nhánh được phân công. Nhật ký thử nghiệm có phí riêng, không được cộng lại vào chi phí áp dụng chính sách. IPW dùng nghịch đảo xác suất được phân công vào nhánh cần đánh giá để đặt trọng số cho kết quả quan sát.',
      'AIPW bắt đầu bằng dự báo của mô hình phụ rồi dùng cùng trọng số để hiệu chỉnh sai số trên nhánh được quan sát. Mô hình phụ cố định từ kỳ học. Chi phí đã biết nên trừ trực tiếp.',
      'Cách giải thích này cần phân công ngẫu nhiên đúng thiết kế và xác suất dương. Xác suất nhỏ nhất là 0,15. Không được suy ra hai chính sách tương đương chỉ vì khoảng chứa 0.',
      'Dòng đầu là chỉ tiêu chính. Hai dòng dưới dùng cùng 100 danh mục, nhưng mỗi người chỉ có một nhãn. Các khoảng này dùng để chẩn đoán độ bất định.'],
      ['research/uplift/off_policy.py và '+review+', Điều gì có thể suy ra nếu chỉ có nhật ký?',report+', future, cột score_k, ipw_k, aipw_k.']);
  table(s,[['Cách tính','R − T','Khoảng t 95%','Thông tin sử dụng'],
    ...[['Xác suất ẩn','score_k','Biết xác suất ở cả ba nhánh'],
        ['IPW','ipw_k','Một nhãn và xác suất phân công'],
        ['AIPW','aipw_k','Như IPW, thêm dự báo phụ']].map(([key,id,desc])=>[key,signed(metrics[id].mean,2),span(metrics[id]),desc])],
    [227,149,343,437],{top:188,header:60,row:77,numeric:[1,2],highlight:[1],boldFirst:true});
  closing(s,'Quỹ đo lường riêng chi trung bình '+fmt(proof.log_fee)+' nghìn đồng mỗi danh mục. Khoản này không trừ vào quỹ hỗ trợ.',528);
}
// 13
{
  const fall=100*(1-metrics.aipw_k.rmse/metrics.ipw_k.rmse);
  const s=page('AIPW giảm sai số nhưng vẫn có thể sai hướng',
    'Đối chiếu hiệu R − T ước lượng từ nhật ký với hiệu theo xác suất ẩn trên 100 danh mục cơ sở',source,[
      'Với mỗi danh mục, lấy hiệu ước lượng trừ hiệu ẩn. Bình phương, lấy trung bình trên 100 danh mục rồi lấy căn bậc hai. Biểu đồ làm tròn đến nghìn đồng.',
      'IPW có sai số căn quân phương '+fmt(metrics.ipw_k.rmse)+' nghìn đồng. AIPW còn '+fmt(metrics.aipw_k.rmse)+' nghìn đồng. Một trung bình IPW tình cờ gần kết quả ẩn hơn không chứng minh IPW ít nhiễu hơn.',
      'Hai ước lượng trái dấu với hiệu ẩn trên gần nửa mẫu. Tỷ lệ này đo sai hướng của chênh lệch danh mục, không phải tỷ lệ người bị hại.',
      'Ba dự báo phụ có thể không chính xác. Không có bảo đảm phương pháp hiệu chỉnh luôn giảm phương sai trên bộ dữ liệu khác.'],
      [results+', regimes.future.pilot_estimates, error.rmse và opposite_sign.',review+', bài tập sáu trạng thái quan sát.']);
  label(s,'Axis summary','Sai số căn quân phương (nghìn đồng)',pos(61,178,693,48),18,navy,true);
  bars(s,['IPW','AIPW'],[{name:'Sai số (nghìn đồng, làm tròn)',values:[metrics.ipw_k,metrics.aipw_k].map(x=>Math.round(x.rmse)),fill:green}],
    2500,500,report+', future, căn trung bình bình phương sai số của hiệu R − T, làm tròn đến nghìn đồng.',pos(49,232,636,354),'Cách ước lượng');
  label(s,'Reduction',fmt(fall)+'%',pos(752,178,439,99),45,green,true);
  label(s,'Meaning','mức giảm sai số khi dùng AIPW thay cho IPW trong mẫu này',pos(755,281,452,113),18,navy,true);
  paragraph(s,755,407,456,'Số danh mục trái dấu','IPW trái dấu ở '+metrics.ipw_k.opposite_sign+' danh mục. AIPW vẫn trái dấu ở '+metrics.aipw_k.opposite_sign+' danh mục.',117);
}
// 14
{
  const s=page('Khi hiệu quả giảm, T và R đều lỗ cả 100 lần',
    'Giữ nguyên quyết định và thay giả định về tác động. Đơn vị là nghìn đồng mỗi danh mục trong 90 ngày',source,[
      'Kịch bản hiệu quả giảm trừ 0,8 trên thang log-odds của hai hình thức hỗ trợ. Xác suất khi không hỗ trợ được giữ nguyên. Đây không phải mức giảm 80%.',
      'Khi không có tác động, cả hai phương án chi hết 3.072 nghìn và mất đúng số tiền này so với không hỗ trợ. Hiệu R trừ T bằng 0 dù cả hai cùng lỗ.',
      'Cùng quyết định và cùng hồ sơ cho ba kịch bản. Chỉ cột cơ sở đã được chọn làm phép xác nhận chính. Không gộp ba cột thành ba lần xác nhận.',
      'Nếu bối cảnh thay đổi, cần xem cả phương án dừng thay vì chỉ đổi mô hình xếp hạng.'],
      [protocol+', ba môi trường chấm sau khi khóa quyết định.',report+', score_k theo environment, kiểm dấu từng danh mục.']);
  table(s,[['Chính sách','Cơ sở','Hiệu quả giảm','Không tác động'],
    ...methods.map(k=>[names[k],...solver.scenes.map(z=>fmt(m[z][k].score_k))])],
    [350,238,270,298],{top:158,header:54,row:59,numeric:[1,2,3],highlight:[1]});
  closing(s,'Nếu hỗ trợ không làm thay đổi hành vi, mỗi chính sách có liên hệ mất đúng số tiền đã chi.',545);
}
// 15
{
  const s=page('Kết luận R thấp hơn T đã được kiểm tra ra sao?',
    'Đối chiếu bằng mã độc lập và chạy lại chương trình gốc trên Windows là hai phép kiểm riêng',
    'Nguồn từ Retail Decision Lab, kiểm tra độc lập P10 và biên bản phát lại trên Windows',[
      'Chương trình đối chiếu kiểm điều kiện nghiệm hồi quy và khôi phục danh sách bằng quy hoạch động viết theo cách khác. Bộ sinh dân số vẫn dùng chung.',
      'Biên bản phát lại ghi nhận trên Windows hai phiên bản Python khớp tệp từng danh mục và bảng điểm sau khi thống nhất dấu xuống dòng. Việc khớp này không thay cho đối chiếu bằng mã khác.',
      'Bản 3.13.17 có đúng hai số phụ khác ở phần kiểm sai số đo AIPW. Sai khác tuyệt đối dưới 10 mũ âm 12. Hai phiên bản không khác kết luận theo giao thức.',
      'Biên bản chỉ chứng minh phạm vi Windows đã nêu. Dấu tệp cho phép kiểm phiên bản. Nó không chứng minh độ đúng của giả định hành vi.'],
      [review+', Số liệu có nhất quán không? và quality/uplift_confirmation/SCOPE.md.','quality/impact/REPLAY.md, bảng Windows và chính sách hai trường.']);
  table(s,[['Phép kiểm','Phạm vi','Kết quả đã ghi nhận'],
    ['Mã độc lập','200 danh sách T và R','Khớp hành động và điểm tối ưu'],
    ['Chấm lại','100 danh mục, 1.500 dòng','Khớp thống kê của hiệu chính'],
    ['Windows, Python 3.10.7','Ba tệp kết quả','Khớp từng byte sau chuẩn hóa'],
    ['Windows, Python 3.13.17','Ba tệp kết quả','Lệch hai số phụ dưới 10⁻¹²']],
    [315,344,497],{top:172,header:57,row:70,bodyPt:16,highlight:[1]});
  closing(s,'Chỉ hai chỉ số về nhiễu AIPW thay đổi. Các quyết định và điểm số từng danh mục đều giữ nguyên.',539);
}
// 16
{
  const s=page('Hội đồng nên yêu cầu bằng chứng nào tiếp theo?',
    'Đề xuất dùng T làm đối chứng và giữ phương án không hỗ trợ trong lần thử tiếp theo',
    'Nguồn từ Retail Decision Lab, giao thức giữ chân P10, bài thực hành và phân tích giới hạn của kiểm tra độc lập',[
      'Trong phạm vi mô phỏng, chưa có cơ sở chọn R thay T. Không đề xuất triển khai thực tế từ kết quả này. Các hệ số, chi phí và quy mô đều là giả định.',
      'Trước một nghiên cứu mới, chốt trước ngưỡng hiệu quả có ý nghĩa, chi phí từng hình thức, quy tắc đủ điều kiện và quy mô đủ để nhận ra một chênh lệch nhỏ. Cần giữ nhánh không hỗ trợ và theo dõi đủ hạn.',
      'Không thể tách riêng tác động ngày 1 và ngày 7 khỏi khác biệt kênh và chi phí trong thiết kế hiện tại. Một nhãn mỗi người cũng chưa đủ để kết luận chắc chắn ai bị hại.',
      'Bài thực hành cho kỹ sư là đổi quỹ ở 8801, dự báo ai đổi kênh, rồi chốt trước khi so ba giả định. Đề nghị giải thích cả trường hợp hai chính sách cùng lỗ.'],
      [protocol+', Đo lường và khóa. '+review+', diễn giải về tác động cá nhân.',ui+' và docs/impact/app.js, thay ngân sách và chốt lựa chọn.']);
  paragraph(s,61,182,530,'Trước khi thử lại','Chốt mức lợi ích tối thiểu đáng theo đuổi, xác minh chi phí hai kênh và tính số danh mục cần thiết để đo được mức đó.',175);
  paragraph(s,656,182,547,'Khi theo dõi','Giữ nhóm không hỗ trợ, ghi xác suất phân công, đợi đủ hạn và kiểm xem tác động có giảm theo thời gian hay không.',175);
  label(s,'Closing question','Nếu cả hai danh sách đều lỗ sau phí,\nđiều gì có thể biện minh cho việc tiếp tục?',pos(60,420,1160,152),28,green,true);
}

// Stage and validate a fresh package. Never replace an existing published deck.
const revision=process.argv[2];
assert.match(revision || '', /^[a-z0-9_-]{1,24}$/);
const staging=resolve(TMP_DIR,revision);
await mkdir(staging);
const candidatePath=join(staging,'candidate.pptx');
await mkdir(join(staging,'output'),{recursive:true});
const finalPath=join(staging,'output','Impact_Brief.pptx');
assert.equal(slideNo(),16);
assert.deepEqual(chartOwners,[9,10,13]);
assert.deepEqual(tableOwners,[3,4,5,7,8,11,12,14,15]);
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
  sheet.getRange('A'+(rows+2)).values=[['Source. '+source+'\n'+disclosure]];
  const file=join(staging,'chart-'+(i+1)+'.xlsx');
  await (await SpreadsheetFile.exportXlsx(book)).save(file);
  pack.file(entry.name,await readFile(file));
}
await writeFile(candidatePath,await pack.generateAsync({type:'nodebuffer',compression:'DEFLATE'}));
const {receiptPath}=await finalizePresentation({
  maxTotalSlideCount:16,nativeChartContracts:['10:1:count-distribution'],requiredNativeTableOwnerSlides:tableOwners,
  requiredNativeChartOwnerSlides:chartOwners,
  workspaceDir:TMP_DIR,candidatePath,finalPath,pythonExecutable:RUNTIME_PYTHON,
  integrityValidatorPath:join(lib,'inspect_presentation_package_integrity.py'),
  layoutValidatorPath:join(lib,'inspect_presentation_layout_geometry.py'),
  layoutArgs:['--expected-slide-size-emu','12192000,6858000','--validate-bullet-geometry',
    ...tableOwners.flatMap(n=>['--require-native-table-slide',String(n)])],
  fontPolicy,verifyArtifactToolImport:true,
  receiptPath:join(staging,'validation.json')
});
console.log({finalPath,receiptPath,chartOwners,tableOwners});
await writeFile(join(staging,'content.json'),JSON.stringify({disclosure,content,checks,chartSourcesByOwner,chartOwners},null,2));
const reopened=await PresentationFile.importPptx(await FileBlob.load(finalPath));
for (const [index,slide] of reopened.slides.items.entries()){
 const png=await reopened.export({slide,format:'png',scale:1});
 await writeFile(join(staging,'slide-'+String(index+1).padStart(2,'0')+'.png'),new Uint8Array(await png.arrayBuffer()));
}
