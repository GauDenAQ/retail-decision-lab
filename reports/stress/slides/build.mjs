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

const proof=JSON.parse(execFileSync(process.env.LAB_PYTHON||'.venv/Scripts/python.exe',
  ['-B','-X','utf8','-m','quality.stress_release','summary'],{encoding:'utf8',maxBuffer:1024*1024}));
assert.deepEqual(proof,JSON.parse(await readFile('quality/stress_release/summary.json','utf8')));
const {notice:disclosure,studies:{P02:M,P03:D,P13:A}}=proof;
const X=M.posthoc_4620,F=D.fixed_20bp,H=D.posthoc_base,Q=A.scenes.shift,V=Q.methods,E=A.worst_shift_premium;
assert.ok([M,D].every(x=>x.phase==='reused_development') && A.phase==='locked_simulation_evaluation');
assert.deepEqual([M.primary.n,D.primary.n,A.primary.n],[12,30,150]);
const money=(n,d=0)=>new Intl.NumberFormat('vi-VN',{minimumFractionDigits:d,maximumFractionDigits:d}).format(n).replace(/^-/, '−');
const signed=(n,d=0)=>(n>0?'+':'')+money(n,d);
// Keep the fee crossover and both cost ledgers linked to paired observations.
const bridge=JSON.parse(await readFile('research/funding_stress/bridge/development.json','utf8')).rows;
assert.equal(bridge.length,30);
const mean=values=>values.reduce((a,b)=>a+b,0)/values.length;
function effect(bp) {
  return mean(bridge.map(({methods:{dated,bucket}})=>dated.score_k-bucket.score_k
    -bp*(dated.shortage_k_days-bucket.shortage_k_days)/3650000));
}
const crossing=effect(0)/(effect(0)-effect(1));
assert.ok(Math.abs(crossing-H.full.break_even_bp)<1e-7);
assert.ok(effect(237.14)>0 && effect(237.15)<0);
const limits=H.full.posthoc_fieller_bp.map(value=>money(value,2)).join('–');
const panel=JSON.parse(execFileSync(process.env.LAB_PYTHON||'.venv/Scripts/python.exe',
  ['-B','-X','utf8','-m','quality.stress_release','chart','P13'],{encoding:'utf8',maxBuffer:16*1024*1024}));
const shift=panel.rows.filter(x=>x.scene==='shift');
const peers=k=>new Map(shift.filter(x=>x.method===k).map(x=>[x.seed,x]));
const premium=peers('premium'),simple=peers('simple');
assert.equal(premium.size,150);
assert.equal(simple.size,150);
const difference=k=>mean(Array.from(premium,([seed,row])=>row[k]-simple.get(seed)[k]));
const terminal=difference('terminal_cost_k'),fullCost=difference('full_k');
assert.ok(Math.abs(difference('operating_k')-A.primary.mean_k)<1e-7 &&
          Math.abs(fullCost-terminal-A.primary.mean_k)<1e-7 && terminal<0);
const eligible=Object.keys(V).filter(k=>V[k].eligible).sort((a,b)=>V[a].operating_k-V[b].operating_k);
assert.ok(eligible.length===7 && eligible[0]==='premium' && !eligible.includes('simple'));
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
      numberFormatCode:slideNo()===3?'0.00':'0',textStyle:text(15,navy,true)}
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


const src='quality/stress_release/summary.json';
const menu='Nguồn từ Retail Decision Lab, nghiên cứu gói dịch vụ P02 và kiểm chéo về nhóm ngoài mẫu.';
const dated='Nguồn từ Retail Decision Lab, nghiên cứu tái tục P03 và kiểm chéo chi phí bù vốn.';
const cash='Nguồn từ Retail Decision Lab, nghiên cứu mức phục vụ P13 và kiểm chéo lịch tiếp quỹ.';
const all='Nguồn từ Retail Decision Lab, báo cáo Ba quyết định bán lẻ khi giả định thay đổi.';
const n=x=>money(x,2),sg=x=>signed(x,2),interval=x=>x.ci95_k.map(n).join(' đến ');
function point(s,txt,y=538,color=green,pt=21) {
 label(s,'Finding',txt,pos(61,y,1159,86),pt,color,true);
}
{
 const s=ppt.slides.add({layoutId:coverLayout.id});
 s.background.fill=palette.brand;
 const title='Ba quyết định bán lẻ\nkhi giả định thay đổi';
 const subtitle='Khi nào nên mở gói dịch vụ, mời tái tục\nhoặc đổi lịch tiếp quỹ?';
 fillLayoutSlot(s,coverTitle,title);
 fillLayoutSlot(s,coverDeck,subtitle);
 label(s,'Product','Retail Decision Lab',pos(69,87,800,50),20,mint,true);
 s.images.add({blob:logo,contentType:'image/png',alt:'Biểu trưng Retail Decision Lab',position:pos(917,202,291,291),fit:'contain'});
 label(s,'Disclosure',disclosure,pos(68,657,1136,30),11,mint,false,{italic:true});
 notes(s,[
 'Giả sử một cách lập lịch thắng đối chứng ở 27 trong 30 danh mục. Nếu cả hai lịch cùng làm giảm lợi ích so với giữ nguyên, anh chị có muốn triển khai không?',
 'Tôi sẽ xét ba quyết định có thể thay đổi khi ta biết thêm về người vắng mặt, thời điểm cần vốn hoặc mức phục vụ ở từng máy.',
 'Các con số chỉ mô tả những thử nghiệm giả lập. Chưa có dữ liệu để đề xuất hành động với khách hàng thật.'],
 ['quality/stress_release/README.md, bảng Phép so sánh chính và mục Phản ví dụ và điều kiện dừng.','Biểu trưng dự án trong '+coverArt+'.']);
 Object.assign(content.at(-1),{title,subtitle});
}
{
 const s=page('Khi nào nên giữ nguyên phương án hiện tại?',
 'Chỉ P13 dùng mẫu đánh giá riêng sau khi chốt phương pháp. P02 và P03 dùng lại mẫu phát triển',all,
 ['Mỗi dòng có một thước đo riêng. Mức bỏ lỡ thấp hơn, lãi tăng thêm và chi phí tăng thêm có ý nghĩa khác nhau. Không cộng chúng thành lợi ích chung.',
 'Với P02, một gói có thể giảm phần lãi bỏ lỡ nhưng vẫn lỗ. Với P03, tôi đặt phương án không mời bên cạnh cả hai lịch tái tục.',
 'Với P13, tôi lọc lịch theo khả năng phục vụ rồi mới xếp chi phí. Mẫu mới vẫn do cùng mô hình tạo ra.'],
 [src+', studies.P02, P03 và P13, các trường phase, primary, stop.','quality/stress_release/README.md, bảng so sánh và điều kiện dừng.']);
 table(s,[['Quyết định','Bằng chứng trong mô phỏng','Khi nào nên dừng?'],
 ['P02\nMở gói dịch vụ','Quy tắc mới giảm mức bỏ lỡ ở cả 12 thị trường thử.','Chưa biết phần lãi của nhóm ngoài mẫu hoặc chi phí cố định.'],
 ['P03\nMời tái tục','Ở kịch bản cơ sở, lịch theo ngày thắng lịch gộp ở 27/30 danh mục.','Cả hai lịch cùng thua giữ nguyên hoặc chưa rõ nguồn bù vốn.'],
 ['P13\nTiếp quỹ máy ATM','Khi cầu còn 40%, có 7/9 lịch đủ bằng chứng về mức phục vụ.','Không lịch nào đủ bằng chứng khi cầu ở mức gốc hoặc bật tăng.']],
 [258,440,458],{top:183,header:57,row:114,bodyPt:17,boldFirst:true});
}
{
 const s=page('P02 giảm mức bỏ lỡ so với quy tắc chờ cũ',
 'Mức bỏ lỡ là phần lãi mất đi so với khi biết trước thị trường. Mỗi mẫu có 1.000 hồ sơ trong 12 tháng',menu,
 ['Mức bỏ lỡ là lãi tốt nhất nếu biết trước thị trường và được quyền không mở, trừ lãi của quy tắc đang xét.',
 'Ở mỗi mức cân nhắc, lấy trung bình ba tình huống. Chọn mức bỏ lỡ lớn nhất trong năm mức từ 25% đến 100% cho từng thị trường, rồi mới lấy trung bình 12 thị trường.',
 'Quy tắc cân bằng chọn một trong hai bảng cho cả thị trường trước khi thử. Bảng cố định chỉ giữ một thành phần. Cả ba cách trên hình đều hỏi 144 lượt trong mỗi thị trường.',
 'Khoảng t 95% cho mức giảm so với quyền chờ cũ là '+interval(M.primary)+' nghìn đồng. So với một bảng cố định, khoảng từ '+interval(M.pure)+' nghìn đồng chứa 0.'],
 ['research/menu_stress/README.md, bảng Cùng thông tin về trả phí. Mẫu học 18 hạt, mẫu đánh giá phát triển 12 hạt.',
 src+', P02.grid_worst_regret_k, primary, pure và robust_profit_at_25_k. Biểu đồ làm tròn đến hai chữ số thập phân.']);
 label(s,'Panel heading','Mức bỏ lỡ lớn nhất bình quân (nghìn đồng)',pos(61,182,744,44),18.5,navy,true);
 bars(s,['Quyền chờ cũ','Một bảng cố định','Cân bằng hai biên'],[{name:'Mức bỏ lỡ (nghìn đồng)',values:['option','pure','robust'].map(k=>Number(M.grid_worst_regret_k[k].toFixed(2))),fill:green}],9000,2000,src+', P02.grid_worst_regret_k, option, pure, robust. Bình quân 12 hạt, nghìn đồng trên 1.000 hồ sơ trong 12 tháng, làm tròn đến hai chữ số thập phân.',pos(52,238,721,324),'Quy tắc mở gói');
 aside(s,175,'Giảm '+n(M.primary.mean_k)+' nghìn đồng','So với quyền chờ cũ, quy tắc cân bằng giảm mức bỏ lỡ ở cả 12 thị trường.',{x:807,w:414});
 aside(s,381,'Chỉ giảm '+n(M.pure.mean_k)+' nghìn đồng','So với một bảng cố định, quy tắc cân bằng thắng 6 lần và thua 6 lần.',{x:807,w:414});
 point(s,'Khi chỉ 25% cân nhắc gói, quy tắc cân bằng vẫn lỗ bình quân 5,42 triệu đồng.',566,brown,18.5);
}
{
 const s=page('Gói dịch vụ P02 có thể lỗ dù tỷ lệ trả phí không đổi',
 'Ở cả hai thị trường, 70% khách cân nhắc gói và tỷ lệ trả phí trong từng phân khúc giống nhau',menu,
 ['Đây là phản ví dụ dựng sau khi xem kết quả, ở hạt 4620. Tôi giữ cùng quy tắc chờ cũ, cùng 144 phản hồi và cùng chi phí thử.',
 'Nếu anh chị chỉ được xem số người trả phí theo từng phân khúc, anh chị có phân biệt được hai thị trường này không? Đợi người nghe nêu giả định về người vắng mặt.',
 'Ở thị trường thứ hai, những hồ sơ đóng góp nhiều có thể vắng mặt thường xuyên hơn. Lấy thêm phản hồi trong cùng nhóm có thể không giúp phân biệt hai thị trường.',
 'Ví dụ ban đầu chỉ giữ tỷ lệ trả phí chung cho kết quả âm 803,46 nghìn đồng. Mức âm 322,09 trên trang dùng ràng buộc chặt hơn theo từng phân khúc. Không gán xác suất cho cấu trúc thiếu mẫu này.'],
 ['quality/menu_review/README.md, hậu kiểm hạt 4620. research/menu_stress/EXTENSION.md, ví dụ giữ tỷ lệ chung.',
 src+', P02.posthoc_4620.regular70_k và strict70_k. Lãi tăng thêm so với dịch vụ cũ, bình quân ba tình huống.']);
 hero(s,60,176,544,sg(X.regular70_k),'Khi mỗi kiểu hồ sơ đều vắng 30%','Với quy tắc chờ cũ, nhóm cân nhắc gói vẫn đại diện cho toàn bộ thị trường.',green,43);
 hero(s,657,176,546,sg(X.strict70_k),'Khi nhóm vắng mặt thay đổi','Cùng quy tắc có thể lỗ nếu nhóm vắng mặt gồm nhiều hồ sơ có đóng góp lớn.',brown,43);
 label(s,'Units','Nghìn đồng trên 1.000 hồ sơ trong 12 tháng. Ví dụ hậu kiểm, bình quân ba tình huống.',pos(61,502,1156,48),16,muted);
 point(s,'Nên giữ quyền không mở gói đến khi ước tính được giá trị của nhóm vắng mặt.',555,green,19);
}
{
 const s=page('P03 có thể mất lợi thế khi cần vốn từ ngày 31',
 'Lãi tăng thêm so với không mời, bình quân 30 danh mục. Cả hai lịch thưởng 20 điểm cơ bản mỗi năm',dated,
 ['Lịch gộp khớp tổng vốn nhân số ngày. Lịch theo ngày chỉ tính phần vốn thực sự có mặt khi cần. Khi chấm, cả hai lịch đều dùng dòng tiền theo ngày.',
 'Mỗi dòng ghi lãi tăng thêm so với không mời, tính trên cả kỳ. Hiệu lấy lịch theo ngày trừ lịch gộp trước khi làm tròn. Ở cơ sở có 27 thắng, 1 hòa và 2 thua. Khoảng t 95% của hiệu từ '+interval(D.primary)+' nghìn đồng.',
 'Danh mục 4512 là ca thua lớn nhất ở cơ sở. Hai lịch đều mời 872 lượt. Lợi thế dự báo 3.383,01 nghìn đồng thành bất lợi 769,99 nghìn đồng, chủ yếu do thưởng tăng.',
 'Khi cả ba nhu cầu dời sang ngày 31, khoảng hiệu từ '+interval(F.late.effect)+' nghìn đồng chứa 0. Khi đảo biên, tương quan cũng tăng nên chưa tách được từng nguyên nhân.'],
 ['research/funding_stress/README.md, bảng Kịch bản sau chốt và phần Hạt 4512.',src+', P03.fixed_20bp, scores_k và effect.mean_k. Phí bù vốn bổ sung chưa áp dụng.']);
 const scenes=[['base','Cơ sở'],['lag','Vốn bị giữ 7 ngày'],['late','Cần vốn từ ngày 31'],['stress','Biên thấp, tương quan cao, trễ 7 ngày'],['reversal','Đảo biên, tương quan cao']];
 table(s,[['Nghìn đồng mỗi danh mục cả kỳ','Lịch gộp','Theo ngày','Chênh lệch'],
 ...scenes.map(([k,t])=>[t,n(F[k].scores_k.bucket),n(F[k].scores_k.dated),sg(F[k].effect.mean_k)])],
 [523,207,213,213],{top:170,header:55,row:58,bodyPt:16.5,numeric:[1,2,3],highlight:[1]});
 point(s,'Khi đảo biên, cả hai lịch đều lỗ so với không mời tái tục.',547,brown,22);
}

{
 const s=page('Phí bù vốn có thể đảo thứ tự hai lịch tái tục P03',
 'Hậu kiểm ở kịch bản cơ sở. Giữ nguyên lịch khi thay đổi phí. Phí và thưởng tính bằng điểm cơ bản năm',dated,
 ['Bảng cho biết lãi theo ngày trừ lãi gộp, tính bằng nghìn đồng cho cả kỳ của mỗi danh mục. Cột giữa chỉ cho thưởng 20 điểm. Cột cuối cho chọn 10, 20 hoặc 30 điểm cơ bản năm.',
 'Với ba mức thưởng, đỉnh thiếu sau đệm của lịch theo ngày tăng bình quân 223,03 triệu đồng. Phụ phí dựa trên tổng phần vốn thiếu sau đệm theo từng ngày, không tính riêng từ đỉnh.',
 'Lợi thế ban đầu là 2.719,65 nghìn đồng. Mỗi điểm phí năm làm mất khoảng 11,47 nghìn đồng. Tính trên 30 danh mục, hiệu bình quân đổi dấu ở khoảng '+money(crossing,9)+' điểm. Tại 237,14 và 237,15 điểm, hiệu lần lượt là '+signed(effect(237.14),6)+' và '+signed(effect(237.15),6)+' nghìn đồng.',
 'Ở 250 điểm, khoảng t 95% của hiệu với ba mức thưởng từ '+interval(H.full.effect_by_bp[250])+' nghìn đồng, vẫn chứa 0. Không cộng lại phí đã tính trong biên và không dùng mốc này làm ngưỡng vận hành.'],
 ['research/funding_stress/bridge/development.json, rows, dated và bucket. Lấy hiệu lãi trừ phụ phí năm nhân hiệu số dư thiếu tích lũy sau đệm, chia 3.650.000.','quality/funding_review/README.md, bảng độ nhạy phụ phí và phần nguồn bù. Hai đầu dải phí đều đã làm tròn.',src+', P03.posthoc_base.fixed và full. Phí tính theo điểm cơ bản năm, hiệu tính bằng nghìn đồng mỗi danh mục cả kỳ.']);
 label(s,'Panel heading','Lãi của lịch theo ngày trừ lịch gộp (nghìn đồng cả kỳ)',pos(61,172,707,45),18,navy,true);
 table(s,[['Phí bù vốn năm','Thưởng 20','Thưởng 10, 20, 30'],
 ...[0,100,250,500].map(k=>[k+' điểm',sg(H.fixed.effect_by_bp[k].mean_k),sg(H.full.effect_by_bp[k].mean_k)])],
 [224,185,245],{top:238,header:55,row:56,numeric:[1,2],bodyPt:16.5});
 hero(s,780,190,440,'≈ '+n(crossing)+' điểm','Phí hòa vốn với ba mức thưởng','Ở 237,14 điểm, lịch theo ngày vẫn hơn '+signed(effect(237.14),3).slice(1)+' nghìn đồng. Ở 237,15 điểm, lịch này kém '+money(-effect(237.15),3)+' nghìn đồng.',brown,36);
 point(s,'Với ba mức thưởng, khoảng t 95% của hiệu chứa 0 khi phí ở dải xấp xỉ '+limits+' điểm.',552,green,20);
}
{
 const s=page('P13 chi thêm để giảm số kỳ hụt từ 39 xuống 0',
 'Cầu còn 40% trong 14 ngày. Mỗi kỳ đạt khi toàn mạng 180 máy phục vụ ít nhất 98% số bó yêu cầu',cash,
 ['Hãy thử chọn giữa lịch đơn giản và lịch tăng dự trữ nếu chỉ biết mức phục vụ trung bình đều vượt 98%. Điểm quyết định là số kỳ hụt ngưỡng.',
 'Lịch đơn giản cộng hai bó. Lịch thích nghi cũ ước tính cầu bị che khi hết tiền. Lịch premium tăng giá thiếu lúc lập lên 30, nhưng khi chấm mọi lịch cùng chịu 12 nghìn đồng cho mỗi bó hụt.',
 'Nhóm chọn premium từ ba biến thể trên 32 hạt phát triển. Trên 150 kỳ mới, kiểm một phía cho xác suất đạt ít nhất 90% với hiệu chỉnh 27 phép so sánh ở mức chung 95%. Cho phép hụt tối đa 4 kỳ.',
 'Premium đạt 150/150 kỳ, đơn giản đạt 111/150. Chi phí bình quân lần lượt là 39.133,01 và 37.812,34 nghìn đồng. Khoảng t 95% cho phần chi thêm từ '+interval(A.primary)+' nghìn đồng. Tính chi phí Premium trừ lịch đơn giản trên cả 150 cặp, kể cả kỳ hụt. Chi phí chính chưa tính phạt hụt tồn cuối kỳ. Riêng khoản phạt của Premium thấp hơn '+n(-terminal)+' nghìn đồng. Nếu cộng phạt, Premium chi thêm '+n(fullCost)+' nghìn đồng. Xếp hạng theo chi phí chính bình quân trên mẫu, chỉ trong bảy lịch đủ bằng chứng.'],
 ['research/service_level/README.md, mục Cầu giảm còn 40%. research/service_level/METHODS.md, mục 5.','research/service_level/evaluation.csv, shift. Ghép theo hạt và so operating_k, terminal_cost_k, full_k.',src+', P13.scenes.shift.methods, max_misses, primary. So chi phí vận hành premium trừ simple.']);
 label(s,'Panel heading','Số kỳ hụt ngưỡng 98% trong 150 kỳ đánh giá',pos(61,176,735,48),18,navy,true);
 bars(s,['Đơn giản','Thích nghi cũ','Premium'],[{name:'Số kỳ hụt trên 150 kỳ',values:['simple','candidate','premium'].map(k=>A.primary.n-V[k].met),fill:green}],45,10,src+', P13.scenes.shift.methods. Số kỳ hụt bằng 150 trừ met của simple, candidate và premium khi cầu còn 40%.',pos(54,238,680,317),'Lịch tiếp quỹ');
 aside(s,174,'Tối đa 4 kỳ hụt','Mục tiêu là ít nhất 90% số kỳ đạt chuẩn. Trên mẫu này, Premium rẻ nhất trong 7 lịch qua ngưỡng.',{x:791,w:422});
 aside(s,377,'Chi thêm '+n(A.primary.mean_k)+' nghìn đồng','Premium so với lịch đơn giản, chưa tính phạt hụt tồn cuối kỳ. Nếu cộng phạt, Premium chi thêm '+n(fullCost)+' nghìn đồng.',{x:791,w:422});
 point(s,'Lịch đơn giản phục vụ bình quân 98,29% số bó nhưng vẫn hụt ngưỡng ở 39 kỳ.',566,green,18.5);
}
{
 const s=page('P13 chưa đủ bằng chứng chọn lịch khi cầu bật tăng',
 'Mỗi tình huống có 150 kỳ. Chín lịch cùng chịu giới hạn tối đa 604 chuyến mỗi kỳ',cash,
 ['Tôi tách hai câu hỏi. Một lịch có đủ bằng chứng về mức phục vụ khi chỉ biết lịch sử không? Nếu biết trước nhu cầu sau bốn ngày đầu đã cố định thì còn cứu được bao nhiêu kỳ?',
 'Cột cuối là số kỳ bất khả thi khi giữ nguyên bốn ngày đầu chung của sáu lịch thích nghi. Đây là phép chặn dùng thông tin tương lai, không cấp thông tin đó cho lịch vận hành.',
 'Ở cầu gốc, 36 trong 39 kỳ đã thiếu quá nhiều ngay trong bốn ngày đầu. Khi cầu bật từ 40% lên 160%, không kỳ nào đã mất cơ hội chỉ vì lượng thiếu đầu kỳ, nhưng 10 kỳ vẫn bất khả thi.',
 'Ở cầu thấp, 0 kỳ bất khả thi cũng không bảo đảm mọi lịch đều đạt. Cần đánh giá từng lịch với thông tin được phép dùng tại thời điểm quyết định.'],
 ['quality/service_review/README.md, bảng số lịch và số kỳ bất khả thi. research/service_level/README.md, phần Cầu gốc và đảo pha.',src+', P13.scenes, eligible_count và impossible.min_lost_fixed4.']);
 table(s,[['Nhu cầu','Lịch đủ bằng chứng','Kỳ không thể đạt dù biết trước cầu\nsau 4 ngày đầu cố định'],
 ...[['shift','Còn 40%'],['base','Mức gốc'],['reversal','Từ 40% lên 160%']].map(([k,t])=>[t,A.scenes[k].eligible_count+' / 9',A.scenes[k].impossible.min_lost_fixed4+' / 150'])],
 [334,312,510],{top:179,header:85,row:78,bodyPt:18,numeric:[1,2],highlight:[1]});
 point(s,'Ở mức cầu gốc, riêng lượng thiếu trong 4 ngày đầu đã khiến 36 kỳ không thể đạt 98%.',542,brown,19);
}
{
 const s=page('P13 đạt 98% toàn mạng dù có máy dưới 90%',
 'Ở mức cầu 40%, lịch Premium đạt ngưỡng toàn mạng trong cả 150 kỳ đánh giá',cash,
 ['Tôi lấy kỳ có tỷ lệ phục vụ toàn mạng thấp nhất của Premium trong tình huống cầu giảm. Thử hỏi có máy nào phục vụ dưới 90% không nếu toàn mạng vẫn phục vụ 98,82%?',
 'Trong kỳ này, mạng thiếu 55 bó trên 4.670 bó yêu cầu. Có 5 máy phục vụ dưới 90% lượng yêu cầu của chính máy. Tỷ lệ toàn mạng cho trọng số lớn hơn cho máy có nhu cầu cao.',
 'Trong 100 kỳ có ít nhất một máy dưới 90%. Trong 15 kỳ có máy thiếu từ ba ngày trở lên. Đây là hai chỉ báo khác nhau, các nhóm có thể giao nhau.',
 'Một phép thử tiếp theo có thể thêm điều kiện riêng cho từng máy. Cần chốt trước tiêu chí rồi kiểm trên mẫu khác.'],
 [src+', P13.worst_shift_premium, hạt 2758185422088. Tỷ lệ bằng 4.615 chia 4.670.',src+', P13.scenes.shift.methods.premium.any_below90 và any_short3.']);
 hero(s,60,176,529,money(E.fill_rate*100,2)+'%','Tỷ lệ phục vụ của cả mạng','Trong kỳ có tỷ lệ thấp nhất, toàn mạng đáp ứng 4.615 trên 4.670 bó yêu cầu. Có 5 máy phục vụ dưới 90% nhu cầu riêng.',green,46);
 hero(s,661,176,553,V.premium.any_below90+' / 150','Số kỳ có máy dưới 90%','Một máy thiếu tiền có thể ít ảnh hưởng đến tỷ lệ chung nếu lượng rút tại máy đó nhỏ.',brown,46);
 point(s,'Nếu cần bảo đảm ở từng máy, phải đặt thêm tiêu chí trước khi thử lịch mới.',553,green,19.5);
}
{
 const s=page('Cần kiểm tra gì trước khi thay đổi quyết định?',
 'Các đề xuất dưới đây dành cho lần thử mô phỏng tiếp theo. Cả ba bài đều chưa có xác nhận thực địa',all,
 ['Nếu chỉ có ngân sách cho một phép kiểm tiếp theo, tôi sẽ hỏi giả định nào dễ đảo quyết định nhất trong bài toán đang xét.',
 'Với gói dịch vụ, thử giải thích vì sao có thêm phản hồi từ cùng nhóm chưa chắc giúp xác định lãi. Với tái tục, thử trình bày cách tính phí bù vốn mà không tính hai lần.',
 'Với tiếp quỹ, nếu thay mục tiêu toàn mạng bằng một điều kiện ở từng máy, liệu lịch rẻ nhất còn đủ điều kiện không? Không thể trả lời từ trung bình toàn mạng.',
 'Khi trình bày kỹ thuật, nêu rõ thời điểm nhìn thấy dữ liệu, đơn vị ghép cặp và một trường hợp phương án thua. Các khoảng t trong phần ghi chú mô tả chênh lệch theo hạt. Không coi các tình huống của cùng hạt là những mẫu độc lập.'],
 ['quality/stress_release/README.md, các mục Phản ví dụ và điều kiện dừng, Ba câu hỏi khi bảo vệ trước nhà tuyển dụng.','research/menu_stress/README.md, research/funding_stress/README.md và research/service_level/README.md, phần giới hạn nghiên cứu.']);
 table(s,[['Quyết định','Phép kiểm đề xuất','Câu hỏi cần trả lời'],
 ['P02\nMở gói','Đo riêng chi phí cố định và phần lãi của nhóm ngoài mẫu.','Nếu người vắng mặt đóng góp nhiều, mở gói còn có lãi không?'],
 ['P03\nTái tục','Tính vốn thiếu từng ngày sau đệm và định giá nguồn bù.','Sau khi trừ phí, lịch mời còn hơn phương án giữ nguyên không?'],
 ['P13\nTiếp quỹ','Đổi lịch 4 ngày đầu cho cả nhóm so sánh và thử trên mẫu mới.','Có thể đạt mục tiêu toàn mạng mà vẫn bảo đảm mức phục vụ ở từng máy không?']],
 [222,430,504],{top:188,header:55,row:116,bodyPt:17,boldFirst:true});
}
// Stage and validate a fresh package. Never replace an existing published deck.
const revision=process.argv[2];
assert.match(revision || '', /^[a-z0-9_-]{1,24}$/);
const staging=resolve(TMP_DIR,revision);
await mkdir(staging,{recursive:true});
const candidatePath=join(staging,'candidate.pptx');
await mkdir(join(staging,'output'),{recursive:true});
const finalPath=join(staging,'output','Stress_Brief.pptx');
assert.equal(slideNo(),10);
assert.deepEqual(chartOwners,[3,7]);
assert.deepEqual(tableOwners,[2,5,6,8,10]);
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
  maxTotalSlideCount:10,nativeChartContracts:[],requiredNativeTableOwnerSlides:tableOwners,
  requiredNativeChartOwnerSlides:chartOwners,
  workspaceDir:root,candidatePath,finalPath,pythonExecutable:RUNTIME_PYTHON,
  integrityValidatorPath:join(lib,'inspect_presentation_package_integrity.py'),
  layoutValidatorPath:join(lib,'inspect_presentation_layout_geometry.py'),
  sourcePresentationPath:join(root,'reports/stress/slides/Stress_Brief.pptx'),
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
