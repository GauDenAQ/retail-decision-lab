/* Score and feasibility read-back for a simulated shift. No solver or data service. */
(function(global) {
  'use strict';
  const methods = {baseline:'Vá lịch cũ', p07:'Phân lại P07', reference:'Theo hạn hẹn', candidate:'Theo thời lượng'};
  const situations = {absence:'Thiếu người', base:'Ca thường', slowdown:'Chậm đồng loạt', cluster:'Chậm theo vùng',
    deadline:'Hai hạn hẹn', locked:'Đang phục vụ', spill:'Kỳ vọng đảo chiều'};
  const reasons = {
    done:'Đã xong trước khi đổi lịch', active:'Đang làm, phải giữ người đang xử lý',
    kept:'Vẫn do người đã hẹn xử lý', new:'Nhận thêm từ hàng chờ', absence:'Người đã hẹn nghỉ giữa ca',
    transfer:'Lịch mới chuyển sang người khác', no_skill:'Không còn người đủ kỹ năng trong vùng',
    no_room:'Không có người phù hợp nào đủ thời gian theo kế hoạch', deferred:'Có người đủ điều kiện nhưng lịch không xếp',
    guard:'Không đủ thời gian an toàn để bắt đầu khi đến lượt'
  };
  const states = {on_time:'Đúng hạn',late:'Trễ hạn',queued:'Còn chờ'};
  const amounts = ['gross','late_fee','owner_fee','change_fee','queue_fee','net'];
  const columns = ('id region skill minutes due value owner booked appointment appointment_end phase '+
    'scheduled start_planned end_planned worker start end reason outcome wait').split(' ').concat(amounts);
  const sum = list => list.reduce((a,b)=>a+b,0);
  function ensure(check, why) { if(!check) throw new Error('Sai dữ liệu ca · '+why); }
  const int = x => Number.isSafeInteger(x) && x>=0;
  function audit(d) {
    ensure(d && d.schema==='shift-assignment/1' && Object.hasOwn(situations,d.scenario),'phiên bản');
    const p=d.problem, n=d.n, h=p.horizon, m=p.staff.length;
    ensure(int(n)&&n>=1&&n<=288&&m>=1&&m<=24&&p.jobs.length===n&&p.prior.length===m,'quy mô');
    ensure(int(p.cut)&&int(h)&&h>p.cut&&h<=1440&&[p.extra,p.change_fee,p.queue_fee,p.late_pct].every(int),'thời gian');
    ensure(d.profile==='gold' ? d.seed===null : int(d.seed)&&d.seed<=2147483647,'hạt');
    const bookings=Array.from({length:n},()=>[null,null,null]);
    p.prior.forEach((route,w)=>{
      let t=0;
      route.forEach(id=>{
        ensure(int(id)&&id<n&&bookings[id][0]===null,'trùng hẹn');
        bookings[id]=[w,t,t+=p.jobs[id].minutes];
      });
    });
    const locks=new Map(p.locked.map(([id,w,t,e])=>[id,{w,t,e}]));
    ensure(locks.size===p.locked.length,'việc đã bắt đầu');
    for(const k of Object.keys(methods)) {
      const a=d.methods[k], b=d.decisions[k];
      ensure(a.items.length===n && a.violations===0 && a.overtime===0,'số hồ sơ');
      ensure([b.nominal,b.ceiling,b.gap,b.expected].every(Number.isSafeInteger)
        && b.gap===b.ceiling-b.nominal && b.gap>=0 && (b.gap===0?'BOUND_MET':'FEASIBLE')===b.status,'cận danh nghĩa');
      const times=p.staff.map(()=>[]), plan=p.staff.map(()=>[]), routes=p.staff.map(()=>[]);
      const queued=new Set(b.queue);
      ensure(queued.size===b.queue.length && b.routes.length===m,'hàng chờ');
      a.items.forEach((x,i)=>{
        const j=p.jobs[i], w=x.worker, f=x.scheduled, done=w!==null, lock=locks.get(i);
        ensure(x.id===i&&j.id===i&&x.owner===j.previous&&['value','minutes','region','due','skill'].every(t=>int(x[t])&&x[t]===j[t]),'định danh');
        ensure(['booked','appointment','appointment_end'].every((t,z)=>x[t]===bookings[i][z]),'lịch cũ');
        ensure(x.phase===(lock?(lock.e===null?'active':'done'):'pending'),'mốc chốt');
        if(lock) ensure(lock.w===w && lock.t===x.start && x.start<p.cut
          && (lock.e===null?x.end>p.cut:lock.e===x.end&&x.end<=p.cut),'đổi việc đã khóa');
        ensure(queued.has(i)===(f===null),'hẹn ngoài lịch');
        if (f!==null) {
          const staff=p.staff[f];
          ensure(int(f)&&f<m&&staff.region===x.region&&staff.skills.includes(x.skill),'kỹ năng');
          ensure(int(x.start_planned)&&x.end_planned>x.start_planned&&x.end_planned<=h,'khung giờ');
          if(!lock) {
            ensure(!p.absent.includes(f)&&x.start_planned>=p.cut,'nghỉ giữa ca');
            routes[f].push([x.start_planned,i]);
          }
          plan[f].push([x.start_planned,x.end_planned]);
        } else ensure(x.start_planned===null && x.end_planned===null,'hồ sơ chưa hẹn');
        if(done) {
          ensure(w===f&&int(x.start)&&int(x.end)&&x.end>x.start&&x.end<=h&&(lock||x.start>=p.cut),'giờ phục vụ');
          times[w].push([x.start,x.end]);
        } else ensure(x.start===null&&x.end===null,'thời gian chờ');
        const outcome=!done?'queued':x.end>j.due?'late':'on_time';
        ensure(x.outcome===outcome&&x.wait===(done?x.start:h)&&Object.hasOwn(reasons,x.reason)
          && (x.reason==='guard')===(f!==null&&!done),'trạng thái');
        const gross=done?j.value:0, late=outcome==='late'?Math.floor(j.value*p.late_pct/100):0;
        const owner=done&&j.previous!==null&&j.previous!==w?j.switch:0;
        const change=x.booked!==null&&x.booked!==w?p.change_fee:0, queue=done?0:p.queue_fee;
        ensure([gross,late,owner,change,queue,gross-late-owner-change-queue].every((v,z)=>v===x[amounts[z]]),'tiền theo hồ sơ');
      });

      ensure(b.queue.every(v=>int(v)&&v<n),'hàng chờ vượt phạm vi');
      const ordered=list=>list.sort((a,b)=>a[0]-b[0]);
      for(let w=0;w<m;w++) {
        for(const ts of [times[w],plan[w]]) ensure(ordered(ts).every(([t],i)=>i===0||ts[i-1][1]<=t),'trùng giờ');
        ensure(a.loads[w]===sum(times[w].map(([s,e])=>e-s)),'phút công');
        ensure(JSON.stringify(ordered(routes[w]).map(t=>t[1]))===JSON.stringify(b.routes[w]),'thứ tự');
      }
      const count=pred=>a.items.filter(pred).length;
      ensure(a.minutes===sum(a.loads) && a.loads.length===m,'tổng tải');
      for(const status of Object.keys(states)) ensure(a[status]===count(x=>x.outcome===status),'số lượng');
      ensure(a.guarded===count(x=>x.reason==='guard') &&
        a.moves===count(x=>x.worker!==null&&x.booked!==null&&x.worker!==x.booked)&&
        a.cancelled===count(x=>x.worker===null&&x.booked!==null)&&
        a.retained===count(x=>x.worker!==null&&x.worker===x.booked)&&
        a.added===count(x=>x.worker!==null&&x.booked===null)&&
        a.switches===count(x=>x.worker!==null&&x.owner!==null&&x.owner!==x.worker),'dịch chuyển');
      const waits=a.items.map(x=>x.wait).sort((x,y)=>x-y);
      for(const pct of [50,95]) {
        const idx=(n-1)*pct, i=Math.floor(idx/100), u=idx%100;
        ensure(a['wait_p'+pct]===(waits[i]*(100-u)+waits[Math.min(n-1,i+1)]*u)/100,'phân vị');
      }
      for(const t of amounts) ensure(sum(a.items.map(x=>x[t]))===a[t==='net'?'score':t],'điểm toàn ca');
    }
    return d;
  }
  function compare(d,primary,ref) {
    const a=d.methods[primary], b=d.methods[ref];
    const rows=a.items.map((x,i)=>{
      const y=b.items[i];
      return {x,y,diff:x.net-y.net,changed:x.worker!==y.worker||x.start!==y.start||x.outcome!==y.outcome};
    });
    return {diff:a.score-b.score,rows,up:sum(rows.map(r=>Math.max(0,r.diff))),
      down:sum(rows.map(r=>Math.min(0,r.diff))),changed:rows.filter(r=>r.changed).length};
  }
  // Stable columns allow Python and browser downloads to be reconciled.
  function csv(d) {
    audit(d);
    const cell=value=>{
      if(value===null) return '';
      if(Number.isSafeInteger(value)) return String(value);
      ensure(typeof value==='string' && /^[a-z][a-z0-9_]*$/.test(value),'dữ liệu xuất');
      return value;
    };
    const header=['seed','scenario','profile','method',...columns].join(',');
    return [header,...Object.keys(methods).flatMap(k=>d.methods[k].items.map(x=>
      [d.seed,d.scenario,d.profile,k,...columns.map(t=>x[t])].map(cell).join(',')))].join('\n')+'\n';
  }
  function promiseKept(x,minutes=30) {
    return x.phase!=='pending'||x.booked===null||
      (x.worker!==null && x.start-x.appointment<=minutes);
  }
  function consequence(d,k,minutes=30,fee=0) {
    ensure(Object.hasOwn(methods,k)&&int(minutes)&&minutes<=120&&int(fee)&&fee<=1000000,'giả định');
    const m=d.methods[k];
    const eligible=m.items.filter(x=>x.phase==='pending'&&x.booked!==null);
    const delayed=eligible.filter(x=>x.worker!==null&&!promiseKept(x,minutes)).length;
    const dropped=eligible.filter(x=>x.worker===null).length;
    const harmed=delayed+dropped;
    return {eligible:eligible.length,delayed,dropped,harmed,adjusted:m.score-fee*harmed};
  }
  const twin = s => s==='slowdown'?'cluster':s==='cluster'?'slowdown':null;
  function unpack(raw,recipe) {
    const {requested,records}=JSON.parse(raw);
    const {scenario,profile,seed}=recipe;
    const other=twin(scenario);
    ensure(requested===scenario && Object.hasOwn(records,scenario) &&
      Object.keys(records).length===(other?2:1),'ca yêu cầu');
    for(const s of [scenario,other].filter(Boolean)){
      const r=audit(records[s]);
      ensure(r.scenario===s && r.seed===seed && r.profile===profile,'ca khác');
      if(s!==scenario) for(const k of ['input_hash','decisions_hash','decisions','problem','proof','diagnostics']){
        ensure(Object.hasOwn(r,k) && JSON.stringify(r[k])===JSON.stringify(records[scenario][k]),'lệch lịch');
      }
    }
    return records;
  }
  function snapshot(samples,key) {
    const record=JSON.parse(samples[key]);
    const other=twin(record.scenario);
    // Join the original numeric tokens, including Python decimals such as 5.0.
    const piece=(s,data)=>JSON.stringify(s)+':'+data;
    const raw='{"requested":'+JSON.stringify(record.scenario)+',"records":{'+
      piece(record.scenario,samples[key])+(other?','+piece(other,samples[record.profile+'-'+other]):'')+'}}';
    unpack(raw,record);
    return raw;
  }
  const lib={unpack,snapshot,twin,methods,situations,reasons,states,audit,compare,csv,promiseKept,consequence};
  if(typeof module!=='undefined' && module.exports) module.exports=lib;
  else global.ShiftRead=lib;
})(typeof window==='undefined'?null:window);
