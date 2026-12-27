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

const proof = JSON.parse(execFileSync(process.env.LAB_PYTHON||'.venv/Scripts/python.exe',
  ['-B','-X','utf8','reports/dispatch/slides/verify.py','--data'],{encoding:'utf8'}));
const {notice:disclosure,plans:P,final:Y,scenarios:sc,primary:primary}=proof;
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
      numberFormatCode:'0',textStyle:text(15,navy,true)}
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


const ex='docs/desk/examples/3701-combined.json';
const ev='dispatch/evidence/REPORT.md';
const field='dispatch/evidence/observations.csv';
const book='Bàn điều phối, danh mục 3701, tình huống kết hợp';
const report='Retail Decision Lab, báo cáo Điều phối lại trước khi thực hiện';
function hero(s,x,y,w,num,caption,detail,color=green,pt=45) {
  label(s,'Key value',num,pos(x,y,w,96),pt,color,true);
  label(s,'Panel heading',caption,pos(x,y+107,w,66),20,navy,true);
  label(s,'Explanation',detail,pos(x,y+191,w,207),17.5,ink);
}
function paragraph(s,x,y,w,title,copy,h=118) {
  label(s,'Panel heading',title,pos(x,y,w,47),19,navy,true);
  label(s,'Text',copy,pos(x,y+52,w,h),17.5,ink);
}

// 1. The local project mark and colours follow the existing Retail Decision Lab identity.
{
  const s=ppt.slides.add({layoutId:coverLayout.id});
  s.background.fill=palette.brand;
  const title='Điều phối lại\ntrước khi thực hiện';
  const subtitle='Bạn sẽ xếp lại lịch thế nào khi một người vắng,\nquỹ giảm và danh sách liên hệ thu hẹp?';
  fillLayoutSlot(s,coverTitle,title);
  fillLayoutSlot(s,coverDeck,subtitle);
  label(s,'Product','Retail Decision Lab v2.2',pos(69,87,800,50),20,mint,true);
  s.images.add({blob:logo,contentType:'image/png',alt:'Biểu trưng Retail Decision Lab',
    position:pos(917,202,291,291),fit:'contain'});
  label(s,'Disclosure',disclosure,pos(68,657,1136,30),11,mint,false,{italic:true});
  notes(s,[
    'Mời anh chị vào vai người phụ trách một chiến dịch 30 ngày. Đội đã phân việc, nhưng chưa ai liên hệ khách. Ta còn cơ hội chọn lại.',
    'Tôi sẽ dừng ở thời điểm phải quyết định. Xin chọn lịch và nêu lý do trước khi xem sổ cuối kỳ. Sau đó ta mới kiểm cách tính và xem bằng chứng trên nhiều danh mục.',
    'Đây là bài tập mô phỏng. Bàn điều phối không phát lệnh, gửi tin hoặc phê duyệt khoản vay.'],
    ['dispatch/CONTRACT.md, phần mở đầu. desk/README.md, phần Diễn tập trong ba phút.','Biểu trưng gốc trong '+coverArt+'.']);
  Object.assign(content.at(-1),{title,subtitle});
}
// 2
{
  const b=proof.blocked;
  const s=page('Ca 3701 còn giữ được bao nhiêu việc?',
    'Lịch cũ có 335 việc cho 1.000 khách trong 30 ngày. Chưa ai thực hiện các việc này',
    'Nguồn từ '+book+' và giao thức chọn mã bị chặn.',
    ['Mở Bàn điều phối, chọn danh mục 3701 rồi chọn Kết hợp. Đây là ca phát triển riêng, tách khỏi mẫu xác nhận.',
     'NV07 trong giao diện ứng với chỉ số 6 trong dữ liệu. Người này có 40 phút việc trên lịch cũ, nay còn 0 phút. Nhân viên khác chỉ nhận cuộc gọi nếu đủ kỹ năng và cùng vùng.',
     'Danh sách chặn lấy từ 1.000 mã, kể cả người chưa đồng ý liên hệ. Trong '+b.outside+' mã ngoài lịch, '+b.outside_consent+' khách từng đồng ý và '+b.no_consent+' khách chưa đồng ý.',
     'Trong '+b.consent+' khách từng đồng ý, chỉ '+b.scheduled+' người có lịch. Sau khi hủy các việc này, còn 319 việc cần xét lại theo quỹ và nhân sự hiện có.'],
    [ex+', original.rows, original.loads, change, staff, budget và original_budget.','dispatch/PROTOCOL.md, mục Bốn tình huống ghép cặp. dispatch/market.py, change_set và eligible, trường consent của danh mục 3701.']);
  table(s,[['Điều kiện','Ban đầu','Khi xếp lại'],['Nhân viên có mặt','8','7'],['Quỹ giữ chỗ (đồng)','1.650.000','1.320.000'],['Mã trong danh sách chặn','0',String(b.total)]],
    [286,195,193],{top:198,header:61,row:83,numeric:[1,2],highlight:[2]});
  hero(s,788,168,415,b.scheduled+' việc','phải hủy, không mất phí',
    'Trong '+b.total+' mã bị chặn, '+b.consent+' khách từng đồng ý liên hệ và '+b.no_consent+' khách chưa đồng ý. Chỉ '+b.scheduled+' người trong nhóm đầu có lịch.');
  closing(s,'NV07 nghỉ. Nếu giữ các cuộc gọi của NV07, hãy giao cho người cùng vùng và đủ kỹ năng.',547);
}
// 3
{
  const s=page('Lịch mới giữ nguyên 310 trong 335 việc',
    'Mỗi việc cũ chịu tối đa một loại phí đổi lịch. Thêm việc mới và hủy bắt buộc đều được miễn',
    'Nguồn từ '+book+' và quy tắc phí trong hợp đồng điều phối.',
    ['Phương án ứng viên đưa phí thay đổi vào ngay lúc xếp lịch. Đọc từ lịch cũ. Có 310 việc giữ nguyên, 6 đổi đề xuất, 2 chuyển người, 1 bỏ chủ động và 16 hủy bắt buộc. Tổng là 335.',
     'KH0007 chuyển từ cuộc gọi tái tục sang tin nhắn, tiết kiệm 16 phút. Dù đổi luôn người phụ trách, hệ thống chỉ tính 200 đồng vì ưu tiên phí đổi đề xuất.',
     'KH0092 vẫn cần 20 phút rà soát. NV03 nhận việc từ NV07 nên chỉ tốn 50 đồng. P04 dừng ở bước rà soát hồ sơ.',
     'Sau khi loại 17 việc và thêm 4 việc mới, danh sách có 322 lượt. Số tiền giữ chỗ là 1.319.946 đồng, còn dư 54 đồng.'],
    [ex+', original.rows và plans.candidate. Chỉ số khách 6 và 91 tương ứng KH0007 và KH0092.',
     'dispatch/CONTRACT.md, mục Tối ưu và đầu ra. Phí hủy, đổi đề xuất và chuyển người là giả định.']);
  table(s,[['Xử lý việc cũ','Số việc','Phí mỗi việc (đ)','Tổng phí (đ)'],
    ['Giữ nguyên','310','0','0'],['Đổi đề xuất','6','200','1.200'],['Đổi người','2','50','100'],
    ['Bỏ chủ động','1','600','600'],['Hủy bắt buộc','16','0','0'],['Tổng','335','','1.900']],
    [224,111,188,156],{top:171,header:55,row:55,numeric:[1,2,3],bodyPt:15.5,headerPt:14.5,highlight:[6]});
  hero(s,793,171,425,'322 lượt','sau khi thêm 4 việc mới',
    'KH0007 chuyển từ gọi sang nhắn tin, giải phóng 16 phút. KH0092 đổi người rà soát và giữ nguyên đề xuất.');
}
// 4
{
  const a=P.candidate,b=P.rebuild;
  const s=page('Bạn sẽ chốt lịch nào trước khi biết kết quả?',
    'Trong năm đối chứng, cách lập từ đầu có dự báo cao nhất. Cả hai lịch dưới đây đều hợp lệ',
    'Nguồn từ '+book+'. So sánh trên cùng một lịch gốc.',
    ['Dừng ở đây và mời người nghe chọn một lịch hoặc tạm dừng. Hãy ghi lý do trước khi mở kết quả ở trang kế tiếp.',
     'Năm đối chứng lần lượt ưu tiên giữ lịch, giá trị, phần tăng so với hủy, tỷ suất phần tăng trên tiền giữ chỗ và lập từ đầu. Lập từ đầu dùng cùng bộ tối ưu nhưng bỏ qua lịch cũ khi chọn. Khi chấm, cả năm đều chịu phí so với lịch cũ.',
     'Ứng viên dự báo kém 3.378 đồng trước phí đổi, nhưng tiết kiệm 11.800 đồng phí. Hiệu sau phí là 8.422 đồng. Lịch này chỉ thắng quy tắc lựa chọn nếu dự báo cao hơn hẳn. Hòa thì giữ đối chứng.',
     'Nếu chưa xác minh chi phí thay đổi, có thể tạm dừng. Mô hình chưa định giá việc chờ nên không gán điểm 0 cho quyết định đó.'],
    [ex+', plans, reference và recommendation. Không dùng tệp kết quả để chọn lịch.','dispatch/PROTOCOL.md, mục Chọn trước năm đối chứng. desk/README.md, mục Diễn tập trong ba phút.']);
  const row=(title,k)=>[title,money(a[k]),money(b[k])];
  table(s,[['Chỉ tiêu','Tính phí khi xếp','Lập từ đầu'],row('Số lượt liên hệ','contacts'),row('Giữ chỗ (đ)','reserve'),
    row('Dự báo trước phí đổi (đ)','gain'),row('Phí đổi lịch (đ)','friction'),row('Điểm dự báo (đ)','score')],
    [273,201,181],{top:176,header:58,row:64,numeric:[1,2],highlight:[5],bodyPt:15.5,headerPt:15});
  hero(s,771,171,440,signed(a.score-b.score)+' đ','lợi thế dự báo sau phí',
   'Chốt một lịch và ghi lý do. Nếu mức phí chưa đáng tin, bạn có thể tạm dừng để kiểm tra.');
}
// 5
{
  const a=Y.candidate,b=Y.rebuild;
  const s=page('Ca 3701 đảo chiều sau khi tính thực chi',
    'Lịch tính phí khi xếp tạo thêm lợi ích gộp, nhưng chi phí thực hiện tăng nhiều hơn',
    'Nguồn từ Bàn điều phối, kết quả cuối kỳ của danh mục 3701 trong tình huống kết hợp.',
    ['Sau khi chốt mới mở kết quả. Bảng so hai lịch trên cùng một bộ kết quả ẩn của từng khách. Mỗi dòng chênh lệch lấy lịch tính phí khi xếp trừ lịch lập từ đầu.',
     'Thực chi tăng 45.874 đồng. Lợi ích gộp tăng 26.797 đồng và giảm phí xáo trộn 11.800 đồng, nên còn thiếu 7.277 đồng. Khoản giữ chỗ chỉ dùng kiểm quỹ.',
     'Một lựa chọn hợp lý khi lập lịch vẫn có thể thua. Ta không đổi đối chứng sau khi xem kết quả. Tiếp theo, hãy phân biệt sai số tối ưu và sai số dự báo.'],
    ['docs/desk/examples/3701-combined-outcomes.json, gross, spend và realized. '+ex+', plans.candidate.friction và plans.rebuild.friction.',
     'dispatch/PROTOCOL.md, mục Kết quả và giới hạn.']);
  const row=(name,v,w)=>[name,money(v),money(w),signed(v-w)];
  table(s,[['Đồng trong 30 ngày','Tính phí khi xếp','Lập từ đầu','Chênh lệch'],
    row('Lợi ích gộp',a.gross,b.gross),row('Thực chi',a.spend,b.spend),
    row('Phí đổi lịch',P.candidate.friction,P.rebuild.friction),row('Giá trị cuối kỳ',a.realized,b.realized)],
    [350,280,260,266],{top:166,header:58,row:65,numeric:[1,2,3],highlight:[4]});
  label(s,'Calculation','26.797 − 45.874 + 11.800 = −7.277 đồng',pos(60,518,1150,73),30,brown,true);
}

// 6
{
  const s=page('Một lượt gọi nên dành cho khách nào?',
    'Ví dụ tính tay với hai khách, một lượt gọi, một tin nhắn và quỹ giữ chỗ 5.000 đồng',
    'Nguồn từ hợp đồng điều phối và ví dụ hai khách trong tài liệu thuật toán.',
    ['Mỗi khách có nhiều nhất một đề xuất. Khách A đã hẹn gọi. Khách B cần người đủ kỹ năng rà soát và chỉ nhận cuộc gọi. Hai cuộc gọi vượt cả hạn ngạch lẫn ngân sách.',
     'Nếu chỉ gọi A, điểm là 4.800 đồng. Chỉ gọi B thì phải trừ 600 đồng do hủy A. Chuyển A sang tin nhắn mất 200 đồng nhưng mở được chỗ cho B.',
     'Điểm mới là 3.100 cộng 5.000 trừ 200. Chi phí thường lệ đã nằm trong giá trị dự báo, nên không trừ tiếp khoản giữ chỗ 3.700 đồng.',
     'Có thể chứng minh không lịch nào tốt hơn bằng cách gán một mức giá cho lượt gọi khan hiếm.'],
    ['dispatch/CONTRACT.md, ví dụ JSON n = 2 và quy tắc tính điểm.','dispatch/ALGORITHM.md, ví dụ mở đầu.']);
  table(s,[['Lựa chọn','Phút gọi','Giữ chỗ (đ)','Giá trị (đ)'],
    ['A, gọi như cũ','12','3.000','4.800'],['A, gửi tin nhắn','0','700','3.100'],['B, gọi rà soát','20','3.000','5.000']],
    [219,122,156,146],{top:188,header:61,row:77,numeric:[1,2,3],highlight:[2,3],bodyPt:16});
  hero(s,763,161,448,'7.900 đ','khi nhắn A và gọi B',
    'Hai lượt giữ chỗ 3.700 đồng. Giá trị dự báo đã trừ chi phí thường lệ. Chỉ cần trừ thêm 200 đồng phí đổi kênh.');
  closing(s,'Nếu chỉ gọi B, phải trừ 600 đồng vì hủy việc của A. Lịch này còn 4.400 đồng.',532);
}
// 7
{
  const s=page('Vì sao 7.900 đồng là điểm tối ưu?',
    'Tạm tính giá một lượt gọi là 1.900 đồng. Các tài nguyên khác có giá bằng 0 trong phép tính cận',
    'Nguồn từ tài liệu thuật toán điều phối, phần cận kiểm độc lập và ví dụ hai khách.',
    ['Tính từ lịch trống có điểm âm 600 vì hủy A. Giữ A giúp tránh phí hủy. Sau khi trừ giá cuộc gọi, gọi A và nhắn A đều cho phần tăng 3.500. Gọi B còn 3.100.',
     'Mỗi khách chỉ được chọn một lần. Cộng mức tốt nhất từng khách sau khi trừ giá, rồi cộng lại giá của toàn bộ hạn mức. Vì giá không âm và lượng dùng không vượt hạn mức, kết quả là cận trên cho mọi lịch hợp lệ.',
     'Lịch nhắn A và gọi B chạm đúng cận này. Đây là chứng nhận tối ưu theo điểm kế hoạch. Không có bảo đảm tương ứng cho giá trị cuối kỳ.',
     'Trong mã, nhân giá với một triệu, cộng bằng số nguyên rồi chia lấy sàn để tránh làm tròn sai cận.'],
    ['dispatch/CONTRACT.md, mục Chứng nhận cận trên.','dispatch/ALGORITHM.md, mục Cận kiểm độc lập và chi phí giảm.']);
  table(s,[['Thành phần','Phép tính (đồng)','Đóng góp (đồng)'],
    ['Lịch trống, hủy A','−600','−600'],['A, chọn cách tốt hơn','Gọi 4.800 + 600 − 1.900 hoặc nhắn 3.100 + 600 − 200','3.500'],
    ['B, gọi rà soát','5.000 − 1.900','3.100'],['Cộng lại hạn mức gọi','1 lượt × 1.900','1.900'],
    ['Cận trên','−600 + 3.500 + 3.100 + 1.900','7.900']],
    [285,609,262],{top:163,header:54,row:66,numeric:[2],highlight:[5],bodyPt:15.5});
  closing(s,'Lịch nhắn A và gọi B đạt đúng cận. Không lịch khả thi nào có điểm kế hoạch cao hơn.',569);
}
// Mô hình lựa chọn và phép kiểm khả thi.
{
  const s=page('Bộ giải chọn cả đề xuất và người thực hiện',
    'Mục tiêu là tối đa hóa tổng giá trị dự báo ròng sau khi trừ phí thay đổi lịch',
    'Nguồn từ hợp đồng điều phối và tài liệu thuật toán, mục Từ lịch cũ đến bài toán nguyên thưa.',
    ['Mỗi khách nhận tối đa một đề xuất. P02 là gói dịch vụ, P03 là tái tục tiền gửi, P04 chỉ rà soát hồ sơ qua điện thoại. Chỉ xét khách đã đồng ý liên hệ và có mã nằm ngoài danh sách chặn.',
     'Đặt x bằng 1 khi chọn một đề xuất và bằng 0 khi bỏ. Số cuộc gọi giao cho từng nhân viên là biến nguyên. Tổng số chỗ người đủ kỹ năng nhận phải khớp số cuộc gọi đã chọn trong mỗi nhóm.',
     'Giải bài toán nới lỏng để ước lượng giá tài nguyên, rồi loại những lựa chọn không còn khả năng cải thiện. Bộ giải thử lịch nguyên và dựng lại từng cặp trước khi chấm.',
     'Phép gom đúng vì các cuộc gọi cùng nhóm dùng cùng số phút và có cùng tập người đủ điều kiện. Nếu thời lượng phụ thuộc từng khách thì phải xem lại mô hình.'],
    ['dispatch/CONTRACT.md, Dữ liệu chuyển cho bộ lập lịch và Tối ưu và đầu ra.',
     'dispatch/ALGORITHM.md, mô hình x, y và chứng minh phép gom. dispatch/opt_model.py, dispatch/opt_flow.py.']);
  paragraph(s,61,176,535,'Điều kiện của một lịch hợp lệ',
    'Mỗi khách nhận tối đa một đề xuất. Kiểm quyền liên hệ, danh sách chặn, quỹ giữ chỗ và hạn mức từng kênh.',155);
  paragraph(s,656,176,542,'Phân công cuộc gọi',
    'Gom việc theo vùng và sản phẩm. Người nhận phải đúng vùng, đủ kỹ năng và còn đủ phút cho cả kỳ.',155);
  label(s,'Panel heading','Từ bài toán tuyến tính đến lịch có thể giao',pos(61,385,1143,60),25,green,true);
  label(s,'Explanation','Bộ giải dùng bài toán tuyến tính (LP) để định giá tài nguyên khan hiếm. Sau đó, nó tìm lịch nguyên trong tập lựa chọn đã thu hẹp và kiểm lại từng việc trước khi giao.',pos(61,466,1100,141),18.5,ink);
}
// 8
{
  const s=page('Lịch 3701 còn cách cận dự báo 48 đồng',
    'Giới hạn một nút và 32 nút cho cùng điểm trong ca này. Các ca khác có thể cho kết quả khác',
    'Nguồn từ tài liệu thuật toán điều phối, thí nghiệm 3701 với 1.000 khách và biến động kết hợp.',
    ['Một biến nhị phân chọn đề xuất, một biến nguyên đếm số cuộc của từng nhóm giao cho từng người. Cùng nhóm có thời lượng và tập người đủ điều kiện giống nhau. Tạo lựa chọn riêng để giữ người cũ khi có phí bàn giao.',
     'Giải bài tuyến tính nới lỏng để lấy giá tài nguyên. Loại lựa chọn chắc chắn không thể cải thiện lịch, sau đó tìm nghiệm nguyên. Giới hạn 32 nút mỗi lượt và 480 khách tự do có thể bỏ lỡ nghiệm tốt nhất.',
     'Cấu hình mặc định đạt 1.417.822 đồng, cận 1.417.870 đồng. Còn cách cận phải ghi FEASIBLE. Chỉ khi điểm bằng cận mới ghi BOUND_MET. Một nút cũng đạt cùng điểm ở ca này.',
     'Trong 2.000 bài nhỏ ở tài liệu thuật toán, cả 2.000 điểm đều khớp vét cạn nhưng 397 bài vẫn còn cách cận. Không suy rộng thành tối ưu ở mọi quy mô.'],
    ['dispatch/ALGORITHM.md, mục Đo trên hạt phát triển 3701, ba dòng 0, 1 và 32 nút, độ rộng 48.','dispatch/CONTRACT.md, điều kiện FEASIBLE và BOUND_MET.']);
  label(s,'Panel heading','Khoảng cách tới cận dự báo (đồng)',pos(60,173,702,45),19,navy,true);
  bars(s,['Chỉ dùng LP','1 nút','32 nút'],[{name:'Cách cận (đồng)',values:[208,48,48],fill:green}],
       250,50,'dispatch/ALGORITHM.md, danh mục 3701, 1.000 khách. Cận trừ điểm theo số nút mỗi lượt.',pos(53,235,664,337),'Giới hạn nút');
  paragraph(s,770,170,435,'Cận trên 1.417.870 đồng','Với 32 nút, bộ giải đạt 1.417.822 đồng. Lịch khả thi và còn có thể cải thiện tối đa 48 đồng.');
  paragraph(s,770,390,435,'Giới hạn của chứng nhận','Cận chỉ áp dụng cho điểm dự báo. Nó không giới hạn khoản thua 7.277 đồng sau thực chi.');
}
// 9
{
  const s=page('Mỗi danh mục trải qua bốn tình huống',
    'Bốn tình huống dùng chung lịch gốc. Tỷ lệ chặn tính trên toàn bộ 1.000 mã khách',
    'Nguồn từ giao thức điều phối, phần Bốn tình huống ghép cặp và Chọn trước năm đối chứng.',
    ['Đề xuất từ P02 là gói dịch vụ, từ P03 là tái tục tiền gửi, từ P04 chỉ là việc rà soát. Cả sáu lịch dùng chung quỹ, giới hạn kênh, kỹ năng, phút và khách bị chặn của từng tình huống.',
     'Các biến động không cộng dồn. Danh sách chặn có thể gồm cả khách chưa đồng ý liên hệ. Tình huống kết hợp chặn 60 trong 100 mã của tình huống chỉ chặn liên hệ. Hai tình huống có người vắng đều chọn cùng một nhân viên.',
     'Chọn đối chứng có dự báo cao nhất trong năm cách. Khi hòa, dùng thứ tự đã quy định. Có 357 lượt chọn lập từ đầu, 43 lượt chọn ưu tiên giữ việc.',
     'Dùng hiệu cuối kỳ của ứng viên gốc trừ đối chứng vừa chọn, kể cả khi ứng viên không được khuyến nghị. Trung bình bốn hiệu trong cùng danh mục trước khi tính khoảng tin cậy.'],
    ['dispatch/PROTOCOL.md, phần Bốn tình huống ghép cặp và Kết quả và giới hạn.',field+', chọn lại theo score và thứ tự phá hòa.']);
  table(s,[['Tình huống','Quỹ còn','Người vắng','Tỷ lệ chặn'],
    ['Vắng một người','100%','1','0%'],['Chặn liên hệ','100%','0','10%'],
    ['Cắt quỹ','75%','0','0%'],['Kết hợp','80%','1','6%']],
    [244,134,155,157],{top:183,header:59,row:76,numeric:[1,2,3],highlight:[4],bodyPt:16,headerPt:15});
  hero(s,803,169,405,'100','danh mục độc lập',
    'Tính trung bình bốn hiệu cuối kỳ trong từng danh mục. Vì vậy, 400 lượt chỉ cho 100 giá trị độc lập.');
}
// 10
{
  const s=page('Lợi thế trung bình là 6.995,57 đồng mỗi kỳ',
    'Lịch tính phí khi xếp thắng 70 và thua 30 danh mục. Mỗi danh mục có 1.000 khách trong 30 ngày',
    'Nguồn từ '+report+' và phép tính lại trên 100 danh mục bằng R.',
    ['Đây là hiệu cuối kỳ trên cả danh mục, không phải tiền trên mỗi khách. Trục ngang chia hiệu thành các khoảng nghìn đồng. Mỗi khoảng nhận đầu trái, loại đầu phải.',
     'Khoảng t hai phía có 99 bậc tự do và p bằng 0,0003188. Cả hai đầu khoảng đều dương trong cơ chế sinh mẫu đã quy định.',
     'Trung vị là 6.853,38 đồng. Phân vị 10% là âm 11.773,60 đồng. Bốn danh mục có hiệu thấp hơn âm 20.000 đồng, cần xem cả phần đuôi trước khi ra quyết định.',
     'Khoảng này đo bất định của trung bình mô phỏng. Nó không dự báo chắc chắn từng chiến dịch và không đo tác động trên khách hàng thực.'],
    [ev+', phần mở đầu. dispatch/evidence/summary.json, statistics.primary.',field+', trung bình bốn hiệu mỗi danh mục rồi đếm theo khoảng. quality/dispatch_stats/verify.R, t.test.']);
  label(s,'Panel heading','Số danh mục theo chênh lệch cuối kỳ (nghìn đồng)',pos(61,171,741,48),18,navy,true);
  bars(s,['Dưới −20','−20 tới 0','0 tới 20','20 tới 40','Từ 40'],[{name:'Số danh mục',values:proof.hist,fill:green}],
    60,15,field+', trung bình bốn hiệu mỗi hạt. Khoảng trái đóng, phải mở. Đơn vị trên trục ngang là nghìn đồng.',
    pos(50,230,721,340),'Khoảng chênh lệch (nghìn đồng)');
  paragraph(s,811,173,394,'Khoảng tin cậy 95%','Từ +3.274,73 đến +10.716,41 đồng cho hiệu trung bình theo cơ chế mô phỏng.');
  paragraph(s,811,387,394,'Danh mục thua','Phân vị 10% là −11.773,60 đồng. Mức tăng trung bình vẫn đi kèm rủi ro thua ở từng danh mục.');
}

// 11
{
  const s=page('Khi chỉ chặn liên hệ, lợi thế dự báo đổi dấu',
    'Mỗi tình huống có 100 cặp. Lấy điểm của lịch tính phí khi xếp trừ điểm đối chứng',
    'Nguồn từ '+report+', bảng Chênh lệch theo tình huống.',
    ['Khi chỉ chặn liên hệ, ứng viên thắng 53 lượt nhưng hiệu trung bình cuối kỳ vẫn âm. Số lần thắng không cho biết độ lớn của các khoản thua.',
     'Đảo chiều là lúc hiệu dự báo dương và hiệu cuối kỳ âm. Tổng bốn nhóm có 138 lần như vậy. Phân tích từng nhóm mang tính mô tả.',
     'Trường hợp cắt quỹ có mức tăng trung bình lớn nhất, song vẫn thua 29 lượt. Không dùng riêng nhóm này làm kết luận chính.'],
    [ev+', mục Chênh lệch theo tình huống.',field+', score, realized và reference.']);
  const names=['Vắng người','Chặn liên hệ','Quỹ còn 75%','Kết hợp'];
  table(s,[['Tình huống','Dự báo (đ)','Cuối kỳ (đ)'],...sc.map((r,i)=>[names[i],signed(r.plan,2),signed(r.net,2)])],
    [194,170,170],{top:217,header:60,row:70,numeric:[1,2],bodyPt:15.5,headerPt:15,negative:[2]});
  label(s,'Panel heading','Số lượt dự báo tăng nhưng cuối kỳ giảm',pos(635,162,581,46),18,navy,true);
  bars(s,names,[{name:'Đảo chiều (lượt)',values:sc.map(x=>x.reversals),fill:palette.chartAmber}],
    60,15,field+', đếm score cao hơn và realized thấp hơn đối chứng trong mỗi nhóm 100 lượt.',pos(623,220,598,340),'Tình huống');
  closing(s,'Có 138 lần đảo chiều trong 400 lượt. Các so sánh theo từng tình huống chỉ dùng để mô tả.',575);
}
// 12
{
  const s=page('Nếu bỏ phí đổi lịch, lợi thế trung bình biến mất',
    'Giữ nguyên mọi lịch và đối chứng. Chỉ thay mức phí khi chấm lại kết quả cuối kỳ',
    'Nguồn từ '+report+', phần độ nhạy theo phí.',
    ['Trước phí xáo trộn, ứng viên thấp hơn 3.561,31 đồng mỗi danh mục. Ứng viên tiết kiệm 10.556,88 đồng phí đổi theo giả định, đưa mức chênh lệch ròng lên 6.995,57 đồng.',
     'Gọi k là hệ số nhân chung cho ba loại phí. Chênh lệch bằng phần trước phí cộng k nhân phần tiết kiệm phí. Lấy số chưa làm tròn để tìm hệ số hòa vốn.',
     'Mốc này chỉ áp dụng khi giữ nguyên lịch. Nếu chạy lại bộ tối ưu với giá mới, các lịch và đối chứng có thể đổi. Cần đo thời gian bàn giao, hủy và sửa đề xuất trước khi đề xuất thử nghiệm.'],
    [ev+', mục Điều gì xảy ra nếu phí thay đổi bị định giá sai?','dispatch/evidence/summary.json, statistics.scenarios, free, double và delta.mean.']);
  table(s,[['Mức phí khi chấm','Chênh lệch (đồng)'],['Miễn phí',signed(proof.free,2)],
    ['Theo giả định',signed(primary.mean,2)],['Gấp đôi',signed(proof.double,2)]],
    [316,283],{top:184,header:63,row:81,numeric:[1],highlight:[2],negative:[1]});
  hero(s,739,164,464,'33,73%','mức phí giả định là điểm hòa vốn',
    'Trước phí đổi, ứng viên kém 3.561,31 đồng. Theo mức phí gốc, lịch này tiết kiệm 10.556,88 đồng phí đổi.');
  closing(s,'Việc cần làm trước khi thử ngoài mô phỏng là đo chi phí hủy, sửa đề xuất và chuyển người.',548);
}
// 13
{
  const s=page('Lần thua lớn nhất đến từ đâu?',
    'Hai lượt cực trị dưới đây dùng cùng đối chứng lập từ đầu. Đơn vị là đồng trên cả danh mục',
    'Nguồn từ '+report+', bảng Hai kết quả cực trị.',
    ['Đây là hai lượt chọn sau khi đo để kiểm phép tính, không phải hai danh mục trung bình. Cả hai đều có lợi thế dự báo và tiết kiệm phí đổi.',
     'Lượt thua có lợi ích gộp giảm 63.797 đồng và thực chi tăng 200.989 đồng. Dù tiết kiệm 53.900 đồng phí đổi, chênh lệch vẫn là âm 210.886 đồng.',
     'Lượt thắng tăng lợi ích gộp và giảm cả hai khoản chi. Khi giải thích kết quả, luôn đọc dấu theo quy tắc lấy chênh lệch lợi ích trừ chênh lệch chi và trừ chênh lệch phí.'],
    [ev+', mục Hai kết quả cực trị.',field+', hạt 1076052039 ở contraction và 1475142021 ở combined, candidate so với rebuild.']);
  table(s,[['Chênh lệch','Quỹ còn 75%','Kết hợp'],
    ['Điểm dự báo','+30.518','+15.784'],['Lợi ích gộp','−63.797','+92.020'],
    ['Thực chi','+200.989','−71.601'],['Phí đổi lịch','−53.900','−26.400'],['Giá trị cuối kỳ','−210.886','+190.021']],
    [251,196,195],{top:173,header:55,row:63,numeric:[1,2],highlight:[5],bodyPt:16});
  hero(s,753,159,452,'+200.989 đ','thực chi tăng ở lượt thua',
    'Lợi ích gộp cũng giảm. Khoản tiết kiệm 53.900 đồng phí đổi lịch chỉ bù được một phần.',brown,41);
}
// 14
{
  const s=page('Kiểm lại lịch và kết quả bằng cách nào?',
    'Bộ kiểm từng quyết định và phép tính lại thống kê bằng R trả lời hai câu hỏi khác nhau',
    'Nguồn từ biên bản đối soát chiến dịch và báo cáo kiểm điểm số điều phối bằng R.',
    ['Bộ kiểm đọc lịch đã lưu, dựng lại giới hạn, xác nhận người đủ điều kiện và duyệt từng cặp để tính cận. Không gọi lại bộ tối ưu trong phép đối soát này. Một số hàm sinh và kiểm của P02 đến P04 vẫn dùng chung.',
     'Trên tập phát triển, 116 kiểm thử đã qua. Các ca làm sai gồm tính phí cho việc buộc phải hủy, sửa một đồng, thay trạng thái và chọn sau khi biết kết quả.',
     'Chương trình R sắp lại các dòng, tự chọn đối chứng theo dự báo và tính khoảng t theo 100 cụm. Đây là hai cách tính trong cùng dự án. Hai phân tích độ nhạy dùng lại dữ liệu.',
     'Khi bỏ lần lượt từng danh mục, 100 ước lượng trung bình nằm trong khoảng 6.141,67 đến 7.641,02 đồng. Điều này không giải quyết bất định về mức phí hay nhu cầu ngoài mô phỏng.'],
    ['quality/replan/README.md, mục Kiểm gì và Phạm vi xác minh.','quality/dispatch_stats/verify.R, hàm describe, t.test, bootstrap và bỏ từng danh mục. quality/dispatch_stats/README.md, kết quả R 4.6.2.']);
  table(s,[['Câu hỏi','Phép kiểm','Bằng chứng'],
    ['Lịch có hợp lệ?','Dựng lại điều kiện, phút, quỹ, phí và cận theo từng người.','192 lịch khớp trong 32 lượt phát triển.'],
    ['Có chọn theo kết quả?','Chọn lại đối chứng bằng dự báo trước khi tính hiệu.','Mã R đối chiếu 2.400 dòng và kiểm lại khoảng t.'],
    ['Kết quả có nhạy với mẫu?','Lấy mẫu lại 20.000 lần theo danh mục, giữ cả bốn biến động.','Khoảng phân vị 95% từ 3.360,61 đến 10.666,45 đồng.']],
    [304,428,424],{top:170,header:58,row:112,bodyPt:16.5});
  closing(s,'Các phép kiểm dùng lại dữ liệu. Chúng chưa xác nhận tác động với khách hàng thật.',575);
}
// 15
{
  const s=page('Nên chốt lịch hay tạm dừng?',
    'Nếu chưa đo được chi phí đổi lịch, hãy ghi lý do tạm dừng trước khi cân nhắc thử nghiệm',
    'Nguồn từ Bàn điều phối, phần Diễn tập trong ba phút và Giới hạn của bằng chứng.',
    ['Với một phần tư mức phí giả định và lịch cố định, chênh lệch còn âm 922,09 đồng. Không dùng mốc này để dự báo kết quả nếu tối ưu lại.',
     'Ở vai trò nghiệp vụ, tôi đề nghị diễn tập trước. Xác minh quyền liên hệ, đo thời gian sửa việc và chi phí nhân sự. Khi có mức phí mới, chạy lại cả ứng viên lẫn đối chứng.',
     'Mở Bàn điều phối bằng python -m desk trên môi trường Python 3.10. Chọn 3701 và Kết hợp, so hai lịch, ghi lý do rồi chốt hoặc dừng. Chạy python -m desk.receipt với tệp JSON đã xuất để kiểm lại.',
     'Khi phỏng vấn, hãy nói rõ phần mình trực tiếp thực hiện. Có thể trình bày cách mô hình hóa chi phí đổi lịch, cách kiểm cận số nguyên và lý do dùng 100 đơn vị suy luận.',
     'Nếu được hỏi vì sao không chọn lịch có điểm cuối kỳ cao nhất, hãy giải thích thời điểm mở thông tin. Dùng lại nhãn đã mở để chọn lịch sẽ làm thiên lệch phép đánh giá.'],
    ['desk/README.md, các mục Diễn tập trong ba phút và Đọc lại hồ sơ tải xuống.',
      'dispatch/PROTOCOL.md, mục Kết quả và giới hạn. dispatch/CONTRACT.md, phần đầu vào và chứng nhận.']);
  paragraph(s,61,185,515,'Với người phụ trách nghiệp vụ',
    'Chọn ca 3701, tình huống Kết hợp. Kiểm tra 16 việc phải hủy và phí bàn giao trước khi chốt lịch.',166);
  paragraph(s,660,185,535,'Khi bảo vệ dự án trong CV',
    'Giải thích cách chọn đối chứng mà không nhìn trước kết quả. Dùng ca 3701 để chỉ ra giới hạn của cận dự báo.',166);
  label(s,'Decision question','Nếu chi phí đổi lịch chỉ bằng một phần tư giả định,\nbạn sẽ kiểm tra điều gì trước khi triển khai?',pos(60,406,1160,130),27,green,true);
  closing(s,'Bàn điều phối chỉ diễn tập. Khi tạm dừng, hệ thống lưu lý do và không chấm điểm việc chờ.',565);
}

// Stage and validate a fresh package. Never replace an existing published deck.
const revision=process.argv[2];
assert.match(revision || '', /^[a-z0-9_-]{1,24}$/);
const staging=resolve(TMP_DIR,revision);
await mkdir(staging,{recursive:true});
const candidatePath=join(staging,'candidate.pptx');
await mkdir(join(staging,'output'),{recursive:true});
const finalPath=join(staging,'output','Dispatch_Brief.pptx');
assert.equal(slideNo(),16);
assert.deepEqual(chartOwners,[9,11,12]);
assert.deepEqual(tableOwners,[2,3,4,5,6,7,10,12,13,14,15]);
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
  maxTotalSlideCount:16,nativeChartContracts:['11:1:count-distribution'],requiredNativeTableOwnerSlides:tableOwners,
  requiredNativeChartOwnerSlides:chartOwners,
  workspaceDir:resolve(TMP_DIR),candidatePath,finalPath,pythonExecutable:RUNTIME_PYTHON,
  sourcePresentationPath:join(root,'reports/dispatch/slides/Dispatch_Brief.pptx'),
  integrityValidatorPath:join(lib,'inspect_presentation_package_integrity.py'),
  layoutValidatorPath:join(lib,'inspect_presentation_layout_geometry.py'),
  layoutArgs:['--cover-role','preserve','--expected-slide-size-emu','12192000,6858000','--validate-bullet-geometry',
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
