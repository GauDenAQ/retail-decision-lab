"use strict";

const source = "https://github.com/GauDenAQ/retail-decision-lab/";
const menu = {
  P02: ["Cùng tỷ lệ trả phí, vì sao gói lại lỗ?", "Ai vắng mặt khi 70% cân nhắc?", "menu_stress", "scores.csv", "menu_review",
        {regular70_k:"Thiếu đều mọi nhóm", thin70_k:"Giữ tỷ lệ trả phí chung", strict70_k:"Giữ tỷ lệ trả phí từng nhóm"}],
  P03: ["Lịch tốt hơn có còn sinh lãi?", "Điều kiện tái tục", "funding_stress", "development.csv", "funding_review",
        {base:"Cơ sở", lag:"Chậm 7 ngày", late:"Cần vốn từ ngày 31", stress:"Biên thu hẹp và trễ", reversal:"Đảo biên"}],
  P13: ["Lịch nào đạt mục tiêu 98%?", "Nhu cầu rút tiền", "service_level", "evaluation.csv", "service_review",
        {shift:"Cầu còn 40%", base:"Cầu gốc", reversal:"Đảo pha"}]
};
const entries = Object.entries;
const fmt = x => x.toLocaleString("vi-VN", {maximumFractionDigits:2});
const signed = x => (x > 0 ? "+" : "") + fmt(x);
const interval = e => "Khoảng t 95% từ " + fmt(e.ci95_k[0]) + " đến " + fmt(e.ci95_k[1]) + ".";
const includesZero = e => e.ci95_k[0] <= 0 && e.ci95_k[1] >= 0;
const el = k => document.getElementById(k);

function marker(x, dashed=false) {
  return '<line x1="'+x+'" x2="'+x+'" y1="0" y2="24" vector-effect="non-scaling-stroke" stroke="'+
    (dashed?'#a55b18" stroke-dasharray="4 2" stroke-width="2':'#88a39e')+'"/>';
}

function figure(title, lines, legend) {
  return '<figure><figcaption>'+title+'</figcaption>'+lines+
    '<p class="legend">'+legend+'</p><div class="fine">'+RESEARCH.notice+'</div></figure>';
}

// Keep series labels in HTML so the text stays readable on a narrow screen.
function bars(title, rows, unit, selected, domain, cutoff) {
  const values = domain || rows.map(r => r[1]);
  const lo = Math.min(0, ...values), hi = Math.max(0, ...values);
  const pos = v => (v-lo) * 240 / (hi-lo || 1);
  const zero = pos(0);
  const lines = rows.map(([name,val,key]) => {
    const x = pos(val);
    return '<div class="bar'+(selected===key ? " selected" : "")+'"><span>'+name+'</span>'+
      '<svg viewBox="0 0 240 24" preserveAspectRatio="none" aria-hidden="true"><rect x="'+Math.min(zero,x)+
      '" y="3" width="'+Math.abs(x-zero)+'" height="18" rx="2" fill="'+(val<0?"#ac432d":"#007158")+
      '"/>'+marker(zero)+(cutoff?marker(pos(cutoff),true):"")+'</svg><span>'+fmt(val)+'</span></div>';
  }).join("");
  const legend = cutoff ? "Nét đứt" + " ở "+cutoff+" kỳ, mức tối thiểu để qua phép kiểm." :
    "Vạch dọc là mốc 0. "+(domain ? "Cùng thang đo cho mọi tình huống." : "Lãi bình quân ba tình huống.");
  return figure(title+" · "+unit, lines, legend);
}

function intervals(title, rows, selected) {
  const values = rows.flatMap(r=>r[1].ci95_k);
  const lo = Math.min(0,...values), hi = Math.max(0,...values);
  const x = v => 4+232*(v-lo)/(hi-lo || 1);
  const lines = rows.map(([name,e,key])=>{
    const a=x(e.ci95_k[0]), b=x(e.ci95_k[1]), mid=x(e.mean_k);
    const color = e.mean_k<0?"#ac432d":"#007158";
    return '<div class="bar'+(key===selected?" selected":"")+'"><span>'+name+'</span>'+
      '<svg viewBox="0 0 240 24" preserveAspectRatio="none" aria-hidden="true">'+marker(x(0))+
      '<path d="M'+a+' 5v14M'+a+' 12H'+b+'M'+b+' 5v14" stroke="'+color+'" stroke-width="1.8" vector-effect="non-scaling-stroke"/>'+
      '<rect x="'+(mid-3.5)+'" y="7" width="7" height="10" fill="'+color+'"/></svg><span>'+signed(e.mean_k)+
      '</span><span class="sr">'+interval(e)+'</span></div>';
  }).join("");
  return figure(title, lines, "Điểm đậm là hiệu bình quân. Đoạn ngang biểu diễn khoảng t 95%. Vạch dọc là mốc 0.");
}

function table(headers, rows, selected) {
  return '<table><thead><tr>'+headers.map(h=>'<th scope="col">'+h+'</th>').join("")+
    '</tr></thead><tbody>'+rows.map(([id,first,...cells])=>'<tr'+(id===selected?' class="current"':'')+
      '><th scope="row">'+first+'</th>'+cells.map(v=>'<td>'+v+'</td>').join("")+'</tr>').join("")+'</tbody></table>';
}

function view(id, key) {
  const s = RESEARCH.studies[id], e = s.primary, choices = menu[id][5];
  let plot, metric, value, reading, note, details, sub=s.unit;
  if (id==="P02") {
    const a=s.posthoc_4620, money=a[key];
    plot=bars("Lãi của quyền chờ · Hậu kiểm hạt 4620",[
      ["Thiếu đều",a.regular70_k,"regular70_k"],["Tỷ lệ chung",a.thin70_k,"thin70_k"],
      ["Từng nhóm",a.strict70_k,"strict70_k"]],s.unit,key);
    metric="Lãi tăng thêm so với dịch vụ cũ"; value=signed(money);
    reading=money<0?"Lỗ dù tỷ lệ trả phí "+(key==="strict70_k"?"từng nhóm":"chung")+" giữ nguyên. Nhóm vắng mặt có nhiều hồ sơ đóng góp lớn.":
      "Đang có lãi. Hãy thử giữ tỷ lệ trả phí từng nhóm nhưng thay thành phần hồ sơ ngoài mẫu.";
    note="Cả ba trường hợp đều có 70% cân nhắc, cùng hỏi 144 lượt và chờ một tháng. Hỏi thêm người đã cân nhắc vẫn có thể bỏ sót phần lãi của nhóm vắng mặt.";
    const r=s.grid_worst_regret_k;
    details='<h3>Thử giảm mức bỏ lỡ trên năm độ phủ</h3>'+
      '<p>Biết trước thị trường sẽ cho mức lãi tốt nhất. Phần chênh giữa mức đó và lãi của mỗi quy tắc là mức bỏ lỡ. Giá trị càng thấp càng tốt.</p>'+
      table(["Quy tắc","Bỏ lỡ bình quân","Giảm khi cân bằng"],
        [["option","Quyền chờ",fmt(r.option),signed(e.mean_k)],["mid","Điểm giữa",fmt(r.mid),signed(s.mid.mean_k)],
         ["pure","Một bảng cố định",fmt(r.pure),signed(s.pure.mean_k)],["robust","Cân bằng hai biên",fmt(r.robust),"Mốc"]],"robust")+
      '<p class="fine">Đơn vị '+s.unit+'. Với từng hạt và từng quy tắc, lấy trung bình qua ba tình huống ở mỗi độ phủ ('+
      s.grid_q.map(q=>fmt(q*100)+"%").join(", ")+'), rồi lấy giá trị lớn nhất. Bảng gộp '+e.n+' hạt chấm sau '+s.training_n+
      ' hạt học. Ví dụ 70% ở trên là hậu kiểm riêng.</p>';
  } else if(id==="P03") {
    const a=s.fixed_20bp[key], r=a.scores_k;
    const domain=Object.values(s.fixed_20bp).flatMap(t=>[t.scores_k.dated,t.scores_k.bucket]);
    plot=bars("Lãi tăng thêm so với giữ nguyên · Thưởng 20 điểm cơ bản",[
      ["Theo ngày",r.dated,"dated"],["Gộp kỳ",r.bucket,"bucket"],["Giữ nguyên",r.keep,"keep"]],s.unit,"dated",domain);
    metric="Theo ngày trừ gộp kỳ"; value=signed(a.effect.mean_k);
    reading=(r.dated<0 && r.bucket<0 ? "Cả hai lịch đều lỗ bình quân. Giữ nguyên cho kết quả cao hơn. " :
      a.effect.mean_k<0 ? "Lịch theo ngày kém lịch gộp về trung bình. " :
      "Lịch theo ngày thắng "+a.effect.positive+"/"+a.effect.n+" hạt. ")+interval(a.effect);
    note="Hạt "+a.worst_seed+" có hiệu thấp nhất, "+signed(a.min_effect_k)+" nghìn đồng. "+
      (a.negative_dated ? "Lịch theo ngày thua giữ nguyên ở "+a.negative_dated+"/"+a.effect.n+" hạt." :
       "Ngay cả khi cả hai lịch có lãi bình quân, lịch theo ngày vẫn có thể thua lịch gộp.");
    details='<h3>Đối chiếu cùng '+e.n+' danh mục</h3>'+
      '<p>Lịch gộp xét tổng số vốn nhân thời gian. Lịch theo ngày chỉ tính vốn có mặt đúng lúc cần. Cả hai được chốt trước khi chấm.</p>'+
      table(["Điều kiện","Theo ngày","Gộp kỳ","Hiệu"],entries(choices).map(([k,label])=>{
        const t=s.fixed_20bp[k]; return [k,label,fmt(t.scores_k.dated),fmt(t.scores_k.bucket),signed(t.effect.mean_k)];
      }),key)+'<p class="fine">Đơn vị '+s.unit+' cho mỗi danh mục. Lãi tăng thêm so với giữ nguyên được lấy bình quân. Cột cuối tính hiệu trước khi làm tròn. Hai dòng cuối còn tăng tương quan giữa các quyết định tái tục.</p>';
  } else {
    const a=s.scenes[key], m=a.methods, t=a.premium_minus_simple, w=s.worst_shift_premium;
    plot=bars("Số kỳ phục vụ ít nhất 98% số bó",["simple","candidate","premium","shield","reserve"].map(k=>[k,m[k].met,k]),
      "trên "+e.n+" kỳ",a.cheapest_at_98,[0,e.n],e.n-s.max_misses);
    metric="Lịch rẻ nhất đủ bằng chứng"; value=a.cheapest_at_98 || "Chưa chọn";
    sub=a.cheapest_at_98 ? "Chi thêm "+fmt(t.mean_k)+" "+s.unit+" so với simple. Trong bảy lịch qua phép kiểm, premium có chi phí bình quân thấp nhất. Xếp hạng này chỉ mô tả mẫu." : "Trong chín lịch, lịch tốt nhất chỉ đạt "+Math.max(...Object.values(m).map(v=>v.met))+"/"+e.n+" kỳ.";
    reading=a.cheapest_at_98 ? "Có "+a.eligible_count+" lịch đạt điều kiện. "+interval(t):
      "Với bốn ngày đầu đã khóa như ở các lịch thích nghi, "+a.impossible.min_lost_fixed4+" kỳ vẫn không thể đạt dù biết trước nhu cầu còn lại.";
    note="Ở mức cầu 40%, hạt "+w.seed+" phục vụ "+fmt(w.served_bundles)+"/"+fmt(w.demand_bundles)+" bó nhưng vẫn có "+w.below90+" máy dưới 90%.";
    details='<h3>Kiểm đủ chín lịch trước khi so chi phí</h3><p>Để có bằng chứng xác suất đạt ít nhất 90%, phép kiểm một phía hiệu chỉnh cho 27 cặp lịch và tình huống cho phép hụt tối đa '+s.max_misses+' kỳ. Mỗi lịch được chấm trên cùng '+e.n+' kỳ.</p>'+
      table(["Lịch","Chi phí","Kỳ đạt","Kỳ có máy dưới 90%"],entries(m).map(([k,v])=>[k,k,fmt(v.operating_k),v.met,v.any_below90]),a.cheapest_at_98)+
      '<p class="fine">Chi phí vận hành bình quân, '+s.unit+', kể cả kỳ hụt và chưa cộng phạt cuối kỳ. Biểu đồ trích năm lịch. Quy tắc simple cộng hai bó. Lịch premium tăng giá thiếu trong bước lập lịch và được chọn trên '+s.training_n+' hạt phát triển.</p>';
  }
  return '<div class="grid">'+plot+'<aside'+(value.startsWith("-")?' class="loss"':'')+'><small>'+metric+'</small><b>'+value+'</b><div>'+sub+'</div><p>'+reading+
    '</p></aside></div><div class="note"><strong>'+s.stop+'</strong>'+note+'</div>'+details;
}

// A threshold in tenths of one percentage point (980 means 98%).
// Match the inclusive rational limits exactly. Current products fit in safe integers.
function serviceChoice(frontier, target) {
  if (!Number.isInteger(target) || target<0 || target>1000) throw new RangeError("Ngưỡng ngoài miền");
  for (const {method,through} of frontier) {
    const [a,b=1] = through.split("/").map(Number);
    if (!(a>=0 && a<=b && b>0 && Number.isSafeInteger(b) && Number.isSafeInteger(a) &&
          Number.isSafeInteger(1000*b))) throw new RangeError("Cận không hợp lệ");
    if (target*b<=1000*a) return method;
  }
  return null;
}

function serviceResult(scene, target) {
  const s=RESEARCH.studies.P13, a=s.scenes[scene];
  const m=serviceChoice(a.posthoc_frontier,target);
  return '<b>'+fmt(target/10)+'% · '+(m||"Chưa chọn")+'</b><p>'+
    (m ? 'Chi phí của lịch rẻ nhất qua phép lọc là '+fmt(a.methods[m].operating_k)+' '+s.unit+'.':
         'Không lịch nào qua phép lọc trong tình huống này.')+'</p>';
}

function feeResult(mode,bp) {
  const s=RESEARCH.studies.P03, p=s.posthoc_base[mode], e=p.effect_by_bp[bp];
  const annotation=includesZero(e)?" Chưa phân biệt được dấu của hiệu.":"";
  return '<div class="grid">'+intervals("Theo ngày trừ gộp kỳ · "+s.unit,
    entries(p.effect_by_bp).map(([k,data])=>[k+" điểm",data,k]),String(bp))+
    '<div class="answer'+(e.mean_k<0?' loss':'')+'" role="status"><small>Hiệu bình quân khi phí là '+bp+' điểm</small><b>'+signed(e.mean_k)+'</b><p>'+
    interval(e)+annotation+'</p><p>Lịch theo ngày thắng '+e.positive+', hòa '+e.zero+' và thua '+e.negative+' danh mục.</p></div></div>'+
    '<p class="fine">'+(mode==="full"?
      'Khi được chọn cả ba mức thưởng, mức phí làm hiệu bình quân đổi dấu xấp xỉ '+fmt(p.break_even_bp)+' điểm phí. Đây là điểm hòa vốn của mẫu.':
      'Khi chỉ được cộng 20 điểm thưởng, hiệu bình quân còn dương ở cả năm mức phí đã thử.')+
    ' Giữ nguyên các lịch và chỉ tính phần phí chưa nằm trong chi phí vốn.</p>';
}

function extraPanel(id,key) {
  const s=RESEARCH.studies[id];
  if(id==="P02"){
    return '<div class="tag">So sánh quy tắc</div><h3>Đổi đối chứng, lợi thế còn bao nhiêu?</h3>'+
      '<div class="grid">'+intervals("Giảm mức bỏ lỡ khi cân bằng · "+s.unit,
        [["Quyền chờ",s.primary,"option"],["Điểm giữa",s.mid,"mid"],["Cố định",s.pure,"pure"]],"option")+
      '<div class="answer"><small>So với quyền chờ</small><b>'+signed(s.primary.mean_k)+'</b><p>'+interval(s.primary)+
      ' Cân bằng thắng '+s.primary.positive+'/'+s.primary.n+' hạt.</p><p>So với một bảng cố định, hiệu chỉ '+signed(s.pure.mean_k)+
      '. '+interval(s.pure)+'</p></div></div><p class="fine">Quy tắc cân bằng chọn ngẫu nhiên giữa hai kế hoạch một lần cho cả thị trường. Khi chỉ 25% cân nhắc gói, cách này vẫn lỗ bình quân '+fmt(-s.robust_profit_at_25_k)+' nghìn đồng.</p>';
  }
  if(id==="P03"){
    return '<div class="tag">Hậu kiểm riêng · Chỉ ở cơ sở</div><h3>Phí bù phần vốn thiếu có làm đổi kết luận?</h3>'+
      '<p>Giữ nguyên nhu cầu cơ sở, kể cả khi đang xem tình huống khác phía trên. Phí tính theo số vốn thiếu sau đệm và số ngày cần bù. Một điểm cơ bản bằng 0,01 điểm phần trăm.</p>'+
      '<div class="settings"><label>Thưởng được phép cho cả hai lịch<select id="bonus">'+
      '<option value="full">Chọn 10, 20 hoặc 30 điểm</option><option value="fixed">Chỉ 20 điểm</option></select></label>'+
      '<label>Phụ phí bù vốn mỗi năm<select id="fee">'+Object.keys(s.posthoc_base.full.effect_by_bp).map(bp=>
       '<option value="'+bp+'"'+(bp==="250"?' selected':'')+'>'+bp+' điểm cơ bản</option>').join("")+
      '</select></label></div><div id="more"></div>';
  }
  return '<div class="tag">Hậu kiểm · '+menu[id][5][key]+'</div><h3>Nếu thay tỷ lệ số bó cần phục vụ?</h3>'+
    '<p>Giữ nguyên lịch và điều kiện hụt tối đa '+s.max_misses+' kỳ. Thử đổi tỷ lệ yêu cầu để tìm lịch rẻ nhất còn qua phép lọc.</p>'+
    '<div class="grid controls"><div><label for="threshold">Mục tiêu theo bó, bước 0,1 điểm phần trăm</label>'+
    '<input type="range" id="threshold" min="850" max="1000" step="1" value="980">'+
    '<div class="limits"><span>85%</span><button id="reset" type="button">Về 98%</button><span>100%</span></div></div>'+
    '<div id="more" class="answer" role="status"></div></div>'+
    '<p class="fine">Bảng phía trên luôn dùng 98%. Quét nhiều ngưỡng sau khi xem kết quả chỉ để thăm dò. Mức tin cậy của phép kiểm ban đầu không áp dụng đồng thời cho toàn bộ thanh trượt.</p>';
}

function sources(id) {
  const [, ,folder,file,review] = menu[id];
  const path = 'research/'+folder+'/';
  const links=[
    ["Phương pháp","tree/"+path],["Dữ liệu gốc","blob/"+path+file],["Kiểm chéo","tree/quality/"+review]
  ];
  if (id==="P02") links.push(["Đính chính","blob/"+path+"ERRATA.md"]);
  if (id==="P03") links.push(["Kiểm phụ phí","tree/"+path+"verified"]);
  if (id==="P13") links.push(["Cách tính ngưỡng","blob/"+path+"METHODS.md"]);
  return links.map(([name,p])=>'<a href="'+source+p.replace("/","/main/")+'">'+name+' ↗</a>').join("");
}

function bindExtra(id) {
  if (id==="P02") return;
  if (id==="P03") {
    const refresh=()=>{el("more").innerHTML=feeResult(el("bonus").value,el("fee").value);};
    el("bonus").onchange=refresh;
    el("fee").onchange=refresh;
    refresh();
  } else {
    const slider=el("threshold");
    slider.oninput=()=>{
      const value=Number(slider.value);
      slider.setAttribute("aria-valuetext",fmt(value/10)+"%");
      el("more").innerHTML=serviceResult(el("scenario").value,value);
    };
    el("reset").onclick=()=>{slider.value="980"; slider.oninput();};
    slider.oninput();
  }
}

function openStudy(){
  const id=Object.hasOwn(menu,location.hash.slice(1))?location.hash.slice(1):"P03";
  const [title,label,,,,choices]=menu[id], s=RESEARCH.studies[id], sel=el("scenario");
  document.querySelectorAll("nav a").forEach(a=>{
    if(a.hash==="#"+id) a.setAttribute("aria-current","page"); else a.removeAttribute("aria-current");
  });
  el("phase").textContent=id+" · "+s.primary.n+" hạt "+(id==="P13"?"đánh giá riêng":"phát triển dùng lại");
  el("title").textContent=title;
  el("label").textContent=label;
  sel.innerHTML=entries(choices).map(([k,v])=>'<option value="'+k+'">'+v+'</option>').join("");
  el("extra").innerHTML=extraPanel(id,sel.value);
  el("sources").innerHTML=sources(id);
  bindExtra(id);
  sel.onchange=()=>{
    el("output").innerHTML=view(id,sel.value);
    if (id==="P13") {
      el("extra").querySelector(".tag").textContent="Hậu kiểm · "+choices[sel.value];
      el("threshold").oninput();
    }
    const answer=el("output").querySelector("aside");
    el("changed").textContent=title+" "+choices[sel.value]+". "+answer.innerText;
  };
  sel.onchange();
}
if(typeof document!=="undefined"){
  window.addEventListener("hashchange",openStudy);
  openStudy();
}
