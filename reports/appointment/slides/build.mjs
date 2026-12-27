// Local source. Author native text, tables, charts and notes with Artifact Tool.
import fs from 'node:fs/promises';
import path from 'node:path';
import {pathToFileURL} from 'node:url';
import assert from 'node:assert/strict';
import {execFileSync} from 'node:child_process';
import {root,here,notice,sha,sources,paths,pins,arms,summary,independent,detail,main,primary,
        joint,example,low,number as n,signed as sign,percent as pct} from './evidence.mjs';

const {SKILL_DIR,RUNTIME_NODE_MODULES,RUNTIME_PYTHON} = process.env;
for(const dir of [SKILL_DIR,RUNTIME_NODE_MODULES,RUNTIME_PYTHON]) assert(dir && path.isAbsolute(dir));
const helper=path.join(SKILL_DIR,'container_tools');
const api=(base,rel)=>import(pathToFileURL(path.join(base,rel)));
const {Presentation,PresentationFile}=await api(RUNTIME_NODE_MODULES,'@oai/artifact-tool/dist/artifact_tool.mjs');
const {resolvePresentationFont,applyPresentationChartFont,makeSpeakerNotesParagraphs,
  finalizePresentation}=await api(helper,'artifact_tool_utils.mjs');
const {addSlideNumber,defineLayoutSlot,fillLayoutSlot}=await api(helper,'native_layout_slots.mjs');
const folder=path.join(root,'.cache/slides226');
await fs.mkdir(folder,{recursive:true});
const workspaceDir=await fs.mkdtemp(path.join(folder,'review-'));
const output=path.join(workspaceDir,'final');
await fs.mkdir(output);
console.log(workspaceDir);
const font=resolvePresentationFont({fontFamily:'Arial'});
const fontPolicy={basis:'design',families:[font]};
const requirements={requiredNativeTableOwnerSlides:[2,4,6,7,8,9,10,12,13],requiredNativeChartOwnerSlides:[5,11]};
const deck=Presentation.create({slideSize:{width:1280,height:720}});
const navy='#152849', ink='#1B3252', teal='#00665F', rust='#A23C1F', faded='#415B70',
  mint='#95EBD6', white='#FFFFFF', light='#E2F5F1', paper='#F1F5F8', none={style:'solid',fill:'none',width:0};
const rect=(left,top,width,height)=>({left,top,width,height});
const style=(size,color,bold=false,alignment='left')=>({
  typeface:font,fontSize:size+'pt',color,bold,alignment,verticalAlignment:'middle',
  insets:0,autoFit:'none',wrap:'square',
});
const pageData=[],charts=[];
function text(s,name,x,y,w,h,value,size,color=ink,bold=false,align='left'){
  if(['Title','Subtitle','Panel heading'].includes(name)) assert(!value.endsWith('.'));
  const shape=s.shapes.add({geometry:'textbox',name,position:rect(x,y,w,h),fill:'none',line:none});
  shape.text=value; shape.text.style=style(size,color,bold,align);
  return shape;
}
function section(cover){
  const mast=deck.masters.add(cover?'Trang bìa':'Nội dung');
  const layout=deck.layouts.add(cover?'Bìa báo cáo P07':'Nghiên cứu giữ hẹn P07');
  layout.setParentLayoutId(mast.id);
  text(mast,'Thông báo mô phỏng',60,669,1112,30,notice,11,cover?'#DCEDF2':faded);
  if(!cover) addSlideNumber(mast,{position:rect(1173,668,47,31),style:style(12,navy,true,'right')});
  const title=defineLayoutSlot(layout,{type:'title',index:0,name:'Title',
    position:cover?rect(60,193,1170,193):rect(60,38,1160,65),
    style:style(cover?52:32,cover?white:navy,true)});
  const sub=defineLayoutSlot(layout,{type:'subtitle',index:1,name:'Subtitle',
    position:cover?rect(63,424,1140,105):rect(61,112,1156,75),
    style:style(cover?23:17.5,cover?mint:faded)});
  return {layout,title,sub};
}
const cover=section(true),body=section(false);
function page(title,subtitle,cues,refs){
  const front=pageData.length===0;
  const template=front?cover:body;
  assert(!title.endsWith('.')&&!subtitle.endsWith('.'));
  const s=deck.slides.add({layoutId:template.layout.id});
  s.background.fill=front?navy:white;
  fillLayoutSlot(s,template.title,title); fillLayoutSlot(s,template.sub,subtitle);
  const sources=refs.map(([key,locator])=>paths[key]+' · '+locator);
  s.speakerNotes.text=makeSpeakerNotesParagraphs({cues,sources});
  pageData.push({page:pageData.length+1,title,subtitle,cues,sources,tables:[],charts:[]});
  return s;
}
function table(s,top,widths,rows,heights,opts={}){
  const {left=60,focus=-1,alignLeft=[0],size=17,hot=[],header=15.5}=opts;
  const total=a=>a.reduce((x,y)=>x+y,0);
  assert(rows.every(row=>row.length===widths.length)&&rows.length===heights.length);
  const t=s.tables.add({rows:rows.length,columns:widths.length,left,top,width:total(widths),height:total(heights),
    columnWidths:widths,values:rows});
  t.styleOptions={headerRow:false,bandedRows:false,firstColumn:false,lastColumn:false,bandedColumns:false,totalRow:false};
  t.borders.assign({style:'solid',fill:'#FFFFFF',width:1.5});
  rows.forEach((r,i)=>{
    t.rows[i].height=heights[i];
    r.forEach((v,j)=>{
      const cell=t.getCell(i,j);
      const accent=hot.some(([ri,cj])=>ri===i&&cj===j);
      cell.fill=accent?'#FCE9DE':!i?navy:i===focus?light:i%2?paper:'#F8FAFB';
      cell.margins={top:3,bottom:3,left:15,right:15};
      cell.anchor='center';
      cell.text.style=style(i?size:header,accent?rust:!i?white:i===focus?teal:ink,accent||!i||i===focus,
        alignLeft.includes(j)?'left':'right');
    });
  });
  pageData.at(-1).tables.push(rows);
}
function comment(s,value,top=549,height=73,sz=19,color=teal){
  text(s,'Nhận định',61,top,1157,height,value,sz,color,true);
}
function aside(s,x,y,w,value,description,sz=33){
  text(s,'Chỉ số',x,y,w,65,value,sz,teal,true);
  text(s,'Diễn giải',x,y+70,w,104,description,17.5,ink);
}
function plot(s,labels,values,name,source,max,step){
  const chart=s.charts.add('bar',{
    position:rect(54,213,715,373),categories:labels,
    barOptions:{direction:'column',grouping:'clustered',gapWidth:74},
    series:[{name,values,fill:teal,valuesFormatCode:'0'}],hasLegend:false,
    dataLabels:{showLegendKey:false,showCategoryName:false,showSeriesName:false,showValue:true,
      showPercent:false,showBubbleSize:false,numberFormatCode:'0',numberFormatSourceLinked:false,
      position:'outEnd',textStyle:{fontSize:'15pt',bold:true,fill:navy}},
    xAxis:{textStyle:{fontSize:'14pt',fill:ink}},
    yAxis:{min:0,max,majorUnit:step,numberFormatCode:'0',textStyle:{fontSize:'12pt',fill:faded},
      majorGridlines:{style:'solid',fill:'#D5E2EA',width:1}},
  });
  applyPresentationChartFont(chart,{fontFamily:font});
  const info={labels,values,name,source};
  charts.push(info);pageData.at(-1).charts.push(info);
}
const data=k=>['summary',k];
const rows=k=>['csv',k];
const rule=k=>['protocol',k];
const audit=k=>['independent',k];
const protocol=rule('Đối chứng, điểm và hậu quả của lỡ hẹn');
const decision=rule('Hai điều kiện chính bắt buộc');
const N=main.d_bad, U=main.d_utility, S=main.d_score;
const p=main.chosen, r=main.reference;
const sel=main.selected;
const heading=(s,x,y,w,label)=>text(s,'Panel heading',x,y,w,42,label,15.5,navy,true);
const headline=(s,x,y,w,label,sz=38,color=teal)=>text(s,'Chỉ số',x,y,w,85,label,sz,color,true);
const bodyText=(s,x,y,w,h,str,sz=18)=>text(s,'Diễn giải',x,y,w,h,str,sz,ink);

let s=page('Giữ hẹn khi có người\nxin nghỉ giữa ca',
  'Kiểm định cách chọn lịch trên 1.024 ca giả lập',
  ['Nếu phải xếp lại lịch sau khi có người xin nghỉ, làm sao cải thiện điểm công việc mà vẫn giữ hẹn? Câu trả lời phụ thuộc vào cả cách tính điểm và những ca đi ngược kết quả trung bình.',
   'Tôi sẽ so quy tắc R30 với lịch theo hạn hoàn tất, trên cùng bối cảnh và cùng thời lượng thực hiện của từng ca. Các giá trị bằng đồng đều là quy đổi trong mô phỏng.'],
  [rule('Câu hỏi và tiền sử, thứ tự khóa và phạm vi'),data('schema, count, primary')]);
text(s,'Tên nghiên cứu',63,75,1155,44,'RETAIL DECISION LAB     /     P07',16,mint,true);

s=page('R30 đạt cả hai tiêu chí đã đăng ký',
  'So với lịch theo hạn hoàn tất, R30 tăng điểm và giảm số hẹn bị hủy hoặc trễ hơn 30 phút',
  ['R30 chọn giữa bốn lịch trước khi biết kết quả. Một hẹn bất lợi là hẹn cũ còn chờ bị hủy hoặc bắt đầu muộn hơn 30 phút. Mỗi hẹn như vậy làm giảm thêm 14.000 đồng mô phỏng.',
   'Mỗi hàng lấy hiệu trên cùng ca, kể cả ca giữ nguyên lịch. Cận dưới của điểm vượt 0. Cận trên của số hẹn bất lợi nhỏ hơn 0. Cả hai điều kiện đều đạt trên 1.024 ca.',
   'Hai cận t một phía 95% là xấp xỉ riêng, không có tuyên bố bao phủ đồng thời 95%. Kết quả cho thấy triển vọng trong mô hình, chưa đo lợi nhuận hay tác động trên người thật.'],
  [decision,data('primary.lower_utility, primary.upper_bad và policies.R30.d_utility, d_bad, gain_but_more_bad'),
   audit('verified, primary, audited.shifts')]);
table(s,190,[410,226,305,219],[
  ['Chỉ tiêu so với đối chứng','Hiệu bình quân','Cận một phía 95%','Điều kiện'],
  ['Điểm sau quy đổi (đồng/ca)',sign(U.mean,2),'Cận dưới '+sign(primary.lower_utility,2),'> 0'],
  ['Hẹn bất lợi (hẹn/ca)',sign(N.mean,4),'Cận trên '+sign(primary.upper_bad,4),'≤ 0']
],[65,94,94],{size:17,header:15,focus:1});
headline(s,60,490,220,n(main.gain_but_more_bad)+' ca',36,rust);
bodyText(s,295,475,890,120,'vẫn có thêm hẹn bất lợi dù điểm sau quy đổi tăng. Cần xem từng ca trước khi cân nhắc sử dụng.',19);

s=page('Phút 125, mỗi vùng có một người xin nghỉ',
  'Một ca dài 360 phút có 144 hồ sơ và 12 chuyên viên thuộc 4 vùng',
  ['Mỗi vùng mất một chuyên viên đa kỹ năng sau khi người này hoàn tất việc đang làm. Người xếp lịch chỉ thấy trạng thái ở phút 125, chưa biết chính xác lúc việc dở kết thúc.',
   'Khóa các việc đã bắt đầu. Việc còn chờ phải đúng kỹ năng, cùng vùng và không vượt quỹ phút. Mô hình cho phép nhận việc chưa tới giờ hẹn vì đã xem tất cả hồ sơ là sẵn sàng.',
   'Điểm công việc tính cho toàn ca. Chỉ tiêu giữ hẹn chỉ xét tập hẹn gốc chưa bắt đầu tại mốc quyết định, cố định trước khi so sánh.'],
  [rule('Thứ tự khóa và phạm vi, mục 3–5'),protocol,data('policies.R30.chosen.cohort, reference.cohort')]);
heading(s,61,194,532,'VIỆC ĐÃ BẮT ĐẦU');
headline(s,60,249,536,'Giữ nguyên',35);
bodyText(s,62,343,520,142,'Người xin nghỉ làm xong hồ sơ đang xử lý rồi rời ca. Lúc xếp lại lịch, chưa ai biết chính xác giờ hoàn tất.',18.5);
heading(s,659,194,550,'VIỆC CÒN CHỜ');
headline(s,658,249,536,'Xếp lại',35);
bodyText(s,660,343,544,142,'Chỉ giao việc trong cùng vùng, cho người đủ kỹ năng và còn thời gian. Hẹn gốc vẫn là mốc để tính trễ.',18.5);
comment(s,'Các lịch cùng xét '+n(p.cohort)+' hẹn gốc chưa bắt đầu trong 1.024 ca.',536,79,19);

s=page('Một hẹn trễ hơn 30 phút làm giảm thêm 14.000 đồng',
  'R30 tính mỗi hẹn bất lợi một lần. Hạn hoàn tất công việc và giờ bắt đầu theo hẹn là hai mốc riêng',
  ['Gọi S là điểm toàn ca sau khi trừ bốn khoản gốc. Hoàn tất quá hạn mất phần nguyên của 40% giá trị. Tiếp quản khác chủ quan hệ khi có chủ và thực sự phục vụ mất 18.000 đồng. Đổi người hẹn hoặc hủy mất 6.000 đồng một lần. Mỗi việc tồn mất 8.000 đồng.',
   'Gọi N là số hẹn bị hủy hoặc bắt đầu sau giờ hẹn cộng 30 phút. Nếu bắt đầu đúng ngưỡng thì không tăng N. Ví dụ tính tay này không trích từ một ca chạy.',
   'Điểm sau quy đổi U bằng S trừ 14.000 nhân N. Trọng số này giả định một bất lợi bổ sung và có thể trùng một phần chi phí gốc. Đây không phải khoản bồi thường đã ghi nhận.'],
  [protocol,['method','observations.csv, định nghĩa score, bad và utility'],rule('Ví dụ tính tay theo bất đẳng thức nghiêm ở ngưỡng h, giờ hẹn giả định là phút 180')]);
table(s,183,[467,272,421],[
  ['Ví dụ hẹn ở phút 180','Số hẹn bất lợi','Khoản trừ thêm (đồng)'],
  ['Bắt đầu ở phút 210','0','0'],
  ['Bắt đầu ở phút 211','1','14.000'],
  ['Không phục vụ trong ca','1','14.000']
],[61,75,75,75],{focus:2});
comment(s,'Điểm sau quy đổi = Điểm toàn ca − 14.000 đồng × Số hẹn bất lợi',508,85,20.5);

s=page('R30 giữ lịch theo hạn ở 521 trong 1.024 ca',
  'Mỗi lịch có hai dự báo tăng điểm. R30 lấy số thấp hơn của mỗi lịch rồi chọn số lớn nhất',
  ['Mỗi việc chưa bắt đầu có sai lệch thời lượng −5, 0 hoặc +5 phút với xác suất lần lượt 20%, 60% và 20%. Một giả thuyết gán nhiễu độc lập từng việc, giả thuyết kia dùng chung nhiễu trong vùng. Cả hai xét trạng thái việc đang dở.',
   'Tính hiệu điểm kỳ vọng bằng phân số chính xác so với lịch theo hạn trong mỗi giả thuyết. Lịch theo hạn luôn cho hiệu 0. Do đó mức tăng dự báo thấp nhất của lựa chọn không âm, nhưng một ca thực hiện vẫn có thể thua.',
   'Khi nhiều lịch cùng đứng đầu, ưu tiên lịch theo hạn, theo thời lượng, P07 gốc rồi lịch cơ sở. Có 44 ca hòa khi chọn. Đừng nhầm với 546 ca có hiệu điểm bằng 0 sau chấm.'],
  [protocol,data('policies.R30.selected và multiple_best'),rows('policy = R30, đếm theo selected')]);
heading(s,61,161,700,'SỐ CA THEO LỊCH MÀ R30 CHỌN');
plot(s,['Theo hạn','Theo thời lượng','P07 gốc','Cơ sở'],
  [sel.reference,sel.candidate,sel.p07,sel.baseline],'Số ca chọn từng lịch',
  'observations.csv, policy = R30. Đếm selected theo reference, candidate, p07, baseline.',600,150);
heading(s,812,203,405,'KHI CHỌN LỊCH');
bodyText(s,812,249,398,114,'Thời lượng có thể biến động riêng từng việc hoặc cùng một mức cho cả vùng.',17.5);
heading(s,812,398,405,'KHI CHẤM ĐIỂM');
bodyText(s,812,444,401,109,'Các lịch dùng chung thời lượng thực hiện. Sai lệch giữa các việc độc lập với nhau.',17.5);

s=page('Chỉ đợt đăng ký thứ hai có kết quả kiểm định',
  'Các ca phát triển giúp chọn giả thuyết. Đợt đầu dừng trước khi chấm và không góp ca nào vào kết quả',
  ['Nhóm đã thử nhiều ngưỡng và trọng số trên 30 ca phát triển. Trên các ca đã xem này, R30 thắng 8, hòa 19 và thua 3 theo điểm sau quy đổi. Nhóm chọn cặp 30 phút và 14.000 đồng sau khi quan sát mẫu phát triển.',
   'Ở đợt 31, chương trình dừng do lỗi bộ giải sau 330 bản ghi lịch, chưa chấm ca nào. Chưa đủ bằng chứng để kết luận nguyên nhân. Bản 2 thay cách xử lý một trạng thái giới hạn rất hẹp nên cần đăng ký mới.',
   'Đợt 32 khóa mã trước, chốt danh sách mới rồi khóa toàn bộ lựa chọn trước khi mở kết quả. Cả 1.024 hạt của lô dừng đều nằm ngoài danh sách mới. Các dấu trong tệp tự chúng chưa chứng minh thứ tự công bố.'],
  [rule('Vì sao đăng ký lại và thứ tự khóa'),['review','Thử trên ca cũ và giới hạn, 30 ca phát triển'],['incident','Biên bản dừng đợt thứ nhất, 330 bản ghi và 0 kết quả chấm'],
   ['old','Danh sách loại trừ toàn bộ đợt 31'],['plan','Danh sách đợt 32, 1.024 vị trí mới'],['manifest','code_sha256, plan_sha256, seal']]);
table(s,200,[333,274,553],[
  ['Giai đoạn','Quy mô','Cách sử dụng'],
  ['Phát triển','30 ca','Chọn ngưỡng và trọng số cho R30'],
  ['Đợt 31 dừng sớm','330 bản ghi lịch','Không chấm, loại toàn bộ lô khỏi đợt sau'],
  ['Đợt 32, bản 2','1.024 ca mới','Kiểm định đúng quy tắc đã đăng ký']
],[60,83,83,83],{alignLeft:[0,2],focus:3});
comment(s,'Nhóm khóa toàn bộ lựa chọn của đợt 32 trước khi chấm ca đầu tiên.',538,81,19);

s=page('Số hẹn bất lợi giảm 221 trên cùng 66.070 hẹn',
  'Hủy hẹn và bắt đầu muộn hơn 30 phút là hai nhóm riêng trong tập hẹn cũ còn chờ',
  ['Hai lịch cùng xét 66.070 hẹn. Tổng số hủy giảm 68 và số bắt đầu quá ngưỡng giảm 153. Chênh lệch này là số ròng, chưa cho biết chính xác những khách nào đổi kết quả.',
   'Tỷ lệ gộp lấy tổng số bất lợi chia tổng số hẹn. Nếu tính tỷ lệ riêng cho từng ca rồi lấy trung bình thì lần lượt là 40,16% và 39,81%. Kiểm định chính dùng số hẹn chênh lệch mỗi ca.',
   'Tổng điểm gốc tăng 9.921.458 đồng. Giảm 221 hẹn bất lợi làm điểm sau quy đổi tăng thêm 3.094.000 đồng. Chia tổng tăng 13.015.458 đồng cho 1.024 được 12.710,41 đồng mỗi ca.'],
  [data('policies.R30.chosen và reference, totals, cohort, mean_bad_rate và pooled_bad_rate'),
   rows('R30, cancelled, delayed, bad, ref_cancelled, ref_delayed, ref_bad, d_score, d_utility')]);
const appointmentRows=[['Hẹn hủy','cancelled'],['Hẹn bắt đầu trễ trên 30 phút','delayed'],['Tổng hẹn bất lợi','bad']];
table(s,189,[460,230,210,260],[
  ['Kết quả trong 1.024 ca','Theo hạn','R30','Chênh lệch'],
  ...appointmentRows.map(([title,key])=>[title,n(r.totals[key]),n(p.totals[key]),sign(p.totals[key]-r.totals[key])]),
  ['Tỷ lệ gộp trên mọi hẹn',pct(r.pooled_bad_rate),pct(p.pooled_bad_rate),sign((p.pooled_bad_rate-r.pooled_bad_rate)*100,2)+' điểm %']
],[58,70,70,70,70],{focus:3});
comment(s,'Kiểm định dùng mức giảm bình quân '+n(N.mean,4)+' hẹn mỗi ca.',555,74,19);

s=page('54 ca tăng điểm nhưng có thêm hẹn bất lợi',
  'Mỗi ô đếm số ca so với lịch theo hạn. Các cột cho biết số hẹn bất lợi thay đổi thế nào',
  ['Đọc hàng đầu tiên từ trái sang phải. Trong 313 ca tăng điểm sau quy đổi, 218 ca ít hẹn bất lợi hơn, 41 ca không đổi và 54 ca nhiều hơn.',
   'Cột nhiều hơn có 155 ca. Ngoài 54 ca tăng điểm còn có 101 ca vừa giảm điểm vừa có thêm hẹn bất lợi. Hiệu trung bình không bảo vệ từng ca.',
   'Có 71 ca tăng điểm gốc S mà vẫn tăng số hẹn bất lợi. Sau khi áp trọng số bổ sung chỉ còn 54 ca tăng U trong nhóm này. Hai cách đếm dùng hai điểm khác nhau.'],
  [rows('R30, bảng chéo dấu d_utility và d_bad, đối chiếu riêng d_score > 0 và d_bad > 0'),
   data('policies.R30.d_utility, d_bad, gain_but_more_bad và score_up_but_more_bad')]);
table(s,187,[338,214,203,216,189],[
 ['Điểm sau quy đổi','Ít bất lợi hơn','Không đổi','Nhiều hơn','Tổng ca'],
 ...joint.map((row,i)=>[['Tăng','Bằng nhau','Giảm'][i],...row.map(v=>n(v)),n(row.reduce((x,y)=>x+y,0))]),
 ['Tổng ca',n(N.wins),n(N.ties),n(N.losses),n(main.n)]
],[62,71,71,71,71],{focus:4,hot:[[1,3],[3,3]],header:15.5});
comment(s,'Trong 155 ca có thêm hẹn bất lợi, 101 ca còn giảm cả điểm sau quy đổi.',555,77,18.5);
s=page('Thêm 4 hẹn trễ nhưng điểm vẫn tăng 46.153 đồng',
  'Ca 824 có 67 hẹn còn chờ. R30 chọn lịch theo thời lượng. Nhóm lấy ví dụ này sau khi chấm',
  ['Tôi chọn ví dụ có số hẹn bất lợi tăng nhiều nhất trong 54 ca vừa tăng điểm sau quy đổi vừa có thêm hẹn bất lợi. Chỉ số trong sổ bắt đầu từ 0.',
   'Mỗi lịch đều hủy 14 hẹn. Số hẹn bắt đầu trễ hơn 30 phút tăng từ 4 lên 8. Mức tăng điểm gốc 102.153 đồng lớn hơn khoản trừ bổ sung 56.000 đồng.',
   'Ví dụ khác ở chỉ số 600 cho thấy cả hai chỉ tiêu có thể xấu đi. Ca đó thêm 3 hẹn bất lợi và mất 177.870 đồng sau quy đổi, mức giảm lớn nhất của R30. Không thay lựa chọn sau khi xem kết quả.'],
  [rows('policy = R30, index = 824 và 600, score, cancelled, delayed, bad, utility, ref_* và d_*'),
   data('policies.R30.d_utility.min')]);
table(s,193,[434,257,232,237],[
  ['Ca có chỉ số 824','Theo hạn','R30','Chênh lệch'],
  ...[['Hẹn hủy','cancelled'],['Hẹn trễ trên 30 phút','delayed'],['Điểm gốc (đồng)','score'],['Điểm sau quy đổi (đồng)','utility']]
    .map(([label,key])=>[label,n(example['ref_'+key]),n(example[key]),sign(example[key]-example['ref_'+key])])
],[61,67,67,67,67],{hot:[[2,3]],focus:4});
comment(s,'Mức tăng sau quy đổi = 102.153 − 4 × 14.000 = 46.153 đồng.',543,79,20);

s=page('Bốn phép so sánh dùng cùng lịch theo hạn',
  'Chỉ R30 dùng cho kết luận chính. Ba dòng còn lại mô tả độ nhạy theo cách chọn lịch và cách tính điểm',
  ['Mỗi hàng lấy hiệu so với lịch theo hạn với cùng ngưỡng và cùng trọng số. Mỗi cặp có 1.024 ca. Không gộp thành 4.096 ca độc lập.',
   'R0 vẫn đếm hẹn trễ trên 30 phút nhưng không trừ khoản bổ sung. R60 dùng ngưỡng 60 phút cho cả việc chọn và chấm. Vì vậy không xếp hạng bốn mức điểm sau quy đổi như thể cùng thước đo.',
   'Lịch theo thời lượng cố định dùng đúng cách chấm của R30 nhưng không chọn giữa bốn lịch. Dòng này có điểm gốc tăng cao nhất, đồng thời số hẹn bất lợi cũng tăng. Không đổi phương án chính sau khi xem kết quả.'],
  [protocol,data('policies.R30, candidate, R0 và R60, d_score.mean, d_utility.mean, d_bad.mean, delay và fee'),
   ['review','Kết luận theo cặp, quy ước chính và mô tả']]);
table(s,196,[218,173,152,208,208,201],[
 ['Phương án','Ngưỡng (phút)','Đồng/hẹn','Điểm gốc (đ)','Quy đổi (đ)','Hẹn bất lợi'],
 ...arms.map((key,i)=>{const a=detail[key];return [['R30','Theo thời lượng','R0','R60'][i],
  n(a.delay),n(a.fee),sign(a.d_score.mean,2),sign(a.d_utility.mean,2),sign(a.d_bad.mean,4)]})
],[64,69,69,69,69],{focus:1,size:16,header:14.5});
comment(s,'Ba cột cuối là chênh lệch bình quân mỗi ca. Số hẹn bất lợi giảm khi hiệu âm.',552,75,18);

s=page('Cùng cách tính điểm, hai cách chọn lịch khác nhau',
  'Hai cách cùng so với lịch theo hạn, cùng ngưỡng 30 phút và mức trừ 14.000 đồng mỗi hẹn bất lợi',
  ['Biểu đồ đếm những ca nhiều hẹn bất lợi hơn đối chứng bất kể điểm tăng hay giảm. Với lịch theo thời lượng cố định có 635 ca như vậy, trong đó 168 ca tăng điểm sau quy đổi. Với R30, hai số tương ứng là 155 và 54.',
   'Theo điểm sau quy đổi, lịch theo thời lượng cố định thắng 454, hòa 37 và thua 533 ca. R30 thắng 313, hòa 546 và thua 165 ca.',
   'Hãy đọc hai cột như hai phép so riêng với cùng đối chứng. Hiệu 480 giữa hai số đếm không cho biết có bao nhiêu ca cụ thể chuyển từ xấu sang tốt.'],
  [data('policies.candidate và R30, d_bad.losses, gain_but_more_bad, d_utility.wins, ties và losses'),
   rows('policy = candidate hoặc R30, số ca có d_bad > 0 trên 1.024 ca mỗi phương án')]);
heading(s,60,174,735,'SỐ CA CÓ THÊM HẸN BẤT LỢI SO VỚI ĐỐI CHỨNG');
plot(s,['Luôn theo thời lượng','R30'],[detail.candidate.d_bad.losses,N.losses],
  'Số ca tăng hẹn bất lợi','observations.csv, đếm d_bad > 0 cho candidate và R30. Mỗi phương án gồm 1.024 ca.',800,200);
heading(s,811,209,407,'LUÔN THEO THỜI LƯỢNG');
bodyText(s,811,254,406,110,'Trong 635 ca có thêm hẹn bất lợi, 168 ca tăng điểm sau quy đổi.',17.5);
heading(s,811,403,392,'R30');
bodyText(s,811,449,408,115,'Trong 155 ca có thêm hẹn bất lợi, 54 ca tăng điểm sau quy đổi.',17.5);

s=page('Cả bốn phương án đều có ca thua lịch theo hạn',
  'Mỗi hàng ghi mức chênh thấp nhất và cao nhất đã gặp. Các cực trị có thể thuộc những ca khác nhau',
  ['Đọc dòng R30. Điểm sau quy đổi có thể giảm 177.870 đồng hoặc tăng 288.193 đồng trong mẫu. Số hẹn bất lợi thay đổi từ giảm 7 đến tăng 5. Đây là biên quan sát, không phải giới hạn cho một ca mới.',
   'Số thắng, hòa, thua trong bảng chỉ xét điểm sau quy đổi theo định nghĩa của từng hàng. Nếu xét số hẹn bất lợi, giảm mới là thắng. R30 giảm ở 240 ca, bằng ở 629 ca và tăng ở 155 ca.',
   'Chỉ dùng ba dòng dưới để mô tả. Đặc biệt, R0 không trừ thêm chi phí lỡ hẹn còn R60 thay đổi ngưỡng trễ. Không lấy mức tốt nhất từng cột để ghép thành một kết quả.'],
  [data('policies, d_utility.min, max, wins, ties, losses và d_bad.min, max, wins, ties, losses'),
   rows('Tách từng policy rồi lấy cực trị của d_utility và d_bad trên 1.024 ca')]);
table(s,194,[218,240,205,203,294],[
  ['Phương án','Hiệu thấp nhất (đ)','Cao nhất (đ)','Hẹn bất lợi','Thắng / Hòa / Thua'],
  ...arms.map((key,i)=>{const {d_utility:u,d_bad:y}=detail[key];return [
    ['R30','Theo thời lượng','R0','R60'][i],sign(u.min),sign(u.max),
    sign(y.min)+' đến '+sign(y.max),[u.wins,u.ties,u.losses].map(x=>n(x)).join(' / ')]})
],[62,69,69,69,69],{focus:1,size:16,header:14.5});
comment(s,'Các cột điểm và số ca thắng, hòa, thua đều dựa trên điểm sau quy đổi.',550,79,18);

s=page('Bộ kiểm độc lập xác nhận sổ của đủ 1.024 ca',
  'Cả 9 mục trong báo cáo tổng hợp đều khớp. Mẫu vẫn gồm một ca có bộ giải chạm giới hạn',
  ['Bộ kiểm đối chiếu dấu của các quyết định rồi dựng lại lịch thực hiện và tính lại điểm. Khi chọn, bộ kiểm đếm các hẹn giữ được bằng đệ quy ngược rồi lấy tổng số hẹn trừ đi số đó. Bộ kiểm dùng chung bộ sinh nền nên vẫn có thể có sai sót chung. Khớp sổ và đạt hai tiêu chí là hai kết luận riêng.',
   'Ở ca chỉ số 528, vùng 0, bộ giải trả mã 4 đúng thông báo giới hạn đã đăng ký, với 160 nút. Nghiệm chọn 17 trong 63 biến, sai số nguyên lớn nhất bằng 0. Bộ kiểm xác nhận tính khả thi. Mã này không chứng minh tối ưu. R30 giữ lịch theo hạn ở ca đó.',
   'Lô chính ghi nhận 226,51 giây cho sáu công đoạn và đỉnh tiến trình 85,95 MiB. Lượt kiểm độc lập ghi riêng 134,16 giây. Các số đo không phải cam kết tốc độ khi vận hành.'],
  [audit('verified, audited, status4, review.elapsed_s, resources.elapsed_ns và process_peak_bytes'),
   rule('Cách xử lý trạng thái của bộ giải danh nghĩa'),['review','Từ hồ sơ đến quyết định, nhật ký vùng và trường hợp chạm trần nút'],
   rows('index = 528, timeout và selected của R30')]);
const a=independent.audited;
table(s,190,[417,272,471],[
  ['Phạm vi kiểm','Số lượng','Cách đếm'],
  ['Hồ sơ đầu vào',n(a.jobs),'144 hồ sơ mỗi ca'],
  ['Dòng hồ sơ theo lịch',n(a.method_items),'Mỗi hồ sơ xuất hiện ở 4 lịch'],
  ['Lựa chọn của quy tắc R',n(a.selections),'R30, R0 và R60 cho mỗi ca'],
  ['Dòng so sánh',n(a.rows),'4 phép so trên mỗi ca']
],[58,68,68,68,68],{focus:2,alignLeft:[0,2]});
comment(s,'Ở ca có chỉ số 528, bộ kiểm xác nhận nghiệm vùng hợp lệ khi dừng ở 160 nút. R30 giữ lịch theo hạn.',540,89,18);

s=page('R30 có triển vọng trong phạm vi mô phỏng',
  'Kết quả trung bình chưa bảo đảm từng ca giữ hẹn tốt hơn. Nghiên cứu chưa đo lợi nhuận thực tế',
  ['Phép kiểm ghép dùng đủ 1.024 ca. Hệ số t một phía ở mức 95% là 1,6463444953385555 với 1.023 bậc tự do. Lấy trung bình trừ t lần độ lệch chuẩn mẫu chia 32 cho điểm, cộng đại lượng đó cho số hẹn.',
   'Các hiệu rời rạc có nhiều giá trị 0. Hai cận chỉ xấp xỉ cho từng đại lượng. Cách lấy mẫu không hoàn lại từ miền lớn cho phép xem các ca gần độc lập dưới bộ sinh này.',
   'Nếu cần bảo vệ riêng từng ca, phải đặt giới hạn và thử một quy tắc mới trên mẫu khác. Giữ nguyên kết quả của R30 kể cả các ca đi ngược mong muốn.'],
  [decision,rule('Đối chứng, điểm và hậu quả của lỡ hẹn, giới hạn của luật thực hiện I'),
   data('policies.R30.d_utility, d_bad và primary')]);
for(const [y,k,desc] of [
  [196,'Rủi ro từng ca','Chốt trước số hẹn bất lợi có thể chấp nhận trong một ca và khi nào cần trưởng ca xem xét.'],
  [333,'Giả định thời lượng','Kiểm tra thêm tình huống nhiều việc trong một vùng cùng kéo dài. Lô này chỉ chấm với nhiễu độc lập.'],
  [473,'Chi phí lỡ hẹn','Đánh giá lại trọng số 14.000 đồng để tránh tính trùng với những khoản đã trừ trong điểm gốc.']
]){
 text(s,'Panel heading',60,y,355,85,k,20,navy,true);
 bodyText(s,441,y-4,778,98,desc,18);
}
comment(s,'Nếu đổi quy tắc, cần đăng ký và đánh giá trên mẫu mới.',591,56,17.5);
assert.equal(pageData.length,14);
const draft=path.join(workspaceDir,'draft.pptx');
await (await PresentationFile.exportPptx(deck)).save(draft);
const annotated = path.join(workspaceDir,'annotated.pptx');
const receiptPath=path.join(workspaceDir,'validation.json');
const finalPath=path.join(output,'Appointment_Brief.pptx');
await fs.writeFile(path.join(workspaceDir,'pages.json'),JSON.stringify(pageData,null,2));
execFileSync(RUNTIME_PYTHON,['-B','-X','utf8',path.join(here,'workbook.py'),draft,annotated,path.join(workspaceDir,'pages.json'),notice]);
await finalizePresentation({...requirements,workspaceDir,candidatePath:annotated,finalPath,
  pythonExecutable:RUNTIME_PYTHON,
  integrityValidatorPath:path.join(helper,'inspect_presentation_package_integrity.py'),
  layoutValidatorPath:path.join(helper,'inspect_presentation_layout_geometry.py'),
  layoutArgs:['--expected-slide-size-emu','12192000,6858000','--validate-bullet-geometry',
    ...requirements.requiredNativeTableOwnerSlides.flatMap(i=>['--require-native-table-slide',String(i)])],
  fontPolicy,verifyArtifactToolImport:true,receiptPath});
const manifest={notice,scope:'P07, lô đăng ký số 32, bản 2. Đọc trích xuất và kiểm số học, không giải lại.',
  normalized_sha256_lf:sources,deck_sha256:sha(await fs.readFile(finalPath)),
  registration:pins,schema:summary.schema, independent:independent.verified,
  metrics:{N:'cancelled + delayed, thời điểm bắt đầu trễ hơn ngưỡng h',
    U:'score − fee × bad', effect:'So với reference cùng ca và cùng h, c. Đơn vị là ca.',
    primary:'R30, cận t một phía riêng với 1.023 bậc tự do. Cận dưới ΔU > 0 và cận trên ΔN ≤ 0.',
    critical_decimal:'1.6463444953385555',zero_based:true},
  pages:pageData.map(({cues,...rest})=>rest)};
await fs.writeFile(path.join(output,'manifest.json'),JSON.stringify(manifest,null,2)+'\n');
console.log(finalPath);
