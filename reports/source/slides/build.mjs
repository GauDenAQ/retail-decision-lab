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

const json = async file => JSON.parse(await readFile(join(root, file), 'utf8'));
const catalog = await json('docs/catalog.json');
const evaluation = await json('reports/evaluation.json');
const scale = await Promise.all(['million','ten-million'].map(n => json('reports/scale/'+n+'.json')));
const E = evaluation.projects;
const cases = catalog.scenarios;
const D = Object.fromEntries(catalog.projects.map(p => [p.pid,p.snapshots.find(s=>s.default).result.methods]));
const disclosure = catalog.disclaimer;
assert.equal(disclosure, 'Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận');
assert.equal(evaluation.notice, disclosure);
assert.equal(evaluation.state,'VERIFIED');
assert.deepEqual(Object.keys(E).sort(), Object.keys(D).sort());
const pairedRuns = Object.values(E).reduce((sum,p) => sum + p.seeds.length,0);
assert.equal(pairedRuns,80);
assert.ok(Object.values(E).every(p=>p.runs.every(r=>r.violations===0)));
const money = (n,digits=0) => {
  assert.ok(Number.isFinite(n), 'Invalid evidence');
  return new Intl.NumberFormat('vi-VN', {maximumFractionDigits:digits,minimumFractionDigits:digits})
    .format(n).replace(/^-/, '−');
};
const signed = (n, digits=0) => (n>0?'+':'') + money(n,digits);
const github='https://github.com/GauDenAQ/retail-decision-lab';
const demo='https://gaudenaq.github.io/retail-decision-lab/';
const results=demo+'#results';
// The extension has a separate run manifest and a separate comparison table.
const appendix=JSON.parse(execFileSync(RUNTIME_PYTHON,['-c',
  'import csv,json; print(json.dumps(list(csv.DictReader(open("reports/extended/summary.csv",encoding="utf-8-sig")))))'],
  {encoding:'utf8'}));
const projectIds=['P13','P14','P15','P16'];
assert.deepEqual(appendix.map(x=>x.project),projectIds);
const ext=Object.fromEntries(await Promise.all(projectIds.map(async pid=>
  [pid,await json('reports/extended/'+pid+'.json')])));
function avg(pid,method,key='kpi') {
  const runs=ext[pid].runs;
  const output=runs.reduce((acc,r)=>acc+r.methods[method][key],0)/runs.length;
  assert.ok(Number.isFinite(output));
  return output;
}
let moreRuns=0;
for(const row of appendix) {
  const pid=row.project, report=ext[pid], comparator=row.comparator;
  assert.equal(row.notice,disclosure);
  assert.equal(report.state,'VERIFIED');
  assert.equal(report.code_hash,row.version);
  assert.deepEqual(report.runs.map(r=>r.meta.seed),row.seeds.split(' ').map(Number));
  assert.equal(report.runs.length,5);
  assert.ok(report.runs.every(r=>r.violations===0 && r.meta.n===+row.n));
  const diff=report.paired[comparator];
  const metrics={baseline:avg(pid,'baseline'),solve:avg(pid,'solve'),comparator_mean:avg(pid,comparator),
    delta:diff.mean,lower:diff.ci95[0],upper:diff.ci95[1],wins:diff.wins,ties:diff.ties,losses:diff.losses};
  for(const [key,v] of Object.entries(metrics)) assert.ok(Math.abs(+row[key]-v)<1e-7);
  moreRuns+=report.runs.length;
}
assert.equal(moreRuns,20);
const palette = { navy:'#102F37', ink:'#143239', green:'#007158', muted:'#506970',
  grid:'#D6E1DE', mint:'#B0F2CD', amber:'#FFBF61', light:'#F1F6F4', white:'#FFFFFF',
  pale:'#DFEFE8', brown:'#984216', chartAmber:'#C2671F', brand:'#132F3A' };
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
const coverTitle=slot(coverLayout,'Title','title',0,pos(70,242,892,100),style(58,white,true));
const coverDeck=slot(coverLayout,'Subtitle','subtitle',1,pos(75,360,914,100),style(26,mint));
const bodyMaster=ppt.masters.add('Nội dung');
const bodyLayout=ppt.layouts.add('Kết quả thực nghiệm');
bodyLayout.setParentLayoutId(bodyMaster.id);
const titleSlot=slot(bodyLayout,'Title','title',0,pos(60,31,1160,65),style(31,navy,true));
const subSlot=slot(bodyLayout,'Subtitle','subtitle',1,pos(61,101,1158,53),style(18,muted));
const sourceSlot=slot(bodyLayout,'Evidence source','body',2,pos(61,636,1150,25),style(10.5,muted,false,{italic:true}));
const warningSlot=slot(bodyLayout,'Disclosure','body',3,pos(61,667,1104,26),style(11,green,false,{italic:true}));
addSlideNumber(bodyMaster,{position:pos(1152,663,65,31),style:style(12,muted,false,{alignment:'right'})});
const logo=await sharp(await readFile('docs/mark.svg'),{density:1200}).resize(560).png().toBuffer();
const notes=(s,cues,sources)=>{s.speakerNotes.text=makeSpeakerNotesParagraphs({cues,sources});};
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
  chartSourcesByOwner.push({source,rows:categories.length+1,cols:series.length+1,series,categories});
}
function aside(s,y,heading,content,{color=green,x=815,w=398,h=128,pt=17}={}) {
  label(s,'Panel heading',heading,pos(x,y,w,44),20,color,true);
  label(s,'Commentary',content,pos(x,y+50,w,h),pt);
}
function closing(s,txt,y=548) {
  label(s,'Interpretation',txt,pos(61,y,1155,80),17,ink);
}

// 1. The supplied application mark is the only raster artwork.
{
  const s=ppt.slides.add({layoutId:coverLayout.id});
  s.background.fill=palette.brand;
  fillLayoutSlot(s,coverTitle,'Retail Decision Lab');
  fillLayoutSlot(s,coverDeck,'Tối ưu quyết định trong ngân hàng bán lẻ');
  s.images.add({blob:logo,contentType:'image/png',alt:'Biểu trưng Retail Decision Lab',
    position:pos(922,216,265,265),fit:'contain'});
  label(s,'Disclosure',disclosure,pos(74,654,1090,35),12,mint,false,{italic:true});
  notes(s,['Câu hỏi mở đầu là ai nên nhận cuộc gọi cuối cùng của chiến dịch.',
    'Mọi ví dụ đều dùng dữ liệu sinh bằng mã. Các kết quả chỉ có giá trị trong mô hình giả lập.'],
    ['Bộ mã nguồn và hướng dẫn chạy tại '+github, 'Bản tương tác tại '+demo, 'Biểu trưng của dự án trong docs/mark.svg']);
}

// 2. Distinguish simulated outcome, ex ante plan and invalid schedules.
{
  const a=cases[0], u=a.independent, b=a.repaired, j=a.joint;
  const uplift=(j.simulated_net/b.simulated_net-1)*100;
  assert.equal(a.n,1000);
  const s=page('Phối hợp các kênh giúp tăng '+money(uplift,1)+'% lợi ích ròng',
    'Một chiến dịch giả lập trong 30 ngày với 1.000 khách và ngân sách 1,65 triệu đồng',
    'Nguồn dữ liệu từ docs/catalog.json, kịch bản chuẩn với seed 42. Quy tắc tính chi phí trong docs/INTEGRATION.md.',
    ['P02 đề xuất gói dịch vụ, P03 đề xuất tái tục và P04 chỉ chuyển yêu cầu kiểm tra hồ sơ cho con người.',
     'Lịch theo quy tắc chọn đề xuất có giá trị cao nhất còn đủ nguồn lực, sau đó bố trí chuyên viên. Lịch phối hợp chọn kênh và thử lại nếu thiếu người.',
     'Hai lịch đều hợp lệ. Chi mô phỏng lần lượt là '+money(b.simulated_spend,2)+' và '+money(j.simulated_spend,2)+' nghìn đồng. Mức tăng dùng kết quả mô phỏng chưa làm tròn.',
     'Kết quả này đến từ một lần chạy, chưa ước lượng tác động trên khách hàng thật.'],
    ['docs/catalog.json, scenarios[0], trường simulated_net, simulated_spend và contacts.',
     'docs/INTEGRATION.md, phần So sánh ba quy trình. Lệnh python lab.py integrated --profile small --seed 42.']);
  label(s,'Panel heading','Lợi ích ròng mô phỏng, nghìn đồng',pos(61,176,705,45),18,navy,true);
  bars(s,['Theo quy tắc','Phối hợp các kênh'],
    [{name:'Lợi ích ròng, nghìn đồng',values:[b,j].map(x=>Math.round(x.simulated_net)),fill:green}],
    1400,350,'docs/catalog.json, scenarios[0], repaired.simulated_net và joint.simulated_net, nghìn đồng trong 30 ngày, làm tròn.',pos(55,230,675,350));
  aside(s,178,u.duplicates+' khách có đề xuất trùng',
    'Các nhóm lập riêng '+u.proposals+' đề xuất cho '+u.distinct+' khách. Một khách có thể bị nhiều nhóm chọn cùng lúc.',
    {x:788,w:426});
  aside(s,386,'Mỗi khách tối đa một lần',
    'Lịch phối hợp liên hệ được '+j.contacts+' khách, so với '+b.contacts+' khách khi xếp theo quy tắc. Cả hai lịch đều giữ đúng ngân sách.',
    {x:788,w:426,h:167});
}

// 3. Scope and limits.
{
  const s=page('Mười hai bài toán quyết định trong ngân hàng bán lẻ',
    'Bộ kiểm tra có '+pairedRuns+' lượt chạy ngoài mẫu. Mỗi bài dùng dữ liệu mới và đối chứng riêng',
    'Nguồn từ docs/catalog.json, reports/evaluation.json và quy ước tích hợp trong docs/INTEGRATION.md.',
    ['Chạy từng bài riêng để so chính sách với đối chứng trên cùng dữ liệu.',
     'Chiến dịch nhận đề xuất từ P02, P03 và P04, dùng P01 chọn kênh và P07 để phân công.',
     'Các chỉ tiêu có kỳ đo, đơn vị và điểm gốc khác nhau. Cộng toàn bộ kết quả sẽ tính trùng lợi ích.'],
    ['docs/catalog.json, danh sách projects và trường unit của từng bài. reports/evaluation.json, bốn bài đầu có 10 lượt mỗi bài, tám bài còn lại có 5 lượt mỗi bài.',
     'docs/INTEGRATION.md, phần Cùng kỳ đo, ghi nhận một lần.']);
  table(s,[['Nhóm quyết định','Nội dung thử nghiệm','Mã dự án'],
    ['Tiếp cận khách','Chọn kênh, hỗ trợ giao dịch số và giữ chân khách','P01, P05, P10'],
    ['Sản phẩm','Gói phí, tái tục, hoàn tiền thẻ và dịch vụ thanh toán','P02, P03, P06, P11'],
    ['Quản trị rủi ro','Hạn mức và phân bổ vốn khi tổn thất tăng mạnh','P04, P08'],
    ['Vận hành và thử nghiệm','Phân công chuyên viên, bố trí ca và chia quỹ thử nghiệm','P07, P09, P12']],
    [298,610,250],{top:177,header:57,row:77,boldFirst:true,bodyPt:16});
  closing(s,'Chiến dịch phối hợp dùng P02, P03 và P04 để tạo đề xuất, P01 để chọn kênh và P07 để phân công.',558);
}

// 4. Exact enumeration.
{
  const s=page('Ai nên nhận cuộc gọi duy nhất?',
    'P01 có một suất gọi và hai suất nhắn. Bảng cho biết giá trị ròng dự kiến, tính bằng nghìn đồng',
    'Nguồn từ projects/P01/README.md và phép kiểm tra độc lập trong tests/independent/test_p01.py.',
    ['So cả bốn khả năng. Gọi A được 150, gọi B được 225, gọi C được 170 và bỏ gọi chỉ được 135.',
     'Nếu A chuyển sang nhận tin nhắn thì mất 5. Nếu B chuyển sang nhận cuộc gọi thì tăng 80. Mức tăng ròng là 75.',
     'Bài lớn dùng biến nhị phân theo đề xuất. Điều kiện cứng gồm tối đa một lần mỗi khách, công suất kênh và ngân sách.'],
    ['projects/P01/README.md, ví dụ gọi và nhắn cho ba khách.',
     'projects/P01/model.py và tests/independent/test_p01.py.']);
  table(s,[['Khách','Gọi','Nhắn','Gọi hơn nhắn'],['A','100','95','5'],['B','90','10','80'],['C','65','40','25']],
    [125,125,125,226],{top:196,row:81,header:68,numeric:[1,2,3],highlight:[2],bodyPt:19});
  aside(s,186,'Gọi A vì giá trị cao nhất',
    'Gọi A, nhắn B và C.\n100 + 10 + 40 = 150 nghìn đồng.',
    {x:725,w:490,h:105,color:muted});
  aside(s,356,'Gọi B vì nhắn tin kém hiệu quả',
    'Nhắn A, gọi B và nhắn C.\n95 + 90 + 40 = 225 nghìn đồng.',
    {x:725,w:490,h:118});
  closing(s,'Đổi người nhận cuộc gọi làm giảm 5 nghìn đồng ở A và tăng 80 nghìn đồng ở B. Lợi ích ròng tăng 75 nghìn đồng.',550);
}

// 5. Out-of-sample paired comparisons.
{
  const p=E.P01, d=p.paired.greedy;
  const m=p.mean, gap=Math.max(...p.runs.map(r=>r.gap));
  assert.equal(d.wins,d.n);
  const s=page('Phân bổ chung vượt cách chọn tham lam cả 10 lần',
    'P01 so ba cách chọn trên cùng 10 mẫu giả lập mới, mỗi mẫu có 10.000 khách',
    'Nguồn từ reports/evaluation.json, P01. Khoảng tin cậy 95% tính theo chênh lệch từng cặp trên 10 mẫu.',
    ['Xếp theo phản hồi ưu tiên xác suất mua. Tham lam ưu tiên giá trị ròng rồi lần lượt dùng ngân sách còn lại.',
     'Phân bổ chung xét ràng buộc toàn chiến dịch. Khoảng cách lớn nhất tới cận dự báo của bộ giải là '+money(100*gap,4)+'%.',
     'Mỗi phương án được chốt trước khi mở dữ liệu chấm. Khoảng tin cậy chỉ phản ánh biến thiên giữa các lần sinh dữ liệu.'],
    ['reports/evaluation.json, projects.P01.mean, projects.P01.paired.greedy và projects.P01.runs.',
     'projects/P01/README.md, tác động tăng thêm và định nghĩa chi phí.']);
  label(s,'Panel heading','Lợi ích ròng trung bình, nghìn đồng mỗi kỳ',pos(61,175,723,45),18,navy,true);
  bars(s,['Theo phản hồi','Tham lam','Phân bổ chung'],
    [{name:'Trung bình, nghìn đồng mỗi kỳ',values:[m.baseline,m.greedy,m.solve].map(Math.round),fill:green}],
    20000,5000,'reports/evaluation.json, projects.P01.mean, baseline, greedy, solve, nghìn đồng mỗi kỳ, trung bình 10 mẫu, làm tròn.',pos(54,234,714,340));
  label(s,'Paired difference',signed(d.mean/1000,2)+' triệu đồng',pos(813,184,405,88),33,green,true);
  label(s,'Paired difference unit','là mức tăng trung bình mỗi kỳ so với cách chọn tham lam.',pos(815,260,399,103),18);
  aside(s,391,'Khoảng tin cậy 95%',
    'Từ '+money(d.ci95[0]/1000,2)+' đến '+money(d.ci95[1]/1000,2)+' triệu đồng trên các mẫu giả lập.',{h:139});
}

// 6. Model selection is not validation.
{
  const p=D.P02, d=E.P02.paired.separate;
  assert.ok(p.solve.objective > p.separate.objective && p.solve.kpi < p.separate.kpi);
  const row=(name,obj)=>[name,money(obj.objective,1),money(obj.kpi,1)];
  const s=page('Gói phí có dự báo tốt nhất vẫn có thể thua',
    'P02 đo lãi tăng thêm trong 12 tháng, đơn vị nghìn đồng. Mẫu minh họa gồm 1.000 khách',
    'Nguồn từ docs/catalog.json, P02 mặc định với seed 42, và reports/evaluation.json, P02 so với phương án tách gói.',
    ['Khách chọn một gói, giữ dịch vụ cũ, chuyển sang dịch vụ lẻ hoặc ngừng dùng. Chào thêm một gói có thể làm thay đổi nhu cầu với gói còn lại.',
     'Duyệt hết danh mục bảo đảm mức dự báo tốt nhất trên lưới lựa chọn. Sai lệch nhu cầu vẫn có thể đảo thứ tự.',
     'Ở bộ kiểm tra riêng gồm mười mẫu 10.000 khách, cách chọn chung thắng chín lần và hòa một lần khi so với cách tách từng gói.'],
    ['projects/P02/README.md, thiết kế lưới phí. docs/catalog.json, P02, methods.baseline, separate và solve.',
     'reports/evaluation.json, projects.P02.paired.separate.']);
  table(s,[['Cách chọn phí','Dự báo','Kết quả chấm'],row('Biểu phí cố định',p.baseline),
    row('Tách từng gói',p.separate),row('Chọn chung',p.solve)],
    [268,192,224],{top:188,header:69,row:88,numeric:[1,2],highlight:[2],negative:[1],bodyPt:17.5});
  aside(s,180,'Trên mẫu minh họa',
    'Chọn chung có dự báo cao hơn '+money(p.solve.objective-p.separate.objective,1)+' nghìn đồng, nhưng lãi khi chấm thấp hơn '+money(p.separate.kpi-p.solve.kpi,1)+' nghìn đồng.',
    {x:793,w:419,h:157});
  aside(s,392,'Trên 10 mẫu mới',
    'Mỗi mẫu có 10.000 khách. Chọn chung thắng '+d.wins+' lần và hòa '+d.ties+' lần khi so với tách từng gói.',
    {x:793,w:419,h:152});
}

// 7. Deposit balance and profitability are separate quantities.
{
  const p=D.P03.solve;
  assert.ok(Math.abs(p.extra_product_k-p.internal_k-p.extra_bank_k)<1e-6);
  const low=(await readFile('projects/P03/study.csv','utf8')).split(/\r?\n/)
    .find(x=>x.startsWith('17,low_spread,')).split(',');
  const s=page('Bao nhiêu tiền gửi tăng thêm đến từ bên ngoài?',
    'P03 loại phần tiền chuyển giữa các sản phẩm trước khi định giá lợi ích của việc tái tục',
    'Nguồn từ docs/catalog.json, P03 mặc định với seed 42. Kịch bản biên thấp dùng seed 17 trong projects/P03/study.csv.',
    ['Dịch chuyển nội bộ làm tăng số dư sản phẩm nhưng không làm tăng nguồn vốn của ngân hàng.',
     'Chi phí ưu đãi kỳ vọng là '+money(p.expected_cost_k,2)+' nghìn đồng, gồm '+money(p.already_renewing_cost_k,2)+' nghìn đồng cho người vốn đã định tái tục.',
     'Khoản dành trước để trả ưu đãi là '+money(p.reserved_k,2)+' nghìn đồng. Chi phí kỳ vọng và số tiền dành trước là hai đại lượng khác nhau.',
     'Kịch bản phát triển riêng với biên vốn kỳ giữa 65 điểm cơ bản có dự báo '+money(+low[3],2)+' và kết quả chấm '+money(+low[4],2)+' nghìn đồng.'],
    ['docs/catalog.json, P03, methods.solve, các trường extra_product_k, internal_k, extra_bank_k, expected_cost_k và kpi.',
     'projects/P03/study.csv, hàng seed 17, scenario low_spread. projects/P03/README.md, độ nhạy theo biên vốn.']);
  table(s,[['Thay đổi số dư dự kiến','Triệu đồng'],
    ['Sản phẩm giữ thêm',money(p.extra_product_k/1000,3)],
    ['Trừ phần chuyển nội bộ',money(-p.internal_k/1000,3)],
    ['Ngân hàng giữ thêm',money(p.extra_bank_k/1000,3)]],
    [365,205],{top:183,row:80,header:65,numeric:[1],highlight:[3],negative:[2],bodyPt:17.5});
  label(s,'Net deposit value',money(p.kpi/1000,2)+' triệu đồng',pos(698,181,516,78),34,green,true);
  label(s,'Meaning of net value','là lợi ích ròng kỳ vọng trong cả kỳ hạn sau khi tính giá trị nguồn vốn và chi phí ưu đãi.',pos(700,273,510,138),18);
  label(s,'Inframarginal cost','Khoảng '+money(100*p.already_renewing_cost_k/p.expected_cost_k,0)+'% chi phí ưu đãi dành cho những người vốn đã định tái tục.',pos(700,409,511,111),17,muted);
  closing(s,'Ở kịch bản biên vốn thấp, dự báo lãi '+money(+low[3],0)+' nghìn đồng nhưng kết quả chấm cho thấy lỗ '+money(-low[4],0)+' nghìn đồng.',553);
}

// 8. Stress test with fixed decisions, no lending recommendation.
{
  const stress=catalog.projects.find(p=>p.pid==='P04').snapshots.filter(s=>s.params.capital_each===55)
    .sort((a,b)=>a.params.pd_shock-b.params.pd_shock).map(s=>s.result.methods.solve);
  assert.equal(stress.length,3);
  assert.ok(stress.every(p=>p.increases===stress[0].increases));
  const s=page('Tổn thất vượt trần khi xác suất vỡ nợ tăng gấp đôi',
    'P04 giữ nguyên quyết định trong 12 tháng và thay đổi giả định rủi ro khi chấm',
    'Nguồn từ docs/catalog.json, P04 với seed 42, capital_each = 55. Trần 5 triệu đồng do dự án giả định.',
    ['Trần được áp trên tổn thất dự báo trước khi quan sát kịch bản bất lợi. Mức vượt trần sau kiểm tra không đồng nghĩa bộ giải đã bỏ qua ràng buộc.',
     'Tổn thất là kỳ vọng theo xác suất trong mô hình, không phải tiền đã mất được quan sát.',
     'Chương trình chỉ mô phỏng chính sách. Luồng phối hợp chỉ chuyển yêu cầu kiểm tra cho con người và không cấp tín dụng.'],
    ['docs/catalog.json, P04, pd_shock bằng 1, 2 và 4, methods.solve.realized_loss và excess_loss.',
     'projects/P04/README.md, định nghĩa tổn thất và trường hợp bất lợi.']);
  label(s,'Panel heading','Tổn thất kỳ vọng, nghìn đồng mỗi năm',pos(61,175,708,45),18,navy,true);
  bars(s,['Ban đầu','Gấp đôi','Gấp bốn'],[{name:'Tổn thất kỳ vọng, nghìn đồng',values:stress.map(x=>Math.round(x.realized_loss)),fill:palette.chartAmber}],
    12000,3000,'docs/catalog.json, P04, capital_each = 55. Tổn thất kỳ vọng theo pd_shock 1, 2 và 4, solve.realized_loss, nghìn đồng, làm tròn.',pos(55,226,682,348));
  aside(s,182,'Trần giả lập 5 triệu đồng',
    'Khi rủi ro tăng gấp đôi, tổn thất kỳ vọng vượt trần '+money(stress[1].excess_loss)+' nghìn đồng.',
    {color:brown,x:783,w:428,h:144});
  aside(s,379,'Kiểm tra trước khi áp dụng',
    'Thử lại chính sách với nhiều mức rủi ro. Chuyển tình huống vượt trần cho người phụ trách xem xét.',
    {x:783,w:429,h:155});
}

// 9. Propensity versus incremental value.
{
  const p=E.P10, d=p.paired.response;
  const s=page('Nên hỗ trợ khách nào để họ tiếp tục hoạt động?',
    'P10 dùng hồi quy logistic để ước tính tác động của hỗ trợ trên 5 mẫu mới, mỗi mẫu có 10.000 khách',
    'Nguồn từ reports/evaluation.json, P10. Ví dụ hai khách và mô hình hồi quy trong projects/P10/README.md.',
    ['Ba mô hình hồi quy logistic học từ một thử nghiệm lịch sử giả lập. Dữ liệu huấn luyện và xác nhận được tách theo thời gian.',
     'Ước tính mức tăng xác suất còn hoạt động ở cả ngày 60 và 90 so với không hỗ trợ, nhân với lãi đóng góp rồi trừ phí.',
     'Với cùng phí, chỉ chọn giá trị dương theo thứ tự giảm dần tới khi hết ngân sách. Chính sách được chấm trên các xác suất ẩn của mô hình mô phỏng.',
     'Khoảng tin cậy 95% của phần tăng so với ưu tiên phản hồi là '+d.ci95.map(v=>money(v/1000,2)).join(' đến ')+' triệu đồng.'],
    ['projects/P10/README.md và projects/P10/learning.py, cách chia mốc thời gian.',
     'reports/evaluation.json, projects.P10.mean và projects.P10.paired.response.']);
  table(s,[['Cách ưu tiên','Lãi trung bình¹'],
    ['Nguy cơ rời bỏ',money(p.mean.baseline/1000,2)],
    ['Khả năng phản hồi',money(p.mean.response/1000,2)],
    ['Lợi ích tăng thêm',money(p.mean.solve/1000,2)]],
    [360,226],{top:182,row:78,header:61,numeric:[1],negative:[1],highlight:[3],bodyPt:17.5});
  label(s,'Table unit','¹ Triệu đồng trong 90 ngày, sau chi phí hỗ trợ.',pos(62,493,593,61),13,muted,false,{italic:true});
  aside(s,174,'Cùng trả phí 5 nghìn đồng',
    'Nếu mỗi khách ở lại mang về 100 nghìn đồng, tăng xác suất từ 5% lên 6% chỉ tạo thêm 1 nghìn đồng. Sau phí, lỗ 4 nghìn đồng.',
    {x:709,w:503,h:169});
  aside(s,405,'Khi hỗ trợ thay đổi hành vi',
    'Tăng từ 50% lên 60% tạo thêm 10 nghìn đồng. Sau phí, lãi 5 nghìn đồng.',
    {x:709,w:504,h:122});
  closing(s,'So với ưu tiên phản hồi, chọn theo lợi ích tăng thêm cho lãi cao hơn trung bình '+money(d.mean/1000,2)+' triệu đồng mỗi mẫu.',562);
}

// 10. Independently traceable operational stress test.
{
  const readme=await readFile('projects/P09/README.md','utf8');
  const rows=readme.split(/\r?\n/).filter(x=>/^\| (Ca cố định|Tối ưu ca),/.test(x))
    .map(x=>x.split('|').slice(2,4).map(Number));
  assert.deepEqual(rows,[[148,180],[151,196],[198,167],[189,163]]);
  const s=page('Cao điểm đến sớm làm đảo thứ tự hai lịch trực',
    'P09 xử lý 220 hồ sơ theo hạn gần nhất. Chỉ thời điểm hồ sơ đến thay đổi giữa hai kịch bản',
    'Nguồn từ projects/P09/README.md, mẫu phát triển với seed 473, giờ gốc và cao điểm sớm hai giờ.',
    ['Giữ nguyên quy tắc xử lý hồ sơ có hạn gần nhất. Hai cách chỉ khác nhau ở việc có dùng dự báo để xếp ca hay không.',
     'Lịch dự báo hơn 47 hồ sơ khi cao điểm đến đúng giờ, nhưng kém 29 hồ sơ khi cao điểm đến sớm hai giờ.',
     'Khi chạy thử, nên ghi nhận chênh lệch lượng đến theo giờ và xác định trước điều kiện điều động nhân sự.'],
    ['projects/P09/README.md, bảng Đảo chiều khi dịch giờ cao điểm.',
     'python lab.py run P09 --profile small --seed 473. Chạy lại với --set peak_shift=-2.']);
  label(s,'Panel heading','Số hồ sơ hoàn tất đúng hạn trong ngày',pos(61,172,705,44),18,navy,true);
  bars(s,['Giờ cao điểm dự kiến','Sớm hơn hai giờ'],
    [{name:'Lịch cố định',values:rows[1],fill:muted},{name:'Lịch theo dự báo',values:rows[2],fill:green}],
    240,60,'projects/P09/README.md, ca cố định và tối ưu ca, cùng ưu tiên hạn gần nhất. Đơn vị hồ sơ đúng hạn mỗi ngày, seed 473.',pos(55,224,705,365));
  aside(s,176,'Khi cao điểm đúng giờ',
    'Lịch theo dự báo giúp xử lý đúng hạn thêm 47 hồ sơ so với lịch cố định.',
    {x:808,w:410,h:128});
  aside(s,362,'Khi cao điểm đến sớm',
    'Lịch theo dự báo kém 29 hồ sơ. Trưởng ca cần phương án điều người khi lượng hồ sơ tăng sớm.',
    {x:808,w:410,h:165,color:brown});
}

// 11. Include ties and losses, using the same synthetic populations for paired comparisons.
{
  const comp=[['P02  Gói phí','Thay từng bậc',E.P02.paired.coordinate],
              ['P06  Hoàn tiền','Tỷ lệ phẳng tốt nhất',E.P06.paired.best_flat],
              ['P08  Phân bổ vốn','Chia đều',E.P08.paired.baseline],
              ['P09  Xử lý hồ sơ','Ưu tiên hạn gần nhất¹',E.P09.paired.roster_edf],
              ['P12  Quỹ thử nghiệm','Phân bổ theo độ lệch chuẩn',E.P12.paired.neyman]];
  const s=page('Kết quả thay đổi theo phương án đối chứng',
    'Năm phép so sánh ngoài mẫu. Mỗi lần chạy dùng cùng dữ liệu cho chính sách đề xuất và đối chứng',
    'Nguồn từ reports/evaluation.json, trường paired. ¹ Hai phương án P09 dùng chung lịch ca theo dự báo.',
    ['Bộ đánh giá gồm '+pairedRuns+' cặp dự án và mẫu. Bảng chọn năm phép so để thể hiện cả trường hợp hòa hoặc thua.',
     'P02 tìm kiếm theo từng bậc và P06 hoàn phẳng tốt nhất đạt kết quả ngang với chính sách chính trong tất cả các mẫu mới.',
     'P08 có điểm rủi ro điều chỉnh thấp hơn chia đều ở bốn mẫu. Khoảng tin cậy cho chênh lệch trung bình chứa mức 0.',
     'Ở P09, ưu tiên hồ sơ còn ít thời gian dư nhất kém cách xét hạn gần nhất trên cả năm mẫu, trung bình '+money(-E.P09.paired.roster_edf.mean,1)+' hồ sơ mỗi ngày.'],
    ['reports/evaluation.json, các trường paired.coordinate, paired.best_flat, paired.baseline, paired.roster_edf và paired.neyman của từng bài.',
     'Định nghĩa chỉ tiêu và đối chứng trong README.md của P02, P06, P08, P09 và P12.']);
  table(s,[['Bài toán','Đối chứng','Thắng','Hòa','Thua'],
    ...comp.map(([name,base,d])=>[name,base,String(d.wins),String(d.ties),String(d.losses)])],
    [314,431,140,128,144],{top:167,header:55,row:59,numeric:[2,3,4],boldFirst:true,bodyPt:16.5});
  closing(s,'Với P09, ưu tiên hạn gần nhất giúp hoàn tất đúng hạn thêm trung bình '+money(-E.P09.paired.roster_edf.mean,1)+' hồ sơ mỗi ngày.',548);
}

// 12. Scale claims are conditional on the sparse tiered offer generator.
{
  const single=await json('reports/scale/single.json'), split=await json('reports/scale/split.json');
  const loss=100*(1-split.metrics.methods.solve.objective/single.metrics.methods.solve.objective);
  assert.deepEqual(scale[1].replayed,[0,499,999]);
  assert.equal(scale[1].metrics.n,10000000);
  assert.ok(scale.every(({metrics:m,manifest:t})=>t.state==='VERIFIED' && t.exit_code===0 &&
    m.violations===0 && m.n===t.processed && t.config.block===10000 && m.active_products===50));
  const s=page('Chia khối giúp xử lý 10 triệu hồ sơ giả lập',
    'P01 xét 50 bậc giá thuộc sáu họ sản phẩm. Mỗi khách chỉ đủ điều kiện cho một bậc trong mỗi họ phù hợp',
    'Nguồn từ reports/scale, các lượt million, ten-million, single và split. Thời gian và bộ nhớ chỉ áp dụng cho máy đo.',
    ['Mỗi khối gồm 10.000 hồ sơ. Chỉ sinh những đề xuất đủ điều kiện. Quy mô này không tương đương bài toán đầy đủ 50 lựa chọn độc lập cho mỗi người.',
     'Bộ nhớ là mức đỉnh của tiến trình. Thời gian gồm sinh dữ liệu, tuần tự hóa, giải các phương án, kiểm tra và chấm. Đây là số đo đơn lẻ của từng lần chạy.',
     'Ở lần chạy 10 triệu hồ sơ, nhóm đã tạo lại và kiểm tra các khối số '+scale[1].replayed.join(', ')+'. Kết quả đạt giới hạn đã đặt nhưng chưa chứng minh tối ưu toàn cục.',
     'Quỹ và công suất chưa dùng được chuyển cho khối sau. Không mượn hạn mức của những khối chưa xử lý.',
     'Trên 1.000 hồ sơ, giải toàn bộ được '+money(single.metrics.methods.solve.objective,2)+' nghìn đồng dự báo. Chia bốn khối được '+money(split.metrics.methods.solve.objective,2)+' nghìn đồng.'],
    ['reports/scale/million.json và reports/scale/ten-million.json. Các trường manifest.wall_s, resources.process_peak_MiB, metrics.feasible_edges và metrics.violations.',
     'reports/scale/single.json, reports/scale/split.json và projects/P01/README.md, phần chạy theo khối.']);
  table(s,[['Hồ sơ','Đề xuất hợp lệ','Thời gian (giây)','RAM đỉnh (MiB)','Vi phạm'],
    ...scale.map(({metrics:m,manifest:t})=>[money(m.n),money(m.feasible_edges),money(t.wall_s,1),
      money(t.resources.process_peak_MiB,1),String(m.violations)])],
    [202,249,247,247,212],{top:177,header:60,row:73,numeric:[0,1,2,3,4],highlight:[2],bodyPt:18});
  aside(s,426,'1.000 khối, mỗi khối 10.000 hồ sơ',
    'Bộ giải xét '+money(scale[1].metrics.positive_variables)+' đề xuất có lợi ích dự báo dương. Khối sau nhận quỹ và công suất chưa dùng.',
    {x:61,w:526,h:117});
  aside(s,426,'Chia khối có thể giảm lợi ích',
    'Cách này chưa bảo đảm tối ưu toàn cục. Với 1.000 khách, chia bốn khối làm giảm '+money(loss,2)+'% lợi ích dự báo so với giải một lần.',
    {x:661,w:550,h:117,color:brown});
}

// 13. Return to the integrated campaign before proposing a controlled pilot.
{
  const s=page('Khi dư công suất, hai cách lập lịch cho cùng kết quả',
    'Chiến dịch 30 ngày so sánh lợi ích ròng mô phỏng của hai lịch hợp lệ, tính bằng nghìn đồng',
    'Nguồn từ docs/catalog.json, ba kịch bản tích hợp. Phản ví dụ khi thiếu chuyên viên nằm trong docs/INTEGRATION.md.',
    ['Chỉ so hai chính sách trong cùng một hàng. Quy mô và ngân sách của kịch bản dư công suất khác hai hàng trước.',
     'Ở kịch bản không có chuyên viên, lịch phối hợp dùng tin nhắn và thông báo ứng dụng. Cả hai lịch không thực hiện cuộc gọi.',
     'Một ca kiểm thử riêng có ba vòng phối hợp đạt giá trị dự báo 10 so với 11 nghìn đồng của lịch theo quy tắc. Vòng thứ tư mới hòa.',
     'Trước khi mở dữ liệu chấm, hệ thống chọn lịch khả thi có giá trị dự báo tốt hơn. Kết quả ngoài mẫu vẫn có thể thua.'],
    ['docs/catalog.json, scenarios, trường repaired.simulated_net và joint.simulated_net.',
     'docs/INTEGRATION.md, phần Khi ba vòng vẫn chưa đủ.']);
  const names=['Kịch bản chuẩn','Không có chuyên viên','Dư công suất'];
  table(s,[['Tình huống','Khách','Theo quy tắc','Phối hợp','Chênh lệch'],
    ...cases.map((a,i)=>[names[i],money(a.n),money(a.repaired.simulated_net,1),
      money(a.joint.simulated_net,1),signed(a.joint.simulated_net-a.repaired.simulated_net,1)])],
    [321,149,239,226,222],{top:178,header:59,row:70,numeric:[1,2,3,4],bodyPt:17,highlight:[3]});
  label(s,'Panel heading','Vì sao cần giữ cả hai lịch?',pos(61,484,1138,45),20,green,true);
  label(s,'Fallback explanation','Có ca thử mà ba vòng phối hợp vẫn thua lịch theo quy tắc. Hệ thống giữ lịch hợp lệ có dự báo tốt hơn trước khi xem kết quả mô phỏng.',pos(61,537,1155,84),17);
}

// 14. A decision, a stop condition and reproducible evidence.
{
  const s=page('Đề xuất thử P01 ở chế độ quan sát',
    'Đội vận hành kiểm tra danh sách đề xuất và giữ nguyên quy trình liên hệ hiện tại',
    'Căn cứ từ projects/P01/README.md và docs/INTEGRATION.md. Đây là đề xuất cho giai đoạn tiếp theo.',
    ['Đề nghị hội đồng xem xét một thử nghiệm nội bộ sau khi có quy trình phê duyệt dữ liệu, quyền truy cập và người chịu trách nhiệm.',
     'Trước mắt có thể kiểm tra ngay trên dữ liệu giả lập. Chạy python lab.py run P01 --profile small --seed 42 và python lab.py integrated --profile small --seed 42.',
     'Kiểm tra quyết định, nhật ký, giới hạn và vi phạm trước khi bàn tới thử nghiệm đối chứng. Chưa có bằng chứng tác động với khách hàng thật.'],
    ['Mã nguồn và hướng dẫn tại '+github,'Bản tương tác tại '+demo,
     'projects/P01/README.md, phần Thực tế triển khai.']);
  const plan=[
    ['Nhóm dữ liệu','Đối chiếu quyền liên hệ, tần suất, chi phí và công suất từng kênh. Loại hồ sơ thiếu căn cứ.'],
    ['Nhóm vận hành','Lập song song hai danh sách. Kiểm tra từng trường hợp khác nhau và ghi lại lý do trước khi chấm.'],
    ['Người phê duyệt','Dừng nếu có vi phạm ngân sách hoặc quyền liên hệ. Chỉ cân nhắc thử nghiệm đối chứng sau khi xử lý xong.']
  ];
  plan.forEach(([role,action],i)=>{
    const y=179+i*114;
    label(s,'Panel heading',role,pos(62,y,301,65),20,green,true);
    label(s,'Next action',action,pos(394,y,816,93),18);
  });
  for (const [name,url,txt,left,width] of [
      ['Repository',github,'Mã nguồn trên GitHub',62,303],
      ['Demo',demo,'Bản mô phỏng tương tác',394,560]]) {
    const link=label(s,name,txt,pos(left,556,width,50),18,green,true).text.get(txt);
    link.link={uri:url,isExternal:true};
    link.color=green;
  }
}

// 15. Extension scope and paired comparisons. Intervals are descriptive.
{
  const p14=ext.P14.paired.baseline;
  const descriptors=[
    ['P13  Tiếp quỹ','Dự trữ thêm 2 bó','Triệu đồng / kỳ',1000],
    ['P14  Điểm phục vụ','Ưu tiên nơi đông khách','Khách / ngày',1],
    ['P15  Cảnh báo','Lịch thu chi','Điểm / 7 ngày',1],
    ['P16  Đầu tư số','Xếp theo ROI','Triệu đồng / 6 quý',1],
  ];
  const s=page('Phụ lục về bốn bài toán mở rộng',
    '12 bài gốc có '+pairedRuns+' lượt đánh giá ngoài mẫu. Bốn bài mở rộng có thêm '+moreRuns+' lượt, mỗi bài 5 lượt',
    'Nguồn từ summary.csv và bốn tệp JSON trong reports/extended. Khoảng tin cậy 95% dựa trên chênh lệch từng cặp.',
    ['Chênh lệch bằng điểm đề xuất trừ điểm của đối chứng có trung bình cao nhất trong từng bài. Chọn đối chứng sau khi xem số liệu chỉ nhằm mô tả.',
     'Mỗi bài có năm lượt chạy trên cùng dãy hạt giống. Cộng số lượt theo bài được 100 lượt cho cả hai nhóm. Các chỉ tiêu có đơn vị khác nhau nên không cộng điểm.',
     'P13 dùng số đối của tổng chi phí. Giá trị âm ở bảng nghĩa là cách đề xuất tốn nhiều hơn. Đơn vị đã đổi từ nghìn sang triệu đồng.',
     'P14 có trung bình '+money(avg('P14','solve'),1)+' khách được phục vụ, so với '+money(avg('P14','baseline'),1)+' nếu ưu tiên nơi đông khách. Mỗi mẫu có 180 người, trong đó bình quân '+money(avg('P14','solve','unserved'),1)+' khách có nhu cầu chưa được phục vụ.',
     'Khoảng tin cậy theo phân phối t phản ánh biến thiên giữa các lượt mô phỏng. Năm lượt là mẫu nhỏ và đối chứng đã được chọn sau khi xem kết quả.'],
    ['reports/extended/summary.csv, các trường comparator, delta, lower và upper.',
     'reports/extended/P14.json, runs.methods.solve.unserved và paired.baseline.',
     'Bảng đối chiếu theo từng bài tại '+results]);
  table(s,[['Bài toán','Đối chứng','Đơn vị','Chênh lệch¹','Khoảng 95%'],
      ...appendix.map((r,i)=>{
        const [problem,benchmark,unit,factor]=descriptors[i];
        return [problem,benchmark,unit,signed(+r.delta/factor,2),
          money(+r.lower/factor,2)+' đến '+money(+r.upper/factor,2)];
      })],[232,274,214,176,261],{top:158,header:50,row:55,numeric:[3,4],negative:[1],bodyPt:15.5,headerPt:15,boldFirst:true});
  label(s,'Comparison definition','¹ Điểm đề xuất trừ điểm đối chứng có trung bình cao nhất. Số dương có lợi cho đề xuất.',pos(62,440,1155,38),14,muted,false,{italic:true});
  label(s,'Interpretation','P14 phục vụ thêm trung bình '+money(p14.mean,1)+' khách mỗi ngày. Kết quả còn bất định vì khoảng 95% chứa cả số âm lẫn số dương. Cách chọn điểm mới thắng '+p14.wins+' lượt, hòa '+p14.ties+' và thua '+p14.losses+'.',pos(61,487,1153,70),17);
  const txt='Xem kết quả của cả 16 bài';
  const range=label(s,'Results',txt,pos(61,569,665,43),16.5,green,true).text.get(txt);
  range.link={uri:results,isExternal:true};
  range.color=green;
}

// 16. Convert the negative cost score back to cost for business readers.
{
  const p=ext.P13.paired;
  const s=page('Thêm hai bó dự trữ giúp giảm chi phí tiếp quỹ',
    'P13 so sánh ba lịch trong 14 ngày trên 180 máy giả lập. Chi phí càng thấp càng tốt',
    'Nguồn từ reports/extended/P13.json, trung bình 5 lượt. Chi phí gồm vận chuyển, giữ vốn và phần quy đổi do thiếu quỹ.',
    ['Lịch định kỳ nạp đầy theo chu kỳ. Quy hoạch động chọn ngày và mức nạp theo dự báo. Lịch dự trữ giữ nguyên ngày, tăng mức nạp thêm hai bó trong giới hạn sức chứa.',
     'Lịch đã khóa trước khi biết nhu cầu. Chi phí bình quân thời điểm chấm được đổi về số dương, khác dấu với điểm trong dữ liệu.',
     'Giữ thêm dự trữ đưa tỷ lệ đáp ứng từ '+money(100*avg('P13','solve','fill_rate'),2)+'% lên '+money(100*avg('P13','buffered','fill_rate'),2)+'%. Chi phí giữ vốn tăng nhưng phần phạt do thiếu tiền giảm nhiều hơn.',
     'Không sử dụng dữ liệu từ máy thật. Hiệu quả phụ thuộc chi phí quy đổi do thiếu tiền và cường độ rút trong kịch bản.'],
    ['reports/extended/P13.json, paired.baseline, paired.buffered và trung bình âm của runs.methods.*.kpi.',
     'projects/P13/README.md, sức chứa, quỹ lượt và quy ước một bó tiền.']);
  label(s,'Panel heading','Tổng chi phí trung bình, nghìn đồng',pos(61,176,720,44),18,navy,true);
  bars(s,['Định kỳ','Theo dự báo','Thêm 2 bó'],
    [{name:'Chi phí kỳ 14 ngày, nghìn đồng',values:['baseline','solve','buffered'].map(k=>Math.round(-avg('P13',k))),fill:green}],
    67500,22500,'reports/extended/P13.json, số đối của trung bình kpi trong 5 lượt với baseline, solve và buffered. Nghìn đồng mỗi kỳ, làm tròn.',pos(58,228,681,352));
  assert.equal(p.baseline.wins,5);
  assert.equal(p.buffered.losses,5);
  aside(s,176,'So với nạp định kỳ',
    'Lịch tối ưu theo dự báo tiết kiệm trung bình '+money(p.baseline.mean/1000,2)+' triệu đồng mỗi kỳ và có chi phí thấp hơn cả 5 lượt.',
    {x:782,w:430,h:152});
  aside(s,372,'So với dự trữ thêm 2 bó',
    'Lịch theo dự báo thua cả 5 lượt, tốn hơn '+money(-p.buffered.mean/1000,2)+' triệu đồng mỗi kỳ. Dự trữ giúp giảm số bó thiếu từ '+money(avg('P13','solve','shortage_bundles'),1)+' xuống '+money(avg('P13','buffered','shortage_bundles'),1)+'.',
    {x:782,w:430,h:183,color:brown});
}

// 17. Separate the two experiments and their units.
{
  const alert=(key,name)=>[name,...['planned','solve'].map(m=>money(avg('P15',m,key),1))];
  const invest=(key,name)=>[name,...['baseline','solve'].map(m=>money(avg('P16',m,key),2))];
  const s=page('Báo nhầm và khởi động muộn ảnh hưởng thế nào?',
    'P15 theo dõi 600 tài khoản trong 7 ngày. P16 đo lợi ích của 36 sáng kiến trong 6 quý',
    'Nguồn từ reports/extended/P15.json và P16.json, trung bình từng chỉ tiêu qua 5 lượt. ROI là tỷ suất lợi ích ròng trên chi phí.',
    ['P15 chọn phân vị của số dư thấp nhất trong tuần để cảnh báo sớm. So với chỉ dùng lịch thu chi, cách này phát hiện thêm '+money(avg('P15','solve','true_alerts')-avg('P15','planned','true_alerts'),1)+' trường hợp nhưng báo nhầm thêm '+money(avg('P15','solve','false_alerts')-avg('P15','planned','false_alerts'),1)+' trường hợp mỗi lượt.',
     'Cảnh báo đúng giúp tránh mất 5 điểm, báo nhầm mất 2 điểm và mỗi cảnh báo tốn thêm 0,2 điểm. Cảnh báo đúng báo trước trung bình '+money(avg('P15','solve','lead_days'),2)+' ngày. Không có lệnh gửi tin hoặc chuyển tiền.',
     'P16 xếp lịch dựa trên ngân sách, ngày công và tiến độ các dự án tiền nhiệm. Phương án này khởi động trung bình '+money(avg('P16','solve','launched'),1)+' sáng kiến. Mức tăng ròng có khoảng tin cậy 95% chứa mức 0, dù cả năm lượt đều cao hơn cách xếp theo ROI.',
     'Lợi ích chậm nhận là phần lợi ích chưa nhận được trong những quý trước khi khởi động, so với giả định tất cả dự án được chọn đều có thể bắt đầu ngay. Giả định đó có thể không khả thi.'],
    ['reports/extended/P15.json, true_alerts, false_alerts, missed, missed_ineligible và lead_days.',
     'reports/extended/P16.json, benefit, spend, kpi, delay_loss. Công thức trong projects/P16/model.py, hàm evaluate.']);
  label(s,'Panel heading','P15 và chất lượng cảnh báo',pos(61,169,558,41),19,navy,true);
  label(s,'Panel heading','P16 và lợi ích đầu tư số',pos(661,169,558,41),19,navy,true);
  table(s,[['Tài khoản','Theo lịch','Phân vị'],alert('true_alerts','Báo đúng'),alert('false_alerts','Báo nhầm'),alert('missed','Bỏ sót')],
    [216,171,171],{top:224,header:53,row:56,bodyPt:16,numeric:[1,2]});
  table(s,[['Triệu đồng','Xếp theo ROI','Lập lịch'],invest('benefit','Lợi ích'),invest('spend','Chi phí'),invest('kpi','Giá trị ròng')],
    [191,196,171],{left:661,top:224,header:53,row:56,bodyPt:16,numeric:[1,2],highlight:[3]});
  label(s,'Missed alerts','Dùng phân vị giúp phát hiện thêm '+money(avg('P15','solve','true_alerts')-avg('P15','planned','true_alerts'))+' ca nhưng tăng '+money(avg('P15','solve','false_alerts')-avg('P15','planned','false_alerts'),1)+' ca báo nhầm. Trong '+money(avg('P15','solve','missed'),1)+' ca bỏ sót, '+money(avg('P15','solve','missed_ineligible'),1)+' ca không đủ điều kiện nhận cảnh báo.',pos(61,481,554,134),16.5);
  label(s,'Delay accounting','Khởi động muộn làm giảm lợi ích '+money(avg('P16','solve','delay_loss'),2)+' triệu đồng so với giả định bắt đầu ngay. Bảng đã tính số quý chờ nên không trừ khoản này lần nữa.',pos(661,481,558,134),16.5);
}

// Stage and validate a fresh package. Never replace an existing published deck.
const revision=process.argv[2];
assert.match(revision || '', /^[a-z0-9_-]{1,24}$/);
const staging=resolve(TMP_DIR,revision);
await mkdir(staging,{recursive:true});
const candidatePath=join(staging,'candidate.pptx');
await mkdir(join(staging,'output'),{recursive:true});
const finalPath=join(staging,'output','Retail_Decision_Lab.pptx');
assert.equal(slideNo(),17);
assert.deepEqual(chartOwners,[2,5,8,10,16]);
assert.deepEqual(tableOwners,[3,4,6,7,9,11,12,13,15,17]);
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
    sheet.getRange(col+'1').values=[[i===2?'Xác suất vỡ nợ':i===3?'Giờ cao điểm':'Cách chọn']];
    assert.equal(sheet.getRange(valueCol+'1').values[0][0],ser.name);
    if (i===3) sheet.getRange(valueCol+'2:'+valueCol+rows).setNumberFormat('0 "hồ sơ"');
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
  maxTotalSlideCount:17,requiredNativeTableOwnerSlides:tableOwners,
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
