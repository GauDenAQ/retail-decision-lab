// Local builder. Run at repository root after reading README.md.
import assert from "node:assert/strict";
import fs from "node:fs/promises";
import path from "node:path";
import { pathToFileURL } from "node:url";
import { execFileSync } from "node:child_process";

const {SKILL_DIR, RUNTIME_PYTHON} = process.env;
if (!SKILL_DIR || !RUNTIME_PYTHON) throw Error("See the runtime requirements in README.md.");
const tools = path.join(SKILL_DIR, "container_tools");
const helper = file => import(pathToFileURL(path.join(tools, file)).href);
const {importRuntimeModule} = await helper("runtime_helpers.mjs");
const {Presentation,PresentationFile,FileBlob} = await importRuntimeModule("@oai/artifact-tool");
const {defineLayoutSlot,fillLayoutSlot,addSlideNumber} = await helper("native_layout_slots.mjs");
const {makeSpeakerNotesParagraphs,resolvePresentationFont,applyPresentationChartFont,finalizePresentation}
  = await helper("artifact_tool_utils.mjs");

const workspaceDir = path.resolve(".cache", "rdl-slides29");
await fs.mkdir(workspaceDir,{recursive:true});
const staging = await fs.mkdtemp(path.join(workspaceDir,"run-"));
const dest = path.join(staging,"checked");
await fs.mkdir(dest);
const candidatePath = path.join(staging,"candidate.pptx");
const finalPath = path.join(dest,"Decision_Review.pptx");
const read = async name => JSON.parse(await fs.readFile(path.join("improvements", name+".json"), "utf8"));
const [service,receipts,roster,repair,atm,reserve] = await Promise.all([
  "service/evidence/arrival/summary", "receipts/evidence/summary", "roster/confirmation",
  "roster/repair_confirmation", "atm/holdout", "atm/reserve_stock"
].map(read));
const disclosure = "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận";
for(const s of [service,receipts,roster,repair,atm,reserve]) assert.equal(s.notice ?? s.disclaimer,disclosure);
const fmt = (v,n=0) => v.toLocaleString("vi-VN",{minimumFractionDigits:n,maximumFractionDigits:n});
const F = resolvePresentationFont({fontFamily:"Arial"});
const fontPolicy = {basis:"design",families:[F]};
const pres=Presentation.create({slideSize:{width:1280,height:720}});
const navy="#102A43", sea="#006D68", amber="#A13A21", gray="#465F70", ice="#E2F4F0",
  blush="#FBECE5", white="#FFFFFF", pale="#F1F6F8", muted="#59717F", mint="#78E9CB";
const clean = {style:"solid",width:0,fill:"none"};
const rect=(left,top,width,height)=>({left,top,width,height});
const style=(size,color=navy,bold=false,extras={})=>({
  typeface:F,fontSize:size+"pt",color,bold,alignment:"left",insets:0,wrap:"square",
  autoFit:"none",verticalAlignment:"top",...extras
});
function text(s,name,box,words,sty) {
  if (["Title","Subtitle","Panel heading"].includes(name)) assert(!words.endsWith("."));
  const item=s.shapes.add({name,geometry:"textbox",position:box,fill:"none",line:clean});
  item.text=words; item.text.style=sty;
  return item;
}
function layout(name,dark=false,front=false) {
  const master=pres.masters.add(name);
  const lay=pres.layouts.add(name);
  lay.setParentLayoutId(master.id);
  const slot=(index,name,type,position,style)=>defineLayoutSlot(lay,{name,type,index,position,style});
  if(!front) addSlideNumber(master,{position:rect(1165,670,55,24),
    style:style(12,dark?white:gray,true,{alignment:"right"})});
  const stamp=slot(2,"Disclosure","body",rect(60,671,1075,26),style(11.5,dark?"#C7DEE6":gray));
  return {
    lay,dark,stamp,
    title:slot(0,"Title","title",front?rect(60,172,1180,227):rect(60,44,1172,66),
      style(front?48:32,dark?white:navy,true)),
    subtitle:slot(1,"Subtitle","subtitle",front?rect(60,421,1150,106):rect(60,113,1160,72),
      style(front?19:17.5,dark?"#C7DEE6":gray)),
    source:front ? null : slot(3,"Source","body",rect(60,644,1152,24),
      style(10.5,dark?"#BCD1DE":muted,false,{italic:true}))
  };
}
const opening=layout("Trang bìa",true,true), body=layout("Kết quả"), closing=layout("Thảo luận",true);
function page(title,subtitle,source,tmpl=body) {
  const slide=pres.slides.add({layoutId:tmpl.lay.id});
  slide.background.fill=tmpl.dark?navy:white;
  for(const [slot,words] of [[tmpl.title,title],[tmpl.subtitle,subtitle],[tmpl.stamp,disclosure]]) {
    assert(!words.endsWith(".")); fillLayoutSlot(slide,slot,words);
  }
  if(tmpl.source) fillLayoutSlot(slide,tmpl.source,"Nguồn dữ liệu của Retail Decision Lab, "+source);
  return slide;
}
const noteList=[];
function notes(slide,seconds,cues,sources){
  const spoken=[seconds+" giây. "+cues[0],...cues.slice(1)];
  noteList.push({seconds,cues:spoken,sources});
  slide.speakerNotes.text=makeSpeakerNotesParagraphs({cues:spoken,sources});
}
function subhead(slide,label,x,y,w) {
  text(slide,"Panel heading",rect(x,y,w,38),label,style(15,navy,true));
}
function description(slide,value,bodyText,x=825,y=196,w=395,accent=sea,large=38) {
  text(slide,"Kết quả",rect(x,y,w,79),value,style(large,accent,true));
  text(slide,"Diễn giải",rect(x,y+82,w,156),bodyText,style(17,navy));
}
function table(slide,values,widths,options={}){
  const {y=199,header=58,row=67,highlights={},size=17,headerSize=15.5,leftCols=[0]}=options;
  const width=widths.reduce((a,b)=>a+b);
  const height=header+(values.length-1)*row;
  const entity=slide.tables.add({rows:values.length,columns:widths.length,
    left:60,top:y,width,height,columnWidths:widths,values});
  entity.styleOptions={headerRow:false,firstColumn:false,bandedRows:false,bandedColumns:false};
  entity.borders.assign({style:"solid",width:0,fill:"none"});
  for(const [i,line] of values.entries()){
    entity.rows[i].height=i?row:header;
    for(const [j] of line.entries()){
      const cell=entity.getCell(i,j),accent=highlights[i+"."+j]??highlights[i];
      const color=i?(accent==="bad"?amber:accent==="good"?sea:navy):white;
      const fill=i?(accent==="bad"?blush:accent==="good"?ice:i%2?pale:white):navy;
      cell.fill=fill;
      cell.margins={left:15,right:15,top:3,bottom:3};
      cell.anchor="center";
      cell.text.style=style(i?size:headerSize,color,!i||!!accent,
        {alignment:leftCols.includes(j)?"left":"right", verticalAlignment:"middle"});
    }
  }
}
function columns(slide,categories,series,maximum,majorUnit,legend=false,y=223,height=339) {
  const label=(size,bold=false)=>({typeface:F,fontSize:size+"pt",fill:navy,bold});
  const chart=slide.charts.add("bar",{
    position:rect(60,y,708,height),categories,series,hasLegend:legend,
    legend:{position:"top",overlay:false,textStyle:label(14)},
    chartFill:white,plotAreaFill:white,chartLine:clean,plotAreaLine:clean,roundedCorners:false,
    barOptions:{direction:"column",grouping:"clustered",gapWidth:legend?58:82,overlap:0},
    xAxis:{textStyle:label(14.5),line:{style:"solid",width:1,fill:"#A7BAC5"},majorGridlines:null},
    yAxis:{min:0,max:maximum,majorUnit,textStyle:label(12),line:clean,
      majorGridlines:{style:"solid",width:1,fill:"#D7E1E7"}},
    dataLabels:{showValue:true,showSeriesName:false,showCategoryName:false,showLegendKey:false,
      showPercent:false,showBubbleSize:false,numberFormatCode:"0",numberFormatSourceLinked:false,
      position:"outEnd",textStyle:label(17,true)}
  });
  applyPresentationChartFont(chart,{fontFamily:F});
}
const chartSource=[];
{
  const s=page("Khi thuật toán đạt điểm cao hơn,\nai chịu thiệt?",
    "Bốn thử nghiệm về lịch hẹn, đối soát khoản thu, xử lý hồ sơ và tiếp quỹ ATM",null,opening);
  text(s,"Dự án",rect(60,60,1120,56),"Retail Decision Lab",style(20,mint,true));
  notes(s,25,[
    "Một lịch mới có thể phục vụ được nhiều người hơn trong khi một khách cụ thể lại lỡ hẹn. Liệu chúng ta có chấp nhận lịch đó?",
    "Mỗi thử nghiệm so các phương án trên cùng dữ liệu giả lập. Tôi sẽ chỉ ra điều kiện nào khiến nhóm giữ hoặc loại một phương án."
  ],["Bốn thiết kế nghiên cứu trong improvements/service, improvements/receipts, improvements/roster và improvements/atm. Mỗi thư mục có README.md và PROTOCOL.md."]);
}
{
  const m=service.groups.exact.methods.by_arrival,c=service.first_new_bad.exact.by_arrival;
  const s=page("Xếp theo giờ đến làm 882 cuộc hẹn xấu đi",
    "Khi biết trước khách sẽ đến đúng giờ, xếp theo giờ đến tăng điểm nhiều nhất so với R30 trong 256 ca",
    "P07, thử nghiệm giờ đến trên 16.713 cuộc hẹn. Hẹn bất lợi là hẹn bị hủy hoặc bắt đầu trễ hơn 30 phút.");
  subhead(s,"SỐ CUỘC HẸN ĐỔI TRẠNG THÁI SO VỚI R30",60,189,727);
  columns(s,["Hết bất lợi","Mới bất lợi"],[{name:"Cuộc hẹn",values:[m.rescued,m.new_bad],fill:sea,
    points:[{idx:0,fill:sea},{idx:1,fill:amber}]}],3500,700,false,232,345);
  chartSource.push("Retail Decision Lab, improvements/service/evidence/arrival/summary.json, groups.exact.methods.by_arrival, rescued và new_bad. Đơn vị là cuộc hẹn trong 256 ca.");
  description(s,fmt(c.after-c.before)+" phút",
    "là thời gian khách phải chờ thêm ở cuộc hẹn số 63. Giờ bắt đầu chuyển từ phút 230 sang phút 270.",815,192,398,amber);
  text(s,"Kết quả của ca",rect(815,436,414,146),
    "Sau phí, điểm của cả ca vẫn tăng "+fmt(c.shift_net_delta)+" đồng mô phỏng.",style(19,navy,true));
  notes(s,45,[
    "Cuộc hẹn số 63 thuộc ca mô phỏng 71844701. Với R30, khách bắt đầu ngay khi đến. Lịch mới đẩy khách qua ngưỡng trễ, dù tổng điểm tăng.",
    "Tính trên cả mẫu, nhiều hẹn thoát bất lợi hơn số hẹn rơi vào bất lợi. Nếu yêu cầu là không tạo thêm một hẹn bất lợi nào, phải loại phương án này.",
    "Mức trừ 14.000 đồng cho mỗi lần hủy hoặc trễ hơn 30 phút là giả định của mô hình. Chỉ xét các hẹn đang chờ tại phút 125."
  ],["improvements/service/ARRIVAL_PLAN.md, phần Cam kết trước khi chấm.",
     "improvements/service/evidence/arrival/summary.json, groups.exact.methods.by_arrival và first_new_bad.exact.by_arrival. Chênh lệch bình quân sau phí là "+fmt(m.net.mean,2)+" đồng mô phỏng mỗi ca."]);
}
{
  const replay=await read("service/evidence/causal/summary");
  assert.equal(replay.notice,disclosure);
  assert.equal(replay.count,service.count);
  const known=replay.groups.known.methods,mixed=replay.groups.mixed.methods;
  const s=page("Cách chèn việc phụ thuộc vào giờ khách đến",
    "Cùng 256 ca, so từng phương án với lịch R30 khi khách đến đúng giờ hoặc lệch ngẫu nhiên trong ±15 phút",
    "P07, kết quả sau khi sửa mô phỏng giờ đến. Điểm tăng tính bằng đồng mô phỏng mỗi ca sau phí. Ba cột cuối đếm lượt trên cả mẫu.");
  const entry=(arrival,label,m)=>[arrival,label,"+"+fmt(m.net.mean,2),fmt(m.new_bad),fmt(m.lost),fmt(m.wait_longer)];
  table(s,[
    ["Giờ đến","Quy tắc chèn việc","Điểm tăng","Mới bất lợi","Mất lượt","Chờ thêm"],
    entry("Biết trước giờ","Theo giờ hẹn",known.idle),
    entry("Lệch ±15 phút","Theo giờ hẹn",mixed.idle),
    entry("Lệch ±15 phút","Kiểm tra khách đã tới",mixed.causal)
  ],[209,281,194,165,144,167],{y:194,header:62,row:69,size:16.5,leftCols:[0,1],
    highlights:{"2.3":"bad","2.4":"bad","2.5":"bad",3:"good"}});
  text(s,"Kết luận",rect(60,504,1160,104),
    "Khi biết chắc giờ đến, chèn việc giúp phục vụ thêm 364 lượt và giảm 357 lượt hủy. Khi giờ đến có thể thay đổi, kiểm tra khách đã tới giúp tránh phát sinh hẹn bất lợi trong mẫu.",style(17.5,navy,true));
  notes(s,55,[
    "Nếu biết chắc giờ đến, chỉ chèn việc vừa khoảng trống ngay cả khi tốn thời gian nhất. Lịch này giảm 524 hẹn bất lợi. Khoảng t 95% cho mức tăng sau phí là 122.675,73 đến 156.863,63 đồng mô phỏng mỗi ca.",
    "Ban đầu, bộ mô phỏng cho phép bỏ qua khách trước khi có thể biết họ sẽ đến trễ. Nhóm sửa cách chạy cả lịch gốc lẫn lịch mới, rồi kiểm lại trên chính 256 ca. Đây là phép kiểm sau khi phát hiện lỗi, không tăng cỡ mẫu.",
    "Khi giờ đến lệch ngẫu nhiên theo bước 5 phút, nhân viên phải chờ đến khi khách xuất hiện hoặc hết mốc còn kịp phục vụ. Tính lại lịch theo cách này giúp giảm 127 hẹn bất lợi và 91 lượt hủy. Vẫn có hai lượt lệch xa giờ hẹn hơn vì bắt đầu sớm. Chưa kiểm tra khách vắng."
  ],["improvements/service/evidence/causal/summary.json, groups.known.methods.idle, groups.mixed.methods.idle và groups.mixed.methods.causal.",
    "improvements/service/evidence/causal/decisions.csv, 256 dòng mỗi cặp kịch bản và phương án. Xem đính chính trong improvements/service/README.md và cách đối chiếu trong causal_grade.py."]);
}
{
  const peak=receipts.results.peak;
  const s=page("Ghép đơn với khoản thu tiết kiệm bao nhiêu công?",
    "Trong 600 tuần đông khách, chỉ gợi ý một cặp nếu mọi cách ghép hợp lệ đều phải dùng cặp đó",
    "Đối soát khoản thu, 840.000 đơn khi đông khách. Mỗi cặp sai cần thêm 20 phút sửa theo giả định.");
  const row=(id,label)=>[label,fmt(peak[id].rates["20"].minutes,2),fmt(peak[id].wrong)];
  table(s,[["Cách ghép","Phút / 1.000 đơn","Cặp sai"],
    row("ref","Chỉ dùng mã tham chiếu"),
    row("near","Gần nhất theo thời gian"),
    row("single","Duy nhất ở cả hai phía"),
    row("forced","Bắt buộc trong mọi cách ghép")
  ],[375,200,124],{y:198,header:59,row:65,highlights:{4:"good","2.2":"bad"},size:16,headerSize:15});
  const ratio=k=>fmt(100*(1-peak.forced.rates["20"].minutes/peak[k].rates["20"].minutes),2)+"%";
  description(s,ratio("ref"),"là mức giảm công so với cách chỉ dùng mã tham chiếu.",810,184,416,sea);
  description(s,ratio("single"),"là phần tiết kiệm thêm nếu đã ghép các cặp duy nhất ở cả hai phía.",810,370,416,navy);
  text(s,"Điều kiện áp dụng",rect(60,563,1160,66),
    "Nếu có thể lẫn khoản thu ngoài nhóm, chỉ ghép theo mã và chuyển phần còn lại cho người kiểm.",style(17,navy,true));
  notes(s,55,[
    "Trong một nhóm ba đơn cùng giá, nếu hai khoản đầu chỉ có thể thuộc hai đơn đầu thì khoản cuối phải thuộc đơn thứ ba. Hai cặp đầu vẫn có thể đổi chỗ. Đây là cách tìm thêm một cặp khi từng khoản xét riêng còn mơ hồ.",
    "Thử nghiệm chính có 1.800 tuần, chia đều ba chế độ. Bảng chỉ trình bày chế độ đông khách. Mức giảm so với cách chỉ dùng mã là so sánh chính. Cận dưới một phía 99,5% đạt 50,28% trong chế độ này.",
    "Lợi ích thêm so với cách ghép duy nhất chỉ mang tính mô tả. Không ghi nhận lỗi trong mẫu vẫn chưa chứng minh xác suất sai bằng không. Cần xác minh mỗi đơn thanh toán đủ và không còn khoản ngoài sổ."
  ],["improvements/receipts/PROTOCOL.md, phần Đối chứng, ứng viên và phép bác bỏ. Bảng trích bốn trong năm cách, bỏ cách ghép theo chi phí ước lượng.",
    "improvements/receipts/evidence/summary.json, results.peak, rates.20 và wrong. Mỗi tỷ lệ bằng một trừ số phút của forced chia cho số phút của phương án so sánh, trước khi làm tròn.",
    "improvements/receipts/evidence/weeks.csv, mode bằng peak. improvements/receipts/unpaid.json nêu trường hợp không phân biệt được khoản ngoài sổ."]);
}
{
  const eq=roster.groups.equal,base=eq.guard110.means,newer=eq.proposed.means;
  const delta=eq.guard110.proposed_minus_method;
  const s=page("Điểm xử lý tăng, hồ sơ cần sửa tồn lại nhiều hơn",
    "Mỗi ngày có 750 hồ sơ. Quy tắc mới cân nhắc cả hạn xử lý và thời gian đã chờ khi chọn việc tiếp theo",
    "P09, 80 bộ dữ liệu độc lập. Mỗi bộ có ba tình huống với trọng số bằng nhau. Các số đếm là bình quân mỗi ngày.");
  const row=(label,key)=>[label,fmt(base[key],2),fmt(newer[key],2)];
  table(s,[
    ["Bình quân ngày","Đối chứng","Đề xuất"],
    row("Điểm sau phí","score"),row("Hồ sơ đúng hạn","on_time"),
    row("Hồ sơ chờ trên 120 phút","tail"),row("Hồ sơ cần sửa còn tồn","repeat_pending")
  ],[361,167,153],{y:202,header:60,row:68,highlights:{"1.2":"good","4.2":"bad"}});
  description(s,"+"+fmt(delta.mean,2)+" điểm",
    "mỗi ngày so với đối chứng mạnh nhất (guard110). Khoảng tin cậy đồng thời 95% cho mức tăng là 1,47 đến 3,85 điểm.",792,188,435,sea,36);
  text(s,"Điều kiện",rect(792,448,423,130),
    "Quy tắc mới vượt cả 11 đối chứng về điểm nhưng chưa cải thiện đồng thời mọi chỉ số phục vụ.",style(17.5,amber,true));
  notes(s,45,[
    "Hai phương án cùng dùng quy tắc điều động nhân viên. Đối chứng guard110 ưu tiên bảo vệ hồ sơ khi thời gian chờ chạm 110 phút. Đề xuất điều chỉnh thứ tự từ sớm theo cả hạn và thời gian đã chờ.",
    "Mỗi bộ đầu vào tạo ba tình huống. Lấy trung bình ba chênh lệch trong một bộ trước khi tính khoảng tin cậy và điều chỉnh Bonferroni cho 11 đối chứng. Đề xuất hơn guard110 trong 64 bộ, thua 16 bộ.",
    "Hồ sơ phải sửa chỉ lộ khi nhân viên xong lượt đầu. Tiêu chí về chất lượng yêu cầu không làm xấu đi chỉ số tồn sửa, nên mức tăng điểm chưa đủ để chọn lịch."
  ],["improvements/roster/PROTOCOL.md, phần Chấm và điều kiện kết luận. Điểm của P09 không quy đổi ra tiền.",
     "improvements/roster/confirmation.json, groups.equal, proposed và guard110. improvements/roster/confirmation.csv có 2.880 lịch."]);
}
{
  const eq=repair.groups.equal;
  const s=page("Ưu tiên sửa cuối ca làm giảm số hồ sơ đúng hạn",
    "Trong 60 bộ dữ liệu mới, nhân viên ưu tiên các lượt sửa có thể hoàn tất trong ba phút cuối ca",
    "P09, thử nghiệm riêng về hồ sơ cần sửa sát giờ đóng cửa. Mỗi bộ có ba tình huống. Phí giả định là 0,50 điểm cho mỗi hồ sơ sửa còn tồn.");
  const row=(id,label)=>[label,...["repeat_pending","on_time","score"].map(key=>fmt(eq[id].means[key],3))];
  table(s,[["Bình quân ngày","Tồn cần sửa","Hồ sơ đúng hạn","Điểm sau phí"],
    row("proposed","Đề xuất ban đầu"),row("repair120","Ưu tiên vừa"),row("repair240","Ưu tiên cao")
  ],[370,244,299,247],{y:191,header:60,row:69,highlights:{"3.1":"good","3.2":"bad","3.3":"bad"}});
  text(s,"Quyết định",rect(60,505,1150,112),
    "Giữ đề xuất ban đầu làm mốc so sánh. Có thể thử rút ngắn thời gian chuẩn bị sửa, hiện là 12 phút, rồi đo xem tỷ lệ sai có tăng hay không.",style(19,navy,true));
  notes(s,45,[
    "Đây là mẫu khác với 80 bộ ở vòng chính. Chỉ so trong cùng một bảng. Mức ưu tiên vừa và cao tương ứng với hai mức giảm 120 và 240 phút quy đổi trong thứ tự xét hồ sơ, không tăng giờ làm.",
    "Chỉ ưu tiên lượt sửa có thể xong ở phút 598, 599 hoặc 600 nếu bắt đầu ngay. Hai phương án lần lượt làm giảm 0,317 và 0,567 hồ sơ đúng hạn mỗi ngày.",
    "Khoảng đồng thời 95% của hiệu điểm ở mức vừa chứa 0. Ở mức cao, cả hai cận đều âm. Phương án giảm thời gian chuẩn bị vẫn là giả thuyết cần thử."
  ],["improvements/roster/REPAIR.md, tiêu chí thay thế và trường hợp đủ thời gian sửa.",
    "improvements/roster/repair_confirmation.json, groups.equal, proposed, repair120 và repair240. Các hiệu tính trước khi làm tròn từ repair_confirmation.csv."]);
}
{
  const s=page("Lịch tiếp quỹ ATM chưa đạt mục tiêu phục vụ",
    "Mỗi kỳ kéo dài 14 ngày. Mục tiêu là đáp ứng ít nhất 98% nhu cầu toàn mạng trong tối thiểu 29 trên 32 kỳ",
    "P13, mẫu kiểm tra ban đầu với 180 ATM và tối đa 604 lượt ghé mỗi kỳ. Ba kịch bản dùng cùng 32 kỳ.");
  const regimes=["base","reversal","shift"];
  const count=k=>regimes.map(r=>atm.summary[r][k].passed);
  subhead(s,"SỐ KỲ ĐẠT TRONG 32 KỲ THEO TỪNG KỊCH BẢN",60,184,725);
  columns(s,["Bình thường","Tăng từ ngày 7","Giảm kéo dài"],[
    {name:"Đối chứng p360",values:count("p360-w50-c1-s1"),fill:"#88A5BC"},
    {name:"Lịch mới",values:count("rebalanced"),fill:sea}
  ],36,6,true,225,360);
  chartSource.push("Retail Decision Lab, improvements/atm/holdout.json, summary, base, reversal và shift. Số kỳ đạt trong 32 kỳ là trường passed của p360-w50-c1-s1 và rebalanced.");
  description(s,fmt(atm.summary.reversal.rebalanced.passed)+"/32 kỳ",
    "đạt khi nhu cầu tăng từ ngày 7. Lịch mới còn thiếu 14 kỳ để đạt mục tiêu.",820,187,392,amber);
  text(s,"Giới hạn",rect(820,415,398,162),
    "Trong cả 15 kỳ đạt, vẫn có máy đáp ứng dưới 90% nhu cầu. Cần kiểm tra riêng nhóm máy phục vụ kém nhất.",style(18,navy,true));
  notes(s,45,[
    "Hai lịch chỉ dùng dữ liệu đã quan sát trước khi chốt từng đoạn. Khi máy cạn tiền, số bó đã giao chỉ là cận dưới của nhu cầu. Lịch mới ước tính phần thiếu trước khi chia lượt tiếp quỹ.",
    "Ở kịch bản tăng từ ngày 7, lịch mới giúp thêm hai kỳ vượt ngưỡng. Kiểm định nhị thức hai phía trên các cặp đổi trạng thái cho p bằng 0,50. Chưa đủ bằng chứng rằng xác suất đạt đã tăng.",
    "Điều kiện của cả mạng không đảm bảo mức phục vụ ở từng máy. Vòng sau đặt thêm giới hạn riêng cho nhóm máy yếu."
  ],["improvements/atm/PROTOCOL.md, phần Cổng và chi phí.",
     "improvements/atm/holdout.json, summary.reversal.rebalanced, các trường passed, passed_with_weak và discordance_p. Không cộng số kỳ giữa các kịch bản."]);
}
{
  const s=page("Chi phí tiếp quỹ giảm, một số ATM đáp ứng kém hơn",
    "Sau khi cập nhật tồn quỹ ngày 11, thử hạ trọng số cho kịch bản cầu tăng từ 10% xuống 7,5% trên 32 kỳ mới",
    "P13. ¹ Chênh lệch tỷ lệ đáp ứng ở 10% máy yếu nhất, tính bằng điểm phần trăm. Tiết kiệm tính bằng nghìn đồng mô phỏng mỗi kỳ.");
  const eq=reserve.summary;
  const row=(key,label)=>{
    const lo=eq.stock_75[key],hi=eq.stock_100[key];
    return [label,fmt(hi.passed)+"/32",fmt(lo.passed)+"/32",fmt(lo.saved_k,2),
      fmt(100*lo.delta_decile,3).replace("-","−")];
  };
  table(s,[["Nhu cầu","Đạt ở 10%","Đạt ở 7,5%","Tiết kiệm","Chênh lệch nhóm yếu¹"],
    row("shift","Tiếp tục thấp"),row("late","Tăng từ ngày 10"),row("ramp","Tăng theo nấc"),row("unseen","Tăng sau lần quan sát cuối")
  ],[342,160,170,190,298],{y:194,header:58,row:58,highlights:{"2.2":"bad","3.4":"bad"}});
  text(s,"Kết luận",rect(60,520,1164,104),
    "Giữ 10% làm mốc nghiên cứu. Mức 7,5% làm mất hai kỳ đạt khi cầu tăng từ ngày 10 và khiến tỷ lệ đáp ứng của nhóm yếu giảm quá 1 điểm phần trăm khi cầu tăng theo nấc.",style(17.5,navy,true));
  notes(s,60,[
    "Trọng số 10% dùng để cân đối chi phí dự báo cho hai hướng cầu. Nó không biểu thị xác suất cú sốc hay tỷ lệ chuyến phải để dành. Cả hai lịch giữ nguyên ngày 10 rồi cập nhật tồn để chốt ba ngày cuối.",
    "Mỗi hướng có 32 kỳ. Cột tiết kiệm là chi phí ở mức 10% trừ chi phí ở mức 7,5%. Cột cuối lấy tỷ lệ đáp ứng ở 7,5% trừ mức 10%. Hai ngưỡng cho phép mất tối đa một kỳ đạt và một điểm phần trăm ở nhóm yếu.",
    "Ngay cả lịch 10% cũng có hạn chế. Khi nhu cầu tăng sau lần quan sát cuối, trong 31 kỳ đạt có 23 kỳ còn máy giao dưới 90% nhu cầu. Chưa có cơ sở đề xuất vận hành thực tế."
  ],["improvements/atm/RESERVE_PROTOCOL.md, bốn tiêu chí đặt trước. Mỗi lịch đã cộng 100 nghìn đồng phí giả định cho lần sửa bổ sung.",
    "improvements/atm/reserve_stock.json, summary.stock_100 và summary.stock_75. Xem thêm improvements/atm/OBSERVATION.md, mục 3."]);
}
{
  const s=page("Khi nào nên bác bỏ thuật toán có điểm cao?",
    "Trước khi đổi quy tắc, cần xác định điều kiện nào đủ để dừng thử nghiệm",
    "Thiết kế và kết quả của bốn thử nghiệm. Các đề xuất chỉ áp dụng cho lần kiểm tra mô phỏng tiếp theo.",closing);
  const line=(y,label,words)=>{
    text(s,"Câu hỏi",rect(60,y,454,118),label,style(20,mint,true));
    text(s,"Tiêu chí",rect(554,y,656,125),words,style(18,white));
  };
  line(210,"Ai phải chờ lâu hơn?","Kiểm từng hẹn và hồ sơ đổi trạng thái. Với ATM, đo thêm mức đáp ứng của nhóm máy yếu nhất.");
  line(346,"Lợi ích phụ thuộc vào đâu?","Đối chiếu với quy tắc mạnh nhất hiện có. Thay phí sửa hoặc thời điểm quan sát để xem lựa chọn có đổi không.");
  line(490,"Khi nào cần giữ cách cũ?","Nếu chưa xác minh được nguồn khoản thu, chỉ ghép theo mã. Mỗi lần sửa thuật toán cần một mẫu mới để kiểm tra.");
  notes(s,45,[
    "Hãy thử bảo vệ hai quyết định. Nếu khách có thể vắng mặt, lịch nào còn bảo vệ được từng người? Nếu một đơn chưa trả lại trùng số tiền với một khoản ngoài sổ, liệu dữ liệu hiện tại có đủ để ghép?",
    "Chưa có bằng chứng cho tình huống khách vắng. Với khoản ngoài sổ, hai tình huống khác nhau có thể cho cùng dữ liệu quan sát. Khi đó, nên chuyển cho người kiểm.",
    "Trong lần thử tiếp theo, hãy chốt trước điều kiện dừng và lưu cả những trường hợp bị ảnh hưởng xấu. Kết quả ở đây chỉ mô tả các mô hình giả lập."
  ],["improvements/service/ARRIVAL_PLAN.md và improvements/receipts/PROTOCOL.md, giới hạn quan sát.",
    "improvements/roster/REPAIR.md và improvements/atm/RESERVE_PROTOCOL.md, tiêu chí chấp nhận các thay đổi."]);
}
assert.equal(noteList.reduce((seconds,r)=>seconds+r.seconds,0),420);
assert.equal(pres.slides.items.length,9);
await fs.writeFile(path.join(staging,"notes.json"),JSON.stringify(noteList,null,2));
const raw=path.join(staging,"authored.pptx");
await (await PresentationFile.exportPptx(pres)).save(raw);
console.log(staging);
const config=path.join(staging,"notes-for-charts.json");
await fs.writeFile(config,JSON.stringify({source:chartSource,font:F}));
execFileSync(RUNTIME_PYTHON,["-B","improvements/brief/slides/workbook_notes.py",raw,candidatePath,config]);
const tables=[3,4,5,6,8];
await finalizePresentation({
  workspaceDir,candidatePath,finalPath,pythonExecutable:RUNTIME_PYTHON,
  maxTotalSlideCount:10,requiredNativeTableOwnerSlides:tables,requiredNativeChartOwnerSlides:[2,7],
  integrityValidatorPath:path.join(tools,"inspect_presentation_package_integrity.py"),
  layoutValidatorPath:path.join(tools,"inspect_presentation_layout_geometry.py"),
  layoutArgs:["--expected-slide-size-emu","12192000,6858000","--validate-bullet-geometry",
    ...tables.flatMap(i=>["--require-native-table-slide",String(i)])],
  fontPolicy,verifyArtifactToolImport:true,
  receiptPath:path.join(staging,"validation.json")
});
const saved=await PresentationFile.importPptx(await FileBlob.load(finalPath));
assert.equal(saved.slides.items.length,9);
console.log("PowerPoint",finalPath);
