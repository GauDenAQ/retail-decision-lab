"use strict";

function startReserve(doc, data, api) {
  const $ = (id) => doc.getElementById(id);
  const {options, methods, scenes, families} = api;
  api.validate(data);

  function el(tag, text, style) {
    const e = doc.createElement(tag);
    if (text != null) e.textContent = text;
    if (style) e.className = style;
    return e;
  }
  function svg(tag, attrs, text) {
    const e = doc.createElementNS("http://www.w3.org/2000/svg", tag);
    for (const [key, value] of Object.entries(attrs)) e.setAttribute(key, String(value));
    if (text != null) e.textContent = text;
    return e;
  }
  function set(id, text) {
    $(id).textContent = text;
  }
  function menu(id, pairs) {
    const entries = pairs.map(([key, label]) => {
      const option = el("option", label);
      option.value = key;
      return option;
    });
    $(id).replaceChildren(...entries);
    $(id).value = pairs[0][0];
  }
  function fmt(x, digits=2) {
    if (Math.abs(x) < .5 * 10 ** -digits) x = 0;
    return x.toLocaleString("vi-VN", {maximumFractionDigits:digits});
  }
  const signed = (x, digits=2) => (x > 0 && x >= .5 * 10 ** -digits ? "+" : "") + fmt(x, digits);
  const pct = x => fmt(100*x) + "%";
  const prob = x => x < .00001 ? "< 0,00001" : fmt(x,5);
  const lower = x => x && Math.abs(x) < .000005 ? x.toExponential(2).replace(".",",") : fmt(x,5);
  const name = key => options[key][0];
  const badge = letter => el("i",letter,letter === "A" ? "badge" : "badge other");
  const counted = i => "Danh mục " + String(i).padStart(2,"0");
  function labelPair(id, a, b, extra=false) {
    const pieces = [a,b].map((key,i) => {
      const span = el("span");
      span.append(badge(i ? "B" : "A"),name(key));
      return span;
    });
    if (extra) pieces.push(el("span","●  Phương án khác","muted"));
    $(id).replaceChildren(...pieces);
  }

  function plot(panel, a, b, scene) {
    const {points, xMax, yMax, yMin} = api.plot(panel,a,b,scene);
    const X = x => 68 + 402 * x / xMax;
    const Y = y => 200 - 165 * (y-yMin)/(yMax-yMin);
    const svgRoot = svg("svg",{viewBox:"0 0 500 254",role:"img",
      "aria-label":"Điểm theo chiều dọc và thiếu ở đuôi 5% theo chiều ngang. Xem bảng đủ 15 phương án ở dưới."});
    svgRoot.append(svg("text",{x:68,y:17,class:"axis-label"},"Điểm ↑"));
    for (let i=0; i<4; i++) {
      const x=xMax*i/3, y=yMin+(yMax-yMin)*i/3;
      svgRoot.append(svg("line",{x1:X(x),x2:X(x),y1:35,y2:200,class:"grid"}));
      svgRoot.append(svg("line",{x1:68,x2:470,y1:Y(y),y2:Y(y),class:"grid"}));
      svgRoot.append(svg("text",{x:X(x),y:220,"text-anchor":"middle"},fmt(x,xMax<10?1:0)));
      svgRoot.append(svg("text",{x:58,y:Y(y)+5,"text-anchor":"end"},fmt(y,0)));
    }
    svgRoot.append(svg("text",{x:470,y:247,"text-anchor":"end",class:"axis-label"},"Thiếu ở đuôi 5% →"));
    for (const p of points.filter(p => p.key !== a && p.key !== b)) {
      const dot = svg("circle", {cx:X(p.x),cy:Y(p.y),r:5.2,class:"context-dot"});
      dot.append(svg("title",{},name(p.key)+" · điểm "+fmt(p.y)+" · đuôi "+fmt(p.x)));
      svgRoot.append(dot);
    }
    const picked = [a,b].map(k => points.find(p=>p.key===k));
    const coords = picked.map(p=>[X(p.x),Y(p.y)]);
    const [[xa,ya],[xb,yb]] = coords;
    svgRoot.append(svg("line",{x1:xa,x2:xb,y1:ya,y2:yb,class:"connector"}));
    coords.forEach(([x,y],i) => {
      const tx=x+(x>400?-14:14), ty=y+((ya<=yb) === (i===0)?-22:22);
      const c=i?"color-b":"color-a";
      svgRoot.append(svg("line",{x1:x,y1:y,x2:tx,y2:ty,class:c}));
      svgRoot.append(svg("circle",{cx:x,cy:y,r:i?4:6,class:c}));
      svgRoot.append(svg("circle",{cx:tx,cy:ty,r:11,class:c}));
      svgRoot.append(svg("text",{x:tx,y:ty+5,"text-anchor":"middle",class:"letter"},i?"B":"A"));
    });
    $("plot").replaceChildren(svgRoot);
    labelPair("legend",a,b,true);
  }

  function grid(id, columns, rows) {
    function row(list,head,cls) {
      const tr = el("tr",null,cls);
      list.forEach((text,i) => {
        const cell = el(head || !i ? "th" : "td", text);
        if (head || !i) cell.scope = head ? "col" : "row";
        tr.append(cell);
      });
      return tr;
    }
    const header=el("thead"), body=el("tbody");
    header.append(row(columns,true));
    for (const [values,cls] of rows) body.append(row(values,false,cls));
    $(id).replaceChildren(header,body);
  }

  function ledger(panel,a,b,scene,d) {
    const headers = ["Chỉ tiêu","A","B","A − B"];
    const values = (l,x,y,s="") => [l,fmt(x)+s,fmt(y)+s,signed(x-y)+(s?" đpt":"")];
    grid("ledger",headers,[
      [values("Thu ròng",d.A.net,d.B.net)],
      [values("Phí giữ vốn",d.A.fee,d.B.fee)],
      [values("Thiếu vốn",d.A.loss,d.B.loss)],
      [values("Điểm",d.A.score,d.B.score),"emphasis"],
      [values("Thiếu ở đuôi 5%",d.A.tail,d.B.tail)],
      [values("Tỷ lệ vượt trần",d.A.freq*100,d.B.freq*100,"%")],
    ]);
    const x=panel.methods[a],y=panel.methods[b];
    grid("limits", headers, [
      [values("Vốn dự kiến",x.plan_capital_k,y.plan_capital_k)],
      [values("Tỷ lệ chừa",d.A.reserve,d.B.reserve,"%")],
      [values("EL dự báo",x.plan_el_k,y.plan_el_k)],
      [values("Lượt rà soát",x.reviews_count,y.reviews_count)],
      [values("Khoản tăng",x.increases_count,y.increases_count)],
    ]);
    const rows = methods.map(key => {
      const item = api.ledger(panel.methods[key],scene);
      const hasPath = families.includes(key.split("_")[0]);
      return [[(key === a?"A · ":key === b?"B · ":"")+name(key),
               fmt(item.reserve)+"%",fmt(item.score),fmt(item.tail),pct(item.freq),
               hasPath ? pct(panel.methods[key].fallback) : "—"],
              key===a?"emphasis":key===b?"contrast":""];
    });
    grid("all",["Phương án","Chừa vốn","Điểm","Đuôi 5%","Vượt trần","Dùng lịch lùi"],rows);
    set("legendNote","Biểu đồ gồm tám phương án cốt lõi và cặp đang xét. Dấu chấm trùng nhau khi kết quả bằng nhau. Cột cuối cho biết tỷ lệ danh mục dùng lịch lùi sau hiệu chỉnh. Dấu gạch ngang nghĩa là không áp dụng.");
    $("definitions").replaceChildren(...[a,b].map((key,i) => {
      const p=el("p");
      p.append(badge(i?"B":"A"),el("strong",name(key)+". "),options[key][1]);
      return p;
    }));
  }

  function stress(panel,a,b) {
    labelPair("stressLegend",a,b);
    const rows = [
      ["aux_union","Luật bao, một vùng nóng"],
      ["aux_double_hot","Hai vùng nóng"],
      ["aux_correlated","Cùng vùng có tương quan"],
      ["aux_lower_caps","Hạ hai trần vốn 5%"],
      ["aux_more_use","Tăng sử dụng 10%"],
    ];
    const x=panel.methods[a], y=panel.methods[b];
    const bars=rows.map(([key,label]) => {
      const div=el("div",null,"stress-row");
      div.append(el("strong",label));
      for (const [i,m] of [x,y].entries()) {
        const bar=el("div",null,"bar");
        const v=svg("svg",{viewBox:"0 0 100 10",preserveAspectRatio:"none","aria-hidden":"true"});
        v.append(svg("rect",{width:100*m[key],height:10,class:i?"fill-b":"fill-a"}));
        bar.append(badge(i?"B":"A"),v,el("span",pct(m[key])));
        div.append(bar);
      }
      return div;
    });
    $("stressBars").replaceChildren(...bars);
    set("surprise","Sau biến động, tỷ lệ lượt có tổn thất kỳ vọng vượt 15.000 là "+pct(x.aux_el_over)+
      " ở A và "+pct(y.aux_el_over)+" ở B. Biến cố này không được cộng vào số lần vượt vốn.");
  }

  function priceChange() {
    const x=api.select(data,$("source").value);
    const d=api.pair(x,$("a").value,$("b").value,$("scene").value).delta;
    const price=Number($("price").value);
    const t=api.tradeoff(d.score,d.tail,price);
    set("unitPrice",fmt(price/1000,3)+" đồng");
    $("price").setAttribute("aria-valuetext",fmt(price/1000,3)+" đồng");
    set("adjusted","A trừ B còn "+signed(t.adjusted)+" nghìn đồng");
    set("switchPoint",t.tied ? "Hai bên bằng điểm ở mọi mức phí." :
      t.cross===null ? "Không có mức hòa điểm với phí không âm." :
      "Hai bên hòa khi phí xấp xỉ "+fmt(t.cross,5)+" đồng."+
      (t.cross>1 ? " Mức này nằm ngoài thanh trượt." : ""));
  }
  $("price").addEventListener("input",priceChange);
  for(const [id,v] of [["free","0"],["thirty","300"]]) {
    $(id).addEventListener("click",()=>{ $("price").value=v; priceChange(); });
  }

  function renderPair() {
    const a=$("a").value, b=$("b").value, scene=$("scene").value;
    const source=$("source").value;
    const panel=api.select(data,source);
    for (const [id,other] of [["a",b],["b",a]]) {
      for (const item of $(id).options) item.disabled=item.value===other;
    }
    const d=api.pair(panel,a,b,scene);
    const mode = panel.mode === "trial" ? "Tổng hợp đã duyệt · 1.000 danh mục" :
      (panel.mode==="example"?counted(source):"Diễn tập 10 danh mục")+" · Không kiểm định";
    set("mode",mode);
    set("comparison",name(a)+" − "+name(b)+" · "+scenes[scene]);
    set("title",d.title);
    set("scoreDelta",signed(d.delta.score));
    set("tailDelta",signed(d.delta.tail));
    priceChange();
    set("reason","A chừa "+fmt(d.A.reserve)+"% vốn, B chừa "+fmt(d.B.reserve)+
      "%. Thu ròng chênh "+signed(d.delta.net)+", phí giữ vốn chênh "+
      signed(d.delta.fee)+" và thiếu vốn chênh "+signed(d.delta.loss)+".");
    let info="So sánh mô tả. Phép kiểm kinh tế chỉ xét Theo vùng trừ Đệm đều, bình quân ba thế giới.";
    if (panel.mode === "dry") {
      const deltas=panel.cases.map(c=>c.methods[a][scene]-c.methods[b][scene]);
      const wins=deltas.filter(x=>x>1e-8).length, losses=deltas.filter(x=>x< -1e-8).length;
      info="Trong 10 danh mục, A cao điểm hơn ở "+wins+", thấp hơn ở "+losses+
           ", ngang nhau ở "+(10-wins-losses)+". Chỉ mô tả diễn tập.";
    } else if (panel.n===1) {
      info="Một danh mục diễn tập. Mức thiếu ở đuôi dùng 2.048 lần thử phụ, tách khỏi sổ điểm.";
      $("portfolio").value = source;
      calibrate();
    } else if (a==="conditional" && b==="scalar" && scene==="score") {
      info="Hiệu điểm có trung vị "+fmt(panel.primary.median)+" và phân vị 10% là "+
           fmt(panel.primary.p10)+". Xem kết luận theo hai cổng ở dưới.";
    }
    set("paired",info);
    plot(panel,a,b,scene);
    ledger(panel,a,b,scene,d);
    stress(panel,a,b);
  }

  function change(a,b) {
    for (const id of ["a","b"]) for (const o of $(id).options) o.disabled=false;
    $("a").value=a;
    $("b").value=b;
    renderPair();
  }

  function calibrate() {
    const key=$("family").value, level=$("level").value, index=Number($("portfolio").value);
    const p=api.path(data,index,key,level), t=p.trace;
    const choice = t.selected === "saturation" ? "phương án lùi" : t.selected.replace(".",",");
    set("calSummary","Mỗi mức được có tối đa "+t.cutoff+" lần vượt. "+t.passed+
      " trong 21 mức đạt liên tiếp. "+(t.passed<21?"Dừng ở mức "+(t.passed+1)+". ":"Đã thử hết dãy. ")+
      "Chọn "+choice+".");
    const container=$("steps"), steps=[...p.visited,p.safe];
    const buttons = [];
    function inspect(pos, focus) {
      buttons.forEach((b,i)=>{
        b.setAttribute("aria-pressed", String(i===pos));
        b.tabIndex = i===pos?0:-1;
      });
      if (focus) buttons[pos].focus();
      const step=steps[pos];
      const when=step.state==="fallback"?"Lịch lùi, không cần hiệu chỉnh":
        step.state==="skip"?"Đã dừng trước khi thử":"Số lần vượt "+step.count+" / 1.024";
      const label=pos===21?"Phương án lùi":(key==="scalar"?"Siết trần ":"Độ lệch log ")+
        (key==="scalar"?fmt(Number(step.key.slice(2))*100)+"%":fmt(Number(step.key.slice(2))));
      const card=el("div",null,"plan-heading");
      card.append(el("strong",label+(step.active?" · đã chọn":"")), el("span",when));
      const dl=el("dl",null,"metrics");
      for (const [label,value] of [["Giá trị dự báo",step.value],["Cận trên LP",step.upper],
                                    ["Cách cận",step.upper-step.value]]) {
        const block=el("div");
        block.append(el("dt",label),el("dd",fmt(value)));
        dl.append(block);
      }
      $("stepDetails").replaceChildren(card,dl);
    }
    steps.forEach((step,i)=>{
      const state={pass:"đạt",stop:"trượt",skip:"chưa thử",fallback:"phương án lùi"}[step.state];
      const number=i===21?"Lùi":String(i+1);
      const button=el("button",null,"step "+step.state+(step.active?" chosen":""));
      button.type="button";
      button.append(el("span",number),el("span",step.active?"★":({pass:"✓",stop:"×",skip:"·",fallback:"↩"})[step.state]));
      button.setAttribute("aria-label",(i===21?"":"Mức "+number+", ")+state+
        (step.active?", được chọn":"")+(step.count===null?"":", "+step.count+" lần vượt"));
      button.addEventListener("click",()=>inspect(i,false));
      button.addEventListener("keydown",e=>{
        const moves={ArrowLeft:Math.max(0,i-1),ArrowRight:Math.min(21,i+1),Home:0,End:21};
        if (Object.hasOwn(moves,e.key)) { e.preventDefault(); inspect(moves[e.key],true); }
      });
      buttons.push(button);
    });
    container.replaceChildren(...buttons);
    inspect(p.selected<0?21:p.selected,false);
  }

  function renderGates() {
    const gateNames=["first","second"];
    const box=(id,title,text,positive)=>{
      $(id).className="gate "+(positive?"yes":"no");
      $(id).replaceChildren(el("strong",title),el("p",text));
    };
    try {
      const numbers=["evA","evB","mean","sd"].map(id=>api.parse($(id).value));
      const c=api.gates(data.rules,...numbers);
      box("first",c.first?"Qua cổng rủi ro":"Dừng ở cổng rủi ro",
        "Giá trị p một phía lần lượt là "+prob(c.p[0])+" và "+prob(c.p[1])+".", c.first);
      if (!c.first) box("second","Không mở","Không được kết luận ưu thế kinh tế dù hiệu điểm lớn.",false);
      else if (c.second==="ZERO_VARIANCE") box("second","Không đủ độ biến thiên",
        "Độ lệch chuẩn bằng 0. Không qua theo giao thức.",false);
      else box("second",c.second==="PASS"?"Qua cổng điểm":"Dừng ở cổng điểm",
        "Cận dưới một phía 95% là "+lower(c.lower)+
        (c.lower>0?", lớn hơn 0.":", không dương."),c.second==="PASS");
      set("conclusion",c.second==="PASS"?
        "Ví dụ này vượt cả hai cổng. Thử đổi một bên từ 38 thành 39 lần vượt trần.":
        "Ví dụ này chưa vượt cả hai cổng. Mỗi bên được tối đa 38 lần vượt và cận dưới điểm phải dương.");
    } catch(e) {
      for (const id of gateNames) {
        $(id).className="gate";
        $(id).replaceChildren();
      }
      set("conclusion",e.message);
    }
  }

  function proof() {
    set("evidence",data.approved ?
      "Kết quả đã nạp dưới đây chỉ áp dụng cho cặp chính trên 1.000 danh mục. Đổi đối chứng ở trên không làm thay đổi kết luận." :
      "Chưa nạp bản tổng hợp xác nhận. Cả hai cổng đều tắt trong mười danh mục diễn tập. Bạn có thể thử quy tắc bằng ví dụ độc lập dưới đây.");
    for (const panel of [data.dry,data.approved].filter(Boolean)) {
      const title=panel.mode==="dry"?"Diễn tập":"Tổng hợp xác nhận";
      $("pins").append(el("strong",title+" · SHA-256 tệp tổng hợp, gồm LF"),el("code",panel.hash),
        el("strong",title+" · Dấu cuối chuỗi"),el("code",panel.tail));
    }
    if (!data.approved) return;
    const docPanel=data.approved, {risk,economic}=docPanel.gates, m=docPanel.primary;
    const section=$("approved");
    section.hidden=false;
    section.append(el("h3",risk.status==="PASS"?"Cổng rủi ro đã qua":"Dừng ở cổng rủi ro"));
    for (const family of families) {
      const a=risk.arms[family];
      section.append(el("p",name(family)+" có "+a.events+" lần vượt trong 1.000 danh mục. Giá trị p "+
        prob(a.p)+". Cận trên 95% một phía là "+pct(a.upper95)+"."));
    }
    section.append(el("p","Chênh lệch điểm chính trung bình "+signed(m.mean)+", sai số chuẩn "+fmt(m.se)+
      ". Theo vùng cao điểm hơn ở "+m.wins+" danh mục, thấp hơn ở "+m.losses+", hòa ở "+m.ties+"."));
    section.append(el("p",{
      NOT_OPENED:"Cổng kinh tế không mở. Tất cả số kinh tế chỉ mang tính mô tả.",
      ZERO_VARIANCE:"Cổng kinh tế không qua vì phương sai bằng 0.",
      PASS:"Vượt cả hai cổng trong mô phỏng.",
      FAIL:"Không đủ bằng chứng cho ưu thế kinh tế."
    }[economic.status],"callout"));
    if (economic.lower95!==null)
      section.append(el("p","Cận dưới một phía 95% "+lower(economic.lower95)+". Giá trị p "+prob(economic.p)+"."));
  }

  const portfolios=Array.from({length:10},(_,i)=>[String(i+1),counted(i+1)]);
  const sources=[["dry","10 danh mục diễn tập"],...portfolios];
  if (data.approved) sources.unshift(["approved","1.000 danh mục đã duyệt"]);
  menu("source",sources);
  menu("scene",Object.entries(scenes));
  for (const id of ["a","b"]) menu(id,methods.map(k=>[k,name(k)]));
  menu("portfolio",portfolios);
  menu("family",families.map(k=>[k,name(k)]));
  menu("level",[["05","5% · chính"],["04","4% · phụ"],["03","3% · phụ"],["02","2% · phụ"]]);
  for (const id of ["source","a","b","scene"]) $(id).addEventListener("change",renderPair);
  for (const id of ["portfolio","family","level"]) $(id).addEventListener("change",calibrate);
  $("primary").addEventListener("click",()=> {
    $("scene").value="score";
    change("conditional","scalar");
  });
  $("cost").addEventListener("click",()=>change("conditional","reference"));
  $("safety").addEventListener("click",()=>change("conditional_02","conditional"));
  $("swap").addEventListener("click",()=>change($("b").value,$("a").value));
  const ids=["evA","evB","mean","sd"];
  for (const id of ids) $(id).addEventListener("input",renderGates);
  for (const [name,values] of Object.entries({edge:[38,38,4,50],miss:[38,39,4,50],weak:[38,38,1,50]})) {
    $(name).addEventListener("click",()=>{
      ids.forEach((k,i)=>{ $(k).value=String(values[i]); });
      renderGates();
    });
  }
  proof();
  change("conditional","scalar");
  calibrate();
  renderGates();
  $("ready").hidden=false;
}

if (typeof module !== "undefined") module.exports=startReserve;
if (typeof document !== "undefined") {
  try {
    startReserve(document, RESERVE_DATA, Reserve);
  } catch (_) {
    const warn=document.getElementById("invalid");
    warn.hidden=false;
    warn.textContent="Không thể đối chiếu bộ dữ liệu. Hãy tải lại đủ các tệp của cùng một phiên bản.";
  }
}
