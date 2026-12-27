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

import { createHash } from 'node:crypto';
const exerciseFile='docs/practice/exercises.js';
const buf=await readFile(exerciseFile);
const digest=createHash('sha256').update(buf).digest('hex');
assert.equal(digest,'4f0942a873bec4f37f0e25c11bc37739b49348e809a24b3e021cd5b774ec85c6');
const {notice:disclosure,problems:P}=JSON.parse(buf.toString('utf8').replace(/^const WORKBOOK = /,'').trim().replace(/;$/,''));
const py=(...args)=>execFileSync(process.env.LAB_PYTHON||'.venv/Scripts/python.exe',
 ['-B','-S','-X','utf8','-m',...args],{encoding:'utf8',maxBuffer:2**22});
py('training.defense.publish');
py('training.defense');
py('unittest','training.defense.test_readback','training.defense.test_publish');
const ids=Object.keys(P),selected=['P08','P09','P10','P13'];
assert.equal(ids.length,12);
assert.equal(Object.values(P).flatMap(p=>p.fields).length,62);
assert.deepEqual(ids.filter(k=>P[k].reveal),selected);
assert.deepEqual(selected.map(k=>P[k].lock),[4,0,2,4]);
for(const k of selected)for(const mode of ['--ask','--reveal','--answer']){
 const result=py('training.defense','--case',k,mode);
 assert.ok(result.includes(disclosure)&&result.includes(k));
}
function data(k,stage='ask'){
 const body=P[k][stage].match(/<tbody>([\s\S]+?)<\/tbody>/)[1];
 return [...body.matchAll(/<tr>(.*?)<\/tr>/g)].map(r=>[...r[1].matchAll(/<td>(.*?)<\/td>/g)].map(t=>t[1]));
}
const calc={};
function verify(k,results){
 assert.deepEqual(results.map(String),P[k].fields.map(x=>x.answer),k);
 calc[k]=results;
}
const sum=xs=>xs.reduce((a,b)=>a+b,0);
const losses=data('P08');
function portfolio(x,y){
 const l=losses.map(r=>(x*r[1]+y*r[2])/100);
 const net=10-sum(l)/4-0.02*y;
 const tail=sum(l.slice().sort((a,b)=>b-a).slice(0,2))/2;
 return {l,net,tail,score:net-tail/2};
}
const kept=portfolio(100,0),split=portfolio(50,50);
const wrong=losses.map(r=>Number(r[1])).sort((a,b)=>a-b)
 .map((v,i)=>(v+losses.map(r=>Number(r[2])).sort((a,b)=>a-b)[i])/2);
const wrongTail=(wrong[2]+wrong[3])/2, wrongScore=10-1-sum(wrong)/4-wrongTail/2;
verify('P08',[kept.score,split.net,split.tail,split.score,wrongTail,wrongScore]);
const a=data('P09')[0].slice(1).map(Number),b=data('P09','reveal')[0].slice(1).map(Number);
const end=a[1]+a[2],back=end+12,duration=Math.ceil(a[2]/2);
const finish=min=>Math.max(back,b[1]+min)+duration;
const total=min=>Number(b[1]+min<=b[3])+Number(finish(min)<=a[3]);
verify('P09',[back,duration,finish(b[2]),total(b[2]),total(b[2]-1)]);
const forecast=data('P10'),facts=data('P10','reveal');
const moneyDelta=(r,t,base=1)=>Number(r[base+t])-Number(r[base])-6;
function list(start){
 const options=forecast.flatMap((r,i)=>[1,2].map(t=>({i,t,profit:moneyDelta(r,t,start)})));
 const winner=options.sort((p,q)=>q.profit-p.profit)[0];
 const squares=sum(forecast.flatMap((r,i)=>[0,1,2].map(t=>(Number(r[start+t])-Number(facts[i][1+t]))**2)));
 return {...winner,squares,actual:moneyDelta(facts[winner.i],winner.t)};
}
const m=list(1),n=list(4);
assert.deepEqual([m.i,m.t,n.i,n.t,m.squares,n.squares],[0,1,1,1,32,600]);
verify('P10',[m.profit,n.profit,'1/'+(60000/m.squares),String(n.squares/60000).replace('.',','),m.actual,n.actual,n.actual-m.actual]);
const demand=stage=>data('P13',stage).map(r=>Number(r[1]));
function stock(day,q,fee,needs){
 let end=0,miss=0,storage=0;
 for(const [i,value] of needs.entries()){
  if(day===i)end=q;
  miss+=Math.max(0,value-end);
  end=Math.max(0,end-value);storage+=end*2;
 }
 const short=Math.max(0,3-end),trips=Number(day!==-1);
 return {day,q,trips,miss,short,storage,cost:fee*trips+storage+5*(miss+short)};
}
function choose(fee){
 const opts=[stock(-1,0,fee,demand('ask'))];
 for(const d of [0,1])for(let q=0;q<=4;q++)opts.push(stock(d,q,fee,demand('ask')));
 return opts.sort((a,b)=>a.cost-b.cost||a.trips-b.trips)[0];
}
const plan=choose(7),after=stock(plan.day,plan.q,7,demand('reveal')),skip=stock(-1,0,7,demand('reveal'));
verify('P13',[plan.day,plan.q,plan.cost,choose(9).trips,after.miss,after.short,after.cost,skip.cost]);
const revision=process.argv[2];
assert.match(revision || '', /^[a-z0-9_-]{1,24}$/);
const staging=resolve(TMP_DIR,revision);
await mkdir(staging);
await writeFile(join(staging,'proof.json'),JSON.stringify({disclosure,digest,calc,m,n,plan,after,skip},null,2));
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
const bodyLayout=ppt.layouts.add('Phòng tập bảo vệ thuật toán');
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
        bold:i===0||marked||((j===0||slideNo()===2&&j===3)&&boldFirst),alignment:numeric.includes(j)?'right':'left',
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

const baseNotes='training/defense/README.md',guide='Nguồn từ training/defense/README.md và docs/practice/exercises.js.';
const ask=k=>'Nguồn từ training/defense/questions.md, mục '+k+' và docs/practice/exercises.js.';
const result=k=>'Nguồn từ training/defense/reveal.md và answers.md, mục '+k+'. Phép tính trong training/defense/proofs.py.';
const refs=(k,show=false)=>['training/defense/questions.md, mục '+k+'.',exerciseFile+', problems.'+k+'.',
 ...(show?['training/defense/reveal.md và training/defense/answers.md, mục '+k+'.','training/defense/proofs.py, phép tính của '+k+'.']:[])];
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
 const title='Phòng tập bảo vệ\nthuật toán';
 const subtitle='Bốn tình huống để luyện cách giải thích\nvà kiểm tra một quyết định';
 fillLayoutSlot(s,coverTitle,title);
 fillLayoutSlot(s,coverDeck,subtitle);
 label(s,'Product','Retail Decision Lab',pos(69,87,800,50),20,mint,true);
 s.images.add({blob:logo,contentType:'image/png',alt:'Biểu trưng Retail Decision Lab',position:pos(917,202,291,291),fit:'contain'});
 label(s,'Disclosure',disclosure,pos(68,657,1136,30),11,mint,false,{italic:true});
 notes(s,[
 'Nếu một dự báo chính xác hơn nhưng khiến ta chọn phương án kém hơn, bạn sẽ bảo vệ dự báo hay quyết định? Hãy giữ câu hỏi này cho đến bài P10.',
 'Chọn một bài cho mỗi lượt. Một người nêu phương án, người thứ hai giữ phiếu dữ kiện mới và hỏi lý do loại phương án khác. Nếu có người thứ ba, nhờ họ ghi lại mốc chốt.',
 'Các bài nhỏ được thiết kế để luyện lập luận. Kết quả của chúng không đo hiệu quả của một sản phẩm thật. Mỗi bài có đơn vị và mục tiêu riêng.'],
 [baseNotes+', phần hướng dẫn người học và người hỏi.',exerciseFile+', 12 bài trong problems.','Biểu trưng Retail Decision Lab trong '+coverArt+'.']);
 Object.assign(content.at(-1),{title,subtitle});
}
{
 const s=page('Chọn bài theo kỹ năng muốn luyện',
 'Bốn bài có số trang kèm theo dùng phiếu mở sau. Tám bài còn lại có trong bộ tự học',
 guide,
 ['Đọc mỗi nửa bảng từ trên xuống. Mã P05 đến P16 trùng với các mục trong bộ phiếu. Tám bài ghi “Trên web” có đầy đủ đề và đáp án ở trang tự học.',
 'Nếu bạn muốn thử cách giải thích cho người giữ quỹ, bắt đầu với P13. Nếu bạn phụ trách kiểm dữ liệu, thử P08. Trưởng ca có thể chọn P09 và người đánh giá mô hình chọn P10.',
 'Khi chiếu trực tiếp, tới trang đầu của bài đã chọn. Đừng mở trang kết quả cho đến khi người trình bày đã lưu câu trả lời và tính thử với dữ liệu mới.'],
 [baseNotes+', bảng chọn bài và cột Có dữ kiện mở sau.',exerciseFile+', các trường topic, lock và reveal.','docs/practice/index.html, bộ tự học.']);
 const where={P08:'Trang 4–5',P09:'Trang 6–7',P10:'Trang 8–10',P13:'Trang 11–12'};
 const cell=id=>[id,P[id].topic,where[id]||'Trên web'];
 table(s,[['Bài','Chủ đề','Nơi xem','Bài','Chủ đề','Nơi xem'],...ids.slice(0,6).map((k,i)=>[...cell(k),...cell(ids[i+6])])],
 [86,318,167,86,332,166],{top:166,header:48,row:54,bodyPt:15,headerPt:15,boldFirst:true});
 point(s,'Mở docs/practice/index.html để chọn bất kỳ bài nào trong bộ 12 bài.',558,green,17);
}
{
 const s=page('Một lượt bảo vệ kéo dài 10 phút',
 'Người trình bày ghi quyết định. Người phản biện giữ phiếu mới và hỏi về phương án bị loại',
 guide,
 ['Dùng đồng hồ nếu muốn. Mốc 10 phút là gợi ý luyện tập. Người trình bày có thể dùng giấy hoặc ô trả lời trên trang tự học.',
 'Khi tới giai đoạn chốt, bấm “Khóa và mở phiếu” trên trang tự học. Nếu dùng bản in, người hỏi chỉ đưa phần tương ứng trong reveal.md. Đừng sửa câu trả lời ban đầu.',
 'Tính các ô sau khi mở bằng phương án chuẩn, dù bạn đã chọn khác. Nếu có phương án riêng, tính thêm và ghi thành dòng riêng để còn so sánh được.',
 'Người hỏi có thể dùng trang 13 sau khi hoàn thành bài. Đến trang 14 để tập tự chấm. Phần mềm chỉ kiểm các ô số. Hãy tự đối chiếu lập luận.'],
 [baseNotes+', gợi ý chia thời gian và cách khóa câu trả lời.','docs/practice/app.js và model.js, trình tự mở phiếu.']);
 line(s,177,'2 phút đầu','Nêu ai có quyền quyết định, giới hạn nào phải giữ và dữ liệu nào đã có.');
 line(s,270,'3 phút tiếp','Chọn phương án, ghi phép tính kèm đơn vị rồi chốt. Riêng P09, chỉ chốt quy tắc nhận việc và cách đếm.');
 line(s,376,'3 phút phản biện','Mở phiếu mới. Tính theo phương án chuẩn, rồi so với lựa chọn ban đầu. Giữ riêng cả hai kết quả.');
 line(s,483,'2 phút cuối','Chỉ ra một lỗi có thể làm đổi kết luận. Nêu khi nào cần dừng và ai sẽ tiếp nhận.');
}
{
 const s=page('P08. Giữ toàn bộ vốn ở X hay chia đôi?',
 'X đang giữ 100 triệu đồng. Cả hai tài sản sinh lãi 10% trước tổn thất. Bốn cú sốc có xác suất bằng nhau',
 ask('P08'),
 ['Bạn là người đề xuất danh mục. Chỉ được giữ toàn bộ ở X hoặc chuyển 50 triệu sang Y. Hãy viết ra phương án có điểm cao hơn.',
 'Người kiểm dữ liệu hỏi một dòng biểu thị điều gì. Bốn cú sốc có xác suất bằng nhau. Mỗi dòng cho biết điều xảy ra đồng thời ở X và Y.',
 'Tính tổn thất từng dòng bằng số vốn đặt ở mỗi tài sản nhân với tỷ lệ lỗ của tài sản đó rồi cộng hai khoản. Lấy đuôi trên tổn thất trước lãi và phí.',
 'Giữ lại điểm của phương án X và ba số của phương án chia đôi. Sau đó người hỏi mở riêng phiếu P08. Hãy tính thêm hai ô trên phiếu trước khi chuyển trang.'],
 refs('P08'));
 table(s,[['Cú sốc','Lỗ của X','Lỗ của Y'],...losses.map(([code,x,y])=>[code,x+'%',y+'%'])],
 [159,178,178],{top:176,header:54,row:61,numeric:[1,2],boldFirst:true});
 aside(s,170,'Lãi bình quân','Trừ lỗ bình quân và phí chuyển khỏi 10 triệu đồng tiền lãi. Phí bằng 2% số vốn thực chuyển.',{x:628,w:580,h:118});
 aside(s,339,'Điểm xếp hạng','Lấy lãi bình quân trừ một nửa mức lỗ đuôi. Mức lỗ đuôi là trung bình hai khoản lỗ lớn nhất của danh mục.',{x:628,w:580,h:140});
 point(s,'Chốt điểm giữ X và ba số khi chia đôi gồm lãi, lỗ đuôi và điểm.',535,green,19.5);
}
{
 const s=page('P08. Ghép sai cú sốc làm đảo thứ tự hai phương án',
 'Khi mất mã cú sốc, người xử lý ghép mức lỗ thấp với thấp, cao với cao. Mỗi tài sản vẫn lỗ bình quân 4%',
 result('P08'),
 ['Theo bảng gốc, giữ X có bốn mức lỗ 0, 0, 8, 8 triệu. Lãi bình quân là 6 triệu, đuôi là 8 triệu nên được 2 điểm. Chia đôi làm bốn khoản lỗ cùng bằng 4 triệu.',
 'Phí chuyển 50 triệu là một triệu. Lãi chia đôi bằng 10 trừ 4 trừ 1, còn 5 triệu. Trừ nửa mức đuôi là 2, ta được 3 điểm. Vì vậy chốt chia đôi dù lợi nhuận bình quân thấp hơn giữ X.',
 'Sau khi ghép sai, Y có thứ tự 0, 0, 8, 8 giống X. Đuôi của phương án chia đôi tăng từ 4 lên 8 triệu. Lãi vẫn là 5 triệu nên điểm giảm còn 1. Tính hai ô này cho phương án chia đôi dù bạn đã chọn giữ X.',
 'Người phản biện yêu cầu chỉ ra bằng chứng hai cột thuộc cùng cú sốc. Hai cách ghép cùng có trung bình 4% nhưng cho kết luận khác nhau. Nếu mất khóa, dừng tự động đổi danh mục và đề nghị khôi phục theo mã và thời điểm.'],
 refs('P08',true));
 label(s,'Chart title','Điểm xếp hạng của từng phương án',pos(61,177,675,47),18.5,navy,true);
 bars(s,['Giữ X','Chia đôi, ghép đúng','Chia đôi, ghép sai'],[{name:'Điểm xếp hạng',values:[kept.score,split.score,wrongScore],fill:green}],
 4,1,'training/defense/answers.md, P08. Điểm bằng lãi bình quân trừ nửa mức lỗ đuôi.',pos(53,233,677,340),'Phương án');
 aside(s,173,'Khi ghép đúng','Sau phí, lãi là 5 triệu đồng. Lỗ đuôi là 4 triệu đồng nên điểm bằng 5 − 4 ÷ 2 = 3.',{x:766,w:449,h:130});
 aside(s,367,'Khi ghép sai','Lãi vẫn là 5 triệu đồng, nhưng lỗ đuôi tăng lên 8 triệu. Điểm còn 1, thấp hơn mức 2 của phương án giữ X.',{x:766,w:449,h:181});
}
{
 const s=page('P09. Khi nào một hồ sơ được tính là đã xong?',
 'Hai nhân viên đang rảnh. Một người có kỹ năng 0, người kia có kỹ năng 1. Họ không thể làm thay nhau',
 ask('P09'),
 ['Bạn là trưởng ca. Chỉ có hồ sơ A đến ở phút 330, cần kỹ năng 0 trong 11 phút, hạn 360. Hãy ghi quy tắc nhận việc trước khi bắt đầu.',
 'Hồ sơ cần làm lại sẽ quay về sau 12 phút tính từ khi kết thúc lần đầu. Việc sửa cần kỹ năng kế tiếp và mất nửa thời lượng gốc làm tròn lên. Hạn của hồ sơ giữ nguyên.',
 'Đừng giả định A chắc chắn cần sửa. Chỉ khi kết thúc lần đầu mới biết điều đó. Người ghi biên bản phải phân biệt lúc biết một sự kiện với lúc có thể giao việc.',
 'P09 không yêu cầu ô số nào trước khi mở. Chốt quy tắc, điều phối A đến phút 341, đọc riêng phiếu mở P09 và dựng nhật ký theo thứ tự thời gian.'],
 refs('P09'));
 hero(s,61,170,537,'Phút 330','Chỉ có hồ sơ A',
 'A cần kỹ năng 0 trong 11 phút. Nhận ngay việc đã đến nếu đủ thời gian làm liền mạch. Không giữ chỗ cho việc chưa đến.',green,39);
 hero(s,656,170,552,'Phút 360','Hết ca và đến hạn của A',
 'Xong đúng phút 360 vẫn hợp lệ. Nếu cần sửa, A trở lại sau 12 phút, đổi kỹ năng và cần nửa thời lượng cũ làm tròn lên.',navy,39);
 point(s,'Chốt cách nhận việc và cách đếm hồ sơ. Đến phút 341 mới mở nhật ký.',552,green,18.5);
}
{
 const s=page('P09. Chỉ B hoàn tất trong ca, A vẫn chờ sửa',
 'Hồ sơ chỉ hoàn tất sau lần xử lý cuối. Ca kết thúc ở phút 360',
 result('P09'),
 ['Phút 330 nhận A. Tới phút 341, nhân viên kỹ năng 0 rảnh nhưng mới biết A cần sửa. A trở lại ở phút 341 cộng 12 bằng 353. Lần sửa cần kỹ năng 1 trong 6 phút vì 11 chia 2 làm tròn lên.',
 'B chỉ xuất hiện lúc 350, cần kỹ năng 1 trong 5 phút và có hạn 360. Phải nhận B ngay vì A chưa sẵn sàng. Phút 355 mới biết B không cần sửa.',
 'Nếu bỏ trần cuối ca, A xong sớm nhất ở phút 355 cộng 6 bằng 361. Đây là mốc giả định. Áp lại trần 360 thì không được bắt đầu sửa. Bàn giao A, chỉ tính một hồ sơ đúng hạn.',
 'Người phản biện rút thời lượng B còn bốn phút. A được sửa liên tục từ 354 đến 360. Cả hai đúng hạn. Đây là phép thử độ nhạy. Ta chưa chứng minh có cách thực tế để tiết kiệm một phút.'],
 refs('P09',true));
 table(s,[['Phút','Dữ kiện vừa biết','Quyết định của trưởng ca'],
 [String(end),'A xong lần đầu và cần sửa','Chờ A trở lại sau 12 phút'],
 ['350','B đến, cần kỹ năng 1 trong 5 phút','Giao B ngay, hạn ở phút 360'],
 [String(back),'A trở lại, cần kỹ năng 1 trong 6 phút','Đưa A vào hàng chờ vì B đang làm'],
 ['355','B xong và không cần sửa','Bàn giao A vì 355 + 6 = 361, quá giờ']],
 [125,505,524],{top:170,row:68,header:53,boldFirst:true,highlight:[4],bodyPt:16});
 point(s,'Nếu B chỉ mất 4 phút, A có thể sửa từ phút 354 đến 360. Cả hai đều đúng hạn.',535,green,18);
}
{
 const s=page('P10. Bạn sẽ dành suất hỗ trợ duy nhất cho ai?',
 'Mỗi mô hình lập một danh sách riêng. Giữ chân thành công sau 90 ngày có giá trị 100 nghìn đồng',
 ask('P10'),
 ['Người giữ quỹ cho phép tối đa một liên hệ trong mỗi danh sách. Liên hệ tốn 6 nghìn đồng và cả quỹ chỉ có 6 nghìn. Cả hai người đều đủ điều kiện. Có thể bỏ trống với lãi tăng thêm bằng 0.',
 'Trong mỗi mô hình, cột 0 là khi không liên hệ. Hai cột còn lại là hỗ trợ ngày đầu hoặc ngày thứ bảy. Các ô là phần trăm. Chỉ so trong cùng dòng khách và cùng mô hình.',
 'Người hỏi yêu cầu ghi ra cả lựa chọn bị loại có điểm tốt nhất. Hãy thử cả hai ngày trước khi chọn. Chốt danh sách và lãi dự báo của từng mô hình.',
 'Đọc phiếu P10 sau khi chốt. Tính kết quả của hai danh sách chuẩn theo xác suất mới rồi mới sang trang. Phần so sai số xác suất nằm ở trang 10.'],
 refs('P10'));
 table(s,[['Khách','M0','M, ngày 1','M, ngày 7','N0','N, ngày 1','N, ngày 7'],...forecast.map(([k,...xs])=>[k,...xs.map(v=>v+'%')])],
 [122,172,172,172,172,172,172],{top:172,row:65,header:55,numeric:[1,2,3,4,5,6],boldFirst:true,headerPt:14.5});
 label(s,'Panel heading','M0 và N0 là xác suất nếu không liên hệ',pos(61,386,1146,44),19,navy,true);
 label(s,'Calculation','Mỗi điểm phần trăm tăng thêm trên cùng một người đáng giá 1 nghìn đồng. Trừ phí liên hệ 6 nghìn đồng. Bỏ trống danh sách cho lãi tăng thêm bằng 0.',pos(61,442,1140,86),17.5);
 point(s,'Chốt người, ngày hỗ trợ và lãi dự báo của từng mô hình.',550,green,20);
}
{
 const s=page('P10. Danh sách của N hơn M 6 nghìn đồng',
 'Sau 90 ngày, bộ chấm mở xác suất sinh nhãn của mô phỏng cho từng lựa chọn',
 result('P10'),
 ['Trước khi mở, M chọn A ngày 1 vì 78 trừ 70 trừ 6 bằng 2 nghìn. B vào ngày 1 chỉ hòa phí. N chọn B ngày 1 vì 50 trừ 40 trừ 6 bằng 4 nghìn. Cả hai mô hình đều dự báo lỗ nếu chọn ngày 7.',
 'Bây giờ dùng xác suất mới cho đúng hai danh sách chuẩn. Với A, mức tăng là 4 điểm phần trăm, chưa đủ bù phí. Với B, mức tăng là 10 điểm phần trăm. Không lấy toàn bộ xác suất giữ chân làm lợi ích của hành động.',
 'Lãi chấm của N trừ M là 4 trừ âm 2 bằng 6 nghìn đồng. Đây là hiệu kỳ vọng trong bài mô phỏng. Nếu ban đầu bạn chọn B cho M, hãy ghi thêm 4 nghìn ở dòng riêng và giữ nguyên điểm của danh sách chuẩn.',
 'Người phản biện hỏi vì sao N vẫn thắng dù mọi xác suất đều sai. Hãy so hiệu giữa hai cột trên từng dòng rồi sang trang tiếp theo.'],
 refs('P10',true));
 table(s,[['Xác suất mở sau','Không liên hệ','Hỗ trợ ngày 1','Hỗ trợ ngày 7'],...facts.map(([k,...xs])=>[k,...xs.map(v=>v+'%')])],
 [297,286,286,286],{top:166,header:52,row:61,numeric:[1,2,3],boldFirst:true});
 paragraph(s,61,385,531,'M chọn A ngày 1','Dự báo lãi 2 nghìn đồng. Khi chấm,\n74 − 70 − 6 = −2 nghìn đồng.');
 paragraph(s,656,385,550,'N chọn B ngày 1','Dự báo lãi 4 nghìn đồng. Khi chấm,\n40 − 30 − 6 = 4 nghìn đồng.');
 point(s,'Chênh lệch kỳ vọng của hai danh sách là 4 − (−2) = 6 nghìn đồng.',547,green,19);
}
{
 const s=page('P10. Vì sao M dự báo sát hơn mà chọn sai?',
 'Phần Brier tăng thêm là trung bình bình phương chênh lệch giữa dự báo và xác suất sinh nhãn trên sáu ô',
 result('P10'),
 ['Gọi p là xác suất sinh nhãn và q là dự báo. Nhãn bằng 1 với xác suất p. Khi đó sai số bình phương kỳ vọng là p(1 − q)² + (1 − p)q², bằng p(1 − p) + (q − p)².',
 'Trừ đi mức Brier nếu dự báo đúng p thì chỉ còn bình phương độ lệch. Hai số trên trang là phần tăng thêm. Brier đầy đủ còn chứa cùng một mức nền 12.763/60.000 cho cả hai mô hình.',
 'Ở M, hai ô ngày đầu sai lần lượt cộng và trừ 0,04. M đánh giá quá cao A và quá thấp B. Ở N, cộng 0,10 vào cả ô liên hệ và ô không liên hệ nên hiệu hai ô vẫn đúng.',
 'Người phỏng vấn có thể hỏi cách kiểm khi chỉ thấy một kết quả cho mỗi người. Cần biết xác suất phân vào các nhánh, có dữ liệu cho cả hai lựa chọn cần so và chờ đủ 90 ngày. Nếu thiếu một nhánh thì dừng ngoại suy cho nhóm đó.'],
 refs('P10',true));
 hero(s,61,170,531,'1/1875','Phần Brier tăng thêm của M',
 'Chỉ hai ô ngày 1 lệch 0,04.\nMức tăng là 2 × 0,04² ÷ 6. Sai số khiến M xếp A trên B.',green,42);
 hero(s,656,170,550,'0,01','Phần Brier tăng thêm của N',
 'Cả sáu ô đều cao hơn 0,10. Khi trừ xác suất không liên hệ của cùng người, hai sai số triệt tiêu nhau.',navy,42);
 point(s,'Muốn kiểm quyết định, hãy so cả lãi của hai danh sách đã chốt.',538,green,19.5);
}
{
 const s=page('P13. Dự báo không có khách, có cần đặt chuyến?',
 'Máy bắt đầu với 0 bó và chứa tối đa 4 bó. Cả D0 và D1 đều có nhu cầu dự báo bằng 0',
 ask('P13'),
 ['Bạn điều phối một máy trong hai ngày, chỉ được đặt tối đa một chuyến trước khi phục vụ trong ngày. Chọn D0 hoặc D1 và mức tồn nguyên từ 0 đến 4 bó. Nếu đã đặt chuyến thì vẫn trả phí dù không nạp thêm.',
 'Cuối kỳ muốn còn 3 bó. Đó là mục tiêu mềm, mỗi bó thiếu so với mức này chịu phạt. Chi phí giữ tồn tính vào cuối cả hai ngày sau phục vụ.',
 'Người giữ quỹ yêu cầu so với phương án không đi. Ở phí 7, ghi ngày nạp, mức tồn muốn nâng đến và chi phí theo dự báo. Ở phí 9, chỉ ghi số chuyến. Nếu hòa thì chọn ít chuyến hơn.',
 'Khóa bốn ô trước khi mở nhu cầu. Phiếu sau dùng lịch chuẩn ở phí 7 để chấm. Nếu chọn lịch khác, ghi riêng kết quả của mình và tránh điều xe lại khi đã thấy nhu cầu.'],
 refs('P13'));
 line(s,174,'Quyền điều phối','Đặt tối đa một chuyến vào đầu ngày, trước khi phục vụ. Chọn ngày và mức tồn muốn nâng đến, tính theo bó nguyên.');
 line(s,287,'Chi phí','Mỗi chuyến tốn 7 nghìn đồng. Mỗi bó còn lại cuối mỗi ngày tốn 2 nghìn đồng, kể cả ngày cuối.');
 line(s,400,'Hai khoản phạt','Mỗi bó thiếu phục vụ bị phạt 5 nghìn đồng. Mỗi bó hụt so với mục tiêu 3 bó cuối kỳ cũng chịu mức phạt đó.');
 point(s,'Chốt lịch và chi phí. Nếu phí tăng lên 9 nghìn đồng, bạn đi mấy chuyến? Khi hòa, chọn ít chuyến hơn.',528,green,17.5);
}
{
 const s=page('P13. Lịch đã chốt tốn 27 nghìn đồng khi cầu tăng',
 'Lịch chuẩn nạp đến 3 bó đầu ngày D1. Nhu cầu mở sau là 0 bó ở D0 và 4 bó ở D1',
 result('P13'),
 ['Trước khi mở, bỏ qua sẽ tốn 15 nghìn vì hụt ba bó cuối kỳ. Cùng một mức nạp, đi D0 phải trả thêm một ngày giữ tồn. Tới bó thứ ba, mỗi bó ở D1 tiết kiệm 5 tiền phạt và chỉ tốn 2 tiền giữ. Bó thứ tư không tiết kiệm thêm.',
 'Vì vậy lịch chuẩn ở phí 7 nạp D1 đến 3 bó. Dự báo chi 7 cộng 3 nhân 2 bằng 13 nghìn. Với phí 9, hai cách đều tốn 15 nghìn nên bỏ chuyến.',
 'Khi mở cầu, lịch chuẩn phục vụ ba bó, mất một yêu cầu và còn 0 bó. Không phải trả phí giữ tồn. Tổng chấm bằng 7 cộng 5 nhân tổng của 1 và 3, được 27 nghìn. Bỏ qua tốn 5 nhân 7 bằng 35 nghìn.',
 'Người phản biện hỏi nếu lịch riêng nạp hai bó ở D1 thì sao. Thiếu hai bó phục vụ, hụt ba bó dự trữ nên tốn 32 nghìn. Giữ phép tính này riêng. Không thêm chuyến và không cộng chi dự báo vào chi chấm.',
 'Nếu sổ chỉ ghi đã giao ba bó, ta không biết có bao nhiêu yêu cầu chưa được đáp ứng. Dừng cập nhật dự báo tự động khi thiếu nhật ký yêu cầu.'],
 refs('P13',true));
 label(s,'Forecast','Theo dự báo, đi D1 tốn 7 + 3 × 2 = 13 nghìn đồng. Bỏ qua tốn 15 nghìn đồng.\nKhi phí tăng lên 9 nghìn đồng, hai cách cùng tốn 15 nghìn đồng nên chọn 0 chuyến.',pos(61,168,1149,87),17.5);
 table(s,[['Khi đã biết cầu','Thiếu phục vụ','Hụt cuối kỳ','Chi phí (nghìn đồng)'],
 ['Lịch chuẩn',after.miss+' bó',after.short+' bó','7 + 5 × (1 + 3) = '+after.cost],
 ['Bỏ qua',skip.miss+' bó',skip.short+' bó','5 × (4 + 3) = '+skip.cost]],
 [243,241,220,450],{top:272,header:57,row:68,numeric:[1,2,3],highlight:[1]});
 point(s,'Chi phí dự báo là 13 nghìn đồng. Khi chấm, tính lại từ đầu với nhu cầu vừa mở.',512,green,18.5);
}
{
 const s=page('Đổi vai để thử bác bỏ lời giải',
 'Mỗi người chọn một câu. Hãy đưa ra phép tính hoặc một dòng nhật ký có thể kiểm lại',
 'Nguồn từ training/defense/answers.md, các mục P08, P09, P10 và P13. Câu hỏi luyện tập theo từng vai.',
 ['P08, thử đưa ra hai cách ghép cụ thể. Một cách ghép đúng cho đuôi 4, cách còn lại cho đuôi 8. Muốn phân biệt cần mã cú sốc và thời điểm. Nếu thiếu, yêu cầu khôi phục khóa.',
 'P09, nếu lúc 350 đã để dành người cho A, bạn đã vi phạm quy tắc nhận ngay B. Lúc ấy A chưa sẵn sàng. Một biên bản đúng ghi riêng lúc biết cần sửa và lúc việc trở lại.',
 'P10, khi nhóm được xét chưa từng có cơ hội nhận một lựa chọn, không suy ra lợi ích của lựa chọn đó chỉ từ tỷ lệ quan sát. Yêu cầu sổ phân nhánh và nêu rõ giới hạn kết luận.',
 'P13, sổ giao ba bó có thể ứng với cả cầu ba và cầu bốn khi tồn chỉ là ba. Đề nghị đối chiếu yêu cầu bị từ chối trước khi cập nhật dự báo.'],
 ['training/defense/answers.md, phần Kỹ thuật và Rủi ro ở P08, P09, P10, P13.',baseNotes+', cách tổ chức lượt phản biện.']);
 table(s,[['Bài','Vai phản biện','Câu hỏi cho người trình bày'],
 ['P08','Người kiểm dữ liệu','Nếu cả hai cột đều có mức lỗ bình quân 4%, làm sao phát hiện ghép sai?'],
 ['P09','Trưởng ca','Ở phút 350, bạn có được giữ nhân viên cho A và để B chờ không?'],
 ['P10','Người đánh giá mô hình','Nếu mỗi người chỉ có một kết quả quan sát được, bạn cần biết thêm gì để so hai danh sách?'],
 ['P13','Người giữ sổ tồn','Giao đủ ba bó có chứng minh nhu cầu chỉ là ba bó không?']],
 [108,299,748],{top:171,header:52,row:80,bodyPt:16,boldFirst:true});
 point(s,'Thiếu dữ kiện nào thì bạn sẽ dừng và bàn giao cho ai?',569,green,18);
}
{
 const s=page('Đếm đúng một hồ sơ vẫn có thể chỉ được 75 điểm',
 'Ví dụ tự chấm P09 theo thang 100. Chỉ cộng điểm cho những gì người trình bày đã ghi',
 'Nguồn từ training/defense/README.md, thang tự chấm và answers.md, mục P09. Điểm minh họa do người hướng dẫn đặt.',
 ['Đây là ví dụ giả định về cách chấm, không phải kết quả của một học viên. Mức gợi ý là 80 trên 100. Mỗi tiêu chí trong nhóm quyết định đáng 5 điểm. Người nói có đủ vai trò, lựa chọn, phương án đối chiếu và mốc chốt.',
 'Phần tính có đủ công thức, kết quả và lý do bác đề xuất sửa A nên được 30 điểm. Phần dữ liệu chỉ nhận diện cờ cần sửa, thiếu cách đối chiếu nên được 10 trên 20.',
 'Phần đơn vị nêu phút và hồ sơ, chỉ ra thời gian làm lại đã xét, nhưng chưa nói chưa có cơ sở quy đổi thời gian thành doanh thu. Vì thế được 10 trên 15.',
 'Phần dừng được 5 điểm vì đã nêu điều kiện thiếu trạng thái sửa. Còn thiếu người tiếp nhận và phương án an toàn. Có thể đề nghị trưởng ca nhận sổ, giữ hồ sơ mở và đối chiếu theo mã.',
 'Nếu xem dữ liệu quá sớm hoặc loại A khỏi sổ để nâng kết quả, phải làm lại dù tổng điểm cao. Giữ cả bài ban đầu và phần sửa. Bộ chấm số trên web không tự chấm phần giải thích.'],
 [baseNotes+', Tự chấm từng bài theo thang 100.','training/defense/answers.md, P09, bàn giao hồ sơ tồn.']);
 table(s,[['Tiêu chí','Bằng chứng trong bài làm minh họa','Điểm'],
 ['Quyết định','Trước khi xử lý A, trưởng ca chọn nhận ngay và loại cách giữ chỗ.','20 / 20'],
 ['Lập luận','355 + 6 = 361, quá giờ nên không sửa A. Chỉ B xong.','30 / 30'],
 ['Dữ liệu','Nêu cờ cần sửa nhưng thiếu cách đối chiếu.','10 / 20'],
 ['Đơn vị và chi phí','Tách phút sửa khỏi số hồ sơ, chưa bàn cách quy ra tiền.','10 / 15'],
 ['Điều kiện dừng','Dừng khi thiếu cờ sửa, chưa nêu ai nhận và xử lý ra sao.','5 / 15']],
 [247,737,169],{top:163,header:50,row:60,bodyPt:15,numeric:[2],boldFirst:true});
 point(s,'Mốc gợi ý là 80/100. Nếu đã xem trước dữ kiện hoặc xóa hồ sơ tồn, hãy làm lại dù tổng điểm cao.',536,green,17.5);
}
{
 const s=page('Tự luyện một lượt với P10',
 'Tại thư mục gốc dự án, chạy từng lệnh khi đến lượt. Có thể dùng trang tự học thay cho dòng lệnh',
 'Nguồn từ training/defense/README.md, phần chạy tại thư mục gốc và docs/practice/index.html.',
 ['Dùng Python từ phiên bản 3.10 trở lên. Lệnh đầu chỉ in đề. Trước khi chạy lệnh thứ hai, viết tên người được chọn, ngày và lãi dự báo của từng danh sách.',
 'Lệnh thứ hai mở xác suất sinh nhãn. Ghi phần Brier tăng, lãi chấm của từng danh sách chuẩn và hiệu N trừ M. Khi đã tính xong mới gọi lệnh thứ ba để kiểm và đọc phần giải thích.',
 'Nếu dùng trang tự học, mở docs/practice/index.html, chọn P10 và bấm Khóa và mở phiếu. Chỉ bấm Đối chiếu phép tính sau khi điền các ô còn lại.',
 'Kết thúc bằng ba câu ngắn. Tôi đã chọn gì với dữ liệu ban đầu? Dữ kiện nào làm tôi đổi kết luận? Bằng chứng nào còn thiếu? Giữ cả hai bản trả lời để người khác có thể kiểm.'],
 ['training/defense/__main__.py, --ask, --reveal và --answer.',baseNotes+', lệnh kiểm một bài.','docs/practice/app.js, Khóa và mở phiếu, Đối chiếu phép tính.']);
 line(s,181,'Đọc đề','python -B -m training.defense --case P10 --ask');
 line(s,279,'Mở sau khi chốt','python -B -m training.defense --case P10 --reveal');
 line(s,377,'So với lời giải','python -B -m training.defense --case P10 --answer');
 point(s,'Giữ lại câu trả lời đầu. Khi sửa, hãy chỉ rõ dữ kiện nào khiến bạn đổi quyết định.',511,green,20);
}
// Stage and validate a fresh package. Never replace an existing published deck.
const candidatePath=join(staging,'candidate.pptx');
await mkdir(join(staging,'output'),{recursive:true});
const finalPath=join(staging,'output','Defense_Brief.pptx');
assert.equal(slideNo(),15);
assert.deepEqual(chartOwners,[5]);
assert.deepEqual(tableOwners,[2,4,7,8,9,12,13,14]);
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
  maxTotalSlideCount:15,nativeChartContracts:[],requiredNativeTableOwnerSlides:tableOwners,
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
