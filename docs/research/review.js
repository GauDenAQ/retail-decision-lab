"use strict";
const el=id=>document.getElementById(id);
const fmt=(x,digits=0)=>x.toLocaleString("vi-VN",{maximumFractionDigits:digits,minimumFractionDigits:digits});
const sign=(x,digits=0)=>(x>0?"+":"")+fmt(x,digits);
const pct=x=>fmt(100*x,2)+"%";
function bar(name,x){
 const width=50*Math.abs(x)/45000;
 if(!Number.isFinite(width)||width>50)throw Error("scale");
 const side=x<0?"right":"left";
 return '<div class="fig"><span>'+name+'</span><b class="'+(x<0?"bad":"good")+'">'+sign(x)+'</b><div class="track"><span class="'+(x<0?"neg":"pos")+'" style="'+side+':50%;width:'+width+'%"></span></div></div>';
}
function draw(){
 const mode=el("path").value,rule=el("rule").value;
 const panel=EVIDENCE.pilot[mode],k=panel[rule];
 el("chart").innerHTML=bar("Áp dụng ngay",panel.immediate.value)+bar("Cách đang chọn",k.value)+bar("Không hỗ trợ",0);
 el("count").textContent=k.expansions+" / 256";
 el("harm").textContent="Tỷ lệ chủ giảm số dư ở cả 5 nơi gộp lại là "+pct(k.hurt);
 el("first").textContent="Riêng nơi thử, tỷ lệ này là "+pct(k.trial_hurt);
 const tips={
  loss:"Tín hiệu ban đầu giống hệt hướng kéo dài. Kết quả từ đợt đầu không báo trước cú đảo dấu.",
  stable:"Thử trước làm giảm số người được hỗ trợ trong đợt đầu. Khi hiệu ứng kéo dài, phần giá trị bỏ lỡ hiện rõ.",
  short:"Khi hiệu ứng hết ở ngày 31, tín hiệu yếu đi. Đổi cách ra quyết định để xem số lần mở rộng thay đổi.",
  adverse:"Riêng đợt thử đã có 13.913/64.000 chủ giảm số dư, vượt giới hạn 6.400/320.000 chủ của cả 256 cụm. Dừng ở đây vẫn quá muộn.",
  rebound:"Thị trường thử có kết quả giống hướng luôn bất lợi. Quyết định dừng cũng bỏ qua cơ hội khi hiệu ứng phục hồi."
 };
 el("reading").textContent=tips[mode]+" Với cách đang chọn, có "+k.negatives+" cụm âm. So với áp dụng ngay, chênh lệch bình quân "+sign(k.value-panel.immediate.value)+" đồng/chủ.";
}
function row(a,b,c){return "<tr><td>"+a+"</td><td>"+b+"</td><td>"+c+"</td></tr>"}
function risk(){
 const key=el("shock").value, g=EVIDENCE.risk[key];
 el("riskBody").innerHTML=[["fixed","Chia đều"],["paired","Hai khoản"],["fill","Lấp đầy"]].map(([k,name])=>row(name,fmt(g[k].kpi,3),g[k].breaches_total)).join("");
 el("riskText").textContent="Lấp đầy so với chia đều đạt "+sign(g.fill.kpi-g.fixed.kpi,3)+" điểm, thắng "+g.fill.wins+"/512 lần. "+
  (key==="change"?"So với chuyển hai khoản, mức tăng chỉ 0,073 điểm, dưới ngưỡng 0,25 đã đặt trước. Tổn thất ở đuôi phân phối cao hơn chia đều.":key==="long_shock"?"Dù miễn phí chuyển vốn, quy tắc này vẫn thua chia đều.":"Đây là phép thử độ nhạy. Chỉ hướng 0,60 được chọn để so sánh chính.");
}
function cite(){
 const t=Number(el("clock").value);
 el("stamp").textContent=t;
 el("cite").textContent=t<190?"Chưa có bản được phép trích. Văn bản cũ đã hết hiệu lực, bản mới chưa công bố.":el("role").value==="A"?"Được trích bản M2 cho cuối tuần. “Cuối tuần. Trực lúc 11h”":"Chuyển người kiểm. Nhóm B không có quyền xem bản mới.";
}
el("retrieval").innerHTML=[["steady","Thường"],["updates","Đổi bản"],["surge","Dồn việc"]].map(([k,name])=>{
 const d=EVIDENCE.search[k];return row(name,pct(d.saving),pct(d.lower));
}).join("");
for(const [id,f] of Object.entries({path:draw,rule:draw,shock:risk,clock:cite,role:cite})){
 el(id).addEventListener("input",f);
}
draw();risk();cite();
const extra=EVIDENCE.challenge;
el("challenge").textContent="Ở vòng đầu, "+fmt(extra.instant)+"/137.356 trích dẫn của phương án xếp lại chỉ vừa đủ quyền hoặc có nguồn ở phút kết thúc lượt. So với phương án này trên 1.800 ca mới, kết luận thiếu căn cứ ngay khi chưa có tài liệu phù hợp làm mất "+fmt(extra.lost)+" trích dẫn cuối và chỉ bổ sung "+fmt(extra.gained)+". Giảm phút công chưa đủ để thay quy trình.";
el("windowResult").textContent="Khi buộc tài liệu phải đọc được từ đầu đến cuối lượt trên "+fmt(extra.shifts)+" ca khác, phương án xếp lại cần thêm "+fmt(extra.retries)+" lượt đọc, tốn "+fmt(extra.minutes)+" phút. Số trích dẫn đúng hạn của chính phương án này giảm ròng "+fmt(extra.late)+". So với chuyển hết cho người kiểm cũng áp dụng điều kiện này, mức giảm công còn "+pct(extra.min)+" đến "+pct(extra.max)+". Đây là số quan sát, không phải cận thống kê.";
