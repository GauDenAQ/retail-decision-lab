// Create an independent editable presentation using the repository's report conventions.
import fs from 'node:fs/promises';
import path from 'node:path';
import {pathToFileURL, fileURLToPath} from 'node:url';
import assert from 'node:assert/strict';
import {execFileSync} from 'node:child_process';
import {createHash} from 'node:crypto';

const here=path.dirname(fileURLToPath(import.meta.url));
const {SKILL_DIR,RUNTIME_NODE_MODULES,RUNTIME_PYTHON}=process.env;
for(const dir of [SKILL_DIR,RUNTIME_NODE_MODULES,RUNTIME_PYTHON])assert(dir && path.isAbsolute(dir));
const run=(script,...args)=>execFileSync(RUNTIME_PYTHON,[
  '-B','-S','-X','utf8',path.join(here,script),...args
],{encoding:'utf8'});
const data=JSON.parse(run('evidence.py','--json'));
const {notice,portfolio:P,appointments:R,scale:L,atm:A,paths}=data;
const helper=path.join(SKILL_DIR,'container_tools');
const api=(base,rel)=>import(pathToFileURL(path.join(base,rel)));
const {Presentation,PresentationFile}=await api(RUNTIME_NODE_MODULES,'@oai/artifact-tool/dist/artifact_tool.mjs');
const {resolvePresentationFont,applyPresentationChartFont,makeSpeakerNotesParagraphs,
  finalizePresentation}=await api(helper,'artifact_tool_utils.mjs');
const {addSlideNumber,defineLayoutSlot,fillLayoutSlot}=await api(helper,'native_layout_slots.mjs');
const folder=path.join(here,'.cache');
await fs.mkdir(folder,{recursive:true});
const workspaceDir=await fs.mkdtemp(path.join(folder,'review-'));
const output=path.join(workspaceDir,'final');
await fs.mkdir(output);
console.log(workspaceDir);
const font=resolvePresentationFont({fontFamily:'Arial'});
const fontPolicy={basis:'design',families:[font]};
const requirements={
  maxTotalSlideCount:13, requestedContentSlideCount:11,
  requiredNativeTableOwnerSlides:[2,4,6,7,9,10],
  requiredNativeChartOwnerSlides:[5,8,11],
  nativeChartContracts:['5:1:count-distribution','8:1:count-distribution'],
};
const deck=Presentation.create({slideSize:{width:1280,height:720}});
const navy='#112D43',ink='#19364A',teal='#00695A',rust='#A43E1C',faded='#425C6D',
      mint='#91EBD0',white='#FFFFFF',light='#E0F4ED',paper='#EFF4F7',
      tint='#FCE9DD',none={style:'solid',fill:'none',width:0};
const rect=(left,top,width,height)=>({left,top,width,height});
const style=(size,color,bold=false,alignment='left',verticalAlignment='middle')=>({
  typeface:font,fontSize:size+'pt',color,bold,alignment,verticalAlignment,
  insets:0,autoFit:'none',wrap:'square'
});
const pageData=[];
const owners=new WeakMap();
const num=(v,p=0)=>new Intl.NumberFormat('vi-VN',{minimumFractionDigits:p,maximumFractionDigits:p}).format(v).replace('-','−');
const plus=(v,p=0)=>(v>0?'+':'')+num(v,p);
const pct=(v,p)=>num(v,p)+'%';
function text(s,name,x,y,w,h,value,size,color=ink,bold=false,align='left'){
  if(['Title','Subtitle','Panel heading'].includes(name))assert(!value.endsWith('.'));
  const shape=s.shapes.add({geometry:'textbox',name,position:rect(x,y,w,h),fill:'none',line:none});
  shape.text=value;
  shape.text.style=style(size,color,bold,align);
  if(owners.has(s))owners.get(s).text.push(value);
  return shape;
}
function section(cover){
  const mast=deck.masters.add(cover?'Trang bìa':'Nội dung');
  const layout=deck.layouts.add(cover?'Bìa báo cáo danh mục':'Trình bày quyết định');
  layout.setParentLayoutId(mast.id);
  text(mast,'Thông báo mô phỏng',60,669,1112,30,notice,11,cover?'#DCEDF2':faded);
  if(!cover)addSlideNumber(mast,{position:rect(1173,668,47,31),style:style(12,navy,true,'right')});
  const title=defineLayoutSlot(layout,{type:'title',index:0,name:'Title',
    position:cover?rect(60,180,1170,206):rect(60,31,1160,67),
    style:style(cover?52:32,cover?white:navy,true)});
  const sub=defineLayoutSlot(layout,{type:'subtitle',index:1,name:'Subtitle',
    position:cover?rect(62,427,1146,110):rect(61,111,1155,77),
    style:style(cover?23:18,cover?mint:faded,false,'left','top')});
  return {layout,title,sub};
}
const cover=section(true),body=section(false);
function page(seconds,title,subtitle,cues,refs){
  const front=pageData.length===0, template=front?cover:body;
  assert(!title.endsWith('.')&&!subtitle.endsWith('.'));
  const s=deck.slides.add({layoutId:template.layout.id});
  s.background.fill=front?navy:white;
  fillLayoutSlot(s,template.title,title);
  fillLayoutSlot(s,template.sub,subtitle);
  const sources=refs.map(([key,locator])=>{
    assert(paths[key]);return paths[key]+' ('+locator+')';
  });
  s.speakerNotes.text=makeSpeakerNotesParagraphs({cues,sources});
  pageData.push({page:pageData.length+1,seconds,title,subtitle,cues,sources,text:[],tables:[],charts:[]});
  owners.set(s,pageData.at(-1));
  return s;
}


function table(s,top,widths,rows,heights,opts={}){
  const {left=60,focus=-1,alignLeft=[0],size=17,hot=[],header=15.5}=opts;
  const total=a=>a.reduce((x,y)=>x+y,0);
  assert(rows.every(row=>row.length===widths.length)&&rows.length===heights.length);
  const t=s.tables.add({rows:rows.length,columns:widths.length,left,top,
    width:total(widths),height:total(heights),columnWidths:widths,values:rows});
  t.styleOptions={headerRow:false,bandedRows:false,firstColumn:false,lastColumn:false,
    bandedColumns:false,totalRow:false};
  t.borders.assign({style:'solid',fill:'#FFFFFF',width:1.5});
  rows.forEach((r,i)=>{
    t.rows[i].height=heights[i];
    r.forEach((v,j)=>{
      const cell=t.getCell(i,j);
      const accent=hot.some(([ri,cj])=>ri===i&&cj===j);
      cell.fill=accent?tint:!i?navy:i===focus?light:i%2?paper:'#F8FAFB';
      cell.margins={top:3,bottom:3,left:15,right:15};
      cell.anchor='center';
      cell.text.style=style(i?size:header,accent?rust:!i?white:i===focus?teal:ink,accent||!i||i===focus,
        alignLeft.includes(j)?'left':'right');
    });
  });
  pageData.at(-1).tables.push(rows);
}
function plot(s,labels,values,name,category,source,max,step,colors={}){
  const chart=s.charts.add('bar',{
    position:rect(51,227,707,362),categories:labels,
    barOptions:{direction:'column',grouping:'clustered',gapWidth:69},
    series:[{name,values,fill:teal,valuesFormatCode:'0'}],hasLegend:false,
    dataLabels:{showLegendKey:false,showCategoryName:false,showSeriesName:false,showValue:true,
      showPercent:false,showBubbleSize:false,numberFormatCode:'0',numberFormatSourceLinked:false,
      position:'outEnd',textStyle:{fontSize:'15.5pt',bold:true,fill:navy}},
    xAxis:{textStyle:{fontSize:'14pt',fill:ink}},
    yAxis:{min:0,max,majorUnit:step,numberFormatCode:'0',textStyle:{fontSize:'12pt',fill:faded},
      majorGridlines:{style:'solid',fill:'#D5E2EA',width:1}},
  });
  const points=Object.entries(colors).map(([k,v])=>({idx:Number(k),fill:v}));
  if(points.length)chart.series.getItemAt(0).apply({name,points});
  applyPresentationChartFont(chart,{fontFamily:font});
  pageData.at(-1).charts.push({labels,values,name,category,source});
}
const heading=(s,x,y,w,label)=>text(s,'Panel heading',x,y,w,42,label,15.5,navy,true);
const detail=(s,x,y,w,h,str,sz=18)=>text(s,'Diễn giải',x,y,w,h,str,sz);
const summary=(s,str,y=530,h=96,sz=18)=>text(s,'Nhận định',61,y,1157,h,str,sz,teal,true);
function side(s,top,metric,explanation,color=teal){
  text(s,'Chỉ số',803,top,414,60,metric,29,color,true);
  detail(s,803,top+61,414,114,explanation,17);
}
function statement(s,y,heading,explanation){
  text(s,'Panel heading',60,y,332,82,heading,21,navy,true);
  detail(s,414,y-9,798,103,explanation,18);
}
let s=page(25,'Khi nào nên thay lịch\ntrong ngân hàng bán lẻ?',
  'Ba tình huống mô phỏng về lịch hẹn, ngân sách liên hệ và tiếp quỹ ATM',
  ['Đề nghị nhóm chọn một quy tắc để kiểm tra thêm mà chưa tác động đến khách hàng. Tôi ưu tiên thử giữ hẹn khi nhân viên nghỉ giữa ca.',
   'Hai tình huống còn lại cho thấy cách nhận ra một cải thiện nhỏ hoặc rủi ro tập trung ở từng điểm phục vụ.'],
  [['index','summary, projects P01, P07, P13'],['summary','primary'],['scale','stages'],['atm','summary']]);
text(s,'Tên dự án',62,76,1154,46,'RETAIL DECISION LAB',18,mint,true);

s=page(55,'11 đề xuất vượt đối chứng tốt nhất theo bài',
  'Cả 16 đề tài qua kiểm tra kỹ thuật trên 100 cặp đề tài và hạt mô phỏng',
  ['Bốn đề tài đầu có 10 hạt mỗi bài, 12 bài sau có 5 hạt mỗi bài. Tổng cộng có 100 cặp đề tài và hạt, với 335 phương án, kể cả đối chứng.',
   'Dòng giữa chọn một đối chứng cố định có điểm trung bình cao nhất sau khi xem mẫu. Dòng cuối chọn lại sau mỗi kết quả. Người lập lịch không có quyền nhìn trước như vậy.',
   'Đọc theo cột số đề tài, không cộng điểm khác đơn vị. Ở P14, ưu thế 0,8 khách mỗi ngày chuyển thành hòa ở dòng cuối.'],
  [['index','summary, projects[].runs[].scores, means, paired, validation, technical']]);
const labels=['Quy tắc ban đầu','Đối chứng có trung bình cao nhất từng bài','Đối chứng tốt nhất trên từng hạt'];
table(s,204,[584,180,170,226],[
  ['Mốc so sánh','Cao hơn','Bằng nhau','Thấp hơn'],
  ...P.signs.map((a,i)=>[labels[i],...a.map(String)])
],[63,82,82,82],{focus:2,size:17.5,header:16});
summary(s,'Dòng giữa so điểm trung bình với một đối chứng cố định cho mỗi bài. Dòng cuối chọn lại đối chứng sau khi biết kết quả từng hạt.',534,93,18);


s=page(55,'P07 dùng 1.024 ca mới sau khi đợt đầu dừng',
  'Đến phút 125, mỗi vùng có một người xin nghỉ. Trưởng ca chọn một trong bốn lịch cho việc còn lại',
  ['Mỗi ca dài 360 phút, có 144 hồ sơ, 12 chuyên viên và 4 vùng. Người xin nghỉ hoàn tất việc đang làm. Nhóm dùng 30 hạt phát triển để xây dựng giả thuyết ban đầu.',
   'Đợt số 31 báo lỗi ở chỉ số 330 khi lập lịch. Chưa đủ thông tin để quy nguyên nhân cho một bộ giải cụ thể. Nhóm không chấm tiếp hoặc cứu riêng 330 lịch đầu.',
   'Đợt số 32 dùng phiên bản 2. Khi bộ giải dừng ở giới hạn, chỉ nhận nghiệm thỏa các phép kiểm đã định. Có một vùng như vậy ở ca 528. Điều này chưa chứng minh lịch tối ưu.',
   'R30 so lợi thế kỳ vọng của từng lịch với lịch theo hạn hoàn tất. Với mỗi lịch, lấy mức thấp hơn dưới hai giả thuyết thời lượng, rồi chọn lịch có mức này lớn nhất.'],
  [['protocol','Câu hỏi và tiền sử, Vì sao đăng ký lại, Đối chứng, điểm và hậu quả của lỡ hẹn'],
   ['incident','Đợt thứ nhất, 330 bản ghi trước lỗi và 0 bản ghi chấm điểm'],
   ['exclude','Toàn bộ danh sách loại trừ'],['plan','Danh sách mới'],['manifest','count, seal'],['check','status4']]);
statement(s,186,'30 hạt phát triển',
  'Nhóm thử nhiều cách quy đổi chi phí lỡ hẹn rồi chọn một quy tắc để kiểm định trên mẫu mới.');
statement(s,326,'Đợt đầu dừng',
  'Lệnh lập lịch báo lỗi sau 330 bản ghi. Nhóm chưa chấm ca nào và loại toàn bộ danh sách của đợt này.');
statement(s,465,'Đợt hai chốt lịch',
  'Nhóm chốt quy tắc và lưu đủ 1.024 lựa chọn trước khi tính điểm. Mỗi ca dùng cùng thời lượng thực hiện để so các lịch.');
summary(s,'R30 chọn lịch có lợi thế kỳ vọng cao nhất theo giả thuyết bất lợi hơn về thời lượng.',586,55,17.5);

s=page(60,'P07 đạt cả hai điều kiện về giữ hẹn',
  'R30 trừ 14.000 đồng cho mỗi hẹn không phục vụ hoặc bắt đầu trễ hơn 30 phút so với giờ hẹn gốc',
  ['Chỉ đếm các hẹn gốc chưa bắt đầu tại lúc chốt. Đến đúng ngưỡng 30 phút không tính. Trễ giờ bắt đầu khác với trễ hạn hoàn tất.',
   'R30 cho phép giữ lịch theo hạn. Điểm quy đổi bằng điểm toàn ca trừ 14.000 đồng nhân số hẹn bất lợi. Mức phạt có thể trùng một phần chi phí sẵn có và chưa đo lợi nhuận.',
   'Đo hiệu R30 trừ đối chứng trên đủ 1.024 ca gồm 546 ca bằng điểm. Với từng dãy hiệu, lấy trung bình cộng hoặc trừ 1,6463444953385555 lần độ lệch chuẩn mẫu chia 32.',
   'Mỗi cận một phía xấp xỉ 95% riêng. Không suy ra mức bao phủ đồng thời 95%. Chỉ quy tắc R30 được dùng để kết luận.'],
  [['protocol','Hai điều kiện chính bắt buộc'],['shifts','policy=R30, d_utility, d_bad'],
   ['summary','primary, policies.R30'],['check','verified, audited']]);
heading(s,60,190,1160,'HIỆU TRUNG BÌNH MỖI CA SO VỚI LỊCH THEO HẠN HOÀN TẤT');
table(s,250,[367,234,282,277],[
  ['Chỉ tiêu','Chênh lệch','Cận một phía 95%','Điều kiện đạt'],
  ['Điểm quy đổi (đồng)',plus(R.gain,2),plus(R.lo,2),'Cận dưới > 0'],
  ['Số hẹn bất lợi',plus(R.bad,3),plus(R.hi,3),'Cận trên ≤ 0'],
],[67,86,86],{size:17,focus:1,alignLeft:[0,3]});
summary(s,'Trong '+num(R.totals[0])+' hẹn gốc chưa bắt đầu, số hẹn bất lợi giảm từ '+num(R.totals[1])+
  ' xuống '+num(R.totals[2])+'. Hai điều kiện chỉ xét trung bình, từng ca vẫn có thể xấu đi.',516,110,18);

s=page(45,'Có 54 ca tăng điểm nhưng thêm hẹn bất lợi',
  'Trong 1.024 ca, R30 tăng điểm quy đổi ở 313 ca, giữ nguyên ở 546 ca và giảm ở 165 ca',
  ['Biểu đồ chỉ lấy 313 ca tăng điểm sau quy đổi. Nếu lấy điểm toàn ca trước khi trừ phí bổ sung, số ca vừa tăng điểm vừa thêm hẹn bất lợi là 71.',
   'Ví dụ chọn sau khi chấm, lấy chỉ số đầu tiên có số hẹn bất lợi tăng nhiều nhất trong nhóm tăng điểm. Đánh số từ 0. Ca 824 có thêm bốn hẹn bắt đầu trễ và số hủy không đổi.',
   'Không chọn lại lịch sau khi biết kết quả. Nếu cần hạn chế thiệt hại từng ca, phải đặt điều kiện mới trước đợt thử tiếp theo.'],
  [['shifts','R30, d_utility > 0, phân nhóm theo d_bad, ví dụ index=824'],
   ['summary','policies.R30.gain_but_more_bad, d_utility']]);
heading(s,60,175,705,'SỐ CA TĂNG ĐIỂM THEO BIẾN ĐỘNG HẸN BẤT LỢI');
plot(s,['Ít hơn','Không đổi','Nhiều hơn'],R.chart,'Số ca tăng điểm quy đổi','Số hẹn bất lợi so với lịch theo hạn',
     paths.shifts+' (R30, d_utility > 0, nhóm theo dấu của d_bad).',250,50,{1:'#7191A5',2:rust});
side(s,188,'Ca số '+R.example.index,
  'Lịch mới có '+R.example.bad+' hẹn bất lợi, nhiều hơn lịch theo hạn '+R.example.d_bad+' hẹn. Điểm gốc tăng '+num(R.example.d_score)+' đồng.',navy);
side(s,398,plus(R.example.d_utility)+' đồng',
  'Điểm quy đổi vẫn tăng sau khi trừ thêm '+num(R.example.d_bad*R.example.fee)+' đồng cho bốn hẹn trễ.',rust);


s=page(50,'P01 chỉ kiểm định trên 30 ca ở quy mô 100.000 hồ sơ',
  'Nhóm so lịch liên hệ hai lượt với lịch gốc. Hai quy mô lớn hơn dùng lại mẫu để thử tải',
  ['Mỗi hồ sơ nhận tối đa một đề xuất từ danh mục 50 sản phẩm. So lịch hai lượt với lịch ban đầu trên cùng hồ sơ và trước khi áp dụng phương án dự phòng.',
   'Một ca đạt khi khoảng cận ban đầu dương, khoảng mới giảm ít nhất 20% và giá trị lịch khả thi không giảm. Đủ 30 ca đạt, vượt mốc 20 ca đã định.',
   'Dưới giả thuyết nhiều nhất nửa miền hạt đạt và cách rút đều không hoàn lại, xác suất đuôi một phía xấp xỉ 9,31 nhân 10 mũ âm 10. Đây chỉ là phép kiểm tiêu chí toán học.',
   'Mỗi dòng là trung bình tỷ lệ riêng của các ca. Một triệu dùng ba vị trí đầu. Mười triệu dùng vị trí đầu tiên. Không cộng gộp thành 34 lần độc lập.'],
  [['scalerule','Mẫu lồng và tiêu chí G0, G1'],['rows','stage, lower_gain_pct, gap_reduction_pct'],
   ['scale','primary, cases'],['scalecheck','primary, verified']]);
table(s,201,[257,260,309,334],[
  ['Hồ sơ mỗi ca','Mục đích','Giá trị dự báo tăng','Khoảng cận giảm'],
  ...L.stages.map((g,i)=>[num(g.size),['30 ca kiểm định','3 ca thử tải','1 ca thử tải'][i],pct(g.gain,7),pct(g.gap,4)])
],[65,78,78,78],{alignLeft:[0,1],focus:1,header:15.5});
summary(s,'Cả 30 ca kiểm định đều thu hẹp khoảng cận ít nhất 20% và giữ hoặc tăng giá trị dự báo. Chưa đo phản hồi thực tế của khách hàng.',531,98);

s=page(55,'Giá trị dự báo chỉ tăng 0,0052732% ở ca 10 triệu hồ sơ',
  'Khoảng cận bằng cận trên trừ giá trị lịch khả thi. Chưa chắc có lịch đạt cận trên',
  ['Giá trị lịch khả thi là cận dưới trong mô hình dự báo. Cận trên là mức không thể vượt theo chứng nhận, có thể chưa đạt được.',
   'Lấy 905.026 chia cho 17.162.716.787 để đo mức tăng giá trị. Lấy 930.942 chia cho 989.519 để đo mức thu hẹp khoảng cận. Phần thu hẹp gồm 905.026 và 25.916 đồng.',
   'Khoảng cận còn 58.577 đồng theo cách quy tròn đã khóa. Chưa chứng minh tối ưu toàn cục hay lợi ích tài chính thực tế.',
   'Ca thử tải này ghi nhận 2.992,33 giây tính vào hạn, gồm kiểm cuối. Bộ nhớ quá trình đạt đỉnh 167,891 MiB. Đây là một lần đo trên máy tham chiếu.'],
  [['rows','stage=10m, L0_vnd, U0_vnd, Lpooled_vnd, Unested_vnd, G0_vnd, G1_vnd'],
   ['scale','cases 10m, metrics, resources, charged_s'],['claims','stages.10m']]);
table(s,205,[309,280,284,287],[
  ['Đồng mô phỏng','Lịch gốc','Lịch hai lượt','Thay đổi'],
  ['Giá trị dự báo',num(L.l0),num(L.l1),plus(L.l1-L.l0)],
  ['Cận trên',num(L.u0),num(L.u1),plus(L.u1-L.u0)],
  ['Khoảng cận',num(L.g0),num(L.g1),plus(L.g1-L.g0)]
],[64,81,81,81],{focus:1,size:17.5,header:16});
summary(s,'Khoảng cận giảm '+pct(L.stages[2].gap,4)+'. Trong '+num(L.g0-L.g1)+' đồng thu hẹp, lịch mới đóng góp '+
        num(L.l1-L.l0)+' đồng và cận trên giảm '+num(L.u0-L.u1)+' đồng.',536,91);

s=page(40,'Lịch chỉ giữ trần cuối kỳ vượt quỹ ở 392 khối',
  'Giá trị dự báo tăng thêm 9.346 đồng so với lịch hai lượt giữ trần sau mỗi khối 10.000 hồ sơ',
  ['Mỗi khối gồm 10.000 hồ sơ. Sau mỗi khối, so chi lũy kế với quỹ đã cấp tới thời điểm đó. Biểu đồ đếm số lần kiểm, không cộng các khoản vượt quỹ.',
   'Cả lịch cũ và lịch hai lượt có ràng buộc lũy kế đều giữ trần tại toàn bộ 1.000 lần kiểm. Lịch chỉ giữ trần cuối kỳ vẫn hợp lệ với điều kiện riêng của nó.',
   'Nếu nghiệp vụ không cho phép ứng trước, chỉ so các lịch giữ trần lũy kế, kể cả khi lịch còn lại cho giá trị dự báo cao hơn.'],
  [['scale','ca 10m, over_prefix_blocks, min_signed_prefix_margin, metrics.lower'],
   ['rows','stage=10m, free_over_cash_blocks, free_max_cash_vnd, Lfree_vnd, Lpooled_vnd']]);
heading(s,60,175,715,'SỐ KHỐI THEO MỨC CHI SO VỚI TRẦN LŨY KẾ');
plot(s,['Trong quỹ đã cấp','Vượt quỹ đã cấp'],L.chart,'Số khối','So với trần lũy kế',
     paths.scale+' (10m, blocks và over_prefix_blocks.free).',700,100,{1:rust});
side(s,188,num(L.excess)+' đồng',
  'Mức vượt quỹ lớn nhất tại một lần kiểm. Lịch này vẫn giữ trần tổng chi cuối kỳ.',rust);
side(s,398,'0 lần vượt',
  'Nếu chưa được ứng trước, hãy dùng lịch hai lượt giữ trần lũy kế.');


const methods=['Lịch gốc','Lịch đề xuất','Lịch có dự phòng'];
s=page(45,'P13 đắt hơn lịch tiếp quỹ có dự phòng',
  'Lịch dự phòng giữ các chuyến và nâng mục tiêu tồn thêm tối đa hai bó, tùy sức chứa của máy',
  ['P13 chấm bằng âm tổng chi phí. Đổi dấu để trình bày chi phí dương. Mỗi cột chi phí trên trang này càng thấp càng tốt.',
   'Mỗi lượt gốc gồm 180 máy. Lịch dự phòng nâng mục tiêu nạp thêm hai bó trong giới hạn sức chứa. So trên cùng nhu cầu thực hiện để tránh nhầm tác động của khác mẫu.',
   'Mức tiết kiệm chỉ tồn tại khi so với lịch gốc. Đây là năm lượt của danh mục ban đầu, tách khỏi 32 kỳ phát triển ở hai trang kế.'],
  [['index','projects P13, paired, runs[].scores'],['record','runs[].methods, baseline, solve, buffered'],
   ['atmcode','buffered, tăng mục tiêu tiếp quỹ thêm hai bó trong giới hạn sức chứa']]);
const changes=P.cost.map(x=>P.cost[1]-x);
table(s,201,[353,388,419],[
  ['Lịch đối chiếu','Chi phí (nghìn đồng/kỳ)','Đề xuất trừ lịch đối chiếu'],
  ...methods.map((m,i)=>[m,num(P.cost[i],1),i===1?'0':plus(changes[i],1)])
],[69,78,78,78],{focus:1,hot:[[3,2]],header:15.5,size:18});
summary(s,'Trong cả 5 lượt đánh giá gốc, lịch đề xuất rẻ hơn lịch gốc và đắt hơn lịch dự phòng. Bảng cho biết chi phí trung bình mỗi kỳ.',529,103);

s=page(55,'Chưa cách lập lịch nào đạt cả ba kịch bản nhu cầu',
  '23 phương án dùng lại 32 kỳ phát triển. Mỗi kịch bản cần ít nhất 29 kỳ đạt mức phục vụ 98%',
  ['Một kỳ đạt khi toàn mạng giao ít nhất 98% số bó khách cần. Cả ba kịch bản dùng lại cùng 32 kỳ phát triển, trong đó bốn kỳ đầu đã dùng để chỉnh thiết kế. Không cộng với năm lượt đánh giá gốc.',
   'Lịch mới định giá số tiền còn lại ở ngày 4 và xét cả hai hướng cầu tại ngày 7 sau tuần thấp. Dòng thứ nhất bỏ cả hai thay đổi. Dòng cuối là lịch joint lập từ đầu cho 14 ngày, vẫn cho phép sửa tại các mốc.',
   'Khi cầu gốc, so lịch mới với cấu hình bỏ hai thay đổi cho thêm 6 kỳ đạt. So với lịch joint lại mất 3 kỳ. Khi cầu bật tăng, lịch mới hơn joint 11 kỳ.',
   'Chỉ tiêu 29 trên 32 là điều kiện dừng diễn tập. Đạt chỉ tiêu đó cũng chưa chứng minh xác suất phục vụ ngoài mẫu.'],
  [['pilot','Mốc chốt, lịch đối chiếu và điều kiện dừng'],['atm','summary, p180-w75-c0-s0, p180-w75-c1-s1, joint-180-150'],
   ['pilotcheck','Đối chiếu kết quả trên 32 kỳ']]);
table(s,203,[429,196,292,243],[
  ['Số kỳ đạt trên 32 kỳ','Cầu gốc','Giảm rồi bật tăng','Giảm kéo dài'],
  ...['Bỏ hai điều chỉnh','Lịch mới','Lập từ đầu cho 14 ngày'].map((name,i)=>
      [name,...A.attained.map(v=>num(v[i]))])
],[69,80,80,80],{focus:2,size:18});
summary(s,'Ở mức cầu gốc, lịch mới có thêm 6 kỳ đạt so với phương án bỏ hai điều chỉnh, nhưng kém 3 kỳ so với lịch lập từ đầu cho 14 ngày.',535,95);

const rate=parts=>pct(100*parts[1]/parts[0],3);
s=page(55,'Toàn mạng đạt 98,031%, máy 65 chỉ đạt 74,026%',
  'Kỳ phát triển đầu tiên khi cầu giảm rồi bật tăng, lịch mới giao 11.453 trong 11.683 bó trên 180 máy',
  ['Tỷ lệ mạng lấy tổng số bó giao chia tổng số bó yêu cầu, không lấy trung bình tỷ lệ từng máy. Máy 65 phục vụ 57 trong 77 bó và nằm trong nhóm 5 máy dưới 90%.',
   'Lịch có 604 chuyến tiếp quỹ. Ngày 9, xe nạp thêm 29 bó vào máy đang có 4 bó. Sau khi phục vụ 4 bó, máy còn 29 bó. Ngày 10 và 11 khách rút 14 và 13 bó, nên chỉ còn 2 bó cho ngày 12.',
   'Ngày 12 cần 15 bó và ngày 13 cần 7 bó. Thiếu tổng cộng 20 bó. Sổ chấm biết nhu cầu, còn người lập lịch chỉ biết số đã giao sau mỗi ngày. Không suy ra giờ cạn máy từ số cuối ngày.',
   'Trong cả 23 kỳ đạt trên đường cầu này, luôn có ít nhất một máy dưới mức 90%. Đây là ngưỡng chẩn đoán để xem lại từng máy.'],
  [['p01','scenes.reversal, p180-w75-c1-s1, lịch số 56, máy 65, ngày 9 đến 13 từ 0'],
   ['atm','primary, machines, days'],['pilotcheck','Máy dưới 90% trong các kỳ đạt']]);
heading(s,60,175,710,'SỐ BÓ TIỀN CÒN LẠI CUỐI NGÀY Ở MÁY 65');
plot(s,A.ledger.slice(9).map(x=>'Ngày '+x[0]),A.ledger.slice(9).map(x=>x[5]),
     'Số bó tiền cuối ngày','Ngày trong kỳ, tính từ 0',
     paths.p01+' (máy 65, reversal, p180-w75-c1-s1). Tồn cuối ngày sau khi nạp và phục vụ.',35,5,{2:rust});
side(s,182,num(A.machine[1])+' trên '+num(A.machine[0])+' bó',
  'Máy 65 chỉ giao được 2 trong 15 bó khách yêu cầu ngày 12. Ngày 13, máy thiếu cả 7 bó.',rust);
side(s,395,num(A.below)+' máy dưới 90%',
  'Chỉ nhìn tỷ lệ toàn mạng sẽ bỏ qua các máy còn thiếu tiền trong kỳ này.');
assert.equal(rate(A.network),'98,031%');
assert.equal(rate(A.machine),'74,026%');

s=page(45,'Đề xuất thử P07 song song với lịch hiện hành',
  'Đợt diễn tập dùng dữ liệu mô phỏng mới và có người giám sát. Lịch của khách hàng giữ nguyên',
  ['Ưu tiên P07 vì quy tắc đạt cả hai điều kiện đã đăng ký. Đề xuất chỉ tính lịch đối chiếu và ghi kết quả trên dữ liệu mô phỏng mới. Quyết định thực tế giữ nguyên.',
   'Giới hạn số hẹn bất lợi dự báo là biện pháp mới cần kiểm tra riêng. Chốt cách dự báo và mức giới hạn với trưởng ca trước khi thử. Thử thêm tình huống thời lượng các việc cùng vùng biến động đồng thời. Luật chấm cũ chỉ dùng nhiễu độc lập.',
   'Đây là đề xuất cho vòng tiếp theo. Nếu sửa điều kiện hay quy tắc lựa chọn, cần chốt giao thức mới và đánh giá trên mẫu khác.'],
  [['protocol','Giới hạn của luật thực hiện'],['summary','primary, policies.R30.gain_but_more_bad'],
   ['scale','over_prefix_blocks'],['pilot','Quy tắc dừng ở diễn tập']]);
statement(s,189,'P07 giữ hẹn',
  'Đặt giới hạn cho số hẹn bất lợi dự báo mỗi ca. Nếu vượt, giữ lịch cũ và chuyển trưởng ca xem xét.');
statement(s,330,'P01 liên hệ',
  'Giữ trần chi sau từng khối. Chỉ xét lịch cần ứng trước\nkhi người quản lý đã cho phép dùng vốn sớm.');
statement(s,471,'P13 tiếp quỹ',
  'Rà từng máy dưới 90%. Dừng ở mức diễn tập nếu có\nkịch bản đạt dưới 29 trong 32 kỳ.');
summary(s,'Đề nghị trưởng nhóm chỉ định người có quyền dừng thử và yêu cầu ghi lý do mỗi lần dừng.',586,60,17.5);


assert.equal(pageData.length,12);
const duration=pageData.reduce((a,p)=>a+p.seconds,0);
assert(duration>=480&&duration<=720);
const draft=path.join(workspaceDir,'draft.pptx');
await (await PresentationFile.exportPptx(deck)).save(draft);
const annotated=path.join(workspaceDir,'annotated.pptx');
const receiptPath=path.join(workspaceDir,'validation.json');
const finalPath=path.join(output,'Portfolio_Brief.pptx');
const pages=path.join(workspaceDir,'pages.json');
await fs.writeFile(pages,JSON.stringify(pageData,null,2));
run('workbook.py',draft,annotated,pages,notice);
await finalizePresentation({...requirements,workspaceDir,candidatePath:annotated,finalPath,
  pythonExecutable:RUNTIME_PYTHON,
  integrityValidatorPath:path.join(helper,'inspect_presentation_package_integrity.py'),
  layoutValidatorPath:path.join(helper,'inspect_presentation_layout_geometry.py'),
  layoutArgs:['--expected-slide-size-emu','12192000,6858000','--validate-bullet-geometry',
    ...requirements.requiredNativeTableOwnerSlides.flatMap(i=>['--require-native-table-slide',String(i)])],
  fontPolicy,verifyArtifactToolImport:true,receiptPath});
const sha=bytes=>createHash('sha256').update(bytes).digest('hex');
const manifest={
  notice, scope:'16 đề tài ban đầu và ba nghiên cứu riêng. Chỉ đọc dữ liệu đã lưu.',
  deck_sha256:sha(await fs.readFile(finalPath)),duration_seconds:duration,
  evidence:data, pages:pageData
};
await fs.writeFile(path.join(output,'manifest.json'),JSON.stringify(manifest,null,2)+'\n');
console.log(finalPath);
