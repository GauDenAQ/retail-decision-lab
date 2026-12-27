/** Build from the repository root. See README.md for the isolated runtime. */
import { createRequire } from 'node:module';
const use=createRequire(join(process.env.RUNTIME_NODE_MODULES,'..','bootstrap.cjs'));
const { FileBlob, Presentation, PresentationFile, SpreadsheetFile }=await import(pathToFileURL(use.resolve('@oai/artifact-tool')).href);
const sharp=use('sharp'),JSZip=use('jszip');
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

// Check the release join and offline evidence. Reproduce the demonstrations in a fresh folder.
const execute=(mod,...args)=>JSON.parse(execFileSync(process.env.LAB_PYTHON||'.venv/Scripts/python.exe',
  ['-B','-X','utf8','-m',mod,...args],{encoding:'utf8',maxBuffer:2**22}));
const get=async path=>JSON.parse(await readFile(path,'utf8'));
const release='quality/scheduling_release/summary.json', compare='quality/scheduling_release/comparison.csv',
      proofs='quality/certificate_review/review.json', cli='quality/scheduling_cli_review/evidence.json';
const {campaign:C,constructed:T,partition:G,disclaimer:disclosure}=await get(release);
const {examples:Y,generated:R}=await get(cli);
const {combined:K,exchange:E,open:O}=Y;
const F=(await get(proofs)).followup;
const {open:U,previously_closed:B,all:A}=F.sensitivity;
const runCheck=(name,...args)=>execFileSync(process.env.LAB_PYTHON||'.venv/Scripts/python.exe',
 ['-B','-S','-X','utf8','-m','quality.'+name,'--check',...args],{encoding:'utf8',maxBuffer:2**22});
const cliQA=await readFile('scheduling_app/QA.md','utf8'); for(const time of ['1,440','1,002','4,904','5,702'])assert.ok(cliQA.includes('| '+time+' |')); runCheck('scheduling_release');
runCheck('scheduling_cli_review');
runCheck('certificate_review','--followup');
const revision=process.argv[2];
assert.match(revision || '', /^[a-z0-9_-]{1,24}$/);
const staging=resolve(TMP_DIR,revision);
await mkdir(staging);
const lines=(await readFile(compare,'utf8')).trim().split(/\r?\n/);
const fields=lines.shift().split(',');
const rows=lines.map(v=>Object.fromEntries(v.split(',').map((x,i)=>[fields[i],x])));
assert.equal(rows.length,63);
// Verify the two subgroups separately before presenting their counts.
const regionalShared=rows.filter(x=>+x.source_row>=44 && +x.source_row<=53);
assert.deepEqual(regionalShared.map(x=>[x.panel,x.case,+x.seed]),
 [7601,7602,7603,7604,7605].flatMap(seed=>['regional','shared'].map(k=>['constructed',k,seed])));
assert.ok(regionalShared.every(x=>['v0','v1','v2','v3'].every(k=>x['score_'+k]===x.exact_score)));
const timings=(await get('research/certificate_engine/followup/timings.json')).rows;
const measured=timings.map(x=>x.modes.screen30);
assert.equal(measured.length,60);
assert.ok(measured.every(x=>x.score===x.upper));
assert.deepEqual([['screen','optimal'],['tree','optimal'],['tree','beaten']].map(([method,status])=>
 measured.filter(x=>x.method===method && x.original===status && (status==='beaten'?x.gain>0:x.gain===0)).length),[39,15,6]);
const selected=timings.filter(x=>x.modes.ordinary.score<x.modes.ordinary.upper);
assert.deepEqual(selected.map(x=>[x.seed,x.phase,x.profile,x.planner,x.modes.screen30.method]),
 [7501,7503].flatMap(seed=>['v0','v3'].map(v=>[seed,'initial','standard',v,'screen'])));
const campaignRows=rows.filter(x=>x.panel==='campaign');
assert.deepEqual([campaignRows.length,T.n,G.auxiliary_only_v3,G.later_equal,G.later_better],[30,33,47,14,2]);
assert.ok(campaignRows.every(x=>x.score_v2===x.score_v3 && +x.seconds_v3>+x.seconds_v2));
assert.deepEqual(campaignRows.filter(x=>x.score_v0!==x.score_v3).map(x=>[x.seed,x.case,+x.score_v3-x.score_v0]),[['7502','initial',1],['7505','initial',1]]);
const gapRow=campaignRows.find(x=>x.source_row==='24');
assert.deepEqual([gapRow.seed,gapRow.case,gapRow.score_v3,gapRow.upper_v3,gapRow.exact_score,gapRow.changed_clients],['7502','combined','14611131','14611137','14611133','6']);
assert.deepEqual([U.n,B.n,F.timings_count,T.vs_v2.wins,C.vs_v2.ties],[4,56,240,21,30]);
assert.deepEqual([K.old_customers,K.changes.kept,K.changes.changed,K.changes.withdrawn,K.changes.added,K.penalty],[18,13,2,3,4,400]);
assert.deepEqual([E.score,E.estimated_gain,R.no_pair.score,R.no_calls.score],[10075000,4874999,5200001,10074999]);
assert.equal(O.problem_sha256,R.closed.problem_sha256);
assert.deepEqual([O.score,O.upper,O.code,R.closed.score,R.closed.gap,R.closed.code],[1400954,1401095,3,1400954,0,0]);
let capScore;const pair=['--profile','small','--scenario','exchange','--seed','13601'];
const session=['--profile','small','--seed','13603','--seconds'];
for(const [name,opt,expected] of [['combined',[],K],['exchange',pair,E],['cap99',[...pair,'--capacity-pct','99'],{score:10074999,upper:10074999,method:'v3',code:0}],
 ['cash99',[...pair,'--budget-pct','99'],R.no_pair],['s0',[...session,'0'],O],['s5',[...session,'5'],R.closed]]){
  const out=join(staging,name);
  const start=(...args)=>{
    try {assert.equal(execute('scheduling_app',...args,'--json')!==null,true);assert.equal(expected.code,0)}
    catch(e){if(expected.code!==3||e.status!==3)throw e;}
  };
  start('run',...opt,'--out',out);
  const record=await get(join(out,'result.json'));
  const decision=record.summary.decision; if(name==='s5')assert.deepEqual(record.payload.v0,(await get(join(staging,'s0/result.json'))).payload.v0);
  assert.deepEqual([decision.score,decision.upper,decision.method],[expected.score,expected.upper,expected.method]);
  if(name!=='cap99')assert.equal(record.payload.problem_sha256,expected.problem_sha256);
  if(name==='cap99')capScore=decision.score; if(name==='cap99')assert.deepEqual(record.payload.source,(await get(join(staging,'exchange/result.json'))).payload.source);
  start('verify','--input',join(out,'result.json'),'--bundle');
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

const report='Nguồn từ quality/scheduling_release/comparison.csv và summary.json.';
const dossier='Nguồn từ quality/scheduling_cli_review/evidence.json và scheduling_app/examples/';
const timeNote='Nguồn từ quality/certificate_review/review.json, mục followup.sensitivity.';
const sec=x=>+x.toFixed(3);
function point(s,txt,y=538,color=green,pt=21) {
 label(s,'Finding',txt,pos(61,y,1159,86),pt,color,true);
}
{
 const s=ppt.slides.add({layoutId:coverLayout.id});
 s.background.fill=palette.brand;
 const title='Khi nào nên xếp lại\nlịch liên hệ?';
 const subtitle='Bài toán P01 về ngân sách, nhân sự\nvà cách chứng minh một lịch đã tối ưu';
 fillLayoutSlot(s,coverTitle,title);
 fillLayoutSlot(s,coverDeck,subtitle);
 label(s,'Product','Retail Decision Lab',pos(69,87,800,50),20,mint,true);
 s.images.add({blob:logo,contentType:'image/png',alt:'Biểu trưng Retail Decision Lab',position:pos(917,202,291,291),fit:'contain'});
 label(s,'Disclosure',disclosure,pos(68,657,1136,30),11,mint,false,{italic:true});
 notes(s,[
 'Một nhân viên báo vắng trước giờ gọi. Quỹ giảm và một số mã khách bị chặn. Nếu sửa lịch, ta phải biết việc đổi này đáng giá bao nhiêu.',
 'Tôi dùng cùng lịch ban đầu để so các phương án. Sau khi tìm lịch khả thi, tôi kiểm độc lập xem còn cách nào đạt điểm cao hơn hay không.',
 'Tôi sẽ minh họa hai thao tác. Giảm quỹ có thể thay đổi lịch tốt nhất. Tăng thời gian tìm kiếm có thể chỉ thu hẹp khoảng chưa biết.',
 'Điểm là giá trị ròng dự báo trong 30 ngày theo mô hình. Mọi mã khách, nhân viên và hạn mức trong bài đều là giả lập.'],
 ['dispatch/CONTRACT.md, điều kiện lập lịch và cách tính phí.','research/scheduling/INDEX.md, các phiên bản và giới hạn.','Biểu trưng Retail Decision Lab trong '+coverArt+'.']);
 Object.assign(content.at(-1),{title,subtitle});
}
{
 const s=page('Lịch thay đổi thế nào khi một người vắng?',
 'Trong ví dụ combined, quỹ còn 80% và bốn mã khách bị chặn trước khi thực hiện',
 dossier+'combined/summary.json.',
 ['Bắt đầu từ 80 mã khách. Lịch cũ có 18 người. Trong bốn mã bị chặn, chỉ ba mã có trong lịch cũ. Cả ba rời lịch và được miễn phí hủy.',
 'Tôi cộng lại số người có mặt trong lịch mới. Có 13 người giữ nguyên đề xuất, hai người đổi đề xuất và bốn người mới. Mỗi người có tối đa một đề xuất.',
 'Cuộc gọi cần người cùng vùng, đủ kỹ năng và còn phút. Ngoài ra, từng kênh còn phải đủ lượt và tổng tiền giữ chỗ phải nằm trong quỹ.',
 'Hai lần đổi đề xuất chịu phí 200 đồng mỗi lần. Giá trị ròng trước phạt là 133.579 đồng. Trừ 400 đồng còn 133.179 đồng. Khoản giữ chỗ chỉ giới hạn quỹ, trừ lần nữa sẽ tính trùng.',
 'Với mã cũ còn đủ điều kiện, tính tối đa một mức phạt theo thứ tự hủy 600, đổi đề xuất 200, đổi người 50 đồng. Bài này chưa xếp giờ gọi cụ thể.'],
 ['dispatch/CONTRACT.md, quy tắc phạt và tính điểm.',cli+', examples.combined.', 'scheduling_app/examples/combined/summary.json, số mã bị chặn và lịch cũ.']);
 hero(s,61,176,525,'19 người','Bốn người mới vào lịch',
 'Trong 18 người có lịch cũ, 13 người giữ nguyên đề xuất, hai người đổi đề xuất và ba người bị chặn phải rời lịch.');
 hero(s,660,176,546,money(K.score)+' đồng','Điểm dự báo 30 ngày sau phí',
 'Hai lần đổi đề xuất tốn tổng cộng 400 đồng. Ba người bị chặn rời lịch mà không chịu phí hủy.',navy);
 point(s,'Mỗi người nhận tối đa một đề xuất. Lịch phải đủ quỹ, lượt liên hệ và phút gọi.',533,green,19);
}
{
 const s=page('Vì sao phải tách hai nhóm đề?',
 'Số lịch đạt điểm tối ưu trên 30 đề chiến dịch và 33 đề dựng tay',
 report,
 ['Nhóm chiến dịch gồm năm hạt từ 7501 đến 7505, mỗi hạt có ba cỡ 80, 1.000 và 10.000 người. Mỗi cỡ có đề ban đầu và đề sau biến động. Hai trạng thái có liên hệ với nhau.',
 'Trong 33 đề dựng tay, cả bốn phiên bản đều đạt tối ưu trên 10 đề regional và shared ở các hạt 7601 đến 7605. Nhóm này kiểm tra cách chia tài nguyên và không cho biết các tình huống đó phổ biến đến đâu.',
 'v0 dùng giá tài nguyên để tìm nhanh một lịch khả thi. v1 ghép hai nửa của bài toán nhỏ. Với v2 ở chế độ bảo vệ nghiêm ngặt, nếu chưa chứng minh được tối ưu thì phải có lịch v0 hợp lệ để so.',
 'v3 giữ kết quả v2 và tìm thêm trên các nhóm cạnh tranh cùng tài nguyên. Trên nhóm đề dựng tay, v3 hơn v2 ở 21 đề và hòa 12 đề. Trên 30 đề chiến dịch, cả hai luôn bằng điểm.',
 'Chỉ dùng 63 dòng cùng đợt v3. Nhóm kiểm tra khôi phục v1 từ hồ sơ v2 có cùng dấu đề. Đạt điểm tối ưu theo hậu kiểm khác với có chứng minh ngay lúc lập lịch.'],
 [compare+', cột score_v0 đến score_v3 và exact_score, đặc biệt source_row 44–53.',release+', campaign.hits và constructed.hits.','research/scheduling/INDEX.md, cách ghép bốn phiên bản.']);
 const versions=['v0','v1','v2','v3'];
 table(s,[['Bộ lập lịch','Cách tìm lịch','Đề chiến dịch','Đề dựng tay'],...versions.map((key,i)=>[key,
 ['Dùng giá tài nguyên để chọn đề xuất','Chia hai nửa rồi ghép các lựa chọn','So với v0 khi chưa chứng minh tối ưu','Tách nhóm dùng chung tài nguyên'][i],
 C.hits[key]+' / '+C.n,T.hits[key]+' / '+T.n])],[165,542,235,211],
 {top:175,row:67,header:61,numeric:[2,3],boldFirst:true,highlight:[4]});
 point(s,'v3 hơn v2 ở 21 đề dựng tay và hòa v2 trên cả 30 đề chiến dịch.',535);
}
{
 const s=page('Nên giữ v0 làm mặc định cho mô phỏng',
 'Trên 30 đề chiến dịch, v3 chỉ hơn v0 ở hai đề và mỗi lần chỉ tăng một đồng dự báo',
 report,
 ['Tôi cộng thời gian lập lịch trong lần đo gốc. v0 mất 34,136 giây, v2 mất 45,574 giây và v3 mất 70,404 giây. Không có phép đo riêng cho v1 trên cùng bộ đề.',
 'Thời gian v3 đã tính cả lần gọi v2 bên trong. Các cột bỏ qua thời gian tạo đề, kiểm tra độc lập và chứng nhận về sau.',
 'Hai lần tăng điểm thuộc các đề ban đầu cỡ 10.000 người, hạt 7502 và 7505. v2 đã đạt cả hai mức điểm đó. Không có bằng chứng để quy phần tăng này cho bước tách nhóm của v3.',
 'Bảng giờ đo trên một máy chỉ mô tả lần chạy gốc. Nếu cần đổi mặc định, nên chốt trước mức tăng điểm đáng kể, thời gian chấp nhận được và chi phí thay lịch rồi kiểm trên đề mới.'],
 [release+', campaign.seconds.',compare+', source_row 23 và 29.','quality/scheduling_release/README.md, giới hạn thời gian đo.']);
 label(s,'Chart title','Tổng thời gian lập lịch (giây)',pos(61,175,700,51),19,navy,true);
 bars(s,['v0','v2','v3'],[{name:'Thời gian lập lịch (giây)',values:['v0','v2','v3'].map(k=>sec(C.seconds[k])),fill:green}],80,20,
 release+', campaign.seconds. Tổng trên 30 đề chiến dịch, làm tròn đến mili giây.',pos(55,235,689,345),'Bộ lập lịch');
 aside(s,173,'Hai lần tăng điểm','v2 đã đạt cả hai mức điểm đó. Bước tách nhóm của v3 không giúp tăng thêm điểm.',{x:795,w:415});
 aside(s,390,'Cách đọc ba cột','v3 gọi v2 trong lúc lập lịch. Cộng hai cột này sẽ tính trùng thời gian. Nhóm thử nghiệm chưa đo riêng v1.',{x:795,w:415,h:172});
}
{
 const s=page('Cận trên cho biết còn có thể tăng tối đa bao nhiêu',
 'Ở đề 7502 sau biến động, lịch v3 đạt 14.611.131 đồng và cận trên là 14.611.137 đồng',
 report,
 ['Điểm của một lịch khả thi là cận dưới của điểm tối ưu. Cận trên hợp lệ chặn điểm mọi lịch có thể đạt. Lấy cận trên trừ điểm hiện tại cho ta mức tăng lớn nhất còn có thể xảy ra.',
 'Với các cận cùng đề, lấy điểm khả thi cao nhất và cận trên nhỏ nhất. Nếu hai số bằng nhau thì ta đã chứng minh tối ưu. Nếu chúng còn khác nhau, lịch hiện tại vẫn có thể đã tối ưu.',
 'Trong 63 đề của v3, chứng thư bổ sung khép cận cho 47 lịch. Khi xét tiếp 16 đề còn lại, 14 lịch đã đạt tối ưu và hai lịch có thể tăng hai đồng mỗi lịch.',
 'Đề 7502 sau biến động cần đổi sáu mã trong lịch tìm thấy. Đề 7504 ban đầu tăng hai đồng với bảy mã đổi. Chưa có chứng minh rằng các lịch này thay ít mã nhất.',
 'Nếu phí phối hợp thực tế chưa nằm trong hàm điểm, một cải thiện rất nhỏ có thể không đáng để sửa lịch. Đây là một câu hỏi về mục tiêu của mô hình.'],
 [compare+', source_row 24 và 27, các cột upper_v3, exact_score và changed_clients.',release+', partition.','research/scheduling/INDEX.md, kết quả kiểm bổ sung.']);
 hero(s,61,173,515,money(+gapRow.upper_gap_v3)+' đồng','Mức tăng tối đa theo cận',
 'Mọi lịch hợp lệ đều có điểm dưới hoặc bằng cận trên. Ta chưa biết có lịch nào đạt đúng cận đó.',navy);
 hero(s,659,173,541,money(+gapRow.loss_v3)+' đồng','Mức tăng sau khi tìm tiếp',
 'Lịch tối ưu đạt '+money(+gapRow.exact_score)+' đồng. Sáu người có lịch liên hệ khác với lịch v3 ban đầu.');
 point(s,'Hai đồng có đáng để sửa lịch cho sáu người?',540);
}
{
 const s=page('Bốn lịch chi phối mức tiết kiệm thời gian',
 'Hai đề 7501 và 7503, mỗi đề có một lịch v0 và một lịch v3 chưa khép cận ở lần kiểm chuẩn',
 timeNote,
 ['Đây là phép đo sau khi lập lịch. Mỗi đề chiến dịch có hai lịch, tổng cộng 60 lịch. Bốn chế độ kiểm trên từng lịch tạo ra 240 phép đo. Thời gian gồm tạo và kiểm chứng thư.',
 'Tôi chọn riêng bốn lịch còn hở cận sau khi đã xem kết quả chuẩn. Chúng đến từ hai đề đầu kỳ, mỗi đề 10.000 người. Vì chọn sau khi biết kết quả, không thể suy rộng mức tiết kiệm này.',
 'Ở chế độ screen30, trước hết thử bác bỏ phương án tăng ít nhất 1 đồng. Khi chưa kết luận, tìm tiếp với hạn mềm 30 giây.',
 'Bước kiểm nhanh (screen) khép cận ngay cho 39 trong 60 lịch, gồm cả bốn lịch chọn sau khi xem kết quả chuẩn. Với 21 lịch còn lại, bước tìm kiếm trên cây (tree) xác nhận 15 lịch đã tối ưu và tìm được điểm cao hơn cho sáu lịch trước khi khép cận.',
 'Tổng thời gian cho 60 lịch giảm từ 115,124 xuống 40,359 giây, trong khi 56 lịch ngoài nhóm chọn riêng tăng 0,155 giây. Ở cỡ 10.000 người, chỉ tám trong 20 lịch nhanh hơn.',
 'Cách chuẩn khép được 56 hồ sơ, gồm 50 lịch đã tối ưu và sáu lịch tăng điểm trước khi chứng minh. screen30 khép đủ 60 trong lần đo bổ sung. Muốn so tốc độ trên mẫu mới cần chốt trước cả tiêu chí thời gian lẫn tỷ lệ khép cận.'],
 [proofs+', followup.prior_open và followup.sensitivity.','research/certificate_engine/followup/timings.json, rows[].modes.ordinary và screen30, các trường method, original, gain, score và upper.','quality/certificate_review/README.md, phạm vi hậu kiểm.']);
 label(s,'Chart title','Thời gian tạo và kiểm chứng thư cho 4 lịch (giây)',pos(61,173,710,52),18,navy,true);
 bars(s,['Kiểm chuẩn','Kiểm giá trước'],[{name:'Thời gian kiểm chứng (giây)',values:[sec(U.ordinary_s),sec(U.screen30_s)],fill:green}],90,30,
 proofs+', followup.sensitivity.open. Tổng cho bốn lịch chọn riêng. Kiểm giá trước dùng screen30.',pos(54,234,677,351),'Chế độ kiểm');
 aside(s,173,'56 lịch còn lại','Tổng thời gian tăng từ '+money(B.ordinary_s,3)+' lên '+money(B.screen30_s,3)+' giây khi kiểm giá trước và chỉ tìm tiếp nếu cần.',{x:781,w:427});
 aside(s,379,'Cả 60 lịch','Tổng giảm từ '+money(A.ordinary_s,3)+' xuống '+money(A.screen30_s,3)+' giây. Bốn lịch chọn riêng sau khi xem kết quả chi phối mức giảm này.',{x:781,w:431,h:163});
}
{
 const s=page('Đổi một tin nhắn lấy hai tin có lợi hơn',
 'Bài tập exchange có quỹ 101 triệu đồng và một cuộc gọi không cần giữ chỗ',
 dossier+'exchange/summary.json.',
 ['Đây là một ví dụ dựng riêng với 1.000 mã, hạt 13601, lịch cũ trống. Mọi tin nhắn đều cần từ 50 triệu đồng. Quỹ đủ cho tối đa hai tin. Chỉ có một tin cần đúng 50 triệu.',
 'v0 chọn tin cho mã 0 với điểm 5.200.000 đồng. Còn 49 triệu đồng nên không thể chọn thêm tin nào. Cuộc gọi cho mã 999 có điểm một đồng và không dùng quỹ.',
 'Để ghép hai tin, chọn mã 998 cần 50 triệu và một mã cần 51 triệu. Trong các mã cần 51 triệu, mã 1 cho điểm cao nhất. Tổng điểm là 4.975.000 cộng 5.099.999 cộng một đồng.',
 'Hỏi người nghe vì sao không thể thêm một tin bằng cách giữ nguyên mã 0. Trên giao diện, mở Đổi một lấy hai, chọn v0, xóa bộ lọc và thử tin nhắn cho mã 998. Sau đó so với v3.',
 'Cả v3 và bước kiểm giá đều đạt điểm tối ưu. Quy tắc phá hòa chọn v3. Chênh lệch so với v0 chỉ đúng trong phản ví dụ này.'],
 ['scheduling_app/rules.py, exchange và exchange_value.','scheduling_app/examples/exchange/summary.json, decision và số tiền giữ chỗ.','scheduling_app/web/README.md, Bài thực hành 5 phút.']);
 hero(s,61,172,545,money(E.score-E.estimated_gain)+' đồng','v0 chọn một tin nhắn',
 'Tin đầu cần 52 triệu đồng. Quỹ còn 49 triệu, thiếu một triệu để gửi thêm tin rẻ nhất.',navy,41);
 hero(s,657,172,552,money(E.score)+' đồng','v3 ghép hai tin nhắn',
 'Hai tin cần 51 triệu và 50 triệu đồng, vừa đủ quỹ. Cả hai lịch đều giữ cuộc gọi có giá trị một đồng.',green,41);
 point(s,'Đổi lựa chọn của ba mã khách giúp tăng '+money(E.estimated_gain)+' đồng dự báo.',531,green,20);
}
{
 const s=page('Giảm quỹ 1% khiến lịch hai tin nhắn vượt trần',
 'Giữ nguyên 1.000 mã của bài exchange và chỉ đổi một giới hạn mỗi lần',
 'Nguồn từ scheduling_app/rules.py và quality/scheduling_cli_review/test_cli_review.py, phép thử giảm 1%.',
 ['Tôi cố định cỡ small, hạt 13601 và kịch bản exchange. Trước khi so, kiểm tra dữ liệu nguồn trùng nhau, sau đó áp mức giảm vào quỹ hoặc số lượt từng kênh.',
 'Với 99% quỹ, trần mới bằng 99.990.000 đồng. Hai tin rẻ nhất cần 101 triệu nên chỉ được giữ tin tốt nhất cùng cuộc gọi. Điểm tối ưu giảm 4.874.999 đồng.',
 'Với 99% sức chứa, số lượt gọi giảm từ một xuống phần nguyên của 0,99 là không. Số lượt tin nhắn còn đủ và quỹ vẫn nguyên. Điểm chỉ giảm một đồng.',
 'Lệnh chạy gốc là python -m scheduling_app run --profile small --scenario exchange --seed 13601 --out runs/pair. Thêm --budget-pct 99 hoặc --capacity-pct 99 và đổi thư mục đầu ra ở mỗi lần chạy.',
 'Bảng kiểm có sẵn dùng cỡ smoke cho no_calls. Ở đây tôi dùng phép thử riêng cỡ small và tự chạy lại với cùng dữ liệu nguồn của mẫu 1.000 người.'],
 ['quality/scheduling_cli_review/test_cli_review.py, test_one_percent_on_identical_thousand_customer_source.','scheduling_app/rules.py, exchange_value và reconstruct.','scheduling_app/examples/exchange/result.json, payload.source.']);
 table(s,[['Giới hạn thay đổi','Quỹ (triệu đồng)','Lịch tối ưu','Điểm (đồng)'],
 ['Giữ nguyên','101','Hai tin và một cuộc gọi',money(E.score)],
 ['Quỹ còn 99%','99,99','Một tin và một cuộc gọi',money(R.no_pair.score)],
 ['Lượt mỗi kênh còn 99%','101','Hai tin, không gọi',money(capScore)]],
 [309,235,365,244],{top:173,row:83,header:64,numeric:[1,3],highlight:[2]});
 point(s,'Giảm 1% số lượt gọi cũng làm mất suất gọi duy nhất vì hệ thống làm tròn xuống.',521,green,19);
}
{
 const s=page('Thêm thời gian tìm kiếm, điểm vẫn giữ nguyên',
 'Với hạt 13603, bước tìm thêm (screen) hạ cận trên mà vẫn giữ lịch v0 trên cùng đề',
 dossier+'open/summary.json.',
 ['Dùng kịch bản combined cỡ small với 1.000 mã. Đầu tiên, kiểm hai dấu problem_sha256 giống nhau. Ở cả hai lần chạy, bộ chọn giữ lịch v0 và không đổi quyết định nào so với v0.',
 'Cờ --seconds 0 tắt phần tìm dự phòng sau kiểm giá. Chương trình vẫn lập v0, v3 và kiểm cận. Mã 3 cho biết lịch hợp lệ còn cách cận 141 đồng. Chưa có bằng chứng tăng được 141 đồng.',
 'Khi đặt --seconds 5, lần chạy này bác bỏ mọi lịch đạt từ 1.400.955 đồng. Cận trên khớp điểm đang có nên chương trình trả mã 0. Một kiểm tra quy hoạch động độc lập cũng xác nhận điểm này.',
 'Tôi chọn bốn lượt trong sáu lượt đo toàn lệnh ở scheduling_app/QA.md. Mẫu combined mất 1,440 giây, exchange mất 1,002 giây. Với hạt 13603, lệnh mất 4,904 giây khi đặt 0 và 5,702 giây khi đặt 5. Đây là các phép đo minh họa riêng, khác bốn lịch trên trang 6.', 'Năm giây là hạn mềm của một bước. Tải máy khác có thể cho cận khác. Mã 7 báo một bước tùy chọn hết thời gian.',
 'Để thử lại, dùng thư mục mới cho từng lệnh. Sau đó chạy python -m scheduling_app verify --input runs/s0/result.json --bundle và làm tương tự với s5. Mẫu ban đầu vẫn giữ mã 3.'],
 [cli+', examples.open và generated.closed.','scheduling_app/examples/open/result.json, summary.decision.','scheduling_app/QA.md, thời gian toàn lệnh và quy tắc khi tắt tìm kiếm.']);
 table(s,[['Hạn tìm thêm','Điểm (đồng)','Cận trên (đồng)','Còn cách (đồng)','Mã thoát'],
 ...[O,R.closed].map(v=>[v.recipe.seconds+' giây',money(v.score),money(v.upper),money(v.gap),String(v.code)])],
 [206,222,258,255,212],{top:169,header:60,row:71,numeric:[1,2,3,4],highlight:[2]});
 label(s,'Panel heading','Thử tại thư mục gốc với hai thư mục đầu ra mới',pos(61,407,1153,46),18,navy,true);
 for (const [i,t] of [0,5].entries())label(s,'Command '+t,'python -m scheduling_app run --profile small --seed 13603 --seconds '+t+' --out runs/s'+t,pos(61,461+45*i,1153,40),16.5,ink);
 point(s,'Hạn tìm thêm chỉ áp dụng cho một bước. Mã 0 xác nhận điểm tối ưu.',566,green,17.5);
}
{
 const s=page('Ba hồ sơ để tự kiểm tra quyết định',
 'Mở docs/scheduling/index.html để xem lịch mẫu hoặc dùng Python để tính lại',
 'Nguồn từ scheduling_app/examples, scheduling_app/web/README.md và quality/scheduling_cli_review/evidence.json.',
 ['Tôi dùng ba hồ sơ đóng gói để minh họa. Chúng không bổ sung quan sát cho 30 đề chiến dịch hoặc 33 đề dựng tay. Chạy lại một hồ sơ với tham số khác cũng không tạo mẫu xác nhận độc lập.',
 'Thử trình bày trong một phút. Với combined, giải thích ai rời lịch và phí nào được miễn. Với exchange, dùng phép cộng để bác lịch ban đầu. Với open, phân biệt cận trên với mức tăng thực sự.',
 'Bản web tĩnh đọc các hồ sơ đã lưu. Muốn tính toàn bộ lịch với tham số mới cần dùng CLI hoặc máy chủ cục bộ. Lệnh verify kiểm tính nhất quán, thêm --rebuild để đối chiếu cả bộ sinh và các lịch gốc.',
 'Khi phỏng vấn, tôi sẽ giữ v0 làm mặc định trên dữ liệu mô phỏng và dùng v3 để khảo sát các ca tranh tài nguyên. Trước khi thay mặc định, tôi cần đo trên đề mới với ngưỡng tăng điểm và chi phí đổi lịch định trước.',
 'Ba giới hạn cuối cùng là điểm dự báo chưa phản ánh kết quả thực, thời gian phụ thuộc máy và cùng điểm chưa bảo đảm cùng mức xáo trộn.'],
 ['scheduling_app/web/README.md, thao tác thử.','scheduling_app/INTEGRATION.md, phạm vi verify và rebuild.','quality/scheduling_release/README.md, khuyến nghị mặc định.']);
 table(s,[['Hồ sơ','Thao tác kiểm tra','Kết quả cần giải thích'],
 ['combined','Đối chiếu lịch cũ với danh sách chặn','Ba người rời lịch, phí hủy bằng 0'],
 ['exchange','Thử thêm tin khi quỹ còn 49 triệu','Phải bỏ tin đầu mới ghép được hai tin'],
 ['open','Cho phép tìm thêm rồi so hai cận','Điểm giữ nguyên, cận khép lại']],
 [182,490,481],{top:171,row:82,header:58,bodyPt:16,boldFirst:true});
 point(s,'Trước khi đổi lịch, hãy cân nhắc cả chi phí mà mô hình chưa tính.',523,green,20);
}
// Stage and validate a fresh package. Never replace an existing published deck.
const candidatePath=join(staging,'candidate.pptx');
await mkdir(join(staging,'output'),{recursive:true});
const finalPath=join(staging,'output','Scheduling_Brief.pptx');
assert.equal(slideNo(),10);
assert.deepEqual(chartOwners,[4,6]);
assert.deepEqual(tableOwners,[3,8,9,10]);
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
  maxTotalSlideCount:10,nativeChartContracts:[],requiredNativeTableOwnerSlides:tableOwners,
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
