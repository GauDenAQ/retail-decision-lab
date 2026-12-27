(() => {
  "use strict";
  const $ = id => document.getElementById(id);
  const M = globalThis.AppointmentMath, data = globalThis.AppointmentSignals;
  const wide = new Intl.NumberFormat("vi-VN",{maximumFractionDigits:2});
  const units = new Intl.NumberFormat("vi-VN",{maximumFractionDigits:0});
  const precise = new Intl.NumberFormat("vi-VN",{maximumFractionDigits:4});
  const vn = v => wide.format(v).replace("-","−");
  const dn = v => units.format(v).replace("-","−");
  const near = v => (v!==0 && Math.abs(v)<.005) ? (v<0?"−":"")+"<0,005" : vn(v);
  const delta = v => v===0?"0":(v>0?"+":"−")+(Math.abs(v)<.005?"<0,005":vn(Math.abs(v)));
  const trend = v => v>0?"up":v<0?"down":"";
  const option = (el,value,label) => $(el).add(new Option(label,String(value)));
  const text = (id,value) => { $(id).textContent=value; };
  const pressed = (id,value) => $(id).setAttribute("aria-pressed",String(value));
  const labels = {I:"Độc lập",C:"Chung vùng"};
  const pickSeed = () => $("seed").value;
  const signal = () => $("signal").value;
  const delay = () => Number($("delay").value);
  const rule = () => $("rule").value;
  const html = (id,content) => { $(id).innerHTML=content; };
  let names, menu, forecast, view="I", isWide=false, resultScene=null, sample=null;
  let open=false, width=20000;

  function fail(){
    $("error").hidden=false;
    text("error","Không thể đối chiếu ca này. Hãy mở lại đúng bộ tệp tĩnh hoặc kiểm tra phiên bản dữ liệu.");
    $("screen").hidden=true;
    $("settings").hidden=true;
  }
  function on(id,event,fn){
    $(id).addEventListener(event,e=>{
      try {fn(e);} catch {fail();}
    });
  }
  function button(label,handler,tip){
    const el=document.createElement("button");
    el.type="button";
    el.textContent=label;
    el.setAttribute("aria-label",tip);
    el.addEventListener("click",()=>{try {handler();} catch {fail();}});
    return el;
  }
  function title(k,mark){
    return `<th scope="row">${names[k]}${mark?"<span>"+mark+"</span>":""}</th>`;
  }
  function table(id, headings, body) {
    html(id,"<thead><tr>"+headings.map(h=>`<th scope="col">${h}</th>`).join("")+
      "</tr></thead><tbody>"+body+"</tbody>");
  }
  const cell = n => `<td class="${trend(n)}">${delta(n)}</td>`;
  function close(){
    open=false; sample=null; resultScene=null;
    $("after").hidden=true;
    $("variants").hidden=true;
    $("reveal").setAttribute("aria-expanded","false");
    text("reveal","Chốt và xem kết quả");
    for (const id of ["actualHelp","receipt","actual","ceiling","scope","totals","risk","rowCount","list"]) text(id,"");
    $("filter").value="all";
  }
  function displayChart(){
    if(!forecast || $("screen").hidden) return;
    const blocks=M.graph(menu,forecast,width);
    const W=Math.max(250,Math.round($("chart").clientWidth||550)), H=W<400?186:194;
    const right=W-10, bottom=H-30, yTop=34;
    const max=Math.max(...blocks.map(b=>Math.max(b.a,b.b)),forecast.advantage);
    const scale=max>0?max:1;
    const short = value => value>=1000000?vn(value/1000000)+" tr":value>=1000?vn(value/1000)+" k":vn(value);
    const label=short(max);
    const left=Math.min(93,Math.max(35,label.length*7+10));
    const x=c=>left+(right-left)*c/width;
    const y=n=>bottom-(bottom-yTop)*n/scale;
    const f=n=>n.toFixed(2);
    let path=`M ${f(left)} ${f(y(blocks[0].a))}`;
    for(const b of blocks) path+=` L ${f(x(b.to))} ${f(y(b.b))}`;
    const current=x(forecast.fee), top=y(forecast.advantage);
    const anchor=current>W-70?"end":current<left+45?"start":"middle";
    const tx=anchor==="end"?right:anchor==="start"?left:current;
    const tick = c => `<text x="${f(x(c))}" y="${H-6}" text-anchor="${c===0?"start":c===width?"end":"middle"}">${short(c)}</text>`;
    const lines = [0,0.5,1].map(p=>`<line class="grid" x1="${left}" y1="${f(y(p*scale))}" x2="${right}" y2="${f(y(p*scale))}"/>`).join("");
    const changes = M.crossings(forecast.parts).filter(row=>row.at>0&&row.at<=width);
    const markers = changes.map(c=>`<path d="M ${f(x(c.at))} ${yTop} V ${bottom}" class="grid"/>`).join("");
    const desc=`Từ 0 đến ${dn(width)} đồng mỗi hẹn. Tại ${dn(forecast.fee)} đồng, lợi thế dự kiến ${delta(forecast.advantage)} đồng.${changes.length?" Có "+changes.length+" mốc đổi lịch trong khung.":""}`;
    html("chart",`<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${desc}">
      ${lines}${markers}
      <text x="${left-7}" y="${bottom+4}" text-anchor="end">0</text>
      ${max>0?`<text x="${left-7}" y="${yTop+4}" text-anchor="end">${label}</text>`:""}
      <path fill="#e3f3ed" fill-opacity=".76" d="${path} L ${right} ${bottom} H ${left} Z"/>
      <path class="profile" d="${path}"/>
      <line x1="${f(current)}" x2="${f(current)}" y1="23" y2="${bottom}" class="marker"/>
      <circle class="cursor" cx="${f(current)}" cy="${f(top)}" r="5.5"/>
      <text class="cost" text-anchor="${anchor}" x="${f(tx)}" y="16">${dn(forecast.fee)} đ</text>
      ${tick(0)}${W>=355?tick(width/2):""}${tick(width)}
    </svg>`);
    text("chartHelp",`Trục ngang là phí mỗi hẹn. Trục dọc là lợi thế cả ca, tính bằng đồng. k = nghìn, tr = triệu. ${max>0?"Đường xanh cho phép đổi lịch ở mỗi mức phí.":"Trong khung này, giữ lịch theo hạn hẹn luôn đạt mức tốt nhất."}`);
  }
  function displayTurns(){
    $("turns").replaceChildren();
    const changes=M.crossings(forecast.parts);
    if(!changes.length) {
      text("turns","Cùng một lịch được ưu tiên với mọi mức phí không âm.");
      return;
    }
    for(const turn of changes){
      const entry=document.createElement("div"), desc=document.createElement("div");
      const note=document.createElement("small"), headline=document.createElement("b");
      const controls=document.createElement("div");
      entry.className="spread";controls.className="steps";
      headline.textContent=names[turn.from]+" → "+names[turn.to];
      const shown=(turn.integer?"":"≈ ")+precise.format(turn.at);
      note.textContent=`Mốc ${shown} đồng. Ngay tại mốc chọn ${names[turn.point]}.`;
      note.title=turn.exact;
      desc.append(headline,note);
      const probes=new Set([turn.before,...(turn.integer?[turn.at]:[]),turn.after]);
      for(const p of probes) {
        if(p>M.MAX) continue;
        controls.append(button(`Thử ${dn(p)}`,()=>{
          price(p);
          $("fee").focus();
        },`Đặt phí ${dn(p)} đồng`));
      }
      entry.append(desc,controls);$("turns").append(entry);
    }
  }


  function recommendation(){
    const p=forecast, a=p.choices[p.selected];
    text("advice",names[p.selected]);
    const explain=p.rule==="R"?"So lợi thế trong cả hai mô hình và lấy mức thấp hơn của mỗi lịch.":
      `Tối đa hóa điểm sau điều chỉnh theo mô hình ${labels[p.rule].toLowerCase()}.`;
    const tie=p.tied.length>1?` ${p.tied.length} lịch hòa, ưu tiên ${names[p.selected]}.`:"";
    text("reason",explain+tie);
    text("metric",p.rule==="R"?"Lợi thế thấp nhất so với lịch theo hạn":"Lợi thế dự báo so với lịch theo hạn");
    text("gain",delta(p.advantage));
    html("pair",M.laws.map(m=>`<div><dt>${labels[m]}</dt><dd>${delta(a[m].gain)} đ</dd></div>`).join(""));
    const other=p.selected==="reference"?"candidate":p.selected;
    const model=p.choices[other].active;
    const alternative=p.choices[other][model], base=p.choices.reference[model];
    const cash=alternative.score-base.score, bad=alternative.count-base.count;
    const note=names[other]+" dưới giả định "+labels[model].toLowerCase()+
      " so với lịch theo hạn hẹn. Điểm tiền "+delta(cash)+" đồng, số hẹn bất lợi "+
      delta(bad)+". Sau phí, chênh lệch là "+delta(alternative.gain)+" đồng.";
    text("band",note);
  }
  function projections(){
    const p=forecast, top=p.top[view];
    for(const m of M.laws) pressed("view"+m,m===view);
    text("lawInfo",`Ca ${pickSeed()} · ${M.scenes[signal()]} · ${p.h} phút · ${dn(p.fee)} đồng/hẹn. Mô hình ${labels[view].toLowerCase()}. Điểm tính bằng đồng mô phỏng cả ca, số hẹn dự báo có thể có phần lẻ.${p.rule!==view?" Bảng này không thay quy tắc chọn.":""}`);
    const rows=M.order.map(k=>{
      const row=p.choices[k][view], chosen=p.selected===k;
      return `<tr class="${chosen?"chosen":""}">${title(k,chosen?"Đề xuất":"")}<td>${near(row.score)}</td>
        <td>${near(row.cancelled)}</td><td>${near(row.delayed)}</td><td>${near(row.count)}</td>
        <td>${near(row.utility)}</td>${cell(row.gain)}</tr>`;
    }).join("");
    table("projected",["Lịch","Điểm tiền","Hủy","Trễ hẹn","Bất lợi","Sau phí","So với theo hạn"],rows);
    const gap=top.utility-p.choices[p.selected][view].utility;
    text("upper",`Nếu biết đúng mô hình này, kỳ vọng cao nhất trong bốn lịch là ${vn(top.utility)} đồng. Lịch đề xuất cách mức đó ${vn(Math.max(gap,0))} đồng.`);
  }
  function listCases(){
    const rows=M.filter(sample.rows,$("filter").value);
    text("rowCount",`${rows.length} / ${sample.rows.length} ca`);
    table("list",["Ca mẫu","Lịch do quy tắc chọn","Chênh dự báo","Chênh tiền","Thêm hẹn bất lợi","Chênh sau phí"],
      rows.map(row=>`<tr><th scope="row"><button type="button" class="link" data-seed="${row.seed}">${row.seed}</button></th>
        <td>${names[row.key]}</td>${cell(row.forecast)}${cell(row.cash)}<td>${delta(row.extra)}</td>${cell(row.gain)}</tr>`).join("")||
        '<tr><td colspan="6">Không có ca phù hợp.</td></tr>');
    $("list").parentElement.scrollTop=0;
  }
  function scoreboard(){
    const p=forecast;
    sample=M.panel(data,globalThis.AppointmentOutcomes,signal(),resultScene,p.h,p.fee,p.rule);
    const {rows,counts,totals:t}=sample, n=rows.length;
    text("scope",`${M.outcomes[resultScene]} · ${M.rules[p.rule]} · ${p.h} phút · ${dn(p.fee)} đồng/hẹn. Mỗi ca dùng lịch do quy tắc chọn trước khi chấm, kể cả khi bạn chọn khác. Các chênh lệch đều trừ lịch theo hạn hẹn.`);
    const amounts=[
      ["Chênh lệch dự báo",delta(t.forecast/n),"đồng/ca theo luật mô phỏng"],
      ["Chênh lệch sau chấm",delta(t.gain/n),`${counts.wins} thắng · ${counts.ties} hòa · ${counts.losses} thua`],
      ["Tổng hẹn bất lợi",`${dn(t.refBad)} → ${dn(t.count)}`,`trên ${dn(t.cohort)} hẹn gốc còn chịu tác động`]
    ];
    html("totals",amounts.map(([label,v,tail])=>`<div><span>${label}</span><strong>${v}</strong><span>${tail}</span></div>`).join(""));
    const low=rows.reduce((a,r)=>r.gain<a.gain?r:a);
    const high=rows.reduce((a,r)=>r.gain>a.gain?r:a);
    const worst=low.gain<0?`Ca ${low.seed} thua nhiều nhất, ${dn(-low.gain)} đồng. `:"Không có ca thua trong mẫu này. ";
    const outlier=high.gain>0?`Bỏ thử ca tốt nhất ${high.seed}, bình quân còn ${delta((t.gain-high.gain)/(n-1))} đồng/ca. `:"";
    text("risk",worst+outlier+"Chỉ dùng để khám phá độ nhạy trên 30 hạt phát triển.");
    listCases();
  }
  function reveal(scene){
    if(!forecast) return;
    const p=forecast, chosen=$("manual").value;
    const law=scene==="cluster"?"C":"I";
    if(scene!==signal() && !(signal()==="slowdown" && scene==="cluster")) throw Error("Sai tín hiệu");
    const info=globalThis.AppointmentOutcomes.results[pickSeed()][scene];
    const result=M.realized(p,menu,info,law);
    open=true;resultScene=scene;
    $("after").hidden=false;$("variants").hidden=signal()!=="slowdown";
    $("reveal").setAttribute("aria-expanded","true");
    text("reveal","Đóng kết quả");
    for(const m of M.laws) pressed("actual"+m,law===m);
    const row=result.all[chosen], titleText=names[chosen];
    const preface=signal()==="slowdown"?"Cùng một lịch đã chốt. Chỉ thay cách mô phỏng thời lượng sau mốc. ":"";
    text("actualHelp",`${preface}Ca ${pickSeed()} · ${M.outcomes[scene]} · ${p.h} phút · ${dn(p.fee)} đồng/hẹn. Bạn chọn ${titleText}. Quy tắc đề xuất ${names[p.selected]}.`);
    let insight="Cùng số hẹn bất lợi, chênh lệch chỉ đến từ điểm tiền.";
    if(row.gain<0 && row.forecast>=0) insight="Kỳ vọng trước ca không giảm nhưng lần mô phỏng này vẫn thua.";
    else if(row.extra>0 && row.cash>0 && row.gain<0) insight="Điểm tiền tăng chưa bù được chi phí các hẹn bất lợi tăng thêm.";
    else if(row.extra<0 && row.cash<0 && row.gain>0) insight="Điểm tiền giảm nhưng bớt hẹn bất lợi đủ để bù lại.";
    else if(row.extra!==0) insight=row.extra>0?"Mỗi hẹn bất lợi tăng thêm làm giảm lợi thế.":"Mỗi hẹn bất lợi tránh được làm tăng lợi thế.";
    else if(chosen==="reference") insight="Bạn giữ lịch đối chứng nên chênh lệch bằng 0.";
    html("receipt",`<strong class="${trend(row.gain)}">${delta(row.gain)} đồng sau điều chỉnh</strong>
      <p>Điểm tiền chênh ${delta(row.cash)} đồng. Số hẹn bất lợi chênh ${delta(row.extra)}. Tác động của phí là ${delta(-row.extra*p.fee)} đồng.</p>
      <p>Dự báo trước ca dưới luật ${labels[law].toLowerCase()} là ${delta(row.forecast)} đồng. ${insight}</p>`);
    table("actual",["Lịch","Điểm tiền","Hủy","Trễ hẹn","Bất lợi","Sau phí","So với theo hạn"],
      M.order.map(k=>{
        const r=result.all[k];
        return `<tr class="${k===chosen?"chosen":""}">${title(k,k===chosen?"Bạn chọn":k===p.selected?"Đề xuất":"")}
          <td>${dn(r.score)}</td><td>${r.cancelled}</td><td>${r.late}</td><td>${r.count}</td>
          <td>${dn(r.utility)}</td>${cell(r.gain)}</tr>`;
      }).join(""));
    text("ceiling",`Nếu biết trước kết quả, lịch tốt nhất đạt ${dn(result.upper)} đồng, cách lựa chọn của bạn ${dn(row.gap)} đồng. Nếu chỉ biết quy luật thời lượng, kỳ vọng cao nhất là ${vn(result.top.utility)} đồng, cách kỳ vọng của lịch bạn chọn ${vn(row.modelGap)} đồng. Hai phép so chỉ xét bốn lịch đang có.`);
    scoreboard();
  }


  function render(){
    close();
    const value=M.amount($("fee").value);
    const invalid=value===null;
    $("fee").setAttribute("aria-invalid",String(invalid));
    $("validation").hidden=!invalid;
    $("screen").className=invalid?"invalid":"";
    $("reveal").disabled=invalid;
    if(invalid) {
      forecast=null;
      text("validation","Nhập số nguyên từ 0 đến 20.000.000, không dùng dấu phân cách.");
      return;
    }
    menu=data.menus[pickSeed()][signal()];
    forecast=M.forecast(menu,delay(),value,rule());
    if(value>20000) isWide=true;
    width=isWide?M.MAX:20000;
    $("slider").max=String(width);
    $("slider").value=String(value);
    $("slider").setAttribute("aria-valuetext",dn(value)+" đồng");
    text("endPrice",dn(width));
    text("zoom",isWide?"Thu về 20.000":"Xem toàn dải");
    $("zoom").disabled=isWide && value>20000;
    $("zoom").title=$("zoom").disabled?"Chọn mức phí từ 20.000 trở xuống để thu hẹp":"";
    pressed("zero",value===0);pressed("six",value===6000);pressed("fourteen",value===14000);
    $("manual").value=forecast.selected;
    const context={
      absence:"Mỗi vùng có một người nghỉ sau việc dở.",
      base:"Không ai nghỉ. Thời lượng dự kiến giữ nguyên.",
      slowdown:"Hai kết quả cho cùng thông tin chậm thêm 5 phút, mở sau khi chốt."
    };
    text("prompt",`144 hồ sơ · 12 người · ${menu.cohort} hẹn chưa bắt đầu. ${context[signal()]}`);
    text("digest",`Dấu đầu vào và bốn lịch của ca này · ${menu.visible_hash}`);
    recommendation();
    displayChart();
    displayTurns();
    projections();
  }
  function price(n) {
    $("fee").value=String(n);
    render();
  }
  function preset(seed) {
    $("seed").value=String(seed);
    $("signal").value="absence";
    $("delay").value="30";
    $("rule").value="R";
    view="I";isWide=false;
    price(14000);
  }
  function init(){
    const seeds=M.load(data);
    names=M.names;
    if(globalThis.location && globalThis.location.protocol==="file:") {
      $("home").href="../index.html";
      $("shift").href=$("returnShift").href="../shift/index.html";
    }
    seeds.forEach(s=>option("seed",s,"Ca "+s));
    for(const [key,label] of Object.entries(M.scenes)) option("signal",key,label);
    for(const [key,label] of Object.entries(M.rules)) option("rule",key,label);
    for(const [key,label] of Object.entries(names)) option("manual",key,label);
    M.delays.forEach(h=>option("delay",h,h+" phút"));
    $("screen").hidden=false;
    for(const id of ["seed","signal","delay","rule"]) on(id,"change",()=>{
      if(id==="rule") view=rule()==="C"?"C":"I";
      render();
    });
    on("slider","input",()=>price(Number($("slider").value)));
    on("fee","input",render);
    on("zero","click",()=>price(0));
    on("six","click",()=>price(6000));
    on("fourteen","click",()=>price(14000));
    on("zoom","click",()=>{isWide=!isWide;render();});
    on("reset","click",()=>preset(19710));
    for(const m of M.laws) {
      on("view"+m,"click",()=>{view=m;projections();});
      on("actual"+m,"click",()=>{
        if(open && signal()==="slowdown") reveal(m==="C"?"cluster":"slowdown");
      });
    }
    on("manual","change",close);
    on("filter","change",()=>{if(open) listCases();});
    on("reveal","click",()=>{
      if(open) return close();
      if(forecast){
        reveal(signal());
        $("observedTitle").focus({preventScroll:true});
        $("after").scrollIntoView({block:"start"});
      }
    });
    on("hide","click",()=>{close();$("manual").focus();});
    on("list","click",e=>{
      const seed=e.target.dataset.seed;
      if(open && seeds.includes(seed)) {
        $("seed").value=seed;
        render();
        $("settings").scrollIntoView({block:"start"});
        $("seed").focus({preventScroll:true});
      }
    });
    for(const seed of ["19710","19725","19719"]) on("try"+seed,"click",()=>{
      preset(seed);
      $("settings").scrollIntoView({block:"start"});
      $("seed").focus({preventScroll:true});
    });
    preset(19710);
    if(typeof ResizeObserver!=="undefined") {
      let previous=$("chart").clientWidth;
      new ResizeObserver(()=>{
        if($("chart").clientWidth!==previous){previous=$("chart").clientWidth;displayChart();}
      }).observe($("chart"));
    }
  }
  try{init();} catch{fail();}
})();
