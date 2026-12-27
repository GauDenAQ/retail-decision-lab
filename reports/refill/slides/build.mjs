/** Build from the repository root. See README.md for the isolated runtime. */
import { createRequire } from 'node:module';
const use=createRequire(join(process.env.RUNTIME_NODE_MODULES,'..','bootstrap.cjs'));
const { FileBlob, Presentation, PresentationFile, SpreadsheetFile }=await import(pathToFileURL(use.resolve('@oai/artifact-tool')).href);
const sharp=use('sharp'),JSZip=use('jszip');
import { readFile, writeFile, mkdir } from 'node:fs/promises';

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
assert.match(revision||'',/^[a-z0-9_-]{1,24}$/);
const staging=resolve(TMP_DIR,revision);
const {case:case1,panel,possible,disclosure}=JSON.parse(await readFile(join(staging,'recomputed.json'),'utf8'));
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
const coverTitle=slot(coverLayout,'Title','title',0,pos(65,202,851,198),style(48,white,true));
const coverDeck=slot(coverLayout,'Subtitle','subtitle',1,pos(68,435,872,122),style(21,mint));
const bodyMaster=ppt.masters.add('Nội dung');
const bodyLayout=ppt.layouts.add('Lịch tiếp quỹ ATM');
bodyLayout.setParentLayoutId(bodyMaster.id);
const titleSlot=slot(bodyLayout,'Title','title',0,pos(60,31,1160,65),style(31,navy,true));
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
function bars(s,categories,series,max,step,source,position=pos(56,190,702,384),axis="Hướng cầu") {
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

function line(s,y,title,description,{x=61,bodyX=329}={}){
 label(s,'Panel heading',title,pos(x,y,bodyX-x-18,60),19,green,true);
 label(s,'Explanation',description,pos(bodyX,y,1214-bodyX,89),17.5,ink);
}
function point(s,txt,y=538,color=green,pt=21) {
 label(s,'Finding',txt,pos(61,y,1159,86),pt,color,true);
}

const A='research/contingent_refill/', Q='quality/contingent_review/';
const E='research/early_service/', F='quality/early_review/';
const M='p180-w75-c1-s1',B='p180-w75-c0-s0',C='p180-w75-c1-s0',S='p180-w75-c0-s1',J='joint-180-150';
const sc=['base','reversal','shift'], names=['Gốc','Bật tăng','Thấp kéo dài'];
const results='Nguồn từ nghiên cứu lịch tiếp quỹ P13 và biên bản kiểm chéo nội bộ, 32 kỳ phát triển.';
const example='Nguồn từ sổ kiểm chéo P13, kỳ 1, kịch bản bật tăng, lịch chính.';
const unit='nghìn đồng cho toàn mạng trong 14 ngày';
const scores=(k,t)=>panel[t].scores[k], counts=k=>sc.map(t=>scores(k,t).n);
const n=x=>money(x,2),sg=x=>signed(x,2),pct=x=>money(100*x,3)+'%';
const field=(name,values,fill)=>({name,values,fill});
const noteCase=Q+'case.py, explain(), position 1, reversal, '+M+'.';
const srcPair=A+'summary.json, all32.scenes, so '+M+' với '+B+'.';
const costKey='Chi phí chính gồm phí chuyến, giữ tiền, thiếu tiền và sửa lịch. Không tính phạt hụt sàn tồn cuối kỳ trong cột chính.';
const dimensions=pos(48,175,731,401);
{
 const s=ppt.slides.add({layoutId:coverLayout.id});
 s.background.fill=palette.brand;
 const title='Tiếp quỹ cho\nmạng lưới ATM';
 const subtitle='P13. Khi cả mạng đạt mục tiêu, máy nào vẫn thiếu tiền?';
 fillLayoutSlot(s,coverTitle,title);
 fillLayoutSlot(s,coverDeck,subtitle);
 label(s,'Product','Retail Decision Lab',pos(69,87,800,50),20,mint,true);
 s.images.add({blob:logo,contentType:'image/png',alt:'Biểu trưng Retail Decision Lab',position:pos(917,202,291,291),fit:'contain'});
 label(s,'Disclosure',disclosure,pos(68,657,1136,30),11,mint,false,{italic:true});
 notes(s,[
 'Mở đầu bằng câu hỏi về người tới máy vào cuối kỳ. Nếu mạng phục vụ đủ 98% số tiền được yêu cầu, liệu người đó có chắc rút được tiền?',
 'Tôi sẽ đi từ một máy cụ thể đến cách lập lịch, rồi kiểm lại hiệu quả với từng đối chứng. Cuối cùng tôi dùng cận biết trước để chọn câu hỏi nghiên cứu tiếp theo.',
 'Đây là bài toán mô phỏng trên dữ liệu phát triển đã xem. Mọi khoản tiền và sức chứa đều là giả định của bài toán.'],
 [A+'PILOT.md, câu hỏi và giới hạn.',noteCase,'Biểu trưng dự án trong '+coverArt+'.']);
 Object.assign(content.at(-1),{title,subtitle});
}
{
 const s=page('Mạng đạt 98%, nhưng máy 65 chỉ đáp ứng 74%',
 'Kỳ 1 khi nhu cầu bật tăng. Tỷ lệ phục vụ bằng số bó đã giao chia cho số bó được yêu cầu',
 example,[
 'Kỳ này có 180 máy, 14 ngày và tối đa 604 chuyến. Một bó giả định bằng 5 triệu đồng. Tỷ lệ tính theo lượng tiền, không đếm số người hay số giao dịch thành công.',
 'Tôi lấy tổng số bó giao của cả mạng chia cho tổng nhu cầu. Khi chấm, 50 lần số bó giao phải ít nhất bằng 49 lần số bó yêu cầu. Điều kiện dùng số nguyên trước khi làm tròn.',
 'Toàn mạng thiếu 230 bó. Có 5 máy dưới 90% và 2 máy thiếu trong ít nhất ba ngày. Máy 65 có tỷ lệ phục vụ thấp nhất trong các máy có cầu ở kỳ này.',
 'Máy 65 là ví dụ chọn sau khi xem kết quả. Tôi sẽ kiểm mức phổ biến của vấn đề trên toàn bộ các kỳ đạt ở trang 11.'],
 [noteCase,'Trường network, machine, served, requested và fill.',A+'PILOT.md, đơn vị và điều kiện một kỳ đạt.']);
 const net=case1.network;
 hero(s,61,180,551,pct(net.served_bundles/net.demand_bundles),'Toàn mạng',
  'Giao '+money(net.served_bundles)+' trong '+money(net.demand_bundles)+' bó yêu cầu.\nMạng đạt mục tiêu của kỳ.',green,54);
 hero(s,666,180,543,pct(case1.served/case1.requested),'Máy 65',
  'Giao 57 trong 77 bó yêu cầu.\nMáy thiếu 20 bó trong hai ngày cuối.',brown,54);
 point(s,'Trong 180 máy của kỳ này, 5 máy phục vụ dưới 90% nhu cầu.',529,green,19);
}
{
 const s=page('Máy 65 cạn tiền vào ngày 12',
 'Năm ngày cuối của kỳ 1, tính bằng bó. Kỳ 14 ngày bắt đầu từ ngày 0',
 example,[
 'Máy có 28 bó khi mở kỳ. Đầu ngày 9 còn 4 bó. Chuyến duy nhất nâng tồn lên 33 nên chỉ nạp 29 bó. Đây là mức đích, không phải lượng đưa thêm vào máy.',
 'Sau khi giao 4 bó ngày 9, 14 bó ngày 10 và 13 bó ngày 11, máy còn 2 bó. Ngày 12 thiếu 13 và ngày 13 thiếu 7. Tổng lượng giao đúng bằng 28 cộng 29.',
 'Khi máy cạn, nhật ký giao dịch chỉ cho biết nhu cầu ít nhất bằng số tiền khả dụng. Người lập lịch không được nhìn số bó thiếu dùng để chấm trên biểu đồ.'],
 [noteCase,'history[9:14], các trường opening, loaded, target, requested, served và closing.',A+'METHODS.md, dữ liệu thật sự có ở từng mốc.']);
 const last=case1.history.slice(9);
 bars(s,last.map(x=>'Ngày '+x.day),[field('Yêu cầu',last.map(x=>x.requested),palette.chartAmber),
  field('Đã giao',last.map(x=>x.served),green)],18,3,noteCase+' history[9:14], đơn vị bó.',dimensions,'Ngày');
 aside(s,191,'Chuyến nạp ngày 9','Máy còn 4 bó. Xe nạp thêm 29 bó để đạt mức đích 33.');
 aside(s,393,'Hai ngày cuối','Máy chỉ giao 2 trong 15 bó ngày 12. Ngày 13, cả 7 bó yêu cầu đều thiếu.',{color:brown});
}
{
 const s=page('Đổi lịch đầu kỳ có thể làm kết quả xấu đi',
 'Thí nghiệm cũ trên 32 kỳ phát triển. Mỗi cột đếm số kỳ toàn mạng phục vụ ít nhất 98% nhu cầu',
 'Nguồn từ thử nghiệm P13 về bốn ngày đầu và biên bản đối chiếu lịch mở đầu.',[
 'Thí nghiệm đầu giữ giá tìm 72 và mức dự phòng 150%. Lịch khóa giữ nguyên bốn ngày đầu của phương án tham chiếu. Lịch kia chọn lại ngày ghé và đích tồn cho bốn ngày này mà không tăng hạn mức chuyến mở đầu.',
 'Từ ngày 4, cả hai cùng lập lại lịch theo các mốc giống nhau. Khi cầu gốc, số kỳ đạt tăng từ 9 lên 19. Khi cầu bật tăng, số kỳ đạt giảm từ 7 xuống 4. Nếu cầu thấp kéo dài, cùng đạt 32 kỳ.',
 'Mỗi kỳ có ba đường cầu trên cùng hồ sơ. Hướng bật tăng từ 40% lên 160% mức gốc ở ngày 7. Hướng còn lại giữ 40% suốt kỳ.',
 'Đây là cặp lịch cũ. Thí nghiệm mới ở trang 7 giữ cố định một thiết kế khác và chỉ thay hai thành phần trong thiết kế đó.'],
 [F+'findings.json, across_periods, locked-72-150 và menu-72-150.',E+'README.md, Một thay đổi, hai kết quả trái chiều.',E+'summary.json, all32.scenarios, means.']);
 bars(s,names,[field('Khóa 4 ngày đầu',counts('locked-72-150'),muted),field('Xếp lại 4 ngày đầu',counts('menu-72-150'),green)],
  36,6,F+'findings.json, across_periods, achieved. Đơn vị kỳ.',dimensions);
 aside(s,187,'Nhu cầu bật tăng','Tuần đầu chỉ bằng 40% mức gốc. Từ ngày 7, nhu cầu tăng lên 160%.');
 aside(s,397,'Câu hỏi tiếp theo','Giữ thêm tiền ở cuối ngày 3 có giúp máy trụ được lâu hơn?',{color:green});
}
{
 const s=page('Đến ngày 10, hai lịch mới được phép khác nhau',
 'Kỳ 1 của lịch chính. Hai kịch bản có cùng tuần đầu thấp và bắt đầu khác nhau ở ngày 7',
 example,[
 'Mỗi hàng ghi số chuyến thực hiện trong cả đoạn. Đầu ngày 0 chỉ có tồn ban đầu, sức chứa và 42 ngày lịch sử. Đến các lần sửa chỉ được thêm số khả dụng và số đã giao trong những ngày đã kết thúc.',
 'Đầu ngày 7 còn 454 chuyến. Tín hiệu từ tuần đầu là 0,4244 ở cả hai hướng. Phải chốt cùng ngày ghé và mức đích đến hết ngày 9, dù lượng tiền rút thực tế đã có thể khác từ ngày 7.',
 'Đến ngày 10 còn 284 chuyến. Từ riêng các ngày 7–9, tín hiệu là 0,4798 nếu vẫn thấp và 1,4930 nếu bật tăng. Khi đó mới chọn hai lịch có số chuyến khác nhau.',
 'Người thiết kế đã biết ngày có thể đổi chế độ và các mức giả lập. Mô hình chưa chứng minh khả năng nhận ra cú sốc vào ngày bất kỳ.'],
 [A+'METHODS.md, Dữ liệu thật sự có ở từng mốc.',A+'README.md, Chạy lịch thật của một kỳ mô phỏng.',noteCase,A+'development.json.gz, kỳ 1, hai lịch shift và reversal của '+M+'.']);
 table(s,[['Ngày chốt','Ngày thực hiện','Dữ liệu mới nhất','Vẫn thấp','Bật tăng'],
 ['0','0–3','Hồ sơ đầu kỳ','147 chuyến','147 chuyến'],
 ['4','4–6','Hết ngày 3','3 chuyến','3 chuyến'],
 ['7','7–9','Hết ngày 6','170 chuyến','170 chuyến'],
 ['10','10–13','Hết ngày 9','6 chuyến','284 chuyến']],
 [181,245,295,215,219],{top:171,row:66,header:59,numeric:[3,4],highlight:[4]});
 point(s,'Khi máy cạn, số bó đã giao chỉ cho biết mức tối thiểu mà khách muốn rút.',530,green,18.5);
}
{
 const s=page('Lịch mới thay đổi hai quyết định',
 'Mỗi kỳ có 180 máy và tối đa 604 chuyến, kể cả những chuyến đến nơi mà không nạp thêm',
 'Nguồn từ giao thức P13 và mô tả thuật toán tiếp quỹ theo bốn đoạn.',[
 'Nếu chỉ tính đến hết ngày 3, một bó còn thừa chỉ làm tăng phí giữ. Khi tính tiếp các ngày sau, chính bó đó có thể giúp tránh một chuyến. Quy hoạch động lùi ước lượng chi phí tương lai theo mức tồn.',
 'Khi tuần đầu thấp, lịch bỏ điều chỉnh thứ hai chỉ phòng trường hợp bật tăng tại mốc 7. Lịch chính cân cả hướng thấp lẫn hướng tăng, gán trọng số 75% cho hướng tăng. Đây là giả định để lập lịch, chưa phải tần suất quan sát.',
 'Cả hai lịch đều phải chọn cùng một quyết định cho những đường có cùng thông tin. Điểm khác là số hướng được tính khi chọn quyết định đó.',
 'Bộ giải tạo các mẫu ngày ghé theo máy, sửa mức nạp rồi ghép bằng quy hoạch động nguyên trong hạn mức từng đoạn. Phép ghép tối ưu trên danh sách đã làm tròn. Hạn mức và danh sách đều được tìm gần đúng.',
 'Giá tìm cho đường gốc và bật tăng là 180. Phí chấm cuối cùng cho mọi hướng là 12 nghìn đồng mỗi bó thiếu. Không đưa giá tìm vào chi phí thực hiện.'],
 [A+'PILOT.md, thiết kế bốn tổ hợp.',A+'METHODS.md, Giá tiếp diễn và Áp trần chuyến trên lịch thật.',A+'README.md, Tách hai thay đổi.']);
 line(s,188,'Đầu ngày 0','Khi xếp lịch, tính cả giá trị số tiền còn lại cuối ngày 3. Một bó giữ thêm có thể tránh được một chuyến.');
 line(s,340,'Đầu ngày 7','Nếu tuần đầu thấp, chọn một lịch cho ba ngày tới.\nGán trọng số 75% cho hướng bật tăng và 25% cho hướng thấp.');
 point(s,'Mỗi lần chốt lịch, nhóm điều phối ấn định cả ngày ghé lẫn mức tiền cần có tại máy.',526,green,19);
}


{
 const s=page('Lịch chính đạt thêm 6 kỳ gốc và 3 kỳ bật tăng',
 'Thí nghiệm mới trên cùng 32 kỳ phát triển. Mỗi cột đếm số kỳ đạt mục tiêu 98% của mạng',
 results,[
 'Cặp chính giữ giá tìm 180 và trọng số 75%. Lịch đối chứng bỏ giá trị tồn chuyển tiếp và chỉ phòng hướng bật tăng ở mốc 7 khi tuần trước thấp. Lịch chính bật cả hai điều chỉnh.',
 'Các cột đọc theo cặp trên cùng kỳ. Ở cả ba hướng, không có kỳ nào đối chứng đạt mà lịch chính trượt. Đếm cả những kỳ trượt khi tính chi phí.',
 'Bốn kỳ đầu được dùng để chọn tham số. Ở bốn kỳ này cả hai lịch đều đạt trên cả ba hướng. Riêng 28 kỳ còn lại, số kỳ đạt lần lượt đổi từ 16 lên 22, từ 16 lên 19 và giữ ở 28.',
 'Đây vẫn là mẫu phát triển. Ba hướng dùng chung dữ liệu ban đầu của từng kỳ. Không nhân ba số kỳ hoặc diễn giải kết quả như tỷ lệ thành công ngoài mẫu.'],
 [srcPair,A+'summary.json, first4 và rest28, trường attained.',Q+'findings.json, panel_totals, gained và lost.']);
 bars(s,names,[field('Bỏ cả hai điều chỉnh',counts(B),muted),field('Lịch chính',counts(M),green)],36,6,srcPair+' Đơn vị kỳ.',dimensions);
 aside(s,178,'Ngưỡng dừng','Cần đạt ít nhất 29 trong 32 kỳ ở từng hướng. Lịch chính chỉ vượt mốc này khi cầu thấp kéo dài.',{color:brown});
 aside(s,397,'Phạm vi kết quả','Đã dùng 4 kỳ để chọn tham số. Cả 32 kỳ đều thuộc tập phát triển.');
}
{
 const s=page('Định giá tiền còn lại giúp thêm 3 kỳ đạt',
 'Khi cầu bật tăng, bốn phiên bản cùng dùng một mức phạt dự báo và một trần chuyến',
 results,[
 'Đọc hàng đầu và hàng thứ ba. Chỉ thêm giá trị tồn chuyển tiếp làm số kỳ đạt tăng từ 20 lên 23. Đọc hai hàng đầu, chỉ cân hai hướng ở ngày 7 lại làm mất một kỳ.',
 'Hiệu tương tác là 23 trừ 23 trừ 19 cộng 20, bằng 1 kỳ. Không thể cộng hai hiệu riêng để dự báo kết quả bật cả hai.',
 'Khi đã định giá tồn, cân thêm hai hướng làm chi phí bình quân giảm 86,625 nghìn đồng nhưng thiếu thêm 0,46875 bó. Số kỳ đạt vẫn là 23. Tính chênh lệch trước khi làm tròn.',
 'Số bó thiếu và chi phí đều tính bình quân trên đủ 32 kỳ. '+costKey],
 [srcPair,A+'summary.json, all32.scenes.reversal.scores, bốn tổ hợp p180-w75-c{0,1}-s{0,1}.',Q+'README.md, Tách hai thay đổi.']);
 table(s,[['Phiên bản','Kỳ đạt / 32','Bó thiếu mỗi kỳ','Chi phí mỗi kỳ (nghìn đồng)'],
 ...[B,S,C,M].map((k,i)=>{const r=scores(k,'reversal');return [['Bỏ cả hai','Chỉ cân hai hướng','Chỉ định giá tồn','Bật cả hai'][i],String(r.n),n(r.lost),n(r.cost)]})],
 [339,180,249,387],{top:168,row:64,header:60,numeric:[1,2,3],highlight:[4]});
 point(s,'Khi đã định giá tồn, xét cả hai hướng giúp tiết kiệm 86,63 nghìn đồng mỗi kỳ. Số kỳ đạt vẫn là 23.',517,green,18.5);
}
{
 const s=page('Giữ tiền lâu hơn làm tăng chi phí',
 'Lịch chính trừ lịch bỏ cả hai điều chỉnh. Bình quân mỗi kỳ, '+unit,
 results,[
 'Chi phí gồm 25 nghìn mỗi chuyến, 1 nghìn cho mỗi bó còn lại cuối mỗi ngày, 12 nghìn mỗi bó thiếu và 100 nghìn mỗi lần sửa. Hai lịch cùng sửa ba lần nên hiệu phí sửa bằng 0.',
 'Khi cầu bật tăng, tổng số chuyến không đổi. Qua 32 kỳ, tồn cuối các ngày tăng 89.756 bó-ngày và bớt thiếu 421 bó. Chi phí tăng 89.756 trừ 12 nhân 421, bằng 84.704 nghìn đồng. Chia 32 được 2.647 nghìn đồng mỗi kỳ.',
 'Khi cầu vẫn thấp, hai lịch cùng đạt 32 kỳ nhưng lịch chính tốn thêm 1.680,75 nghìn mỗi kỳ. Khoản tăng là cái giá của việc chuẩn bị cho khả năng cầu tăng trở lại.',
 'Nếu cộng phạt hụt sàn tồn cuối kỳ, chênh lệch ở hướng bật tăng còn +2.552,125 nghìn đồng mỗi kỳ. Bảng hiển thị chi phí chính. Từng tổng được tính trước khi làm tròn.'],
 [Q+'days.csv, tổng 14 ngày cho từng scene chia 32.',Q+'findings.json, cost_delta_k, terminal_adjusted_delta_k.',A+'PILOT.md, giá chấm cuối.']);
 table(s,[['Nhu cầu','Phí chuyến','Giữ tiền','Phạt thiếu','Tổng tăng'],
 ...sc.map((t,i)=>[names[i],...['transport_k','holding_k','shortage_k','operating_k'].map(k=>sg(panel[t].totals[k]/32))])],
 [254,218,226,219,238],{top:172,row:74,header:57,numeric:[1,2,3,4],highlight:[2]});
 point(s,'Khi cầu bật tăng, hai lịch dùng cùng tổng số chuyến. Phần phí giữ tiền tăng cao hơn khoản phạt thiếu tiết kiệm được.',500,green,18.5);
}
{
 const s=page('Lịch cũ vẫn tốt hơn khi nhu cầu ở mức gốc',
 'So với lịch cũ lập cho cả 14 ngày. Chi phí chính tính bằng nghìn đồng mỗi kỳ trên toàn mạng',
 'Nguồn từ bảng kết quả P13 của hai thí nghiệm, cùng 32 kỳ phát triển.',[
 'Tôi đổi câu hỏi ở trang này. Lịch cũ joint-180-150 lập từ đầu với tầm nhìn 14 ngày. Đây là đối chứng lịch sử riêng, khác với lịch bỏ cả hai điều chỉnh ở trang 7.',
 'Khi cầu gốc, lịch cũ đạt thêm 3 kỳ và rẻ hơn 1.296,25 nghìn đồng mỗi kỳ. Đây là phản ví dụ cho nhận định rằng lịch mới luôn tốt hơn.',
 'Khi cầu bật tăng, lịch chính đạt thêm 11 kỳ và rẻ hơn 271,46875 nghìn đồng mỗi kỳ. Hai con số này so với lịch cũ. Mức tăng 3 kỳ và phí tăng 2.647 trên các trang trước dùng đối chứng khác.',
 'Không được chờ đến khi biết đường cầu rồi chọn lịch thắng của từng hàng. Khi chỉ có dữ liệu đầu kỳ, người lập lịch phải chốt một quy tắc duy nhất.'],
 [A+'summary.json, all32.scenes, '+J+' và '+M+', attained và metrics.operating_k.',E+'summary.json, all32.scenarios, means, '+J+'.']);
 table(s,[['Nhu cầu','Lịch cũ đạt','Lịch chính đạt','Chi phí lịch cũ','Chi phí lịch chính'],
 ...sc.map((t,i)=>[names[i],... [J,M].map(k=>scores(k,t).n+' / 32'),...[J,M].map(k=>n(scores(k,t).cost))])],
 [218,181,231,246,279],{top:169,row:75,header:60,numeric:[1,2,3,4],highlight:[1]});
 point(s,'Khi cầu bật tăng, lịch chính đạt thêm 11 kỳ và rẻ hơn 271,47 nghìn đồng mỗi kỳ.',502,green,18.5);
}
{
 const s=page('Cả 23 kỳ bật tăng đạt mục tiêu đều có máy yếu',
 'Chỉ xét các kỳ lịch chính đạt 98% toàn mạng. Máy yếu phục vụ dưới 90% số bó được yêu cầu',
 'Nguồn từ kiểm chéo nội bộ P13, phân bố mức phục vụ theo máy trong những kỳ mạng đạt.',[
 'Đọc hàng bật tăng. Trong 32 kỳ có 23 kỳ mạng đạt. Mỗi kỳ trong số 23 kỳ này vẫn có ít nhất một máy có cầu mà tỷ lệ phục vụ dưới 90%. Các máy đó có thể khác nhau giữa các kỳ.',
 'Cột cuối đếm những kỳ có ít nhất một máy thiếu trong ba ngày trở lên, không cần liên tiếp. Máy này không nhất thiết trùng máy dưới 90%. Hai cột có thể chồng lấp nên không cộng lại.',
 'Đây là ngưỡng chẩn đoán cục bộ. Nó chưa phải một cam kết vận hành. Trước khi so sánh trên mẫu mới cần chốt trước cách xử lý máy ít giao dịch và ngày không có cầu.'],
 [Q+'findings.json, panel_totals, passed, pass_with_weak_machines và pass_with_repeated_shortages.',A+'observations.csv, lọc met=True, '+M+', kiểm below90 và machines_short3.']);
 table(s,[['Nhu cầu','Kỳ mạng đạt','Có máy dưới 90%','Có máy thiếu từ 3 ngày'],
 ...sc.map((t,i)=>{const data=panel[t].info;return [names[i],String(data.passed),data.pass_with_weak_machines+' / '+data.passed,data.pass_with_repeated_shortages+' / '+data.passed]})],
 [242,207,307,399],{top:166,row:74,header:66,numeric:[1,2,3],highlight:[2]});
 point(s,'Tỷ lệ toàn mạng có thể che khuất cả mức thiếu lẫn số ngày thiếu tại từng máy.',506,brown,19);
}


{
 const s=page('Biết trước nhu cầu có thể cứu 8 trong 9 kỳ trượt',
 'Khi cầu bật tăng, giữ nguyên lịch 10 ngày đầu và xếp lại 4 ngày cuối trong hạn mức còn lại',
 'Nguồn từ phân tích cận sau thí nghiệm P13, lịch chính, các kỳ 5 và 23.',[
 'Đây là phép tính sau khi chấm. Bộ tính cận biết toàn bộ cầu còn lại, được phép nạp đầy và chỉ tối đa hóa số bó phục vụ. Nó bỏ qua chi phí. Không truyền những thông tin này cho bộ lập lịch.',
 'Trong 32 kỳ, sau 10 ngày vẫn có 31 kỳ có thể đạt nếu biết trước. Lịch thực đạt 23. Đối chiếu từng kỳ cho thấy 8 trong 9 kỳ trượt còn khả thi theo cận. Điều này không chứng minh có thể dự báo và cứu đủ 8 kỳ.',
 'Kỳ 5 cho phép hụt tối đa 234 bó. Sau 10 ngày nếu biết trước có thể chỉ hụt 106, trong khi lịch thực hụt 348. Các lượng hụt đều tính cho cả kỳ.',
 'Kỳ 23 cho phép hụt 268 bó. Sau 4 ngày, dù biết trước vẫn hụt ít nhất 327. Nếu giữ lịch đầu, cần ít nhất 617 chuyến toàn kỳ, cao hơn trần 604. Nếu biết trước từ ngày 0 thì 578 chuyến đã đủ.',
 'Khoảng cách có thể đến từ bất định, dự báo hoặc cách tìm phương án. Chưa tách được ba nguyên nhân này.'],
 [A+'diagnostics.json, counts.reversal, remaining_possible và records ở vị trí 5, 23.',A+'README.md, Một kỳ trượt từ lúc nào?']);
 line(s,178,'Kỳ 5','Được phép thiếu tối đa 234 bó. Lịch đã chọn thiếu 348 bó.\nNếu biết trước nhu cầu 4 ngày cuối, có thể chỉ thiếu 106 bó.');
 line(s,329,'Kỳ 23','Được phép thiếu tối đa 268 bó. Sau 4 ngày đầu, dù biết trước\nnhu cầu còn lại, lịch tốt nhất vẫn thiếu 327 bó.');
 point(s,'Cận này chỉ cho biết điều còn khả thi. Người lập lịch không được biết trước nhu cầu.',508,brown,19);
}
{
 const s=page('Bộ kiểm chéo khớp cả 3.456 đoạn lịch mới',
 'Nhóm kiểm tra trong cùng dự án đã viết lại phép tính và đối chiếu từng quyết định trên dữ liệu lưu',
 'Nguồn từ biên bản kiểm chéo P13, các phần kiểm sổ và giải lại theo từng mốc.',[
 'Phần đối soát bao trùm 23 lịch, 32 kỳ và 3 hướng. Từng lượt có 180 máy trong 14 ngày, tổng cộng 5.564.160 ngày-máy. Kiểm số chuyến, mức tồn, lượng giao, chi phí và thông tin được phép dùng khi chốt.',
 'Riêng 9 lịch mới được giải lại bằng một bộ tính viết riêng. So từng ngày, máy, mức đích, hạn mức và chi phí dự báo đã làm tròn tại bốn mốc. Có 1.984 bài phân biệt vì một số đoạn có chung đầu vào.',
 'Với 14 lịch cũ, bộ kiểm đối chiếu lịch đã lưu và chấm lại. Nhóm không giải lại bộ tối ưu lịch sử ở bước này.',
 'Khớp quyết định giúp kiểm chứng việc thực hiện thuật toán. Nó không chứng minh tối ưu toàn mạng, tính đúng của giả định nhu cầu hay khả năng áp dụng trên dữ liệu mới.'],
 [Q+'README.md, Kiểm lại từ gốc kho và Kết quả chạy.',Q+'findings.json, schedules, methods và periods.','Lệnh kiểm trong kho mã · python -B -m quality.contingent_review --solve --verbose']);
 hero(s,61,177,540,'2.208 lượt','Đối soát sổ của cả 23 lịch','23 lịch × 32 kỳ × 3 hướng cầu.\nKiểm cả các chuyến không nạp tiền.',navy,43);
 hero(s,657,177,555,'3.456 đoạn','Giải lại riêng 9 lịch mới','9 lịch × 32 kỳ × 3 hướng × 4 mốc.\nCó 1.984 bài có đầu vào khác nhau.',green,43);
 point(s,'Bộ kiểm xác minh cách tính trên mẫu đã biết. Cần thử lại trên các kỳ mới.',514,green,18.5);
}
{
 const s=page('Chưa nên triển khai lịch tiếp quỹ mới',
 'Không lịch nào trong 23 lịch đạt ít nhất 29 trên 32 kỳ ở cả ba hướng cầu',
 'Nguồn từ tiêu chí dừng của thử nghiệm P13 và kết quả kiểm chéo. Các phép thử tiếp theo là đề xuất.',[
 'Nếu chỉ có một phút, tôi sẽ nói rằng lịch chính cải thiện số kỳ đạt so với lịch bỏ hai điều chỉnh nhưng đắt hơn ở cả ba hướng. Lịch cũ vẫn thắng ở cầu gốc và tỷ lệ toàn mạng che thiếu hụt ở máy yếu.',
 'Trước khi thử tiếp, tôi sẽ chốt ngưỡng dịch vụ theo máy cùng cách đo số ngày thiếu, tổng chi phí và ngưỡng đạt toàn mạng. Sau đó khóa quy tắc và dùng các kỳ chưa từng xem.',
 'Ở bốn ngày cuối, tôi muốn so lịch hiện tại với cách dự báo theo từng máy, giữ nguyên thời điểm nhận dữ liệu. Cần thử cả trường hợp nhu cầu đổi sớm hoặc muộn hơn giả định.',
 'Trước khi nghĩ đến vận hành, cần mô hình hóa tuyến xe, thời gian, mệnh giá và an toàn. Dù đạt ngưỡng trên tập phát triển, vẫn cần kiểm chứng trên mẫu riêng.'],
 [A+'PILOT.md, quy tắc dừng.',Q+'findings.json, at_least_29_everywhere.',A+'README.md, Hướng tiếp theo.']);
 line(s,173,'Bảo vệ từng máy','Đặt trước ngưỡng dịch vụ theo máy. Đếm cả số ngày thiếu và chi phí để cải thiện nhóm máy yếu.');
 line(s,316,'Kiểm bốn ngày cuối','So cách phân bổ chuyến hiện tại với dự báo theo từng máy. Thử thay ngày nhu cầu bật tăng.');
 line(s,465,'Dùng mẫu mới','Chốt tiêu chí trước khi đo trên các kỳ chưa xem. Kiểm thêm tuyến xe, thời gian, mệnh giá và an toàn.');
}

// Stage and validate a fresh package. Never replace an existing published deck.
const candidatePath=join(staging,'candidate.pptx');
await mkdir(join(staging,'output'),{recursive:true});
const finalPath=join(staging,'output','Refill_Brief.pptx');
assert.equal(slideNo(),14);
assert.deepEqual(chartOwners,[3,4,7]);
assert.deepEqual(tableOwners,[5,8,9,10,11]);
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
  maxTotalSlideCount:14,nativeChartContracts:[],requiredNativeTableOwnerSlides:tableOwners,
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
await writeFile(join(staging,'content.json'),JSON.stringify({disclosure,content,checks,chartSourcesByOwner,chartOwners},null,2));
const reopened=await PresentationFile.importPptx(await FileBlob.load(finalPath));
for (const [index,slide] of reopened.slides.items.entries()){
 const png=await reopened.export({slide,format:'png',scale:1});
 await writeFile(join(staging,'slide-'+String(index+1).padStart(2,'0')+'.png'),new Uint8Array(await png.arrayBuffer()));
}
