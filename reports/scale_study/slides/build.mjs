// Local source. Author native text, tables, charts and notes with Artifact Tool.
import fs from 'node:fs/promises';
import path from 'node:path';
import {pathToFileURL} from 'node:url';
import assert from 'node:assert/strict';
import {execFileSync} from 'node:child_process';
import {root,here,notice,sha,sources,paths,stats,reg,stages,small,big,case18,case24,linuxStats,
        number as n,pct} from './evidence.mjs';

const {SKILL_DIR,RUNTIME_NODE_MODULES,RUNTIME_PYTHON} = process.env;
for(const dir of [SKILL_DIR,RUNTIME_NODE_MODULES,RUNTIME_PYTHON]) assert(dir && path.isAbsolute(dir));
const helper=path.join(SKILL_DIR,'container_tools');
const api=(base,rel)=>import(pathToFileURL(path.join(base,rel)));
const {Presentation,PresentationFile}=await api(RUNTIME_NODE_MODULES,'@oai/artifact-tool/dist/artifact_tool.mjs');
const {resolvePresentationFont,applyPresentationChartFont,makeSpeakerNotesParagraphs,
  finalizePresentation}=await api(helper,'artifact_tool_utils.mjs');
const {addSlideNumber,defineLayoutSlot,fillLayoutSlot}=await api(helper,'native_layout_slots.mjs');
const folder=path.join(root,'.cache/slides224');
await fs.mkdir(folder,{recursive:true});
const workspaceDir=await fs.mkdtemp(path.join(folder,'review-'));
const output=path.join(workspaceDir,'final');
await fs.mkdir(output);
console.log(workspaceDir);
const font=resolvePresentationFont({fontFamily:'Arial'});
const fontPolicy={basis:'design',families:[font]};
const requirements={requiredNativeTableOwnerSlides:[2,4,5,7,8,10,11],requiredNativeChartOwnerSlides:[6,9]};
const deck=Presentation.create({slideSize:{width:1280,height:720}});
const navy='#102D46', ink='#19384C', teal='#00675F', rust='#9C421A', faded='#415B70',
  mint='#84EDCE', white='#FFFFFF', light='#E9F5F2', paper='#F1F5F8', none={style:'solid',fill:'none',width:0};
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
  const layout=deck.layouts.add(cover?'Bìa báo cáo P01':'Báo cáo thử tải P01');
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
  const {left=60,focus=-1,alignLeft=[0],size=17}=opts;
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
      cell.fill=!i?navy:i===focus?light:i%2?paper:'#F8FAFB';
      cell.margins={top:3,bottom:3,left:15,right:15};
      cell.anchor='center';
      cell.text.style=style(i?size:15.5,!i?white:i===focus?teal:ink,!i||i===focus,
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
const c=(pos,fields)=>['csv',pos+' · '+fields];
const protocol=['protocol','Mục 2–5 về thiết kế lồng, tiêu chí trước dự phòng và hạn tài nguyên'];
const mainCase=c('10m, vị trí 1','L0_vnd, Lpooled_vnd, U0_vnd, Unested_vnd, G0_vnd, G1_vnd');
let s=page('Lập lịch liên hệ cho\n10 triệu khách giả lập',
  'Thử tải thuật toán hai lượt và đo khoảng cách tới cận trên',
  ['Một lịch tuân thủ ngân sách có thể còn cách phương án tốt nhất bao xa? Tôi sẽ dùng hai con số để trả lời. Một số đo giá trị lịch, số kia đo khoảng còn lại tới cận trên.',
   'P01 đánh giá giá trị dự kiến trên dữ liệu giả lập. Nghiên cứu không liên hệ người thật và không đo doanh thu phát sinh.'],
  [protocol,['results','stage = 10m, cases, metrics.prefix và metrics.final']]);
text(s,'Tên nghiên cứu',63,75,1155,44,'RETAIL DECISION LAB     /     P01',16,mint,true);

s=page('Giá trị dự kiến tăng 0,005273% ở mốc 10 triệu khách',
  'Khoảng giữa hai cận thu hẹp 94,0803%. Hai tỷ lệ dùng mẫu số khác nhau',
  ['Lịch khả thi cho biết mô hình đạt ít nhất bao nhiêu. Cận trên giới hạn giá trị tốt nhất mà bất kỳ lịch hợp lệ nào cũng có thể đạt.',
   'Chia 905.026 cho 17.162.716.787 để tính mức tăng giá trị. Chia 930.942 cho 989.519 để tính phần thu hẹp khoảng. Cận trên giảm 25.916 đồng giải thích phần chênh còn lại.',
   'Cả hai lịch tuân thủ hạn mức ở cuối từng khối. Đây là một ca thử tải. Mức tăng theo mô hình chưa cho biết hiệu quả tài chính khi vận hành.'],
  [mainCase,['audit','cases, stage 10m, prefix và g0, g1'],['claims','stages.10m.distribution, gap_reduction_pct và lower_gain_pct']]);
table(s,195,[414,249,249,248],[
  ['Giá trị mô hình (đồng)','Lịch gốc','Lịch hai lượt','Thay đổi'],
  ['Cận dưới từ lịch khả thi',n(big.L0_vnd),n(big.Lpooled_vnd),'+'+n(big.lower_gain_vnd)],
  ['Cận trên của giá trị tối ưu',n(big.U0_vnd),n(big.Unested_vnd),'−'+n(big.upper_drop_vnd)],
  ['Khoảng giữa hai cận',n(big.G0_vnd),n(big.G1_vnd),'−'+n(big.gap_reduction_vnd)]
],[60,81,81,81],{focus:1});
comment(s,'So với lịch hai lượt, giá trị tối ưu cao hơn nhiều nhất '+n(big.G1_vnd)+' đồng.\nThí nghiệm chưa đo lợi nhuận thực tế.',535,87,18.5);

s=page('Hai lượt xử lý giúp phân bổ quỹ giữa các khối',
  'Mỗi khối có 10.000 khách. Mỗi khách nhận tối đa một đề xuất trong danh mục 50 sản phẩm',
  ['Sau lọc, ca 10 triệu còn 178.662.840 cách ghép khách, sản phẩm và kênh. Đây là số phương án để xem xét, không phải số lượt liên hệ.',
   'Ở cuối khối thứ b, hạn mức tích lũy của ba kênh lần lượt là 600b, 1.500b và 2.200b lượt. Trần chi là 25 triệu đồng nhân b. Phần chưa dùng có thể chuyển tiếp.',
   'Bài toán tuyến tính trên tập phương án giới hạn giúp chọn giá và phân bổ. Muốn có cận toàn bài, cần xét cả các lựa chọn nằm ngoài tập đó.'],
  [protocol,['method','Phản ví dụ và ràng buộc ngân sách, trần theo b và phần dư từng khách'],
   ['registration','products, stages, threads'],c('10m, vị trí 1','blocks, edges, pooled_contacts, pooled_cash_vnd')]);
text(s,'Panel heading',61,210,537,42,'LƯỢT ĐẦU',16.5,navy,true);
text(s,'Chỉ số',60,259,554,90,n(big.edges),43,teal,true);
text(s,'Tập đề xuất',61,355,532,83,'cách ghép khách, sản phẩm và kênh liên hệ sau khi lọc.',19,ink);
text(s,'Mô tả',61,454,518,123,'Thuật toán lập lịch gốc và giữ thêm các phương án chia quỹ cho từng khối.',18,ink);
text(s,'Panel heading',664,210,550,42,'LƯỢT SAU',16.5,navy,true);
text(s,'Chỉ số',663,259,547,90,n(big.pooled_contacts),43,teal,true);
text(s,'Kết quả',664,355,538,83,'lượt liên hệ trong lịch mới, dùng hết 25 tỷ đồng quỹ giả lập.',19,ink);
text(s,'Cách phân bổ',664,454,540,123,'Sau khi so sánh các phương án, thuật toán lập lại lịch cho từng khối theo phần quỹ đã phân bổ.',18,ink);

s=page('Chỉ 30 ca đầu tham gia kiểm định chính',
  'Hai mốc lớn dùng lại phần đầu của mẫu để thử tải. Tổng số ca chạy là 34',
  ['Ba ca một triệu dùng ba vị trí đầu của mẫu. Ca mười triệu mở rộng vị trí đầu tiên. Mỗi lần mở rộng dùng lại các khối đầu vào, còn quyết định có thể thay đổi.',
   'Một ca đạt nếu khoảng ban đầu dương, khoảng mới giảm ít nhất 20% và giá trị lịch không giảm. Khoảng ban đầu bằng 0 tính trượt. So sánh trước khi chọn phương án dự phòng.',
   'Quy tắc đăng ký cần ít nhất 20 ca đạt và giá trị p một phía không quá 5%. Với 30 ca đạt, p xấp xỉ 9,31 × 10⁻¹⁰ dưới giả thuyết tối đa một nửa số vị trí đạt. Kiểm định siêu bội giả định rút đồng đều không hoàn lại và kết quả cố định cho mỗi vị trí. Dấu băm không tự chứng minh quy trình rút mẫu.'],
  [protocol,['status','completed, mode, primary.hits, primary.confirmed và primary.p_value'],
   ['claims','campaign.sample_size, blocks, distinct_blocks và stages.*.total.repeated_blocks']]);
table(s,186,[226,156,255,523],[
  ['Khách mỗi ca','Số ca','Khối mỗi ca','Vai trò của mẫu'],
  ['100.000','30','10','Kiểm định trên toàn bộ mẫu'],
  ['1 triệu','3','100','Thử tải ở ba vị trí đầu'],
  ['10 triệu','1','1.000','Thử tải ở vị trí đầu tiên']
],[57,77,77,77],{focus:1,alignLeft:[0,3]});
comment(s,'Cả 30 ca đều giảm khoảng giữa hai cận ít nhất 20% và tăng giá trị lịch.\nPhép kiểm một phía ở mức 5% yêu cầu ít nhất 20 ca đạt.',509,101,19);

s=page('Giá trị lịch tăng bình quân dưới 0,01% ở mỗi mốc',
  'Bảng dùng trung bình tỷ lệ từng ca. Mốc 10 triệu chỉ có một quan sát',
  ['Tại 100.000 khách, mức giảm trung bình của khoảng là 93,5088%. Nếu cộng các khoảng rồi mới tính tỷ lệ thì được 95,1048%, do ca có khoảng gốc rộng nhận trọng số cao hơn.',
   'Các mức tăng đều tính từ cận dưới bằng đồng nguyên. Riêng ở 10 triệu, sau khi tính sai số làm tròn từng lựa chọn, tỷ lệ tăng của giá trị trước làm tròn nằm từ 0,005273195% đến 0,005273228%.',
   'Không dùng xu hướng ba dòng để dự báo mức sinh lợi hay suy ra tăng quy mô sẽ luôn cải thiện lịch.'],
  [['claims','stages.*.distribution.*.mean, weighted.gap_reduction_pct, weighted.model_delta_low_pct và model_delta_high_pct'],
  c('Tất cả ca','lower_gain_vnd, lower_gain_pct, gap_reduction_pct')]);
table(s,193,[235,267,323,335],[
  ['Khách mỗi ca','Khoảng thu hẹp','Giá trị lịch tăng','Tăng bình quân (đồng)'],
  ...stages.map((v,i)=>{const d=v.distribution;return [['100.000','1 triệu','10 triệu'][i],
     pct(d.gap_reduction_pct.mean,4),'+'+pct(d.lower_gain_pct.mean,6),'+'+n(d.lower_gain_vnd.mean,2)]})
],[65,84,84,84],{focus:3});
comment(s,'Ở nhóm 100.000 khách, mức tăng nhỏ nhất là '+n(small.distribution.lower_gain_vnd.low)+' đồng và lớn nhất là '+n(small.distribution.lower_gain_vnd.high)+' đồng mỗi ca.',539,81,18);

s=page('Cận trên có thể xấu đi dù lịch tốt hơn',
  'Ở ca 18 trong nhóm 100.000 khách, cận trên mới cao hơn cận cũ 747 đồng',
  ['Cận trên thấp hơn mới giúp thu hẹp khoảng khi giữ nguyên lịch. Ca này tăng cận dưới 10.418 đồng, đủ bù cho cận trên tăng 747 đồng.',
   'Tiêu chí chính dùng 1.100 đồng, tính bằng cận trên mới trừ giá trị lịch mới. Sau đó mới giữ cận cũ chặt hơn để có khoảng 353 đồng.',
   'Nếu đưa 353 đồng vào phép kiểm chính, ta đã thay đổi quy tắc sau khi biết kết quả.'],
  [c('100k, vị trí 18','G0_vnd, G1_vnd, prefix_gap_vnd, lower_gain_vnd, upper_drop_vnd'),protocol]);
text(s,'Panel heading',61,167,710,40,'KHOẢNG GIỮA HAI CẬN (ĐỒNG)',15.5,navy,true);
plot(s,['Ban đầu','Kiểm định','Giữ cận cũ'],[case18.G0_vnd,case18.G1_vnd,case18.prefix_gap_vnd],
  'Khoảng giữa hai cận (đồng)','extended_cases.csv, 100k, vị trí 18. G0_vnd, G1_vnd, prefix_gap_vnd.',12000,3000);
aside(s,805,192,414,'+'+n(case18.lower_gain_vnd)+' đồng','Giá trị lịch tăng đủ để bù phần cận trên xấu đi.',28);
aside(s,805,397,414,n(case18.G1_vnd)+' đồng','Đây là khoảng dùng để kiểm định. Nếu giữ cận cũ, khoảng còn 353 đồng.',28);

s=page('Đủ quỹ cuối kỳ vẫn có thể vượt trần giữa kỳ',
  'Tại mốc 10 triệu khách, trần chi tích lũy tăng 25 triệu đồng sau mỗi khối 10.000 khách',
  ['Quỹ tích lũy cho phép giữ lại phần chưa chi từ các khối trước. Lịch chỉ chịu trần cuối kỳ có thể dùng trước phần quỹ của khối sau.',
   'Cả hai lịch đều chi hết 25 tỷ đồng. Lịch chỉ chịu trần cuối kỳ đạt giá trị cao hơn 9.346 đồng, nhưng 392 lần vượt trần khiến lịch này không đủ điều kiện cho bài toán kia.',
   'Các mốc kiểm nằm ở ranh giới khối. Không suy ra cam kết tại từng vị trí khách bên trong khối. Không phát hiện lần vượt trần kênh nào của lịch chỉ chịu trần cuối.'],
  [c('10m, vị trí 1','pooled_cash_vnd, free_cash_vnd, free_over_cash_blocks, free_max_cash_vnd, prefix_L_vnd, final_L_vnd'),
   ['results','cases, stage 10m, over_prefix_blocks, min_signed_prefix_margin và metrics.free_max']]);
table(s,194,[514,323,323],[
  ['Kết quả của lịch được chọn','Trần cuối mỗi khối','Chỉ trần cuối kỳ'],
  ['Tổng chi (đồng)',n(big.pooled_cash_vnd),n(big.free_cash_vnd)],
  ['Số mốc vượt quỹ tích lũy','0 / 1.000',n(big.free_over_cash_blocks)+' / 1.000'],
  ['Mức vượt lớn nhất (đồng)','0',n(big.free_max_cash_vnd)],
  ['Giá trị dự kiến (đồng)',n(big.prefix_L_vnd),n(big.final_L_vnd)]
],[58,69,69,69,69],{focus:2});
comment(s,'Lịch chỉ giữ trần cuối kỳ hơn '+n(big.final_L_vnd-big.prefix_L_vnd)+' đồng nhưng vi phạm trần chi giữa kỳ.',548,82,18.5);

s=page('Giữ trần từng khối có thể làm giảm giá trị tối ưu',
  'Cần so sánh cận của cả hai bài toán để biết trần chi làm giảm giá trị tối ưu bao nhiêu',
  ['Giá trị tối ưu khi chỉ chịu trần cuối kỳ ít nhất bằng giá trị tối ưu khi phải giữ trần từng khối. Vì vậy cận dưới của mức giảm không thể âm.',
   'Với ca 24, lấy 171.900.717 trừ 171.895.015 được 5.702 đồng. Lấy 171.901.693 trừ 171.893.807 được 7.886 đồng. Hai khoảng không giao nhau.',
   'Ở mốc 10 triệu, khoảng cho mức giảm còn chứa 0. Có thể khác biệt giữa hai lịch chỉ phản ánh chất lượng thuật toán, nên chưa xác định được tác động dương của ràng buộc.'],
  [c('100k, vị trí 24 và 10m, vị trí 1','prefix_L_vnd, prefix_U_vnd, final_L_vnd, final_U_vnd, cost_of_prefix_low_vnd, cost_of_prefix_high_vnd'),
   ['method','Phản ví dụ và ràng buộc ngân sách, công thức chặn hiệu hai tối ưu']]);
table(s,214,[413,360,387],[
  ['Mức giảm (đồng)','100.000 khách, ca 24','10 triệu khách'],
  ['Giảm ít nhất',n(case24.cost_of_prefix_low_vnd),n(big.cost_of_prefix_low_vnd)],
  ['Giảm nhiều nhất',n(case24.cost_of_prefix_high_vnd),n(big.cost_of_prefix_high_vnd)]
],[62,93,93],{focus:1});
comment(s,'Ở mốc 10 triệu, hai lịch chênh nhau 9.346 đồng. Khoảng từ 0 đến 70.050 đồng vẫn cho phép hai giá trị tối ưu bằng nhau.',492,116,19.5);

s=page('Ca 10 triệu hoàn tất trong 49 phút 52 giây',
  'Thời gian tính vào hạn 120 phút gồm cả kiểm tra và phát lại trên một luồng',
  ['Tổng thời gian ghi sổ là 2.992,330 giây. Phần đầu gồm lập lịch, kiểm số học và đo riêng lịch gốc. Lượt soát cuối 1.295,474 giây đã gồm 1.022,430 giây phát lại.',
   'Không cộng lại thời gian đã nằm trong tổng. Biểu đồ làm tròn riêng từng cột. Hạn ca loại trừ chờ duyệt, khởi động chung và kiểm ngoài sổ.',
   'Đỉnh bộ nhớ là mức cao nhất của tiến trình. Không cộng đỉnh của nhiều giai đoạn. Một lần thử tải chưa xác định thời gian cam kết cho hệ thống vận hành.'],
  [c('10m, vị trí 1','seconds_last_build, seconds_check, seconds_v0, seconds_recheck, seconds_charged, peak_mib'),
   ['status','history, DONE và CHECKED của 10m, timing'],protocol]);
text(s,'Panel heading',61,168,720,39,'THỜI GIAN THEO CÔNG ĐOẠN (GIÂY)',15.5,navy,true);
plot(s,['Soát cuối','Lập lịch','Đo lịch gốc','Kiểm số học'],
  [big.seconds_recheck,big.seconds_last_build,big.seconds_v0,big.seconds_check].map(Math.round),
  'Thời gian (giây, làm tròn)','extended_cases.csv, 10m, vị trí 1. seconds_recheck, seconds_last_build, seconds_v0, seconds_check. Làm tròn tới giây.',1500,300);
aside(s,806,182,412,n(big.peak_mib,3)+' MiB','Mức RAM cao nhất của tiến trình, dưới trần 1.024 MiB.',30);
aside(s,806,394,412,n(big.seconds_charged,2)+' giây','Tổng thời gian tính vào hạn. Không gồm thời gian chờ duyệt hoặc kiểm ngoài sổ.',30);

s=page('Cách kiểm cận khi quá trình tìm giá dừng sớm',
  'Thuật toán ước tính giá mỗi lượt liên hệ và mỗi đồng ngân sách. Mã dừng 2 chưa cho thấy hội tụ',
  ['Mỗi lịch có một lần tìm giá cục bộ ở mỗi khối. Cùng một khối có thể xuất hiện dưới nhiều lịch. Không cộng các cột rồi gọi là số khối duy nhất.',
   'Giá không âm cho phép chặn giá trị một lựa chọn bằng chi phí tài nguyên theo giá đó cộng phần dư. Mỗi khách chọn tối đa một phương án, nên ta chỉ cần cộng phần dư dương lớn nhất của từng khách.',
   'Giá không tăng theo khối cho phép áp trần tích lũy. Khi chỉ có trần cuối, dùng giá hằng. Kiểm lại cận bằng cách quét mọi lựa chọn và làm tròn ra ngoài.',
   'Sổ công khai cho phép đối chiếu số học. Muốn xác nhận từng đề xuất hợp lệ cần dữ liệu tái tạo. Trong lần biên tập báo cáo này tôi không giải lại.'],
  [['results','cases, stage 10m, metrics.search_codes và metrics.stopped'],['audit','cases, stage 10m, stopped và prefix'],
   ['protocol','Chi tiết khóa, quy tắc chấp nhận giá và yêu cầu quét đủ đề xuất'],['method','Phạm vi kiểm, giới hạn của kiểm số học']]);
table(s,192,[487,332,341],[
  ['Lịch tại mốc 10 triệu','Số lần tìm giá','Số lần dừng mã 2'],
  ['Lịch gốc','1.000',n(big.v0_code2)],
  ['Hai lượt, trần mỗi khối','1.000',n(big.pooled_code2)],
  ['Hai lượt, chỉ trần cuối kỳ','1.000',n(big.free_code2)]
],[59,77,77,77],{focus:2});
comment(s,'Bộ kiểm quét mọi đề xuất hợp lệ để tính lại cận trên theo giá đã ghi.',513,96,19);

s=page('Hai nền tảng cho cùng lựa chọn trên 15 ca nhỏ',
  'Phép so sánh Windows với Ubuntu chỉ dùng mẫu phát triển đến 50.000 khách',
  ['Các ca phát triển dùng các khối lồng nhau. Đọc tỷ lệ trùng hồ sơ riêng với tỷ lệ khớp quyết định và cận.',
   'Có 14 khối khác mảng rủi ro, trong đó hai khối còn khác giá trị. Bốn hệ số giá tiền lệch hơn 64 đơn vị ở chữ số cuối của số thực, nhưng giá nguyên sau quy tròn vẫn trùng.',
   'Điều kiện cho phép sai khác đã biết được lập sau khi quan sát các ca này. Đổi nền tảng cần kiểm lại trên máy đích và điều tra từng sai khác mới.'],
  [['portability','Hồ sơ tham chiếu Linux sau khi đã đo, 15 ca phát triển'],['linux','exact_record, observations.changed và issues của các ca đã công bố']]);
table(s,194,[744,416],[
  ['Phạm vi đối chiếu','Số trường hợp trùng'],
  ['Hồ sơ kết quả trùng từng byte',linuxStats[1]+' / '+linuxStats[0]],
  ['Khối có dữ liệu quan sát trùng nhau',linuxStats[3]+' / '+linuxStats[2]],
  ['Ca giữ nguyên lựa chọn và cận nguyên','15 / 15']
],[60,84,84,84],{focus:3});
comment(s,'Khi đổi nền tảng, cần kiểm cả dữ liệu đầu vào, lịch và cận trên máy đích.',533,89,18.5);

s=page('Điều kiện trước khi cân nhắc triển khai',
  'Ca 10 triệu cho thấy mô hình chạy được trong hạn thử tải. Hiệu quả vận hành vẫn cần kiểm chứng',
  ['Trước hết cần xác định ngân sách có thể dùng trước hay bắt buộc tuân thủ ở cuối mỗi khối. Lấy ca vượt 392 mốc làm ví dụ nếu người nghe hỏi vì sao không chọn lịch có giá trị cao hơn.',
   'Đề nghị chạy lặp trên hạ tầng đích, kiểm chất lượng dữ liệu và ghi riêng chi phí tính toán. Sau đó mới thiết kế phép đo kết quả thực tế có đối chứng và phê duyệt phù hợp.',
   'Khi giới thiệu dự án, nối đường dẫn /scale/ vào địa chỉ gốc của website Retail Decision Lab. Đối chiếu hai mẫu số ở trang 2 trước khi diễn giải kết quả.'],
  [protocol,mainCase,['portability','Đọc CI trên hai nền tảng và giới hạn suy rộng']]);
for(const [y,key,value] of [
  [194,'Quy tắc ngân sách','Chốt thời điểm kiểm trần và cách xử lý khi chi vượt quỹ tích lũy.'],
  [337,'Đo trên máy đích','Đo lại thời gian và RAM qua nhiều lần chạy. So lịch khi thay thư viện tính toán.'],
  [477,'Giá trị thực tế','Dùng thử nghiệm có đối chứng để đo lợi ích sau khi trừ chi phí.']
]){
  text(s,'Panel heading',61,y,355,78,key,21,navy,true);
  text(s,'Khuyến nghị',450,y,765,82,value,18.5,ink);
}
text(s,'Đường dẫn',61,591,1160,52,'Trên website Retail Decision Lab, mở đường dẫn /scale/ để xem nghiên cứu P01.',16.5,teal,true);

assert.equal(pageData.length,12);
const draft=path.join(workspaceDir,'draft.pptx');
await (await PresentationFile.exportPptx(deck)).save(draft);
const annotated = path.join(workspaceDir,'annotated.pptx');
const receiptPath=path.join(workspaceDir,'validation.json');
const finalPath=path.join(output,'Scale_Brief.pptx');
await fs.writeFile(path.join(workspaceDir,'pages.json'),JSON.stringify(pageData,null,2));
execFileSync(RUNTIME_PYTHON,['-B','-X','utf8',path.join(here,'workbook.py'),draft,annotated,path.join(workspaceDir,'pages.json'),notice]);
await finalizePresentation({...requirements,workspaceDir,candidatePath:annotated,finalPath,
  pythonExecutable:RUNTIME_PYTHON,
  integrityValidatorPath:path.join(helper,'inspect_presentation_package_integrity.py'),
  layoutValidatorPath:path.join(helper,'inspect_presentation_layout_geometry.py'),
  layoutArgs:['--expected-slide-size-emu','12192000,6858000','--validate-bullet-geometry',
    ...requirements.requiredNativeTableOwnerSlides.flatMap(i=>['--require-native-table-slide',String(i)])],
  fontPolicy,verifyArtifactToolImport:true,receiptPath});
const manifest={notice,scope:'P01, báo cáo từ số liệu lưu sẵn, không giải lại',
  normalized_sha256_lf:sources,deck_sha256:sha(await fs.readFile(finalPath)),
  study_head:stats.head,registration:stats.registration,
  metrics:{gap_reduction_pct:'100 × (G0_vnd − G1_vnd) / G0_vnd',
  lower_gain_pct:'100 × (Lpooled_vnd − L0_vnd) / L0_vnd',
  groups:'Trung bình tỷ lệ theo ca, 30 ca chính và hai mốc tải lồng.',
  charged_s:'seconds_done + seconds_recheck, không cộng lặp replay_s',
  website:'Đường dẫn /scale/ theo yêu cầu, không kiểm tra trang trực tuyến.'},
  pages:pageData.map(({cues,...rest})=>rest)};
await fs.writeFile(path.join(output,'manifest.json'),JSON.stringify(manifest,null,2)+'\n');
console.log(finalPath);
