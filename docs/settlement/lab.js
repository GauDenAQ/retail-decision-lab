"use strict";
const by = id => document.getElementById(id);
const fmt = (v,d=0) => v.toLocaleString("vi-VN",{minimumFractionDigits:d,maximumFractionDigits:d});
const scenarios = [
  {orders:[9,11,14], pays:[12,12,22], at:75, why:"Hai khoản lúc 10:12 phải chia cho A và B. Chỉ còn khoản 3 cho C, dù cả ba đơn đều nằm trong cửa sổ 15 phút của khoản này."},
  {orders:[5,10,21], pays:[12,28], at:90, why:"Khoản 2 quá muộn với A và B nên thuộc C. Khoản 1 có thể thuộc A hoặc B. Chưa thể kết luận đơn nào còn nợ."},
  {orders:[0,9], pays:[10,11], at:75, why:"B xuất hiện ở phút 54 và khoản 2 ở phút 56. Khi chốt, cả hai đơn đều có thể nhận từng khoản. Gợi ý A lúc đầu có thể sai."}
];
let example=0, cursor=0, early=true;
function enumerate(orders,pays){
  const plans=[];
  function next(used) {
    if (used.length===pays.length){ plans.push(used); return; }
    orders.forEach((time,j)=>{
      const lag=pays[used.length]-time;
      if (!used.includes(j) && lag>=0 && lag<=15) next([...used,j]);
    });
  }
  next([]);
  return plans;
}
function paint(){
  const s=scenarios[example], wait=example===2 && early;
  const os=wait?[0]:s.orders, ps=wait?[10]:s.pays, scope=by("scope").checked;
  const plans=enumerate(os,ps), active=scope && !wait;
  const show=plans[cursor%plans.length];
  const fixed=ps.map((_,i)=>active && plans.every(p=>p[i]===show[i]));
  const y=(i,n)=>100*(i+.5)/n;
  const time=v=>"10:"+String(v).padStart(2,"0");
  let svg='<svg aria-hidden="true" viewBox="0 0 100 100" preserveAspectRatio="none">';
  if(active) show.forEach((j,i)=>{
    svg+='<line x1="32" y1="'+y(j,os.length)+'" x2="68" y2="'+y(i,ps.length)+'" vector-effect="non-scaling-stroke" '+(fixed[i]?'stroke="#006c55" stroke-width="3"':'stroke="#8b6948" stroke-dasharray="6 5" stroke-width="2"')+'/>';
  });
  svg+='</svg>';
  [os,ps].forEach((seq,side)=>seq.forEach((t,i)=>{
    const solid=fixed[side?i:show.indexOf(i)];
    svg+='<span class="node'+(solid?' yes':'')+'" style="top:'+y(i,seq.length)+'%;'+(side?'right':'left')+':0"><b>'+(side?String(i+1):"ABC"[i])+'</b>'+time(t)+'</span>';
  }));
  by("graph").innerHTML=svg;
  by("state").textContent=(wait?"10:15  ·  ĐANG NHẬN DỮ LIỆU":(s.at===75?"11:15":"11:30")+"  ·  ĐÃ HẾT THỜI GIAN CHỜ");
  by("decision").textContent=!scope?"Chuyển người kiểm":wait?"Chưa được ghép":example===0?"Chỉ ghép C với khoản 3":example===1?"Chỉ ghép C với khoản 2":"Để trống cả hai cặp";
  by("why").textContent=!scope?"Một khoản ngoài nhóm có thể trùng cả giá và giờ. Với dữ kiện này, phần mềm không được suy ra đơn đã trả.":wait?"Hiện chỉ thấy đơn A và khoản 1. Kênh có thể chậm 45 phút. Chụp kết quả ngay lúc này có thể bỏ sót đơn cạnh tranh.":s.why;
  by("cycle").hidden=!active;
  by("cycle").textContent="Đổi cách ghép · "+(cursor%plans.length+1)+"/"+plans.length;
  by("time").hidden=example!==2;
  by("time").textContent=wait?"Chờ đến 11:15":"Trở về 10:15";
  by("meta").textContent=active?"Nét đứt minh họa một khả năng. Đổi cách ghép để thấy cặp nào giữ nguyên.":"Không xuất gợi ý ở thời điểm này.";
}
document.querySelectorAll("[data-case]").forEach(b=>b.onclick=()=>{
  document.querySelectorAll("[data-case]").forEach(x=>x.setAttribute("aria-pressed",String(x===b)));
  example=Number(b.dataset.case); cursor=0; early=true; paint();
});
by("cycle").onclick=()=>{cursor++;paint()};
by("time").onclick=()=>{early=!early;cursor=0;paint()};
by("scope").onchange=paint;
const names={ref:"Chỉ dùng tham chiếu",near:"Gần nhất hai phía",cost:"Chi phí ước lượng",single:"Duy nhất ở hai phía",forced:"Bắt buộc trong mọi cách ghép"};
function report(){
  const mode=by("mode").value, fee=by("fee").value, base=by("base").value;
  const stats=STUDY.results[mode], row=m=>stats[m].rates[fee];
  const f=row("forced"), delta=100*(1-f.minutes/row(base).minutes);
  by("headline").textContent="Ghép bắt buộc giảm "+fmt(delta,2)+"% phút công so với cách "+names[base].toLowerCase()+".";
  by("rows").innerHTML=Object.keys(names).map(k=>{
    const d=stats[k], v=row(k).minutes;
    const bad=d.wrong?' class="alert"':'';
    return '<tr'+(k==="forced"?' class="focus"':'')+'><th scope="row">'+names[k]+'</th><td><i style="width:'+Math.round(v/900*55)+'%"></i>'+fmt(v,2)+'</td><td'+bad+'>'+fmt(d.wrong)+'</td><td'+bad+'>'+d.unsafe+'/600</td></tr>';
  }).join("");
  by("evidence").textContent=(base==="ref" && fee==="20"?
    "So sánh chính đã định trước. Cận dưới một phía 99,5% của mức giảm là "+fmt(f.lower*100,2)+"%. ":
    "Đây là so sánh bổ sung. Đối chứng chính chỉ dùng tham chiếu, với 20 phút sửa một cặp. ")+
    "Cách ghép bắt buộc gợi ý "+fmt(stats.forced.suggested)+" đơn. Thời gian lâu nhất từ phát sinh đến xử lý xong là "+fmt(f.worst,2)+" phút. Không có việc trễ hơn 24 giờ.";
}
["mode","fee","base"].forEach(id=>by(id).onchange=report);
paint();report();
