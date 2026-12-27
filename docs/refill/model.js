/* P13 · Phát lại sổ ATM, không gọi bộ lập lịch hay dùng API mạng. */
(function (root, factory) {
  "use strict";
  const model = factory();
  if (typeof module === "object" && module.exports) module.exports = model;
  else root.RefillModel = model;
})(globalThis, function () {
  "use strict";

  const hash = "2584480f9fa1ad0a1be03dc0f0e50519f6d7efff8b4cb548db4b572a8d940fe9";
  const notice = "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận";
  const epochs = [0,4,7,10,14];
  const scenes = ["base","reversal","shift"];
  const primary = "p180-w75-c1-s1", comparison = "p180-w75-c0-s0";
  const factors = [comparison, "p180-w75-c0-s1", "p180-w75-c1-s0", primary];
  const methods = ["reference","premium","shield","reserve",
    ...[72,180].flatMap(p => ["locked","full","joint","block","menu"].map(s => s+"-"+p+"-150")),
    ...factors, "p72-w50-c1-s1","p180-w25-c1-s1","p180-w50-c1-s1","p360-w50-c1-s1","p600-w70-c1-s1"];

  function guard(ok, message="Dữ liệu kỳ không hợp lệ") {
    if (!ok) throw new Error(message);
  }
  const integer = (x, hi=1e6) => Number.isSafeInteger(x) && x >= 0 && x <= hi;
  const list = (array, n) => Array.isArray(array) && array.length === n;
  const same = (a,b) => JSON.stringify(a) === JSON.stringify(b);
  const current = d => d && d.version === "p13.v1" && d.hash === hash && d.notice === notice;
  const ratio = (delivered,requested) => requested ? delivered/requested : null;

  function catalog(c) {
    guard(current(c) && c.periods === 32 && c.machines === 180 && c.days === 14 && c.visits === 604 &&
      same(c.epochs,epochs) && same(c.methods,methods) && same(c.scenes,scenes) &&
      c.primary === primary && c.comparison === comparison && list(c.pairs,3) &&
      c.pairs.every((p,i)=>p.primary === primary && p.comparison === factors[i] && typeof p.title === "string") &&
      list(c.files,32) && c.files.every((s,i)=>s === "p"+String(i+1).padStart(2,"0")+".js"),
      "Danh mục P13 bị thiếu hoặc sai phiên bản");
    for (const scene of scenes) for (const method of methods) {
      const s = c.summary[scene][method];
      guard(integer(s.attained,32) && integer(s.empty_trips,604*32) &&
        [s.fill_rate,s.below90,s.operating_k,s.full_k].every(x=>Number.isFinite(x) && x>=0) &&
        s.fill_rate<=1 && s.below90<=180 && s.full_k>=s.operating_k, "Bảng 32 kỳ bị sai");
    }
    return c;
  }

  function group(request,served) {
    guard(integer(request,14e6) && integer(served,request));
    if (!request) return "none";
    if (10*served < 9*request) return "low";
    return 50*served >= 49*request ? "high" : "mid";
  }

  function step(open,target,request) {
    const available = Math.max(open,target);
    const loaded = available-open, served = Math.min(available,request);
    return {target,open,loaded,available,request,served,lost:request-served,end:available-served};
  }

  function machine(id,initial,targets,requests) {
    let open=initial, served=0, request=0, trips=0, empty=0, held=0, received=0;
    const missing=[], days=[];
    for (let d=0; d<14; ++d) {
      const line = step(open,targets[d],requests[d]);
      days.push(line);
      served+=line.served;
      request+=line.request;
      held+=line.end;
      received+=line.loaded;
      if (line.target) ++trips;
      if (line.target && !line.loaded) ++empty;
      if (line.lost) missing.push(d);
      open=line.end;
    }
    return {id,days,request,served,trips,received,empty,held,missing,lost:request-served,
      end:open,rate:ratio(served,request),group:group(request,served)};
  }

  function validateTrace(card, counts, method) {
    let remaining=604;
    const legacy = methods.indexOf(method)<14;
    const groups=[["NQH"],["N","QH"],["N","QH","H"],["N","H","Q"]];
    guard(list(card.trace,4));
    for (let t=0;t<4;++t) {
      const x=card.trace[t];
      guard(x.day===epochs[t] && x.remaining===remaining && x.used===counts[t]);
      if (legacy) guard(x.quota===null && x.group===null && x.signals===null);
      else guard(integer(x.quota,remaining) && x.used<=x.quota && groups[t].includes(x.group) &&
          list(x.signals,[0,1,1,2][t]) && x.signals.every(z=>Number.isFinite(z) && z>=0));
      remaining-=x.used;
    }
  }

  function validateBound(card, method) {
    const b=card.bound, s=card.score;
    if (!factors.includes(method)) return guard(b===null);
    const limit=Math.floor(s.demand_bundles/50);
    guard(b && list(b.minimum_lost,5) && b.required_loss_at_most===limit &&
      b.minimum_lost.every((x,i,a)=>integer(x,s.shortage_bundles) && (!i || a[i-1]<=x)) &&
      b.minimum_lost[4]===s.shortage_bundles &&
      b.first_unrecoverable_at===(epochs.find((_,i)=>b.minimum_lost[i]>limit)??null) &&
      list(b.physical_lost,4) && list(b.spent,4) && list(b.least_total_visits,4));
    for (let i=0;i<4;++i) {
      const minimum=b.least_total_visits[i];
      guard(b.spent[i]===604-card.trace[i].remaining && integer(b.physical_lost[i],b.minimum_lost[i]) &&
        (minimum===null ? b.physical_lost[i]>limit :
          integer(minimum,14*180) && minimum>=b.spent[i] && b.physical_lost[i]<=limit &&
            (minimum<=604)===(b.minimum_lost[i]<=limit)));
    }
  }

  function replay(period,scene,method) {
    guard(methods.includes(method) && scenes.includes(scene));
    const panel=period.scenes[scene], card=panel.methods[method];
    guard(integer(card.schedule,period.schedules.length-1) && /^[a-f0-9]{64}$/.test(card.decision_hash));
    const visits=period.schedules[card.schedule], counts=[0,0,0,0];
    guard(Array.isArray(visits) && visits.length<=604);
    const targets=Array.from({length:180},()=>new Int32Array(14));
    for (const assignment of visits) {
      guard(list(assignment,3));
      const [id,day,target]=assignment;
      guard(integer(id,179) && integer(day,13) && integer(target,period.capacity[id]) &&
        target>0 && targets[id][day]===0, "Chuyến trùng hoặc sai giới hạn");
      targets[id][day]=target;
      ++counts[day<4?0:day<7?1:day<10?2:3];
    }
    validateTrace(card,counts,method);
    const machines=targets.map((row,id)=>machine(id,period.initial[id],row,panel.demand[id]));
    const sum=fn=>machines.reduce((total,m)=>total+fn(m),0);
    const request=sum(m=>m.request), served=sum(m=>m.served), lost=request-served;
    guard(request>0);
    const trip=visits.length*25, hold=sum(m=>m.held), revisions=method==="reference"?0:300;
    const gap=sum(m=>Math.max(0,period.terminal[m.id]-m.end));
    const direct=trip+hold+revisions, operating=direct+12*lost;
    const scores=machines.map(x=>x.rate).filter(x=>x!==null).sort((a,b)=>a-b);
    const tail=scores.slice(0,Math.ceil(scores.length/10));
    const range=(start,end)=>sum(m=>m.days.slice(start,end).reduce((s,d)=>s+d.lost,0));
    const expected={
      trips:visits.length,trips4:counts[0],trips7:counts[0]+counts[1],empty_trips:sum(m=>m.empty),
      demand_bundles:request,served_bundles:served,shortage_bundles:lost,fill_rate:served/request,
      met:50*served>=49*request,below90:sum(m=>Number(m.group==="low")),
      machines_short3:sum(m=>Number(m.missing.length>=3)),max_machine_lost:Math.max(...machines.map(m=>m.lost)),
      worst_machine:scores[0],worst_decile:tail.reduce((s,x)=>s+x,0)/tail.length,
      lost4:range(0,4),lost7:range(0,7),lost7to9:range(7,10),
      transport_k:trip,holding_k:hold,revision_k:revisions,shortage_cost_k:12*lost,terminal_cost_k:12*gap,
      direct_k:direct,operating_k:operating,full_k:operating+12*gap,
    };
    for (const [key,value] of Object.entries(expected)) {
      const actual=card.score[key];
      guard(actual===value || (["fill_rate","worst_machine","worst_decile"].includes(key) &&
        Number.isFinite(actual) && Math.abs(actual-value)<=1e-12), "Sổ không khớp "+key);
    }
    validateBound(card,method);
    return {method,scene,card,machines,score:expected,position:period.position};
  }


  function load(period,position) {
    guard(current(period) && integer(position,32) && position>0 && period.position===position,
      "Sai kỳ hoặc sai phiên bản");
    guard(list(period.capacity,180) && list(period.initial,180) && list(period.terminal,180) &&
      period.capacity.every((x,i)=>integer(x) && x>0 && integer(period.initial[i],x) && integer(period.terminal[i],x)) &&
      Array.isArray(period.schedules) && period.schedules.length<=69);
    for (const scene of scenes) {
      const requests=period.scenes[scene].demand;
      guard(list(requests,180) && requests.every(row=>list(row,14) && row.every(x=>integer(x))));
    }
    const {shift,reversal}=period.scenes;
    guard(shift.demand.every((row,i)=>same(row.slice(0,7),reversal.demand[i].slice(0,7))));
    const used=new Map();
    const bank={};
    for (const scene of scenes) {
      bank[scene]={};
      for (const method of methods) {
        const result=replay(period,scene,method);
        bank[scene][method]=result;
        const {schedule,decision_hash}=result.card;
        guard(!used.has(schedule) || used.get(schedule)===decision_hash);
        used.set(schedule,decision_hash);
      }
    }
    guard(used.size===period.schedules.length && new Set(used.values()).size===used.size);
    for (const method of methods) {
      const l=shift.methods[method], r=reversal.methods[method];
      const prefix=x=>period.schedules[x.schedule].filter(([,d])=>d<10);
      guard(same(prefix(l),prefix(r)) && same(l.trace.slice(0,3),r.trace.slice(0,3)),
        "Hai đường cầu đổi lịch quá sớm");
    }
    return {period,bank};
  }

  function rank(machines) {
    return machines.filter(x=>x.request>0).sort((a,b)=>
      a.served*b.request-b.served*a.request || b.lost-a.lost || a.id-b.id);
  }

  function csv(a,b,id=null) {
    guard(a.position===b.position && a.scene===b.scene && a.method!==b.method);
    guard(id===null || integer(id,179));
    const fields=id===null ?
      ["Yêu cầu","Khách rút được","Thiếu","Ngày hụt (số ngày)","Chuyến","Ghé không nạp","Nạp","Tồn cuối kỳ"] :
      ["Ngày","Đầu ngày","Mức đích (0 nếu không ghé)","Nạp","Khả dụng","Yêu cầu","Khách rút được","Thiếu","Cuối ngày"];
    const rows=[["Kỳ","Đường cầu","Lịch","Phương pháp","Máy",...fields,"Đơn vị lượng","Thông báo"]];
    for (const [letter,p] of [["A",a],["B",b]]) {
      guard(methods.includes(p.method) && scenes.includes(p.scene) && integer(p.position,32));
      const prefix=[p.position,p.scene,letter,p.method];
      if (id===null) {
        for (const m of p.machines) rows.push([...prefix,m.id,m.request,m.served,m.lost,
          m.missing.length,m.trips,m.empty,m.received,m.end,"bó",notice]);
      } else {
        p.machines[id].days.forEach((d,i)=>rows.push([...prefix,id,i,d.open,d.target,d.loaded,
          d.available,d.request,d.served,d.lost,d.end,"bó",notice]));
      }
    }
    return "\ufeff"+rows.map(row=>row.map(cell=>'"'+String(cell).replaceAll('"','""')+'"').join(",")).join("\r\n")+"\r\n";
  }

  return Object.freeze({catalog,load,group,step,rank,csv,notice});
});
