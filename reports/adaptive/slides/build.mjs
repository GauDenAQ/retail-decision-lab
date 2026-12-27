/** Build from the repository root. See README.md for the isolated runtime. */
import { Presentation, PresentationFile, SpreadsheetFile } from '@oai/artifact-tool';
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
const demo='https://gaudenaq.github.io/retail-decision-lab/adaptive/?study=reserves';
const report=github+'/blob/main/adaptive/REPORT.md';
const proof='adaptive/summary.json';
const csv='adaptive/observations.csv';
const cross='quality/crosscheck/verified.json';
const disclosure='Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận';
const groups=['pricing','deposits','reserves','shifts','refill'];
const codes=['Biểu phí','Tái tục','Dự phòng','Đổi ca','Tiếp quỹ'];
const modes=['base','shift','reversal'];
const cases=['Cơ sở','Dịch chuyển','Đảo chiều'];
const checked=JSON.parse(execFileSync(RUNTIME_PYTHON,['reports/adaptive/slides/verify.py','--evidence'],
  {encoding:'utf8',maxBuffer:5000000}));
assert.equal(checked.disclaimer,disclosure);
const {studies:D, sample, incident, seed, dev, alternative}=checked;
const get=(k,i)=>D[k].scenarios[modes[i]];
const metric=(k,i,m,f)=>get(k,i).indicators[m].mean[f];
const delta=(k,i,m='reference')=>get(k,i).paired[m].mean;
const avg=vals=>vals.reduce((a,b)=>a+b,0)/vals.length;
const interval=s=>s.primary.ci95.map(x=>money(x,2)).join(' đến ');
const src=(k,f)=>proof+', studies.'+k+'.'+f+'.';
const protocol='pilots/CONTRACT.md, phần Thiết kế trước khi mở dữ liệu xác nhận.';
const doc=k=>'pilots/'+k+'/PROTOCOL.md';
const foot=k=>'Nguồn từ Retail Decision Lab, thử nghiệm '+k+' trên 100 hạt xác nhận. Các số liệu theo tình huống chỉ dùng để mô tả.';
const seconds=[20,35,45,40,75,50,45,40,35,40,35,35,40,30,35];
assert.equal(seconds.reduce((a,b)=>a+b,0),600);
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
const coverTitle=slot(coverLayout,'Title','title',0,pos(70,242,820,100),style(51,white,true));
const coverDeck=slot(coverLayout,'Subtitle','subtitle',1,pos(75,360,798,154),style(24,mint));
const bodyMaster=ppt.masters.add('Nội dung');
const bodyLayout=ppt.layouts.add('Kết quả thực nghiệm');
bodyLayout.setParentLayoutId(bodyMaster.id);
const titleSlot=slot(bodyLayout,'Title','title',0,pos(60,31,1160,65),style(31,navy,true));
const subSlot=slot(bodyLayout,'Subtitle','subtitle',1,pos(61,101,1158,53),style(18,muted));
const sourceSlot=slot(bodyLayout,'Evidence source','body',2,pos(61,636,1150,25),style(10.5,muted,false,{italic:true}));
const warningSlot=slot(bodyLayout,'Disclosure','body',3,pos(61,667,1104,26),style(11,green,false,{italic:true}));
addSlideNumber(bodyMaster,{position:pos(1152,663,65,31),style:style(12,muted,false,{alignment:'right'})});
const logo=await sharp(await readFile('docs/mark.svg'),{density:1200}).resize(560).png().toBuffer();
const notes=(s,cues,sources)=>{
  const n=seconds[ppt.slides.items.length-1];
  cues[0]=n+' giây. '+cues[0];
  s.speakerNotes.text=makeSpeakerNotesParagraphs({cues,sources});
};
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
  const fmt=max===80000?'# ##0':'0', c=s.charts.add('bar',{position,categories,series,
    barOptions:{direction:'column',grouping:'clustered',gapWidth:series.length>1?62:94,overlap:0},
    hasLegend:series.length>1,legend:{position:'bottom',overlay:false,textStyle:text(14.5)},
    xAxis:{textStyle:text(14.5),line:{fill:muted,width:1,style:'solid'},majorGridlines:null},
    yAxis:{min:0,max,majorUnit:step,numberFormatCode:fmt,textStyle:text(13,muted),
      majorGridlines:{fill:grid,width:1,style:'solid'}},
    dataLabels:{visible:true,position:'outEnd',showValue:true,showLegendKey:false,showSeriesName:false,
      showCategoryName:false,showPercent:false,showBubbleSize:false,numberFormatSourceLinked:false,
      numberFormatCode:fmt,textStyle:text(15,navy,true)}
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
function link(s,txt,x,y,w,url) {
  const run=label(s,'Project resource',txt,pos(x,y,w,53),18,green,true).text.get(txt);
  run.link={uri:url,isExternal:true};run.color=green;
}
function chart(s,heading,categories,names,data,max,step,source) {
  label(s,'Chart heading',heading,pos(61,173,701,53),18,navy,true);
  const series=names.map((name,i)=>({name,values:data[i].map(x=>Number(x.toFixed(2))),fill:[green,palette.chartAmber][i]}));
  bars(s,categories,series,max,step,source,pos(53,233,707,353));
}
function caption(s,tag1,body1,tag2,body2) {
  aside(s,173,tag1,body1,{x:790,w:428,h:145,pt:17});
  aside(s,385,tag2,body2,{x:790,w:428,h:165,pt:17,color:brown});
}
const refNew=['reference','candidate'];
const methods=(key,f,scale=1)=>refNew.map(m=>modes.map((_,i)=>metric(key,i,m,f)*scale));
const unit12='nghìn đồng trong 12 tháng';

// 1. The existing project mark is the only illustration.
{
  const s=ppt.slides.add({layoutId:coverLayout.id});
  s.background.fill=palette.brand;
  fillLayoutSlot(s,coverTitle,'Khi nhu cầu đổi chiều');
  fillLayoutSlot(s,coverDeck,'Năm quyết định trong ngân hàng bán lẻ\nRetail Decision Lab 2.1');
  s.images.add({blob:logo,contentType:'image/png',alt:'Biểu trưng Retail Decision Lab',
    position:pos(922,216,265,265),fit:'contain'});
  label(s,'Disclosure',disclosure,pos(74,654,1090,35),11,mint,false,{italic:true});
  notes(s,[
    'Nếu một phương án thường tốt hơn nhưng làm tình huống xấu nhất tệ đi, anh chị có chọn nó không?',
    'Tôi sẽ dùng bài dự phòng vốn để thử câu hỏi đó ngay trên trình duyệt. Sau đó tôi sẽ chỉ ra một lỗi kỹ thuật có thể khiến việc so sánh thiếu công bằng.',
    'Các kết quả đều đến từ mô phỏng. Nhóm chưa thử trên khách hàng thật.'
  ],[protocol,'Retail Decision Lab, nghiên cứu 2.1. '+github,'Biểu trưng của dự án trong docs/mark.svg.']);
}

// 2. A win on the mean need not be a win on the minimum.
{
  const r=D.reserves;
  const s=page('P04 tăng điểm trung bình nhưng giảm điểm thấp nhất',
    'Với mỗi hạt mô phỏng, hai phương án cùng trải qua ba tình huống',
    'Nguồn từ Retail Decision Lab, 100 hạt cho mỗi bài. Mỗi cột đếm số hạt mà phương án mới có điểm cao hơn đối chứng chính.',
    ['Một hạt tạo ra một bộ dữ liệu giả lập. Ta chấm cùng bộ ấy khi nhu cầu giữ nguyên, dịch chuyển và đảo chiều.',
     'Ở bài dự phòng vốn P04, phương án mới thắng về điểm trung bình trên 65 hạt. Nhưng nếu so điểm thấp nhất của mỗi bên, đối chứng thắng cả 100 hạt.',
     'Với biểu phí P02, số lần thắng tăng khi đổi tiêu chí. Đếm số lần thắng chưa cho biết mỗi lần thắng bao nhiêu.'],
    [proof+', studies.*.primary.wins và studies.*.worst.wins. Mức hòa bằng 10⁻⁸.',protocol]);
  chart(s,'Số lần phương án mới thắng trên 100 hạt',codes,['Điểm trung bình','Điểm thấp nhất'],
    ['primary','worst'].map(f=>groups.map(k=>D[k][f].wins)),120,20,
    proof+' / studies.* / primary.wins, worst.wins. Số hạt thắng khi so với đối chứng chính.');
  caption(s,'Trung bình ba tình huống',
    'So với đệm cố định 5%, dự phòng theo vùng thắng '+r.primary.wins+' lần. Điểm tăng trung bình '+money(r.primary.mean,2)+' nghìn đồng trong 12 tháng.',
    'Tình huống xấu nhất',
    'Nếu so hai điểm thấp nhất của mỗi hạt, dự phòng theo vùng thua cả '+r.worst.losses+' lần, trung bình kém '+money(-r.worst.mean,2)+' nghìn đồng.');
}

// 3. Primary inference is limited to the predeclared comparison.
{
  const names=['P02  Biểu phí','P03  Tái tục','P04  Dự phòng','P09  Đổi ca','P13  Tiếp quỹ'];
  const units=['nghìn đ/12 tháng','nghìn đ/toàn kỳ hạn','nghìn đ/12 tháng','hồ sơ quy đổi/ngày','nghìn đ/14 ngày'];
  assert.deepEqual(groups.map(k=>D[k].primary.mean>0 && D[k].holm_p<.05),[false,true,true,true,true]);
  assert.ok(D.pricing.holm_p<.05);
  const s=page('Bốn phương án tăng điểm, riêng biểu phí giảm điểm',
    'Mỗi bài có 100 hạt độc lập. Với mỗi hạt, lấy trung bình ba hiệu điểm của phương án mới so với đối chứng',
    'Nguồn từ Retail Decision Lab, 500 hạt tạo ra 1.500 lượt mô phỏng. Điểm cao hơn tốt hơn. Các hàng khác đơn vị và kỳ hạn.',
    ['Trước khi chấm, nhóm chốt một đối chứng chính cho mỗi bài. Trong mỗi tình huống, lấy điểm mới trừ điểm đối chứng. Mỗi hạt chỉ góp một quan sát vào phép kiểm định.',
     'Khoảng tin cậy dùng phân phối t với 99 bậc tự do và tính riêng từng bài. Nhóm điều chỉnh năm giá trị p hai phía bằng Holm ở mức 5%.',
     'P02 giảm điểm dù một số tình huống có lợi. P09 quy đổi thời gian chờ và chi phí điều động thành điểm theo hồ sơ đúng hạn. Với P13, điểm bằng số đối của chi phí.',
     'Trọng số bằng nhau chỉ là quy ước. Không cộng tiền giữa các bài hoặc dùng các kết quả này để dự báo lợi nhuận thực tế.'],
    [protocol,proof+', studies.*.primary.mean, primary.ci95, holm_p và unit.',cross+', đối chiếu từng nghiên cứu.']);
  table(s,[['Quyết định','Đơn vị','Chênh lệch','Khoảng tin cậy 95%','p sau Holm'],
    ...groups.map((k,i)=>[names[i],units[i],signed(D[k].primary.mean,2),interval(D[k]),
      D[k].holm_p<.0001?'< 0,0001':money(D[k].holm_p,4)])],
    [218,238,186,350,166],{top:172,header:58,row:60,numeric:[2,3,4],negative:[1],boldFirst:true,bodyPt:16});
  closing(s,'Chỉ năm so sánh chính dùng kiểm định t hai phía và hiệu chỉnh Holm ở mức 5%. Từng khoảng 95% áp dụng riêng cho một bài.',550);
}

// 4. Required reserves at decision time and outcomes after the shock.
{
  const k='reserves';
  const chosen=['baseline','reference','candidate','fixed_10'];
  const s=page('P04 vẫn vượt vốn ở 43 trong 100 lần nhu cầu tăng',
    'Mỗi phương án chốt hạn mức cho 3.000 hồ sơ trước khi biết vùng nào sẽ dùng vốn nhiều hơn',
    foot('P04'),
    ['Tất cả danh mục đều hợp lệ lúc chốt. Điểm bằng thu ròng 12 tháng trừ phí giữ vốn và khoản phạt thiếu vốn. Phần vượt tổng và phần vượt vùng có thể trùng nhau nên chỉ lấy mức lớn hơn.',
     'Khi lập kế hoạch, cách mới tính mức sử dụng tăng 16% nói chung và 32% ở một vùng bất kỳ. Phép thử đẩy hai hệ số lên 20% và 45%, vượt phạm vi bảo vệ.',
     'Đệm 10% chỉ vượt vốn trong 13 lượt khi nhu cầu tăng. Cần cân nhắc phần thu bị bỏ lỡ trong hai tình huống khác trước khi chọn mức đệm lớn.',
     'Các ràng buộc theo vùng dựa trên một tập giả định hữu hạn. Việc sửa nghiệm từ bài toán tuyến tính cho danh mục khả thi, chưa chứng minh tối ưu nguyên.'],
    [src(k,'scenarios.{base,shift}.indicators.*.mean.over_count nhân 100 và reserve_pct'),
     doc(k)+', mục Thế giới giả lập và Phương pháp chốt trước.']);
  chart(s,'Số lượt vượt tổng vốn trên 100 hạt',['Không đệm','Đệm 5%','Theo vùng','Đệm 10%'],
    ['Cơ sở','Nhu cầu tăng'],[0,1].map(i=>chosen.map(m=>100*metric(k,i,m,'over_count'))),120,20,
    src(k,'scenarios.{base,shift}.indicators.*.mean.over_count nhân 100, số lượt vượt tổng vốn'));
  caption(s,'Khi chốt hạn mức',
    'Phương án theo vùng giữ lại trung bình '+money(metric(k,0,'candidate','reserve_pct'),2)+'% vốn. Đối chứng giữ đệm 5%.',
    'Khi nhu cầu vượt dự báo',
    'Nhu cầu tăng 45% ở một vùng và 20% ở các vùng còn lại. Dự phòng theo vùng giảm số lượt vượt vốn từ 76 xuống 43.');
}

// 5. The live demonstration has an offline reconstruction for one extreme seed.
{
  const k='reserves', r=D[k];
  const trio=modes.map(m=>sample[m]);
  const s=page('P04 thua cả ba tình huống ở hạt '+seed,
    'Hạt có chênh lệch trung bình thấp nhất trong 100 hạt, tính bằng '+unit12,
    'Nguồn từ Retail Decision Lab, bảng điểm P04. Chênh lệch tính từ điểm chưa làm tròn. Hạt này minh họa một trường hợp bất lợi.',
    ['Mở liên kết trên trang. Chọn Dự phòng vốn và giữ đối chứng Dự phòng cố định 5%. Theo trọng số mặc định, chênh lệch trung bình trên 100 hạt là '+signed(r.primary.mean,2)+' nghìn đồng.',
     'Bấm Hai cực tiểu. Chênh lệch chuyển thành '+signed(r.worst.mean,2)+' nghìn đồng. Đó là trung bình của hai điểm thấp nhất đã trừ nhau trong từng hạt.',
     'Bấm 100% ở Tăng tại một vùng để thấy '+signed(delta(k,1),2)+' trên cả mẫu. Tìm hạt '+seed+' và đọc hàng Dịch chuyển. Hạt này thua ngay cả khi trung bình toàn mẫu thắng.',
     'Nếu không mở được web, dùng bảng trên màn hình. Tại hạt này, hiệu hai cực tiểu là '+signed(trio[2].candidate-trio[2].reference,2)+'. Hiệu nhỏ nhất lại nằm ở hàng Dịch chuyển.',
     'Đổi tỷ trọng để thăm dò độ nhạy. Thao tác này không tạo ra một kiểm định mới.'],
    [csv+', study=reserves, seed='+seed+', method=candidate và reference.',
     src(k,'primary.min, primary.mean, worst.mean và scenarios.shift.paired.reference.mean'),demo]);
  const rows=trio.map(o=>[o.reference,o.candidate,o.candidate-o.reference]);
  table(s,[['Tình huống','Đệm cố định 5%','Theo vùng','Chênh lệch'],
    ...[...cases,'Trung bình'].map((name,i)=>{
      const vals=i===3?[0,1,2].map(j=>avg(rows.map(row=>row[j]))):rows[i];
      return [name,money(vals[0],2),money(vals[1],2),signed(vals[2],2)];
    })],[280,312,270,296],{top:171,header:56,row:63,numeric:[1,2,3],boldFirst:true,highlight:[4]});
  link(s,'Mở P04 trên trình duyệt',61,535,346,demo);
  label(s,'Demonstration', 'Trên cả mẫu, đổi từ “Theo trọng số” sang “Hai cực tiểu” để thấy chênh lệch chuyển từ '+signed(r.primary.mean,2)+' sang '+signed(r.worst.mean,2)+' nghìn đồng.',pos(428,527,784,90),17);
}

// 6. This case never contributes to a confirmed score.
{
  const o=incident.original,p=incident.price_join;
  const s=page('P03 dừng ở hạt thứ 63 vì đối chứng chưa tối ưu',
    'Hạt 135912259 dùng để chẩn đoán. Mục tiêu kế hoạch tính bằng nghìn đồng trên toàn kỳ hạn',
    'Nguồn từ nhật ký sự cố P03, bộ kiểm độc lập và kết quả giải lại. Tất cả số liệu ở đây thuộc lần xác nhận đầu đã loại.',
    ['Bộ giải báo thành công và độ hở bằng 0. Nhưng cận trên do chính nó báo cao hơn giá trị danh mục đến '+money(incident.objective_change_k,2)+' nghìn đồng.',
     'Khoảng cách tới cận chưa đủ bác bỏ nghiệm. Bằng chứng quyết định là một danh mục khả thi khác có giá trị cao hơn. Nếu giữ kết quả ban đầu, ta có thể phóng đại lợi thế của phương án mới.',
     'Đặt cả hai danh mục đã lưu dưới cùng mục tiêu danh nghĩa cho thấy phương án mới khả thi và tốt hơn. Khi tắt tiền xử lý trên cùng ma trận, bộ giải cũng đạt cận trên. Chưa xác định được phép biến đổi nội bộ nào gây ra sự cố.',
     'Nhóm loại toàn bộ đợt xác nhận đầu của P03, kể cả 186 lượt đã qua kiểm. Các con số ở trang này chỉ phục vụ chẩn đoán.'],
    ['pilots/round1/README.md, phần Khi đối chứng bị chấm thấp.',
     'repair/deposits/incident.json, programs.reference.original và price_join.',
     cross+', excluded_initial_deposits.challenger, reference và difference.']);
  table(s,[['Phép kiểm','Giá trị','Điều có thể kết luận'],
    ['Nghiệm ban đầu',money(o.recomputed_k,2),'Bộ giải báo độ hở bằng 0 dù cận trên là '+money(o.bound_k,2)+'.'],
    ['Danh mục khả thi khác',money(alternative.challenger,2),'Có thể nâng mục tiêu thêm '+money(alternative.difference,2)+' mà vẫn hợp lệ.'],
    ['Ghép hai nửa danh mục',money(p.objective_k,2),'Nghiệm mới đạt cận trên và qua bộ kiểm gốc.']],
    [314,202,642],{top:183,header:58,row:87,numeric:[1],bodyPt:17,negative:[1],highlight:[3]});
  closing(s,'Nhóm loại toàn bộ đợt xác nhận P03 đầu tiên, kể cả 186 lượt đã qua kiểm. Nhóm giữ nguyên mục tiêu và dùng 100 hạt mới để xác nhận lại.',538);
}

// 7. Independent verification of a finite plan, separate from the outcome simulation.
{
  const p=incident.price_join;
  const s=page('P03 kiểm tra nghiệm bằng hai cách độc lập',
    'Tối đa 12 nhóm hồ sơ. Mỗi nhóm có thể giữ nguyên hoặc nhận một ưu đãi theo kỳ hạn',
    'Nguồn từ bản sửa P03, mô hình danh nghĩa của hạt 135912259 và kiểm thử hồi quy trên 30 hạt phát triển riêng biệt.',
    ['Với mỗi nhóm, tính giá trị của từng lựa chọn sau khi trừ chi phí nguồn lực theo giá đối ngẫu. Mức kém hơn lựa chọn tốt nhất của nhóm luôn không âm.',
     'Gọi cận trên là U và nghiệm tốt nhất hiện có là B. Nếu tổng phần kém hơn đã vượt U trừ B, mọi cách ghép tiếp đều không thể cải thiện B. Mã có đệm cho sai số tính toán và dừng nếu vượt giới hạn tìm kiếm.',
     'Bộ kiểm gốc dựng hệ số từ dữ liệu nhóm rồi duyệt cây lựa chọn. Hai đường tính khác nhau giúp phát hiện lỗi ngay cả khi bộ giải báo thành công.',
     'Trên 30 hạt phát triển, hành động và điểm không đổi. Giá đối ngẫu mới làm thay đổi mã băm chứng nhận. Cận chỉ áp dụng cho bài toán lập kế hoạch hữu hạn.'],
    ['repair/deposits/README.md, phần Thuật toán thay thế và chứng minh.',
     'repair/deposits/incident.json, programs.reference.price_join.work và original_audit_leaves.',
     'repair/deposits/development.json, scores_checked, scores_changed và different_certificate_hashes.',
     'pilots/deposits/proof.py, kiểm cận theo từng nhánh.']);
  table(s,[['Cách kiểm tra','Công việc','Bằng chứng ở hạt sự cố'],
    ['Ghép hai nửa','Chia nhóm thành hai nửa. Bỏ cặp không còn cơ hội vượt điểm tốt nhất hiện có.',
     'Trong '+money(p.work.pairs)+' lượt xét cặp, chỉ '+money(p.work.priced)+' lượt cần tính đủ mục tiêu.'],
    ['Duyệt cây độc lập','Dựng lại hệ số và kiểm cận trên của từng nhánh, không gọi bộ giải ghép cặp.',
     'Bộ kiểm chấm '+money(p.original_audit_leaves)+' phương án ở lá và không tìm thấy nghiệm tốt hơn.']],
    [248,476,434],{top:180,header:60,row:140,bodyPt:17,boldFirst:true});
  closing(s,'Khi chạy lại '+dev.seeds+' hạt phát triển, cả '+dev.scores+' điểm đều khớp. Chứng nhận tối ưu chỉ áp dụng cho mô hình lập kế hoạch. Hiệu quả sau quyết định cần phép thử riêng.',554);
}

// 8. Use only the replacement P03 sample for any outcome comparison.
{
  const k='deposits';
  const s=page('P03 giảm số lần lỗ khi vốn dài hạn mất giá',
    'Mỗi hạt có 8.000 hồ sơ. So phương án xét bốn đường giá trị vốn với đối chứng chỉ xét một đường dự báo',
    foot('P03')+' P03 chỉ dùng tập thay thế.',
    ['Mỗi phương án chốt ưu đãi trước khi biết nhu cầu. Phương án mới dành 80% trọng số cho giá trị trung bình và 20% cho đường bất lợi nhất trong mô hình lập kế hoạch.',
     'Vốn chuyển từ tài khoản khác trong cùng hệ thống không tạo nguồn vốn mới. Phải trừ khoản này và tính cả lãi ưu đãi cho người vốn đã định tái tục.',
     'Mỗi cột đếm số hạt có giá trị tăng thêm âm sau khi lấy trung bình trên 256 đường mô phỏng. Các đường trong cùng một hạt có liên hệ với nhau. Số mẫu độc lập vẫn là 100.',
     'Khi lãi suất dài hạn giảm tương đối, phương án mới tăng '+money(delta(k,2),2)+' nghìn đồng so với đối chứng chính. Tuy vậy, mời đồng loạt kỳ 6 tháng theo hạn mức còn tốt hơn '+money(-delta(k,2,'uniform'),2)+' nghìn đồng trong tình huống này.'],
    [src(k,'scenarios.*.indicators.*.negative_scores và scenarios.reversal.paired.{reference,uniform}.mean'),
     doc(k)+', phần Các phương án đã chốt và Cách chấm.','pilots/round1/README.md, cam kết thay 100 hạt.']);
  chart(s,'Số lần lỗ trên 100 hạt so với giữ nguyên',['Cơ sở','Giảm đều','Kỳ dài mất giá'],
    ['Một đường dự báo','Bốn đường dự báo'],
    refNew.map(m=>modes.map((_,i)=>get(k,i).indicators[m].negative_scores)),120,20,
    src(k,'scenarios.*.indicators.{reference,candidate}.negative_scores. Số hạt có điểm âm trên toàn kỳ hạn'));
  caption(s,'Khi kỳ dài mất giá',
    'Số hạt có điểm âm giảm từ 96 xuống 35. Lợi thế trung bình là '+money(delta(k,2),2)+' nghìn đồng trên toàn kỳ hạn.',
    'Khi giá trị vốn giảm đều',
    'Phương án mới có 13 hạt lỗ, nhiều hơn đối chứng một hạt. Mức lỗ và số lần lỗ cần theo dõi riêng.');
}

// 9. Show the losing hypothesis and the absolute levels.
{
  const k='pricing';
  const s=page('P02 kém đối chứng ở hai trong ba tình huống',
    'Một biểu phí chung cho 1.000 hồ sơ. Bảng ghi lãi kỳ vọng tăng thêm, '+unit12,
    foot('P02'),
    ['Đối chứng chọn biểu phí cho lãi kỳ vọng cao nhất theo dự báo gốc. Phương án mới duyệt 1.872 danh mục và giảm phần lãi bỏ lỡ lớn nhất so với danh mục tốt nhất ở từng trạng thái.',
     'Khi khách nhạy với phí hơn, khách có thể chọn dịch vụ cũ hoặc không dùng gói. Phương án mới lỗ ít hơn, nhưng tất cả 100 hạt của nó đều âm sau chi phí quyền lợi và vận hành.',
     'Khi khách ít nhạy phí hơn, lợi thế nghiêng về đối chứng. Đây là bài duy nhất có chênh lệch chính âm sau hiệu chỉnh Holm. Muốn đánh giá mức tiếp cận dịch vụ, cần thêm thước đo riêng.'],
    [src(k,'primary.mean, scenarios.*.means, paired.reference.mean và indicators.candidate.negative_scores'),
     doc(k)+', phần Câu hỏi và phương án.']);
  table(s,[['Tình huống','Tối đa lãi dự báo','Giảm lãi bỏ lỡ','Chênh lệch'],
    ...['Cơ sở','Nhạy phí hơn','Ít nhạy phí hơn'].map((name,i)=>[name,
      ...refNew.map(m=>money(get(k,i).means[m],2)),signed(delta(k,i),2)])],
    [320,310,291,237],{top:190,header:62,row:84,numeric:[1,2,3],negative:[2],boldFirst:true,bodyPt:17.5});
  closing(s,'Khi khách nhạy phí hơn, phương án mới vẫn lỗ ở cả 100 hạt. Tính đều ba tình huống, phương án này kém đối chứng '+money(-D[k].primary.mean,2)+' nghìn đồng.',543);
}

// 10. Raw on-time counts in the chart and the penalized metric in the interpretation.
{
  const k='shifts';
  const s=page('P09 tăng điểm khi hồ sơ dồn về cuối ngày',
    '68 nhân viên xử lý 750 hồ sơ một ngày. Chỉ 24 người có thể đổi ca và mỗi người chỉ đổi một lần',
    foot('P09'),
    ['Đối chứng quyết định một lần ở phút 30. Phương án mới có thể điều một phần ở phút 30 rồi xem lại ở phút 90. Cả hai chỉ biết các lượt đến trước từng mốc và cùng ưu tiên hạn gần nhất.',
     'Khi nhiều hồ sơ đến sớm, trì hoãn điều động làm giảm số hồ sơ đúng hạn. Khi khối lượng công việc quay lại cuối ngày, giữ người cho ca muộn lại có lợi.',
     'Biểu đồ đếm hồ sơ. Điểm chính trừ chi phí giữ quyền, điều động, chờ, tồn và làm lại. Mỗi bên trả 2,4 điểm giữ quyền. Điểm trung bình tăng '+money(D[k].primary.mean,2)+' hồ sơ đúng hạn quy đổi mỗi ngày.',
     'So với quy tắc đợi đến phút 90 rồi điều cả nhóm nếu đủ tải, phương án mới kém '+money(-avg(modes.map((_,i)=>delta(k,i,'delayed'))),2)+' điểm bình quân. Đây là so sánh phụ.'],
    [src(k,'scenarios.*.indicators.*.mean.on_time, primary.mean và scenarios.*.paired.{reference,delayed}.mean'),
     doc(k)+', phần Quyền điều động và điểm.']);
  chart(s,'Số hồ sơ đúng hạn trung bình mỗi ngày',['Cơ sở','Đến sớm','Dồn cuối ngày'],
    ['Chốt ở phút 30','Xét ở phút 30 và 90'],methods(k,'on_time'),800,200,
    src(k,'scenarios.*.indicators.{reference,candidate}.mean.on_time. Làm tròn tới hồ sơ gần nhất'));
  caption(s,'Khi hồ sơ đến sớm',
    'Phương án xét hai lần kém đối chứng '+money(-delta(k,1),2)+' điểm sau chi phí. Phương án mới thua ở '+get(k,1).paired.reference.losses+' trong 100 hạt.',
    'Khi hồ sơ dồn cuối ngày',
    'Phương án mới giữ được người cho ca muộn và tăng '+money(delta(k,2),2)+' điểm sau chi phí. Mỗi điểm tương đương một hồ sơ đúng hạn.');
}

// 11. Costs have the opposite sign to the score.
{
  const k='refill';
  const s=page('P13 giảm chi phí khi cập nhật lịch tiếp quỹ',
    'Mạng giả lập gồm 180 máy trong 14 ngày. Lịch cập nhật cho phép sửa vào đầu ngày 4, 7 và 10',
    foot('P13')+' Các cột làm tròn đến nghìn đồng.',
    ['Mỗi lịch có tối đa 604 chuyến. Lịch cố định dùng nhiều đường dự báo từ đầu kỳ. Lịch mới giữ bốn ngày đầu rồi cập nhật phần còn lại bằng dữ liệu đã thấy.',
     'Máy cạn chỉ cho biết nhu cầu ít nhất bằng lượng đã cấp. Mô hình Poisson dùng thông tin đó thay vì gán phần nhu cầu chưa thấy bằng 0. Khi máy không có tiền lúc mở ngày, quan sát này không cho biết mức cầu.',
     'Chi phí gồm vận chuyển, tồn cuối ngày, thiếu hụt và phạt tồn cuối kỳ. Cả chuyến rỗng vẫn mất phí. Mô hình chưa tính phí tổ chức lại lịch.',
     'Kịch bản đảo chiều giữ cầu ở 40% trong bảy ngày đầu, sau đó lên 160%. Lịch điều chỉnh ở ngày 10 là lịch đầu tiên có thể dùng tín hiệu tăng cầu.'],
    [src(k,'scenarios.*.means.{reference,candidate} đổi dấu để hiển thị chi phí và primary.mean'),
     doc(k)+', phần Câu hỏi và dữ liệu và Chính sách đã định trước.']);
  chart(s,'Tổng chi phí bình quân trong 14 ngày (nghìn đồng)',['Cầu gốc','Cầu còn 40%','Cầu bật tăng'],
    ['Lịch cố định','Lịch cập nhật'],methods(k,'score',-1),80000,20000,
    src(k,'scenarios.*.means.{reference,candidate} nhân −1. Chi phí trong 14 ngày, làm tròn tới nghìn đồng'));
  caption(s,'Chi phí thấp hơn thì tốt hơn',
    'Điểm bằng số đối của chi phí. So với lịch cố định, lịch cập nhật giảm trung bình '+money(D[k].primary.mean,2)+' nghìn đồng trong 14 ngày.',
    'Khi máy đã cạn',
    'Lượng đã cấp chỉ là cận dưới của nhu cầu. Khi sửa lịch, mô hình ước lượng thêm phần nhu cầu không quan sát được.');
}

// 12. A matched-rights comparator puts the cost difference into perspective.
{
  const k='refill',methods=['reference','candidate','simple'];
  const line=(m,f)=>metric(k,1,m,f);
  const s=page('Lịch tiếp quỹ rẻ nhất cũng để thiếu nhiều bó nhất',
    'P13 so sánh ba lịch khi cầu còn 40% suốt 14 ngày. Hai lịch cập nhật có cùng quyền sửa ở ba mốc',
    foot('P13')+' Mức đáp ứng là trung bình tỷ lệ theo từng hạt.',
    ['Quy tắc đơn giản dùng lượng đã cấp để điều chỉnh dự báo và cộng thêm hai bó trong giới hạn. Nó có cùng quyền sửa lịch như mô hình ước lượng cầu bị che khi máy cạn.',
     'So với lịch cố định, cả hai lịch cập nhật đều giảm mạnh số chuyến nhưng để thiếu nhiều bó hơn. Vì vậy, chỉ so với một lịch không được sửa có thể làm nổi bật lợi ích của quyền sửa lịch.',
     'Khi cầu còn 40%, nên hỏi lịch nào giảm phí mà vẫn đạt mức phục vụ yêu cầu. Khi cầu bật tăng, mô hình xử lý dữ liệu máy cạn lại giảm chi phí '+money(delta(k,2,'simple'),2)+' nghìn đồng so với quy tắc đơn giản.',
     'Nếu nhóm vận hành đặt một mức đáp ứng tối thiểu, lựa chọn có thể thay đổi. Cần chốt mức ấy trước một lượt thử mới.'],
    [src(k,'scenarios.shift.indicators.{reference,candidate,simple}.mean.{score,trips,shortage_bundles,fill_rate}'),
     src(k,'scenarios.{shift,reversal}.paired.simple.mean'),doc(k)+', quy tắc simple.']);
  table(s,[['Lịch tiếp quỹ','Chi phí (nghìn đ)','Số chuyến','Số bó thiếu','Đáp ứng'],
    ...methods.map((m,i)=>[['Cố định','Ước lượng khi cạn','Dự báo cộng hai bó'][i],
      money(-line(m,'score'),2),money(line(m,'trips'),2),money(line(m,'shortage_bundles'),2),
      money(100*line(m,'fill_rate'),2)+'%'])],
    [323,241,204,205,185],{top:185,header:60,row:83,bodyPt:17,numeric:[1,2,3,4],boldFirst:true,highlight:[3]});
  closing(s,'Ước lượng nhu cầu khi máy cạn tốn thêm '+money(-delta(k,1,'simple'),2)+' nghìn đồng so với cách cộng hai bó, đổi lại số bó thiếu giảm trung bình '+money(line('simple','shortage_bundles')-line('candidate','shortage_bundles'),2)+' bó.',538);
}

// 13. An exploratory sensitivity analysis, with no post hoc p-value.
{
  const keys=['pricing','reserves','shifts'];
  const s=page('Thay tỷ trọng dịch chuyển có thể đảo kết luận',
    'Gán một tỷ trọng cho tình huống dịch chuyển, chia đều phần còn lại cho cơ sở và đảo chiều',
    'Nguồn từ Retail Decision Lab, tính thêm từ trung bình từng tình huống. Đây là phân tích độ nhạy sau thử nghiệm.',
    ['Ví dụ ở P04, khi bỏ tình huống tăng nhu cầu, chênh lệch trung bình của hai tình huống còn lại là −466,50. Nếu chỉ xét tăng nhu cầu, chênh lệch là +1.705,04 nghìn đồng.',
     'Với tỷ trọng dịch chuyển w, chênh lệch bằng w nhân hiệu khi dịch chuyển cộng một trừ w nhân trung bình hai hiệu còn lại. Giải phương trình cho chênh lệch bằng 0 để tìm mốc trên bảng.',
     'P09 có hướng ngược lại. Khi tình huống đến sớm chiếm hơn khoảng hai phần ba, lợi thế của việc xem xét ở hai mốc mất đi.',
     'Các mốc này phụ thuộc vào mẫu và giả định chia đều. Chưa có căn cứ để coi chúng là tần suất thị trường hay ngưỡng triển khai. P03 và P13 có chênh lệch dương ở cả ba trung bình.'],
    [proof+', studies.{pricing,reserves,shifts}.scenarios.*.paired.reference.mean.',
     'Gọi A là trung bình hiệu ở cơ sở và đảo chiều, B là hiệu khi dịch chuyển. Tỷ trọng hòa bằng A chia cho (A − B). Dùng số chưa làm tròn.',demo]);
  table(s,[['Quyết định','Khi tỷ trọng 0%','Khi tỷ trọng 100%','Tỷ trọng hòa','Khi nào cách mới thắng?'],
    ...keys.map((k,i)=>{
      const a=(delta(k,0)+delta(k,2))/2,b=delta(k,1);
      assert.ok(a*b<0);
      return [['P02  Biểu phí','P04  Dự phòng','P09  Đổi ca'][i],signed(a,2),signed(b,2),
        money(100*a/(a-b),2)+'%',b>0?'Trên mức hòa':'Dưới mức hòa'];
    })],[217,203,233,184,321],{top:181,header:79,row:81,bodyPt:16,headerPt:15,numeric:[1,2,3],boldFirst:true});
  closing(s,'P02 và P04 tính bằng nghìn đồng trong 12 tháng. P09 tính bằng hồ sơ đúng hạn quy đổi mỗi ngày. Tỷ trọng hòa chỉ mô tả mẫu mô phỏng này.',538);
}

// 14. Career demonstration of an independently checkable chain of evidence.
{
  const s=page('Từ một dòng điểm có thể kiểm lại những gì?',
    'Bộ kiểm độc lập tính lại 8.700 điểm từ 1.500 bản ghi quyết định mà không gọi lại bộ giải',
    'Nguồn từ Retail Decision Lab, báo cáo kiểm tra chéo năm bài và gói bản ghi adaptive-1500.zip.',
    ['Trong buổi phỏng vấn, chọn đúng hạt ở trang 5. Tải bảng điểm, tìm quyết định rồi phát lại một trường hợp bất lợi. Có thể mở phần Kiểm tra hành động và tái lập hạt này trên web để lấy câu lệnh.',
     'Ví dụ từ gốc dự án, chạy python -m workbench.revision run reserves --seed 810547523 --scenario shift --out runs/reserves-demo. Chọn thư mục mới cho mỗi lần chạy.',
     'Bộ kiểm dùng chung bộ sinh đầu vào. Sai sót trong bộ sinh có thể ảnh hưởng cả hai lần tính. Chấm lại đúng điểm cũng chưa chứng minh mọi chính sách đều tối ưu.'],
    ['quality/crosscheck/README.md, phần Truy vết và giới hạn.',cross+', records, scores và max_abs_score_error.',
     csv+', trường study, seed, scenario, method và sha256.','workbench/revision.py, lệnh run và verify.']);
  table(s,[['Câu hỏi','Cách kiểm tra','Giới hạn'],
    ['Điểm đến từ đâu?','Đối chiếu mã bài, hạt, tình huống và dấu SHA-256 với nhật ký quyết định.',
     'Dấu khớp giúp kiểm tra tính toàn vẹn. Giả định mô hình vẫn cần kiểm riêng.'],
    ['Lịch có hợp lệ?','Phát lại từng ca làm và từng chuyến. Kiểm tra thông tin đã có ở mỗi mốc.',
     'Lịch có thể hợp lệ nhưng vẫn để hồ sơ trễ hoặc máy thiếu quỹ.'],
    ['Điểm có khớp?','Tính lại chi phí và điểm từ nhật ký. Sai lệch tuyệt đối lớn nhất dưới 10⁻⁷.',
     'Tính lại đúng điểm chưa chứng minh đã chọn phương án tốt nhất.']],
    [252,469,437],{top:175,header:58,row:121,bodyPt:16.5,boldFirst:true});
}

// 15. End with a proposed test and roles rather than a deployment claim.
{
  const s=page('Lần thử tiếp theo nên đặt giới hạn thiếu quỹ',
    'Đề xuất cho P13 trên dữ liệu giả lập mới, cùng quyền sửa lịch và cùng ngân sách chuyến',
    'Căn cứ từ thử nghiệm P13 khi nhu cầu giảm. Thiết kế dưới đây là đề xuất nghiên cứu tiếp.',
    ['Tôi đề xuất thử lại bài tiếp quỹ vì có thể so đồng thời chi phí và lượng cầu chưa phục vụ. Điều cần quyết định trước là mức đáp ứng tối thiểu cho phép.',
     'Nhóm vận hành đặt mức phục vụ và phí sửa lịch. Nhóm mô hình chốt trước đối chứng đơn giản. Kỹ sư kiểm thử phát lại nhật ký và từ chối phương án đọc trước dữ liệu hoặc vượt ngân sách.',
     'Kết quả chỉ có ý nghĩa trong mô phỏng. Nhóm chưa có dữ liệu giao dịch thật để đo tần suất các kịch bản hoặc chứng minh hiệu quả thương mại.',
     'Nếu phải chọn một tiêu chí loại phương án trước khi so chi phí, anh chị sẽ chọn tỷ lệ phục vụ hay số ngày máy thiếu quỹ?'],
    [doc('refill'),src('refill','scenarios.shift.indicators.*.mean.{fill_rate,score}'),github,report,demo]);
  label(s,'Panel heading','Nhóm vận hành',pos(61,198,520,48),22,green,true);
  label(s,'Decision criterion','Chốt mức đáp ứng tối thiểu và phí tổ chức lại lịch. So chi phí giữa các lịch đạt mức phục vụ đã chọn.',pos(61,267,507,202),21);
  label(s,'Panel heading','Nhóm mô hình và kiểm thử',pos(628,198,590,48),22,green,true);
  label(s,'Reproduction','Giữ lịch cộng hai bó làm đối chứng. Phát lại nhật ký để kiểm tra thời điểm nhận dữ liệu và đánh dấu từng ngày thiếu quỹ.',pos(628,267,573,202),21);
  link(s,'Xem mã nguồn',61,540,287,github);
  link(s,'Đọc kết quả đầy đủ',437,540,348,report);
  link(s,'Thử trên trình duyệt',842,540,376,demo);
}

// Stage and validate a fresh package. Never replace an existing published deck.
const revision=process.argv[2];
assert.match(revision || '', /^[a-z0-9_-]{1,24}$/);
const staging=resolve(TMP_DIR,revision);
await mkdir(staging);
const candidatePath=join(staging,'candidate.pptx');
await mkdir(join(staging,'output'),{recursive:true});
const finalPath=join(staging,'output','Adaptive_Brief.pptx');
assert.equal(slideNo(),15);
assert.deepEqual(chartOwners,[2,4,8,10,11]);
assert.deepEqual(tableOwners,[3,5,6,7,9,12,13,14]);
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
    sheet.getRange(col+'1').values=[[['Quyết định (hạt thắng)','Cách giữ vốn (lượt vượt)','Tình huống (hạt lỗ)','Tình huống (hồ sơ/ngày)','Tình huống (nghìn đ/14 ngày)'][i]]];
    assert.equal(sheet.getRange(valueCol+'1').values[0][0],ser.name);
    sheet.getRange(valueCol+'2:'+valueCol+rows).setNumberFormat(i>=3?'#,##0.00':'0');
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
  workspaceDir:root,candidatePath,finalPath,pythonExecutable:RUNTIME_PYTHON,
  integrityValidatorPath:join(lib,'inspect_presentation_package_integrity.py'),
  layoutValidatorPath:join(lib,'inspect_presentation_layout_geometry.py'),
  layoutArgs:['--expected-slide-size-emu','12192000,6858000','--validate-bullet-geometry',
    ...tableOwners.flatMap(n=>['--require-native-table-slide',String(n)])],
  fontPolicy:{basis:'design',families:[font]},verifyArtifactToolImport:true,
  receiptPath:join(staging,'validation.json')
});
console.log({finalPath,receiptPath,chartOwners,tableOwners});
