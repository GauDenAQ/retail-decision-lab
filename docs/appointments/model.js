/* Pricing arithmetic. Recommendations accept a menu, never a realization or scenario code. */
((root) => {
  "use strict";
  const names = {reference:"Theo hạn hẹn", candidate:"Theo thời lượng", p07:"Phân lại P07", baseline:"Vá lịch cũ"};
  const rules = {R:"Thận trọng", I:"Nhiễu độc lập", C:"Nhiễu chung vùng"};
  const scenes = {absence:"Thiếu người", base:"Ca thường", slowdown:"Chậm thêm 5 phút"};
  const outcomes = {absence:"Thiếu người",base:"Ca thường",slowdown:"Chậm · nhiễu độc lập",cluster:"Chậm · nhiễu chung vùng"};
  const order = Object.keys(names), delays = [0,15,30,45,60], laws = ["I","C"];
  const MAX = 20000000;
  const own = (o,k) => Object.hasOwn(o,k);
  const must = flag => { if (!flag) throw Error("Dữ liệu hoặc lựa chọn không hợp lệ"); };
  const nonnegative = n => Number.isSafeInteger(n) && n>=0;
  function amount(value) {
    if(typeof value!=="string" || !/^(?:0|[1-9]\d{0,7})$/.test(value) || +value>MAX) return null;
    return +value;
  }
  function rational(text) {
    must(typeof text==="string" && /^-?\d{1,32}(\/[1-9]\d{0,31})?$/.test(text));
    const [p,q=1n] = text.split("/").map(t=>BigInt(t));
    return [p,q];
  }
  const number = r => Number(r[0])/Number(r[1]);
  const approx = text => number(rational(text));
  const diff = (a,b) => [a[0]*b[1]-b[0]*a[1],a[1]*b[1]];
  const sign = a => a[0]===0n ? 0 : a[0]>0n ? 1 : -1;
  const compare = (a,b) => sign(diff(a,b));
  const priced = (x,cost,fee) => diff(x,[cost[0]*BigInt(fee),cost[1]]);
  function load(data) {
    must(data && data.version==="appointment-cost/1" && data.unit==="đồng mô phỏng / ca");
    must(data.delays.join()===delays.join() && data.methods.join()===order.join() &&
      data.fees.join()==="0,6000,14000" && data.laws.join()==="I,C" && data.rules.join()==="I,C,R");
    const seeds = Object.keys(data.menus);
    must(seeds.length===30 && seeds.every((s,i)=>s===String(19701+i)));
    const hashes = new Set();
    for (const groups of Object.values(data.menus)) {
      must(Object.keys(groups).length===3);
      for (const s of Object.keys(scenes)) {
        const m=groups[s];
        must(m && Object.keys(m).sort().join()==="cohort,plans,rules,visible_hash" &&
          nonnegative(m.cohort) && m.cohort<=144 && /^[0-9a-f]{64}$/.test(m.visible_hash));
        hashes.add(m.visible_hash);
        for (const k of order) for (const law of laws) {
          const p=m.plans[k][law];
          rational(p.score);
          let previous=[BigInt(m.cohort),1n];
          const cancelled=rational(p.cancelled);
          must(sign(cancelled)>=0 && p.bad.length===5 && p.delayed.length===5);
          for (let i=0;i<5;i++) {
            const bad=rational(p.bad[i]);
            const late=rational(p.delayed[i]);
            must(sign(late)>=0 && compare(diff(bad,cancelled),late)===0 && compare(previous,bad)>=0);
            previous=bad;
          }
        }
        for (const rule of Object.keys(rules)) {
          const all=m.rules[rule];
          must(all.segments.length===5 && all.selected.length===5);
          for (const parts of all.segments) {
            must(parts[0].at==="0");
            let previous=[-1n,1n];
            for (const x of parts) {
              const value=rational(x.at);
              must(compare(previous,value)<0 && own(names,x.point) && own(names,x.after) &&
                x.tied[0]===x.point && x.after_tied[0]===x.after && laws.includes(x.active) &&
                laws.includes(x.after_active));
              previous=value;
            }
          }
        }
      }
    }
    must(hashes.size===90);
    return seeds;
  }
  function point(parts,fee) {
    const value=[BigInt(fee),1n];
    for(let i=parts.length-1;i>=0;i--) {
      const q=parts[i], d=compare(value,rational(q.at));
      if(d===0) return {key:q.point, tied:q.tied, active:q.active};
      if(d>0) return {key:q.after, tied:q.after_tied, active:q.after_active};
    }
    throw Error("Thiếu mốc 0");
  }
  function forecast(menu,h,fee,rule) {
    const idx=delays.indexOf(h);
    must(idx>=0 && nonnegative(fee) && fee<=MAX && own(rules,rule));
    const choices={}, top={};
    let best=null, selected=null, tied=[];
    for (const k of order) {
      const target=choices[k]={};
      for (const law of laws) {
        const values=menu.plans[k][law];
        const score=rational(values.score), count=rational(values.bad[idx]);
        const utility=priced(score,count,fee);
        const gain=diff(utility,k==="reference"?utility:choices.reference[law].exact);
        target[law]={score:number(score), count:number(count), utility:number(utility), gain:number(gain),
          exact:utility, delta:gain, cancelled:approx(values.cancelled), delayed:approx(values.delayed[idx])};
        if (!top[law] || compare(utility,top[law].exact)>0) top[law]={key:k,exact:utility,utility:number(utility)};
      }
      const active=rule==="R" ? (compare(target.I.delta,target.C.delta)<=0?"I":"C") : rule;
      const v=target[active].delta;
      target.active=active;
      target.advantage=number(v);
      if (best===null || compare(v,best)>0) {best=v; selected=k; tied=[k];}
      else if(compare(v,best)===0) tied.push(k);
    }
    const parts=menu.rules[rule].segments[idx], confirmed=point(parts,fee);
    must(confirmed.key===selected && confirmed.tied.join()===tied.join() &&
      confirmed.active===choices[selected].active && sign(best)>=0);
    const col=[0,6000,14000].indexOf(fee);
    if(col>=0) must(selected===menu.rules[rule].selected[idx][col]);
    return {selected, choices, top, parts, fee, rule, h, idx, tied,
      advantage:number(best), active:confirmed.active};
  }
  function effect(menu,h,rule,fee,k) {
    const idx=delays.indexOf(h);
    const line=law=>{
      const a=menu.plans[k][law], b=menu.plans.reference[law];
      return (approx(a.score)-approx(b.score)) - fee*(approx(a.bad[idx])-approx(b.bad[idx]));
    };
    return rule==="R" ? Math.min(line("I"),line("C")) : line(rule);
  }
  function graph(menu,plan,extent) {
    must(nonnegative(extent) && extent>0 && extent<=MAX && extent>=plan.fee);
    const {parts,h,rule}=plan;
    const blocks=[];
    for (let i=0;i<parts.length;i++) {
      const current=parts[i], start=approx(current.at);
      if(start>=extent) break;
      const end=i+1<parts.length?Math.min(approx(parts[i+1].at),extent):extent;
      const value=p=>Math.max(0,effect(menu,h,rule,p,current.after));
      blocks.push({from:start,to:end,key:current.after,a:value(start),b:value(end)});
    }
    return blocks;
  }
  function crossings(parts) {
    const rows=[];
    for(let i=0;i<parts.length;i++) {
      const part=parts[i], prior=i ? parts[i-1].after : part.point;
      if(prior===part.point && prior===part.after) continue;
      const [a,b]=rational(part.at);
      rows.push({exact:part.at, at:number([a,b]), before:a===0n?0:Number((a-1n)/b), after:Number(a/b)+1,
        from:prior, to:part.after, point:part.point, integer:a%b===0n});
    }
    return rows;
  }
  function realized(plan,menu,raw,law) {
    must(laws.includes(law));
    const all={};
    let upper=-Infinity, best=null;
    for(const k of order) {
      const x=raw[k], count=x.bad[plan.idx], late=x.delayed[plan.idx];
      must(Number.isSafeInteger(x.score) && nonnegative(count) && count<=menu.cohort &&
        nonnegative(late) && nonnegative(x.cancelled) && count===late+x.cancelled);
      const utility=x.score-plan.fee*count;
      must(Number.isSafeInteger(utility));
      all[k]={score:x.score, count, late, cancelled:x.cancelled, utility};
      if(utility>upper){upper=utility;best=k;}
    }
    for(const k of order) {
      const row=all[k], expected=plan.choices[k][law];
      row.cash=row.score-all.reference.score;
      row.extra=row.count-all.reference.count;
      row.gain=row.utility-all.reference.utility;
      row.gap=upper-row.utility;
      row.modelGap=number(diff(plan.top[law].exact,expected.exact));
      row.forecast=expected.gain;
    }
    return {all,best,upper,law,top:plan.top[law],chosen:all[plan.selected]};
  }


  function panel(data,shown,signal,scene,h,fee,rule) {
    must(own(scenes,signal) && (scene===signal || (scene==="cluster" && signal==="slowdown")) &&
      data.version===shown.version && data.source_sha256===shown.source_sha256);
    const law=scene==="cluster"?"C":"I";
    const totals={gain:0,extra:0,cash:0,forecast:0,count:0,refBad:0,cohort:0,modelGap:0,gap:0};
    const counts={wins:0,losses:0,ties:0};
    const rows=[];
    for(const [seed,signals] of Object.entries(data.menus)) {
      const m=signals[signal], plan=forecast(m,h,fee,rule);
      const report=realized(plan,m,shown.results[seed][scene],law);
      const row={seed,key:plan.selected,...report.chosen,refBad:report.all.reference.count,cohort:m.cohort};
      rows.push(row);
      counts[row.gain>0?"wins":row.gain<0?"losses":"ties"]++;
      for (const k of Object.keys(totals)) totals[k]+=row[k];
    }
    must(rows.length===30);
    return {rows,counts,totals,law};
  }
  const predicates={
    all:()=>true, loss:r=>r.gain<0, win:r=>r.gain>0, tie:r=>r.gain===0,
    trade:r=>r.cash>0 && r.extra>0, reverse:r=>r.forecast*r.gain<0
  };
  function filter(rows,key) {
    must(own(predicates,key));
    return rows.filter(predicates[key]);
  }
  root.AppointmentMath=Object.freeze({names,order,delays,laws,rules,scenes,outcomes,MAX,
    amount,load,forecast,realized,point,graph,crossings,panel,filter});
})(globalThis);
