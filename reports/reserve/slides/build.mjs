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
const {summary:S,cases,only,high,dry,max_change,finite,captured}=JSON.parse(await readFile(join(staging,'recomputed.json'),'utf8'));
const {disclaimer:disclosure,primary:P,paired:D,methods:{scalar:A,conditional:B},gates:G}=S;
const R=G.risk.arms;
assert.equal(S.tail_sha256,'acf167ddfe06e5e4a2da2087445be865a68ae9f3f509d056df36c21b35db0430');
assert.equal(S.manifest.plan_sha256,'723743b8962da20419514f1e281cb603f287913a7f879a7e3d82b9ed64dddaf7');
assert.ok(G.passed && G.risk.status==='PASS' && G.economic.status==='PASS');
assert.deepEqual(only,[2,7]);assert.deepEqual(high,[7,17]);
assert.deepEqual(dry,{Windows:[10,10,10,10],Ubuntu:[10,8,9,10]});
assert.deepEqual(captured.map(t=>t.slice(0,19)),['2026-12-27T07:41:59','2026-12-27T09:03:42']);
assert.deepEqual(cases['19'].events,[0,1]);assert.equal(cases['757'].fallback,1);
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
const bodyLayout=ppt.layouts.add('Xác nhận mô phỏng P04');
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
      numberFormatCode:'0.00',textStyle:text(15,navy,true)}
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


// Fields read from the three final confirmation logs and their exit reports.
// No raw schedules, private paths, or identifiers are needed by the slide builder.
const audits={
  "proof": {
    "log_sha256": "f96ea4042c91ee06c941ce90e9a67b299388959b9ccda4fcb8db12fa7bde866f",
    "start": "2026-12-27T09:03:58.8090195Z",
    "exitcode": 0,
    "count_plans": 43000,
    "ledgers": 90000,
    "csv_rows": 15000,
    "tail_sha256": "acf167ddfe06e5e4a2da2087445be865a68ae9f3f509d056df36c21b35db0430"
  },
  "origin": {
    "log_sha256": "75cbd6128140ffe30b1b2c3c1620d1a69965163834e7431528dfe00b4b8a0b58",
    "start": "2026-12-27T09:03:58.8118568Z",
    "exitcode": 0,
    "ladder_checks": 43000,
    "historical_checks": 5000,
    "tail_sha256": "acf167ddfe06e5e4a2da2087445be865a68ae9f3f509d056df36c21b35db0430"
  },
  "strict": {
    "log_sha256": "75a21739030ea04ca2c8208ed6bce8a3e679d11b3e3e2ab4c0ad4879be82892a",
    "start": "2026-12-27T09:03:58.8165962Z",
    "exitcode": 0,
    "replay": true,
    "n": 1000,
    "tail_sha256": "acf167ddfe06e5e4a2da2087445be865a68ae9f3f509d056df36c21b35db0430"
  }
};
for (const v of Object.values(audits)) {
 assert.equal(v.tail_sha256,S.tail_sha256);
 assert.equal(v.exitcode,0);assert.ok(v.start>captured[1]);
}
const n=x=>money(x,2),sg=x=>signed(x,2),rate=x=>n(100*x)+'%',round=x=>+x.toFixed(2);
const dir='reports/reserve/evidence/',sumFile=dir+'summary.json',scores=dir+'scores.csv',protocol='research/reserve_trial/PROTOCOL.md';
const unit='nghìn đồng / 3.000 hồ sơ / 12 tháng';
const source='Nguồn từ '+sumFile+' và scores.csv.';
const rules='Nguồn từ '+protocol+' và '+sumFile+'.';
const paired='Hiệu = phương án theo vùng (conditional) trừ phương án siết đều (scalar).';
function line(s,y,title,description,{x=61,bodyX=329}={}){
 label(s,'Panel heading',title,pos(x,y,bodyX-x-18,60),19,green,true);
 label(s,'Explanation',description,pos(bodyX,y,1214-bodyX,89),17.5,ink);
}
function point(s,txt,y=538,color=green,pt=21) {
 label(s,'Finding',txt,pos(61,y,1159,86),pt,color,true);
}
{
 const s=ppt.slides.add({layoutId:coverLayout.id});
 s.background.fill=palette.brand;
 const title='Dự phòng vốn\ntheo vùng';
 const subtitle='P04. Khi điểm tăng, khoản thiếu vốn\ntrong tình huống xấu thay đổi thế nào?';
 fillLayoutSlot(s,coverTitle,title);
 fillLayoutSlot(s,coverDeck,subtitle);
 label(s,'Product','Retail Decision Lab',pos(69,87,800,50),20,mint,true);
 s.images.add({blob:logo,contentType:'image/png',alt:'Biểu trưng Retail Decision Lab',position:pos(917,202,291,291),fit:'contain'});
 label(s,'Disclosure',disclosure,pos(68,657,1136,30),11,mint,false,{italic:true});
 notes(s,[
 'Giả sử hai cách dự phòng đều qua ngưỡng xác suất vượt vốn. Khi nào chúng ta vẫn nên từ chối kết luận rằng cách có điểm cao hơn an toàn hơn?',
 'Đơn vị quan sát là một danh mục 3.000 hồ sơ trong 12 tháng. Mọi khoản tiền trong bài đều tính bằng nghìn đồng cho một danh mục. Cả dữ liệu và hành động đều là giả lập.',
 'Tôi sẽ tách phép kiểm xác nhận khỏi phân tích tình huống xấu. Kết quả không hướng dẫn cấp tín dụng và không đại diện cho hoạt động của ngân hàng.'],
 [protocol+', Đơn vị và giới hạn, Quy tắc kết luận.',sumFile+', manifest và gates.','Biểu trưng Retail Decision Lab trong '+coverArt+'.']);
 Object.assign(content.at(-1),{title,subtitle});
}
{
 const s=page('Điểm tăng, nhưng mức thiếu vốn ở đuôi cũng tăng',
 'Chênh lệch giữa dự phòng theo vùng và siết đều, tính bằng '+unit,
 source,
 ['Cách siết đều bớt cùng một tỷ lệ ở trần tổng và trần vùng. Cách theo vùng ước lượng lượng vốn sử dụng khi từng vùng chịu cú sốc. Đây là hai phương pháp chính đã ấn định trước.',
 'Cả hai đạt điều kiện về xác suất vượt vốn. Chênh lệch điểm trung bình dương và qua phép kiểm thứ hai. Tôi chỉ kết luận tăng điểm trong mô phỏng theo các giả định đã chốt.',
 'Số bên phải đến từ nhóm phép thử phụ. Đó là mức thiếu bình quân trong 5% tình huống bất lợi nhất của từng danh mục, sau đó lấy trung bình qua danh mục.',
 'Hai số có cùng đơn vị nhưng dùng kịch bản và mục đích khác nhau. Không lấy số thứ nhất trừ số thứ hai để thay thước đo đã đăng ký.'],
 [sumFile+', primary.mean, gates và paired.aux_es95_k.',scores+', score và aux_es95_k.',paired]);
 hero(s,61,171,527,sg(P.mean),'Điểm trung bình tăng','Cả hai cách qua cổng rủi ro. Cận dưới một phía 95% của chênh lệch điểm là '+n(G.economic.lower95)+', lớn hơn 0.');
 hero(s,653,171,550,sg(D.aux_es95_k.mean),'Mức thiếu vốn ở đuôi tăng','Trong 5% tình huống xấu nhất của mỗi danh mục, mức thiếu bình quân tăng từ '+n(A.aux_es95_k)+' lên '+n(B.aux_es95_k)+'.',brown);
 point(s,'Qua cùng một ngưỡng chưa đủ để kết luận hai cách có rủi ro ngang nhau.',540,green,18.5);
}
{
 const s=page('Hai cách dự phòng dùng cùng trần vốn ban đầu',
 'Mỗi danh mục có trần tổng 165.000 và trần mỗi vùng 51.150, tính bằng '+unit,
 rules,
 ['Tại thời điểm lập kế hoạch, giới hạn tổn thất kỳ vọng là 15.000 nghìn đồng, tối đa 60 lượt rà soát và nhiều nhất một hành động trên mỗi hồ sơ. Vượt sau cú sốc là kết quả đo riêng.',
 'Mỗi cách có 21 mức, chạy theo thứ tự đã khóa. Siết đều giảm tỷ lệ từ 18% xuống 8%. Theo vùng dùng mức dịch log từ 0,30 xuống 0,10 để tính vốn kỳ vọng có chặn. Các mức này có ý nghĩa khác nhau.',
 'Mỗi mức phải có nhiều nhất 37 biến cố trong 1.024 lượt hiệu chỉnh. Đó là phép thử đuôi trái ở mức 2,5% cho từng dãy, với giả thuyết rủi ro từ 5% trở lên. Dừng ở lần đầu trượt.',
 'Trong các mức đã qua và phương án dự phòng chung, chọn giá trị dự báo cao nhất. Phương án chung giữ trần ngay cả khi mức sử dụng đạt 100%. Xác suất sai đồng thời tối đa 5% cho hai dãy trên một danh mục theo giả định của giao thức.',
 'Bộ chọn không thấy nhiễu chấm, chỉ số vùng nóng hay mã sinh. Danh sách ứng viên được khóa trước hiệu chỉnh, quyết định cuối được khóa trước chấm.'],
 [protocol+', Đơn vị và giới hạn, Phương pháp và hiệu chỉnh.',sumFile+', fallback_counts.']);
 table(s,[['Cách lập kế hoạch','Siết đều (scalar)','Theo vùng (conditional)'],
 ['Tạo 21 mức','Giảm trần tổng và trần vùng theo cùng một tỷ lệ.','Tính vốn dự kiến khi từng vùng lần lượt chịu cú sốc lớn hơn.'],
 ['Khoảng thử','Giảm từ 18% xuống 8% theo bước 0,5 điểm phần trăm.','Hạ mức dịch trên thang log từ 0,30 xuống 0,10 theo bước 0,01.'],
 ['Dùng dự phòng chung',money(S.fallback_counts.scalar)+' / 1.000 danh mục',money(S.fallback_counts.conditional)+' / 1.000 danh mục']],
 [293,413,448],{top:175,header:56,row:88,bodyPt:16,boldFirst:true});
 point(s,'Dừng mỗi dãy ngay khi một mức có trên 37 lần vượt trong 1.024 lượt hiệu chỉnh.',520,green,18);
}
{
 const s=page('Phải tách thời điểm chốt khỏi thời điểm kiểm',
 'Giao thức yêu cầu cam kết danh sách 1.000 mã trước khi mở danh sách cho bộ chạy',
 'Nguồn từ research/reserve_trial/PROTOCOL.md, FREEZE.json và reports/reserve/evidence/reserve-execution.jsonl.',
 ['Trước khi đo, giao thức yêu cầu khóa mã, ngưỡng và dấu SHA-256 của danh sách theo đúng thứ tự. Dấu danh sách bắt đầu bằng 723743b8, dấu khóa là 4db7ec21. Kiểm tra 1.000 mã phân biệt và đúng thứ tự chỉ kiểm được tính nhất quán.',
 'Nhật ký ghi đợt đầu kết thúc ngày 27/12/2026 lúc 07:41:59 UTC và đợt cuối lúc 09:03:42 UTC. Đây là thời điểm ghi nhận các đợt, không dùng làm giờ công bố cam kết. Các dấu tệp tự thân không xác nhận thời điểm công bố hay cách chọn mẫu.',
 'Đối với từng danh mục, phải khóa ứng viên trước hiệu chỉnh và khóa quyết định trước khi mở nhiễu chấm. Không chọn lại sau khi thấy ba kịch bản. Cả hai phương pháp đều giữ các trường hợp dùng phương án dự phòng.',
 'Ba kiểm tra sau lô bắt đầu lúc 09:03:58 UTC, đều trả mã 0 và cùng dấu cuối acf167dd. Kiểm chứng thư đọc '+money(audits.proof.ledgers)+' sổ. Kiểm nguồn gốc so '+money(audits.origin.ladder_checks)+' phương án và '+money(audits.origin.historical_checks)+' đối chứng lịch sử. Kiểm nghiêm ngặt chạy lại đủ '+money(audits.strict.n)+' danh mục.'],
 [protocol+', Quy tắc kết luận và Chẩn đoán và sự cố.',dir+'manifest.json và reserve-execution.jsonl, dòng 1 và 40.','Trích biên bản proof, origin, strict trong build.mjs, mục audits.']);
 line(s,170,'Trước khi đo','Khóa phương pháp, hai cổng và thứ tự mẫu. Dấu tệp cho biết danh sách có thay đổi hay không.');
 line(s,285,'Khi chọn phương án','Khóa ứng viên trước hiệu chỉnh. Sau khi chốt quyết định, chấm cả hai cách trên cùng cú sốc.');
 line(s,397,'Khi đủ mẫu','Ngày 27/12/2026, nhật ký ghi đủ 40 đợt, mỗi đợt 25 danh mục. Ba phép kiểm sau đó cùng xác nhận một dấu cuối.');
 point(s,'Nhật ký ghi xong lô lúc 09:03:42 UTC. Giờ công bố cam kết chưa có trong nhật ký.',540,green,18);
}
{
 const s=page('Cổng 1. Cả hai cận trên đều dưới 5%',
 'Mỗi danh mục đóng góp một phép thử mới. Mỗi cách phải có tối đa 38 biến cố trên 1.000 danh mục',
 rules,
 ['Với mỗi lượt, lần lượt đặt vùng chịu sốc lớn ở bốn vị trí. Nếu tổng vượt trần hoặc có vùng vượt trần ở bất kỳ vị trí nào, tính một biến cố duy nhất. Ngưỡng sai số tiền là 10⁻⁷ nghìn đồng.',
 'Hệ số sử dụng bằng 1,45 ở vùng chịu sốc và 1,20 ở phần còn lại. Nhân tố chung dùng giá trị lớn hơn giữa 0,095 Z và 0,15 Z, không trừ nửa phương sai của nhân tố chung. Phép bao này phụ thuộc luật sinh đã chốt.',
 'Kiểm một phía cho mỗi cách dưới giả thuyết xác suất biên ít nhất 5%. Bác cả hai mới được mở cổng kinh tế. Phép giao này không đòi hỏi hai cách độc lập. Hai cận 95% là cận riêng.',
 'Hai cách cùng vượt ở 26 danh mục. Chỉ siết đều vượt ở '+only[0]+' trường hợp, chỉ theo vùng vượt ở '+only[1]+' trường hợp. Phép kiểm trên trang không so trực tiếp xác suất hai cách với nhau.',
 'Các lượt hiệu chỉnh và 2.048 lượt chẩn đoán của mỗi danh mục không được thêm vào mẫu kiểm chính.'],
 [protocol+', Luật sinh và đo, Quy tắc kết luận 1.',sumFile+', gates.risk.arms.',scores+', cột event theo index.']);
 table(s,[['Phương pháp','Số lần vượt','Tỷ lệ','Cận trên 95%','Giá trị p một phía'],
 ...[['Siết đều',R.scalar],['Theo vùng',R.conditional]].map(([key,x])=>[key,String(x.events),rate(x.events/1000),rate(x.upper95),money(x.p,6)])],
 [248,180,180,246,300],{top:185,row:81,header:59,numeric:[1,2,3,4],boldFirst:true});
 paragraph(s,61,447,534,'Một lần vượt được tính thế nào?','Chỉ cần vượt trần tổng hoặc một trần vùng, dù nhiều trần cùng bị vượt.');
 paragraph(s,652,447,555,'Hai cách có rủi ro bằng nhau?','Chưa thể kết luận. Phép kiểm chỉ so từng cách với mốc 5%.');
}
{
 const s=page('Cổng 2. Chênh lệch điểm trung bình dương',
 'Hiệu điểm bình quân trên ba kịch bản, tính bằng '+unit,
 source,
 ['Lấy thu sau tổn thất kỳ vọng, trừ 2% phần vốn còn chừa theo dự báo và trừ khoản thiếu vốn sau cú sốc. Tổn thất kỳ vọng chỉ bị trừ một lần. Dùng trần gốc để chấm.',
 'Khoản thiếu là số lớn hơn giữa phần vượt dương của tổng và tổng phần vượt dương của từng vùng. Cách này tránh cộng trùng hai lần cùng một phần vượt.',
 'Với mỗi danh mục, tính điểm theo vùng trừ siết đều trong từng kịch bản rồi lấy trung bình đều ba hiệu. Dùng 1.000 hiệu ghép cặp. Không coi 3.000 cặp kịch bản là các quan sát độc lập.',
 'Độ lệch chuẩn của hiệu bằng '+n(P.sd)+', sai số chuẩn bằng '+n(P.se)+'. Cận dưới một phía 95% bằng trung bình trừ phân vị t với 999 bậc tự do nhân sai số chuẩn. Giá trị p xấp xỉ 1,27 × 10⁻²².',
 'Trung vị là '+sg(P.median)+'. Phân vị 10% là '+n(P.p10)+'. Khi bỏ 10 hiệu có độ lớn tuyệt đối cao nhất, trung bình còn '+n(P.trimmed_mean)+'. Đây chỉ là kiểm tra độ nhạy. Phép kiểm t vẫn là xấp xỉ, kể cả khi có đủ 1.000 danh mục.'],
 [protocol+', Quy tắc kết luận 2.',sumFile+', primary và gates.economic.',paired]);
 hero(s,61,170,535,sg(P.mean),'Hiệu điểm trung bình','Điểm của cách theo vùng là '+n(B.score)+', so với '+n(A.score)+' khi siết đều. Theo vùng thắng '+P.wins+' lần và thua '+P.losses+' lần.');
 hero(s,650,170,556,sg(G.economic.lower95),'Cận dưới một phía 95%','Cận dương nên qua cổng kinh tế. Kiểm định t ghép cặp cho kết quả xấp xỉ theo giả định lấy mẫu.',navy);
 point(s,'Điểm = thu sau tổn thất kỳ vọng − 2% vốn chừa lại − mức thiếu vốn',532,green,19);
}
{
 const s=page('Điểm tăng nhiều nhất khi mức sử dụng tăng',
 'Hiệu điểm trung bình của cách theo vùng so với siết đều, tính bằng '+unit,
 source,
 ['Cùng một phương án đã chốt được chấm lần lượt trong ba thế giới. Mức cơ sở giữ nguyên. Khi tăng sử dụng, nhân 1,20 ở vùng thường và 1,45 ở vùng nóng. Khi đảo chiều, các hệ số lần lượt là 0,80 và 0,55.',
 'Ba kịch bản kinh tế dùng nhiễu gốc, khác với lượt kiểm rủi ro dùng phép bao. Không lấy khoản thiếu trong lượt chẩn đoán để thay phần phạt ở điểm kinh tế.',
 'Tính trên các giá trị chưa làm tròn, phần thu ròng tăng '+n(D.avg_net_k.mean)+', chi phí chừa vốn giảm '+n(-D.fee_k.mean)+' và phần thiếu tăng '+money(D.avg_shortfall_k.mean,3)+'. Hiệu cuối bằng '+n(P.mean)+'.',
 'Nếu bỏ trọng số kịch bản tăng sử dụng thì hiệu điểm còn '+n(D.weight0.mean)+'. Nếu kịch bản này chiếm một nửa thì hiệu là '+n(D.weight50.mean)+'. Hai số chỉ để kiểm độ nhạy.'],
 [scores+', base, shift, reversal, avg_net_k, fee_k và avg_shortfall_k.',sumFile+', paired, weight0 và weight50.',paired]);
 label(s,'Chart title','Hiệu điểm theo kịch bản (nghìn đồng)',pos(61,176,695,50),18.5,navy,true);
 bars(s,['Cơ sở','Tăng sử dụng','Đảo chiều'],[{name:'Hiệu điểm (nghìn đồng)',values:[D.base,D.shift,D.reversal].map(x=>round(x.mean)),fill:green}],180,45,
 sumFile+', paired.base, shift, reversal. Theo vùng trừ siết đều, '+unit+'.',pos(56,231,681,348),'Kịch bản');
 aside(s,175,'Thu ròng tăng','Sau khi trừ tổn thất kỳ vọng, thu ròng tăng trung bình '+n(D.avg_net_k.mean)+' nghìn đồng.',{x:773,w:432});
 aside(s,365,'Chi phí chừa vốn giảm','Chi phí này giảm '+n(-D.fee_k.mean)+' nghìn đồng. Phần phạt do thiếu vốn tăng '+money(D.avg_shortfall_k.mean,3)+' nghìn đồng.',{x:773,w:435,h:167});
}
{
 const s=page('Mức thiếu bình quân ở đuôi tăng '+n(D.aux_es95_k.mean)+' nghìn đồng',
 'Mỗi danh mục có 2.048 lượt chẩn đoán riêng. Đơn vị là '+unit,
 source,
 ['Trong mỗi lượt phụ, xét điểm nóng bất lợi nhất trên bốn vùng và tính mức thiếu. Với từng danh mục, lấy bình quân của 5% lượt xấu nhất, rồi bình quân đều trên 1.000 danh mục.',
 'Năm phần trăm của 2.048 là 102,4. Có thể hình dung lấy 102 giá trị lớn nhất rồi thêm 0,4 lần giá trị thứ 103, chia cho 102,4. Khi có nhiều giá trị bằng nhau ở ngưỡng, phân bổ đúng phần khối lượng còn thiếu.',
 'Thước đo này có thể gồm cả các lượt không thiếu nếu tần suất vượt thấp hơn 5%. Đây không phải bình quân có điều kiện chỉ trên các lượt vượt.',
 'Tần suất vượt trong phép thử phụ tăng từ '+rate(A.aux_union)+' lên '+rate(B.aux_union)+'. Thiếu bình quân qua mọi lượt tăng từ '+n(A.aux_shortfall_k)+' lên '+n(B.aux_shortfall_k)+'. Sai số chuẩn của hiệu đuôi theo danh mục bằng '+n(D.aux_es95_k.se)+'.'],
 [protocol+', Chẩn đoán và sự cố.',scores+', aux_union, aux_shortfall_k và aux_es95_k.',sumFile+', paired.aux_es95_k.']);
 label(s,'Chart title','Thiếu bình quân trong 5% lượt xấu nhất',pos(61,177,690,50),18.5,navy,true);
 bars(s,['Siết đều','Theo vùng'],[{name:'Mức thiếu ở đuôi (nghìn đồng)',values:[round(A.aux_es95_k),round(B.aux_es95_k)],fill:palette.chartAmber}],1500,500,
 sumFile+', methods.scalar và methods.conditional, aux_es95_k. '+unit+'.',pos(56,234,668,344),'Cách dự phòng');
 aside(s,175,'Tính riêng từng danh mục','Lấy mức thiếu bình quân ở 5% lượt xấu nhất, sau đó lấy trung bình trên 1.000 danh mục.',{x:752,w:461});
 aside(s,379,'Nhìn trên toàn bộ lượt','Mức thiếu trung bình cũng tăng, từ '+n(A.aux_shortfall_k)+' lên '+n(B.aux_shortfall_k)+' nghìn đồng. Đây là phép đo phụ.',{x:752,w:460,h:172});
}
{
 const s=page('Hai danh mục cho thấy hai chiều đánh đổi',
 'Ví dụ chọn sau khi xem kết quả. Theo vùng trừ siết đều, đơn vị '+unit,
 'Nguồn từ '+scores+', vị trí 19 và 757, cột score, event, fallback và aux_es95_k.',
 ['Hai ví dụ được chọn sau khi xem kết quả để kiểm tra cách diễn giải. Không gán tần suất xuất hiện của hai ví dụ này cho một tổng thể khác.',
 'Vị trí 19, điểm tăng '+n(cases[19].delta)+' nhưng chỉ cách theo vùng vượt trần trong lần kiểm chính. Mức thiếu đuôi tăng từ '+n(cases[19].tail[0])+' lên '+n(cases[19].tail[1])+'. Một lần vượt chưa đủ để ước lượng rủi ro riêng.',
 'Vị trí 757, cách theo vùng chọn dự phòng chung. Mức thiếu ở đuôi về 0 nhưng điểm giảm nhiều nhất lô. Cả hai đều không vượt trong lượt kiểm chính. Dự phòng có chi phí ngay cả khi không phát sinh thiếu.',
 'Ở vị trí 934, cả hai cách đều không vượt trong lượt chính. Riêng theo vùng có 117 trên 2.048 lượt phụ vượt, tức '+rate(cases[934].union)+'. Tần suất phụ này có sai số lấy mẫu và không thay biến cố chính.'],
 [scores+', index 19, 757 và 934 ở hai phương pháp.',sumFile+', primary.removed_positions.',paired]);
 table(s,[['Vị trí','Hiệu điểm','Chênh thiếu ở đuôi','Lượt kiểm rủi ro chính'],
 ...[19,757].map(i=>[String(i),sg(cases[i].delta),sg(cases[i].tail[1]-cases[i].tail[0]),i===19?'Chỉ theo vùng vượt trần':'Cả hai đều không vượt'])],
 [135,237,319,464],{top:178,row:79,header:58,numeric:[1,2],boldFirst:true});
 paragraph(s,61,435,535,'Vị trí 19','Chỉ nhìn phần điểm tăng sẽ bỏ sót cả biến cố vượt trần lẫn mức thiếu ở đuôi tăng.');
 paragraph(s,655,435,552,'Vị trí 757','Phương án dự phòng chung giúp mức thiếu ở đuôi về 0, nhưng điểm giảm mạnh nhất lô.');
}
{
 const s=page('Đổi luật mô phỏng có thể đẩy rủi ro vượt 5%',
 'Tỷ lệ lượt vượt trần tổng hoặc trần vùng, lấy trung bình đều trên các danh mục',
 source,
 ['Bảng dùng các lượt chẩn đoán đã định trước, tách khỏi một lần kiểm chính. Mỗi hàng thay một giả định, giữ nguyên quyết định và tính lại tỷ lệ vượt tổng hoặc vùng.',
 'Kịch bản hai vùng nóng cho phép hai vùng cùng chịu hệ số lớn. Kịch bản tương quan đưa thành phần chung của từng vùng vào nhiễu riêng. Kịch bản tăng sử dụng nhân thêm 1,10 trước khi chặn ở 1.',
 'Khi hạ cả trần tổng và vùng 5%, tỷ lệ vượt lên khoảng 31% ở cả hai phương pháp. Đây là thay luật thử. Trần kế hoạch ban đầu vẫn giữ nguyên.',
 'Với tương quan vùng và hạ trần, theo vùng có tỷ lệ thấp hơn một chút. Với hai vùng nóng và tăng sử dụng, thứ tự đảo lại. Báo cả hai chiều và không chọn lại cách thắng dựa trên bảng này.'],
 [protocol+', Chẩn đoán và sự cố.',scores+', aux_union, aux_double_hot, aux_correlated, aux_more_use, aux_lower_caps.']);
 const scenarios=[['Luật bao ban đầu','aux_union'],['Hai vùng cùng chịu sốc lớn','aux_double_hot'],['Nhiễu tương quan trong vùng','aux_correlated'],['Tăng thêm 10% mức sử dụng','aux_more_use'],['Hạ cả hai loại trần 5%','aux_lower_caps']];
 table(s,[['Giả định trong lượt chẩn đoán','Siết đều','Theo vùng'],...scenarios.map(([name,k])=>[name,rate(A[k]),rate(B[k])])],
 [593,273,289],{top:166,header:52,row:61,numeric:[1,2],boldFirst:true});
 point(s,'Ngay ở luật gốc, '+high[1]+' danh mục theo vùng có tỷ lệ phụ trên 5%. Tỷ lệ này có sai số lấy mẫu.',547,green,18);
}
{
 const s=page('Điều kiện chọn mẫu quyết định cách hiểu mốc 38',
 'Nếu rút đều 1.000 mã phân biệt từ 2 tỷ mã và mỗi mã có nhãn cố định, ngưỡng vẫn giữ nguyên',
 'Nguồn từ quality/reserve_finite/evidence.json và README.md, hai số đếm giả định ở biên rủi ro 5%.',
 ['Đây là phép thử giả định ở biên, tách khỏi hai số đếm 28 và 33 của lô. Giao thức dùng nhị thức với chỉ báo độc lập cùng phân phối. Nếu mẫu là một tập đều không hoàn lại và ánh xạ mã sang nhãn cố định, có thể xét luật siêu bội.',
 'Bảng ghi xác suất đuôi trái khi tỷ lệ tổng thể bằng 5%. Với 38 biến cố, cả hai xác suất đều dưới 5%. Với 39, cả hai đều vượt 5%. Việc đối chiếu không thay đổi quy tắc đã khóa.',
 'Phản ví dụ chọn mẫu lấy 2 triệu khối, mỗi khối 1.000 mã. Dồn mọi nhãn vượt vào 100.000 khối, chọn đều một khối rồi xáo trộn bên trong. Mọi vị trí đều có phân phối đều và không trùng mã, nhưng xác suất gặp 0 biến cố là 95%.',
 'Vì vậy chỉ thấy 1.000 mã khác nhau chưa đủ. Nếu tải máy hoặc phá hòa thay đổi kết quả theo thứ tự, điều kiện mỗi mã có nhãn cố định cũng cần được kiểm tra riêng.'],
 ['quality/reserve_finite/README.md, Hai cách đặt câu hỏi và phản ví dụ chia khối.','quality/reserve_finite/evidence.json, examples và sweep.']);
 table(s,[['Số biến cố giả định','Đuôi nhị thức','Đuôi siêu bội','So với ngưỡng 5%'],
 ...finite.map(x=>[String(x.hypothetical_count),money(+x.protocol_binomial.left_at_five_percent*100,6)+'%',money(+x.finite_hypergeometric.left_at_five_percent*100,6)+'%',x.protocol_binomial.at_most_alpha?'Qua':'Trượt'])],
 [283,280,281,311],{top:174,header:58,row:73,numeric:[1,2],boldFirst:true});
 label(s,'Panel heading','Nếu rút cả một khối 1.000 mã thì sao?',pos(61,426,1155,49),19,navy,true);
 label(s,'Counterexample','Giả sử mọi biến cố nằm trong 5% số khối và chiếm trọn từng khối đó. Khi rút đều một khối, ta có 95% khả năng thấy 0 biến cố dù các mã trong mẫu đều khác nhau.',pos(61,487,1146,117),18);
}
{
 const s=page('Đổi máy có thể làm đổi phương án được chọn',
 'Lô xác nhận chạy trên Windows. Bảng dưới chỉ gồm 10 danh mục diễn tập ở lượt kiểm 52080190276',
 'Nguồn từ quality/reserve_portability/observed.json và README.md. Các lượt 52080190276, 52081182508 và 52081801232.',
 ['Cấu hình xác nhận là Windows AMD64, CPython 3.10.7, NumPy 2.2.6 và SciPy 1.15.3. Không nối lô bằng một cấu hình khác. Phần kiểm tính di động chỉ chạy trên bộ diễn tập 4201 đến 4210.',
 'Giữ nguyên quyết định rồi chấm lại trên Ubuntu ở lượt đầu cho mức lệch tiền tối đa 2,91 × 10⁻¹¹ nghìn đồng. Ngưỡng cho phép ở phép đối chiếu diễn tập là 10⁻⁸. Giải mới lại có thể đổi quyết định.',
 'Trên Ubuntu, các danh mục 4206 và 4209 khác danh sách ứng viên. Ở 4209, bộ đếm hiệu chỉnh thay từ 36 thành 37 và lựa chọn cuối của cách theo vùng thay đổi. Điểm một kịch bản lệch tới '+money(max_change,3)+' nghìn đồng / 3.000 hồ sơ / 12 tháng.',
 'Lượt 52081182508 sau đó ghi nhận hai sai khác trên Windows trong khi Ubuntu khớp. Lượt 52081801232 cố định nhân OpenBLAS Haswell cho kết quả khớp trên cả hai hệ. Điều này chỉ áp dụng cho 10 danh mục diễn tập theo phép so đã nêu.'],
 [sumFile+', manifest.runtime.','quality/reserve_portability/observed.json, jobs.Windows và jobs.Ubuntu, hạt 4209.','quality/reserve_portability/README.md, Kết quả đo trên hai hệ điều hành.']);
 const kinds=['Chấm lại quyết định đã lưu','Giải mới khớp mọi phương án','Giải mới khớp các lựa chọn cuối','Giải mới khớp mọi biến cố'];
 table(s,[['Số danh mục khớp bản lưu','Windows','Ubuntu'],...kinds.map((x,i)=>[x,dry.Windows[i]+' / 10',dry.Ubuntu[i]+' / 10'])],
 [608,268,277],{top:164,row:61,header:53,numeric:[1,2],boldFirst:true});
 point(s,'Ở lượt sau, Windows lệch ở 4206 và 4209.\nKhi cố định nhân OpenBLAS Haswell, hai hệ cùng khớp 10/10 danh mục diễn tập.',500,green,17.5);
}
{
 const s=page('Ba câu hỏi khi bảo vệ kết quả P04',
 'Kết luận cần nói rõ đơn vị đo, điều kiện lấy mẫu và phạm vi của bằng chứng',
 'Nguồn từ research/reserve_trial/PROTOCOL.md, reports/reserve/evidence/summary.json và quality/reserve_portability/README.md.',
 ['Nếu chỉ có một phút, tôi sẽ nói cách theo vùng đạt điểm trung bình cao hơn dưới luật đã khóa, nhưng mức thiếu vốn ở đuôi cũng tăng. Chưa thể coi hai cách ngang rủi ro.',
 'Với người hỏi kỹ thuật, hãy mô tả đúng ba tập nhiễu dùng cho hiệu chỉnh, biến cố chính và chẩn đoán. Nhiễu chấm kinh tế có luồng riêng. Một danh mục chỉ đóng góp một quan sát cho từng cổng.',
 'Để bảo vệ khả năng tái lập, hãy phân biệt chấm lại phương án đã lưu với giải mới. Nêu điều kiện môi trường và một trường hợp quyết định thật sự thay đổi trên lô diễn tập.',
 'Một bước nghiên cứu tiếp theo là định trước ngưỡng mức thiếu đuôi và tiêu chí so sánh ở cùng mức rủi ro, sau đó kiểm trên mẫu mới. Đây là đề xuất, chưa phải kết quả của lô hiện tại.'],
 [protocol+', Quy tắc kết luận.',sumFile+', primary, gates, paired.aux_es95_k.','quality/reserve_portability/README.md, Hai câu hỏi kiểm tra riêng.']);
 line(s,176,'Vì sao là 1.000?','Mỗi danh mục góp một chỉ báo vượt trần và một hiệu điểm. Các lượt hiệu chỉnh và chẩn đoán có mục đích riêng.');
 line(s,301,'An toàn hơn?','Cả hai cách đều qua ngưỡng 5%. Cách theo vùng có điểm cao hơn, nhưng phần thiếu vốn trong tình huống xấu cũng cao hơn.');
 line(s,422,'Cần kiểm gì tiếp?','Đặt trước giới hạn cho mức thiếu ở đuôi, rồi so điểm trên mẫu mới khi hai phương pháp chịu cùng mức rủi ro.');
 point(s,'Kết quả này chỉ áp dụng cho mô phỏng. Không dùng để quyết định cấp tín dụng.',551,green,17.5);
}
// Stage and validate a fresh package. Never replace an existing published deck.
const candidatePath=join(staging,'candidate.pptx');
await mkdir(join(staging,'output'),{recursive:true});
const finalPath=join(staging,'output','Reserve_Brief.pptx');
assert.equal(slideNo(),13);
assert.deepEqual(chartOwners,[7,8]);
assert.deepEqual(tableOwners,[3,5,9,10,11,12]);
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
  maxTotalSlideCount:13,nativeChartContracts:[],requiredNativeTableOwnerSlides:tableOwners,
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
