/* P13 · Mọi hồ sơ, biểu đồ và tệp tải đều dùng dữ liệu trong thư mục này. */
(() => {
  "use strict";

  const $ = id => document.getElementById(id);
  const put = (id,value) => { $(id).textContent=value; };
  const el = (tag,text,cls) => {
    const item=document.createElement(tag);
    if (text!==undefined) item.textContent=text;
    if (cls) item.className=cls;
    return item;
  };
  const fill = (id,values) => $(id).replaceChildren(...values.map(([v,label])=>{
    const option=el("option",label);
    option.value=String(v);
    return option;
  }));
  const num = d => new Intl.NumberFormat("vi-VN",{minimumFractionDigits:d,maximumFractionDigits:d});
  const whole=num(0), dec=num(2), rate=num(3), factor=num(4);
  const n = x => whole.format(x);
  const pct = x => x===null ? "Không có cầu" : rate.format(100*x)+"%";
  const signed = (x,fmt=n) => (x>0?"+":"")+fmt(x);
  const pad = x => String(x).padStart(2,"0");
  const label={base:"Cầu gốc",reversal:"Giảm rồi bật tăng",shift:"Giảm kéo dài"};
  const direction={base:"Cầu gốc",reversal:"40% → 160% từ ngày 7",shift:"40% suốt kỳ"};
  const scenario = s => label[s]+" · "+direction[s];
  const preset=[
    "A tính giá trị tồn ngày 4 và cân hai hướng cầu ngày 7 sau tuần thấp. B bỏ cả hai điều chỉnh.",
    "Hai lịch đều cân hai hướng cầu sau tuần thấp. Riêng A tính giá trị tiền còn lại khi sang ngày 4.",
    "Hai lịch đều tính giá trị tồn ngày 4. Sau tuần thấp, A cân hai hướng ngày 7, B chỉ dự phòng hướng tăng.",
    "Chọn hai lịch khác nhau. Chọn trùng sẽ đổi chỗ A và B. Mọi lịch đều được chấm cùng mức phạt.",
  ];
  const filters=[["all","Tất cả máy"],["low","Dưới 90%"],["mid","90 đến dưới 98%"],["high","Từ 98%"],
    ["any","Có ít nhất một ngày hụt"],["repeat","Hụt từ 3 ngày"],["today","Hụt ngày đang xem"]];
  const controls=["period","scene","pair","reset","selectA","selectB","swap"];
  const M=window.RefillModel;

  function describe(method) {
    const parsed=/^p(\d+)-w(\d+)-c([01])-s([01])$/.exec(method);
    if (parsed) {
      return (parsed[3]==="1"?"Tính":"Bỏ")+" giá trị tồn ngày 4 · "+
        (parsed[4]==="1"?"Hai hướng":"Chỉ hướng tăng")+" ở ngày 7 sau tuần thấp · Giá tìm "+
        parsed[1]+" · Trọng số bật tăng "+parsed[2]+"%";
    }
    const names={reference:"Lịch cố định 14 ngày",premium:"Đối chứng premium",shield:"Đối chứng shield",
      reserve:"Đối chứng reserve",locked:"Giữ nguyên bốn ngày đầu",full:"Nạp đầy ở ngày ghé cũ trong bốn ngày đầu",
      joint:"Lập lại từ đầu, xét 14 ngày",block:"Lập lại đoạn mở đầu",menu:"Chọn trong danh sách lịch mở đầu"};
    const [type,price]=method.split("-");
    return names[type]+(price?" · Giá tìm "+price+" · Dự phòng 150%":"");
  }

  const init = () => ({position:1,scene:"reversal",pair:0,methods:[C.primary,C.comparison],
    active:0,id:65,day:12,filter:"all"});
  let C,state,data,pending;
  const pair = () => state.methods.map(name=>data.bank[state.scene][name]);
  const current = () => pair()[state.active];
  const letter = () => state.active===0?"A":"B";
  const title = () => "Kỳ "+state.position+" · "+label[state.scene];
  const caption = () => title()+" · Lịch "+letter();
  const row = (items,cls) => {
    const tr=el("tr",undefined,cls);
    items.forEach((value,i)=>{
      const cell=el(i?"td":"th",value);
      if (!i) cell.scope="row";
      tr.append(cell);
    });
    return tr;
  };

  function setControls() {
    $("period").value=String(state.position);
    $("scene").value=state.scene;
    $("pair").value=String(state.pair);
    $("custom").hidden=state.pair!==3;
    $("selectA").value=state.methods[0];
    $("selectB").value=state.methods[1];
    $("machine").value=String(state.id);
    $("filter").value=state.filter;
    put("explain",preset[state.pair]);
  }

  function clear() {
    $("results").hidden=true;
    $("error").hidden=true;
    $("csvDay").disabled=$("csvMap").disabled=true;
    put("spoken","");
    for (const id of ["netRate","atmRate","netText","atmText","risk","insight","dayLine","ledger","plot",
      "days","scale","daily","grid","weak","metrics","costs","bound","stages","total","shortText","stop",
      "tradeoff","names","context","count","decision","boundLine","netState","atmState","atmName","picked",
      "chartTitle","capacity","dailyTitle","stageContext","mapContext","costContext"]) $(id).replaceChildren();
  }

  function fail(fatal=false) {
    data=null;
    clear();
    put("status","");
    $("error").hidden=false;
    $("retry").hidden=fatal;
    put("message",fatal ? "Không đọc được danh mục. Mở lại từ bộ tệp P13 đầy đủ." :
      "Không thể kiểm tra kỳ "+state.position+". Kiểm tra tệp "+C.files[state.position-1]+" và phiên bản dữ liệu.");
  }

  function load() {
    setControls();
    pending=null;
    if (data?.period.position===state.position) return render();
    data=null;
    clear();
    put("status","Đang kiểm tra 69 lịch của kỳ "+state.position+"…");
    const script=document.createElement("script");
    const request={script,position:state.position,item:null,count:0};
    pending=request;
    script.src="./data/"+C.files[state.position-1];
    script.onerror=()=>{
      script.remove();
      if (pending!==request) return;
      pending=null;
      fail();
    };
    script.onload=()=>{
      script.remove();
      if (pending!==request) return;
      pending=null;
      try {
        if (request.count!==1) throw new Error("Thiếu hoặc trùng kỳ");
        data=M.load(request.item,request.position);
      } catch {
        fail();
        return;
      }
      put("status","");
      render();
    };
    document.head.append(script);
  }

  function render() {
    setControls();
    if (!data) return;
    const active=current();
    $("results").hidden=false;
    $("csvDay").disabled=$("csvMap").disabled=false;
    const {score:s,method}=active;
    $("a").setAttribute("aria-pressed",String(state.active===0));
    $("b").setAttribute("aria-pressed",String(state.active===1));
    put("context",title()+" · "+method);
    put("netState",s.met?"Đạt 98%":"Dưới 98%");
    $("netState").className=s.met?"chip ok":"chip alert";
    put("netRate",pct(s.fill_rate));
    put("netText",n(s.served_bundles)+" / "+n(s.demand_bundles)+" bó · thiếu "+n(s.shortage_bundles));
    put("risk",s.below90+" máy dưới 90% · "+s.machines_short3+" máy hụt từ 3 ngày ↓");
    put("mapContext",caption());
    drawMachine();
    drawMap();
    compare();
    drawStages();
    put("spoken",caption()+". Mạng "+pct(s.fill_rate)+". Máy "+state.id+" "+pct(active.machines[state.id].rate)+".");
  }

  function drawMachine() {
    const machine=current().machines[state.id], {id}=machine;
    const weak=machine.group==="low";
    put("atmName","Máy "+id);
    put("atmRate",pct(machine.rate));
    $("atmRate").className=weak?"worry":"";
    put("atmState",weak?"Dưới 90%":machine.request?machine.missing.length+" ngày hụt":"Không có cầu");
    $("atmState").className=weak?"chip alert":"chip";
    put("atmText",n(machine.served)+" / "+n(machine.request)+" bó · thiếu "+n(machine.lost));
    put("chartTitle","Máy "+id+" · 14 ngày");
    put("dailyTitle","Sổ từng ngày · máy "+id+" · lịch "+letter());
    put("capacity","Tồn đầu "+data.period.initial[id]+" · Sức chứa "+data.period.capacity[id]+
      " · Sàn cuối kỳ "+data.period.terminal[id]+" bó");
    $("nextLoss").disabled=!machine.missing.length;
    put("nextLoss",machine.missing.length?"Ngày hụt kế tiếp →":"Không có ngày hụt");
    $("daily").replaceChildren(...machine.days.map((d,i)=>row(
      [i,d.open,d.target||"—",d.loaded,d.available,d.request,d.served,d.lost,d.end],d.lost?"miss":"")));
    put("picked","Máy "+id+" · "+pct(machine.rate));
    put("shortText",machine.missing.length?
      "Thiếu "+machine.lost+" bó vào "+(machine.missing.length>1?"các ":"")+"ngày "+machine.missing.join(", ")+
      ". "+machine.trips+" chuyến, nạp "+machine.received+" bó.":
      "Không có ngày hụt. "+machine.trips+" chuyến, nạp "+machine.received+" bó.");
    chart(machine);
  }


  function svg(tag,attributes) {
    const item=document.createElementNS("http://www.w3.org/2000/svg",tag);
    for (const [key,value] of Object.entries(attributes)) item.setAttribute(key,String(value));
    $("plot").append(item);
    return item;
  }

  function chart(machine) {
    const {days}=machine;
    const peak=Math.ceil(Math.max(1,...days.flatMap(d=>[d.request,d.end]))/4)*4;
    const y=v=>160-152*v/peak;
    $("scale").replaceChildren(...[4,3,2,1,0].map(i=>el("span",peak*i/4)));
    $("plot").replaceChildren();
    svg("rect",{x:state.day*50+2,y:0,width:46,height:168,rx:6,class:"selectedDay"});
    for (let i=0;i<=4;++i) svg("line",{x1:0,y1:y(peak*i/4),x2:700,y2:y(peak*i/4),class:"guide"});
    for (const start of [4,7,10]) svg("line",{x1:start*50,x2:start*50,y1:0,y2:165,class:"divider"});
    const points=[];
    const buttons=days.map((d,i)=>{
      const x=i*50+25;
      if (d.served) svg("rect",{x:x-13,y:y(d.served),width:26,height:y(0)-y(d.served),rx:2,class:"served"});
      if (d.lost) svg("rect",{x:x-13,y:y(d.request),width:26,height:y(d.served)-y(d.request),rx:2,class:"unmet"});
      points.push(x+","+y(d.end));
      const item=el("button",i);
      item.type="button";
      item.tabIndex=i===state.day?0:-1;
      const accessible="Ngày "+i+", khách rút được "+d.served+" trên "+d.request+" bó, thiếu "+d.lost+
        ", tồn cuối "+d.end+(d.target?", ghé nạp "+d.loaded+" bó":"");
      item.setAttribute("aria-label",accessible);
      item.setAttribute("aria-pressed",String(i===state.day));
      item.title=accessible;
      item.onclick=()=>chooseDay(i,true);
      item.onkeydown=e=>{
        const next={ArrowLeft:i-1,ArrowRight:i+1,Home:0,End:13}[e.key];
        if (next===undefined) return;
        e.preventDefault();
        chooseDay(Math.max(0,Math.min(13,next)),true);
      };
      return item;
    });
    $("days").replaceChildren(...buttons);
    svg("polyline",{points:points.join(" "),class:"track"});
    days.forEach((d,i)=>{
      const x=i*50+25;
      svg("circle",{cx:x,cy:y(d.end),r:3,class:"endPoint"});
      if (d.target) svg("rect",{x:x-5,y:y(d.end)-5,width:10,height:10,class:"refilled",
        transform:"rotate(45 "+x+" "+y(d.end)+")"});
    });
    $("dayPick").value=String(state.day);
    const t=state.day, d=days[t], start=C.epochs.filter(x=>x<=t).pop();
    put("dayLine","Ngày "+t+" · "+(current().method==="reference"?"Chốt từ đầu kỳ":"Chốt ở ngày "+start)+
      (d.target?" · Ghé, mức đích "+d.target:" · Không ghé")+" · Yêu cầu "+d.request+" bó");
    $("ledger").replaceChildren(...[["Đầu",d.open],["Nạp",d.loaded],["Rút",d.served],["Cuối",d.end],["Thiếu",d.lost]]
      .map(([key,value],i)=>{
        const cell=el("div",undefined,i===4 && value?"short":"");
        cell.append(el("dt",key),el("dd",value));
        return cell;
      }));
    const message=d.lost?"Máy cạn tiền và thiếu "+d.lost+" bó.":
      d.end===0?"Tồn cuối bằng 0, mọi yêu cầu trong ngày vẫn được đáp ứng.":
      d.target && !d.loaded?"Ghé khi đã đủ tiền. Chuyến này vẫn tính phí.":"Đáp ứng đủ, còn "+d.end+" bó sau giao dịch.";
    const other=pair()[1-state.active].machines[machine.id].days[t];
    put("insight",message+" Lịch "+(state.active?"A":"B")+" thiếu "+other.lost+" bó cùng ngày.");
  }

  function chooseDay(day,focus=false) {
    state.day=day;
    chart(current().machines[state.id]);
    if (state.filter==="today") drawMap();
    if (focus) $("days").children[day].focus();
  }

  function chooseMachine(id,focus=false) {
    const m=current().machines[id];
    state.id=id;
    state.day=state.filter==="today"?state.day:(m.missing[0]??m.days.findIndex(d=>d.target));
    if (state.day<0) state.day=0;
    $("machine").value=String(id);
    drawMachine();
    drawMap();
    if (focus) Array.from($("grid").children).find(x=>x.dataset.id===String(id))?.focus();
  }

  function move(event,index) {
    const nodes=Array.from($("grid").children);
    const followingRow=nodes.findIndex(node=>node.offsetTop!==nodes[0].offsetTop);
    const width=followingRow<1?nodes.length:followingRow;
    const destination={ArrowLeft:index-1,ArrowRight:index+1,ArrowUp:index-width,ArrowDown:index+width,
      Home:0,End:nodes.length-1}[event.key];
    if (destination===undefined) return;
    event.preventDefault();
    const i=Math.max(0,Math.min(nodes.length-1,destination));
    nodes[index].tabIndex=-1;
    nodes[i].tabIndex=0;
    nodes[i].focus();
  }

  function drawMap() {
    const {machines}=current();
    const keep=m=>state.filter==="all" || m.group===state.filter ||
      (state.filter==="any" && m.lost>0) || (state.filter==="repeat" && m.missing.length>=3) ||
      (state.filter==="today" && m.days[state.day].lost>0);
    const visible=machines.filter(keep), active=visible.some(m=>m.id===state.id);
    const text=visible.length+" / 180 máy"+(state.filter==="today"?" · ngày "+state.day:"");
    put("count",text+(active?"":" · Máy "+state.id+" nằm ngoài bộ lọc"));
    $("grid").replaceChildren(...visible.map((m,i)=>{
      const b=el("button",m.id,m.group);
      b.type="button";
      b.dataset.id=String(m.id);
      b.tabIndex=(active?m.id===state.id:i===0)?0:-1;
      b.setAttribute("aria-pressed",String(m.id===state.id));
      b.title="Máy "+m.id+" · "+pct(m.rate)+" · thiếu "+m.lost+" bó · "+m.missing.length+" ngày hụt";
      b.setAttribute("aria-label",b.title);
      b.onclick=()=>chooseMachine(m.id,true);
      b.onkeydown=event=>move(event,i);
      return b;
    }));
    if (!visible.length) $("grid").append(el("p","Không có máy thỏa bộ lọc. Thử hiển thị tất cả máy."));
    $("weak").replaceChildren(...M.rank(machines).slice(0,5).map(m=>{
      const b=el("button");
      b.type="button";
      b.append(el("span","Máy "+m.id),el("span",pct(m.rate)));
      b.setAttribute("aria-pressed",String(m.id===state.id));
      b.onclick=()=>{
        chooseMachine(m.id);
        Array.from($("weak").children).find(item=>item.getAttribute("aria-pressed")==="true").focus();
      };
      return b;
    }));
  }


  function compare() {
    const [A,B]=pair(), a=A.score, b=B.score;
    put("costContext",title()+" · 14 ngày");
    $("names").replaceChildren(...[A,B].map((p,i)=>{
      const box=el("div");
      box.append(el("strong",(i?"B":"A")+" · "+p.method),el("p",describe(p.method),"sub"));
      return box;
    }));
    const numberRow=(key,text,strong=false)=>row([text,n(a[key]),n(b[key]),signed(a[key]-b[key])],strong?"sum":"");
    const pointGap=100*(a.fill_rate-b.fill_rate);
    $("metrics").replaceChildren(
      row(["Phục vụ",pct(a.fill_rate),pct(b.fill_rate),signed(pointGap,x=>rate.format(x))+" đpt"],"sum"),
      numberRow("demand_bundles","Bó yêu cầu"),numberRow("served_bundles","Bó khách rút được"),
      numberRow("shortage_bundles","Bó thiếu"),numberRow("below90","Máy dưới 90%"),
      numberRow("machines_short3","Máy hụt ≥ 3 ngày"),numberRow("trips","Chuyến"),
      numberRow("empty_trips","Ghé không nạp"));
    $("costs").replaceChildren(
      numberRow("transport_k","Đi chuyến"),numberRow("holding_k","Giữ tiền"),numberRow("revision_k","Sửa lịch"),
      numberRow("direct_k","Trực tiếp",true),numberRow("shortage_cost_k","Phạt thiếu"),
      numberRow("operating_k","Chi phí chính",true),numberRow("terminal_cost_k","Phạt hụt sàn cuối"),
      numberRow("full_k","Gồm phạt cuối",true));
    const difference=a.operating_k-b.operating_k;
    put("tradeoff","So với B, lịch A "+(pointGap===0?"trả cho khách cùng số bó":
      "trả cho khách "+(pointGap>0?"nhiều":"ít")+" hơn "+n(Math.abs(a.served_bundles-b.served_bundles))+" bó")+
      " và "+(difference===0?"có cùng chi phí chính":
        (difference>0?"tốn thêm ":"tiết kiệm ")+n(Math.abs(difference))+" nghìn đồng chi phí chính")+
      ". Đơn vị đpt là điểm phần trăm.");
    const values=[];
    for (const scene of C.scenes) for (let i=0;i<2;++i) {
      const s=C.summary[scene][state.methods[i]];
      values.push(row([label[scene],i?"B":"A",s.attained+" / 32",pct(s.fill_rate),
        dec.format(s.below90),dec.format(s.operating_k)],scene===state.scene?"sum":""));
    }
    $("total").replaceChildren(...values);
    const passed=C.methods.filter(m=>C.scenes.every(s=>C.summary[s][m].attained>=29)).length;
    put("stop",passed+" / "+C.methods.length+" lịch đạt từ 29 kỳ trên 32 ở cả ba đường cầu. "+
      (passed?"Cần xác nhận riêng trước khi triển khai.":"Chưa lịch nào qua ngưỡng để tiến tới thử nghiệm lớn hơn."));
  }

  function drawStages() {
    const {card,method,score}=current(), fixed=method==="reference", b=card.bound;
    const groups={NQH:"Xét cả ba hướng",N:"Cầu gốc",QH:"Giảm kéo dài hoặc bật tăng",Q:"Tiếp tục thấp",H:"Bật tăng"};
    put("stageContext",caption());
    $("stages").replaceChildren(...card.trace.map((x,i)=>{
      const article=el("article");
      const section=x.day+"–"+(C.epochs[i+1]-1);
      const signals=x.signals?.map(z=>factor.format(z)).join(" / ");
      const caption=x.group?groups[x.group]:fixed?"Giữ lịch đầu kỳ":"Lịch đối chứng";
      article.append(el("h3","Ngày "+section),el("strong",x.used+" chuyến"),
        el("p","Còn "+x.remaining+" trước đoạn"+(x.quota===null?"":" · hạn mức "+x.quota),"sub"),
        el("p",caption),el("p",signals?"Hệ số "+signals:
          fixed?"Đã chốt từ ngày 0":i===0?"Dữ liệu trước kỳ":"Đã thấy đến ngày "+(x.day-1),"sub"));
      return article;
    }));
    const low=data.bank.shift[method].card.trace, high=data.bank.reversal[method].card.trace;
    let text=fixed?"Lịch cố định cả kỳ. Các đoạn chỉ phân chia chuyến để đối chiếu.":
      "Hai đường có cùng tuần thấp đều dùng "+low[2].used+" chuyến ngày 7–9. "+
      "Tới ngày 10, lịch dùng "+low[3].used+" chuyến nếu tiếp tục thấp và "+high[3].used+" nếu bật tăng.";
    if (card.trace[3].signals) text+=" Hai hệ số ở mốc 10 lần lượt ước từ ngày 0–6 và 7–9.";
    put("decision",text);
    $("boundArea").hidden=!b;
    $("bound").replaceChildren();
    if (!b) {
      put("boundLine","Lịch này chưa được tính cận. Chọn một trong ba cặp gợi ý để xem.");
      return;
    }
    const at=b.first_unrecoverable_at;
    const diagnosis=at===null?"Lịch đã đạt mục tiêu.":at===14?
      "Đầu ngày 10 vẫn còn cách đạt. Lịch đã chốt cho đoạn cuối không đạt.":
      "Từ đầu ngày "+at+", ngay cả khi biết trước phần cầu còn lại cũng không thể đạt với 604 chuyến.";
    put("boundLine","Tối đa "+b.required_loss_at_most+" bó thiếu để đạt 98%. Kết quả thiếu "+
      score.shortage_bundles+" bó. "+diagnosis);
    $("bound").replaceChildren(...card.trace.map(({day},i)=>{
      const pass=b.minimum_lost[i]<=b.required_loss_at_most;
      return row([day,b.spent[i],b.least_total_visits[i]??"Vô nghiệm dù bỏ trần",
        b.minimum_lost[i],pass?"Có":"Không"],pass?"":"miss");
    }));
  }

  function download(single) {
    if (!data) return;
    const [a,b]=pair();
    const blob=new Blob([M.csv(a,b,single?state.id:null)],{type:"text/csv;charset=utf-8"});
    const link=el("a"), url=URL.createObjectURL(blob);
    link.href=url;
    link.download=["p13","ky"+pad(state.position),state.scene,a.method,b.method,
      single?"may"+state.id:"180may"].join("_")+".csv";
    document.body.append(link);
    link.click();
    link.remove();
    setTimeout(()=>URL.revokeObjectURL(url),1000);
  }

  function bind() {
    fill("period",C.files.map((_,i)=>[i+1,"Kỳ "+pad(i+1)]));
    fill("scene",C.scenes.map(x=>[x,x==="base"?label[x]:scenario(x)]));
    fill("pair",[...C.pairs.map((pair,i)=>[i,pair.title]),[3,"Tự chọn · 23 lịch"]]);
    for (const id of ["selectA","selectB"]) fill(id,C.methods.map(x=>[x,x]));
    fill("machine",Array.from({length:C.machines},(_,id)=>[id,"Máy "+id]));
    fill("dayPick",Array.from({length:C.days},(_,day)=>[day,"Ngày "+day]));
    fill("filter",filters);
    for (const id of controls) $(id).disabled=false;

    $("period").onchange=()=>{
      const position=Number($("period").value);
      if (!Number.isInteger(position) || position<1 || position>C.periods) return setControls();
      state.position=position;
      load();
    };
    $("retry").onclick=load;
    $("scene").onchange=()=>{
      if (C.scenes.includes($("scene").value)) state.scene=$("scene").value;
      render();
    };
    $("reset").onclick=()=>{
      state=init();
      $("details").open=false;
      load();
    };
    $("pair").onchange=()=>{
      const index=Number($("pair").value);
      if (![0,1,2,3].includes(index)) return setControls();
      state.pair=index;
      if (index<3) state.methods=[C.pairs[index].primary,C.pairs[index].comparison];
      state.active=0;
      render();
    };
    ["selectA","selectB"].forEach((id,i)=>{
      $(id).onchange=()=>{
        const name=$(id).value;
        if (state.pair!==3 || !C.methods.includes(name)) return setControls();
        if (state.methods[1-i]===name) state.methods.reverse();
        else state.methods[i]=name;
        state.active=i;
        render();
      };
    });
    $("swap").onclick=()=>{
      if (state.pair!==3) return;
      state.methods.reverse();
      render();
    };
    ["a","b"].forEach((id,i)=>{
      $(id).onclick=()=>{state.active=i; render();};
    });
    $("machine").onchange=()=>{
      const id=Number($("machine").value);
      if (Number.isInteger(id) && id>=0 && id<C.machines) chooseMachine(id);
    };
    $("filter").onchange=()=>{
      state.filter=$("filter").value;
      drawMap();
    };
    $("nextLoss").onclick=()=>{
      const lost=current().machines[state.id].missing;
      if (lost.length) chooseDay(lost.find(d=>d>state.day)??lost[0]);
    };
    $("dayPick").onchange=()=>{
      const day=Number($("dayPick").value);
      if (Number.isInteger(day) && day>=0 && day<C.days) chooseDay(day);
    };
    $("csvDay").onclick=()=>download(true);
    $("csvMap").onclick=()=>download(false);
    window.AtmLoad=item=>{
      if (pending && document.currentScript===pending.script) {
        pending.count++;
        pending.item=item;
      }
    };
  }

  try {
    C=M.catalog(window.AtmCatalog);
  } catch {
    fail(true);
    return;
  }
  state=init();
  bind();
  load();
})();
