"use strict";
(() => {
  const get = id => document.getElementById(id);
  const book = JSON.parse(get("data").textContent);
  const number = (x, precision=3) => (Math.abs(x)<1e-8 ? 0 : x).toLocaleString("vi-VN",{maximumFractionDigits:precision});
  const sign = x => Math.abs(x)<1e-8?0:Math.sign(x);
  const signed = x => (sign(x)>0?"+":"")+number(x, Math.abs(x)<0.01 ? 6 : 3);
  const pages = document.querySelectorAll("[data-page]");
  let current = "P07";
  function text(id, value) {get(id).textContent=value;}
  function elem(tag, value, name) {
    const el = document.createElement(tag);
    if (value != null) el.textContent=value;
    if (name) el.className=name;
    return el;
  }
  function label(value) {return sign(value)<0 ? "low" : sign(value)>0 ? "high" : "flat";}
  function draw() {
    const data = book[current], plan = plans[current], fee=+get("fee").value;
    const seed = get("seed").value, ref = get("ref").value, terminal=get("terminal").checked;
    const selected = seed ? data.filter(r => String(r.seed)===seed) : data;
    const result = rows => replay(rows,current,ref,fee,terminal);
    const q=result(selected);
    const group = seed ? "Hạt "+seed : "Trung bình "+data.length+" hạt";
    const base = ref === "reference" ? plan.ref : "Quy tắc gốc";
    const message = sign(q.difference)>0 ? "Đề xuất có điểm cao hơn" : sign(q.difference)<0 ? "Đối chứng có điểm cao hơn" : "Hai lịch bằng điểm";
    text("unit","nghìn đồng / "+plan.unit);
    text("verdict",message+". Ở giả định gốc, hiệu là "+signed(q.original)+" nghìn đồng.");
    text("shown",number(fee));
    get("fee").setAttribute("aria-valuetext", number(fee)+" đồng");
    text("delta",signed(q.difference));
    get("delta").className=label(q.difference);
    text("selection",group);
    const inside = q.equal !== null && q.equal>=0 && q.equal<=plan.max;
    let insight = q.equal===null
      ? (sign(q.fixed)===0?"Hai lịch luôn hòa.":"Đổi phí không làm thay đổi hiệu điểm.")
      : inside ? "Hai lịch hòa ở khoảng "+number(q.equal,2)+" đồng."
               : "Không có mức hòa trong dải 0 đến "+number(plan.max)+" đồng.";
    if (q.equal!==null) insight += " Tăng phí 1.000 đồng làm hiệu "+(q.slope>0?"tăng ":"giảm ")+number(Math.abs(q.slope))+" nghìn đồng.";
    text("breakeven",insight);
    get("near").hidden=!inside;
    if (inside) {
      get("near").value=String(Math.round(q.equal));
      text("near","Gần hòa · "+number(Math.round(q.equal)));
    }
    const bars=get("bars");
    bars.replaceChildren();
    const max=Math.max(...q.delta.map(Math.abs),0.001);
    q.delta.forEach((v,i) => {
      const line=elem("div",null,"term "+label(v));
      const span=elem("span",null,"track");
      const rect=elem("i");
      const size=50*Math.abs(v)/max;
      rect.style.width=size+"%";
      rect.style.left=(sign(v)<0?50-size:50)+"%";
      span.append(rect);
      line.append(elem("span",plan.parts[i]),span,elem("b",signed(v)));
      bars.append(line);
    });
    const siblings=get("seeds"), all=data.map(r=>result([r]));
    const up=all.filter(r=>sign(r.difference)>0).length;
    const down=all.filter(r=>sign(r.difference)<0).length;
    text("totals",up+" hạt có điểm cao hơn, "+(data.length-up-down)+" hòa, "+down+" thấp hơn. Chọn một hạt để xem chi tiết. Đơn vị nghìn đồng.");
    const list=[result(data),...all];
    list.forEach((r,i)=>{
      const button=siblings.children[i];
      button.className=label(r.difference);
      button.setAttribute("aria-pressed",String(button.value===seed));
      button.lastChild.textContent=signed(r.difference);
    });
    text("labelRef",base);
    text("context",plan.label+" · "+group+" · "+number(fee)+" đồng mỗi đơn vị."+
      (current==="P13" ? " Phạt tồn cuối kỳ "+(terminal?"12.000":"0")+" đồng mỗi bó hụt." : ""));
    text("caption","Các khoản đã tính dấu, đơn vị nghìn đồng. Các dòng sau điểm số là số lượng.");
    const body=get("details");
    body.replaceChildren();
    function line(title,x,y,cls="") {
      const row=elem("tr",null,cls);
      const head=elem("th",title);
      head.scope="row";
      row.append(head,elem("td",number(x)),elem("td",number(y)),elem("td",signed(x-y),label(x-y)));
      ["Đề xuất",base,"Hiệu"].forEach((s,i)=>row.children[i+1].dataset.title=s);
      body.append(row);
    }
    plan.parts.forEach((part,i)=>line(part,q.a.items[i],q.b.items[i]));
    line("Điểm số",q.a.total,q.b.total,"sum");
    line("Số "+plan.count,q.a.units,q.b.units,"quantity");
    plan.signals.forEach((s,i)=>line(s,q.a.signals[i],q.b.signals[i],"quantity"));
  }

  function choose(page) {
    current=page;
    const plan=plans[page], all=book[page];
    for(const el of pages) el.setAttribute("aria-pressed",String(el.dataset.page===page));
    text("title",plan.question);
    text("description",plan.detail);
    text("price",plan.price);
    text("note",plan.note);
    text("primary",plan.ref);
    get("ref").value="reference";
    get("terminal").checked=true;
    get("penalty").hidden=current!=="P13";
    get("fee").max=plan.max;
    get("fee").value=plan.default;
    text("normal","Gốc · "+number(plan.default));
    get("zero").hidden=plan.default===0;
    get("seed").replaceChildren();
    get("seeds").replaceChildren();
    for (const seed of ["",...all.map(r=>String(r.seed))]) {
      const name=seed?"Hạt "+seed:"Trung bình";
      const opt=elem("option",name);
      opt.value=seed;
      get("seed").append(opt);
      const button=elem("button");
      button.value=seed;
      button.append(elem("span",name),elem("b"));
      button.onclick=()=>{get("seed").value=seed;draw();};
      get("seeds").append(button);
    }
    draw();
  }
  for(const el of pages) el.onclick=()=>choose(el.dataset.page);
  get("reset").onclick=()=>choose(current);
  for(const id of ["ref","terminal","seed"]) get(id).onchange=draw;
  get("fee").oninput=draw;
  for(const id of ["zero","near","normal"]) get(id).onclick=()=>{
    get("fee").value=id==="near"?get("near").value:id==="zero"?0:plans[current].default;
    draw();
  };
  get("download").onclick=()=>{
    const csv=exportRows(book[current],current,get("ref").value,+get("fee").value,
                        get("terminal").checked,get("notice").textContent);
    const link=elem("a");
    link.href=URL.createObjectURL(new Blob([csv],{type:"text/csv;charset=utf-8"}));
    link.download="RDL-"+current+"-"+get("ref").value+"-"+get("fee").value+"-VND"+
      (current==="P13"?"-terminal-"+(get("terminal").checked?"12000":"0"):"")+".csv";
    link.click();
    setTimeout(()=>URL.revokeObjectURL(link.href),3000);
  };
  // A link specifies the starting case only. All costs begin at published values.
  const anchor=typeof location==="undefined" ? "" : location.hash;
  const entry=/^#(P01|P07|P13)\/(\d{1,10})$/.exec(anchor);
  if (entry && book[entry[1]].some(r=>String(r.seed)===entry[2])) {
    choose(entry[1]);
    get("seed").value=entry[2];
    draw();
  } else {
    choose(current);
  }
})();
