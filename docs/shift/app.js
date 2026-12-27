(() => {
  'use strict';
  const $=id=>document.getElementById(id);
  const {methods,situations,reasons,states,audit,compare,csv,unpack,snapshot,twin}=window.ShiftRead;
  const locale=new Intl.NumberFormat('vi-VN',{maximumFractionDigits:3});
  const vn=v=>locale.format(v).replace('-','−'), cash=v=>vn(v/1000), delta=v=>(v>0?'+':'')+cash(v);
  const code=i=>'HS'+String(i).padStart(3,'0'), person=i=>i===null?'—':'NV'+String(i).padStart(2,'0');
  const assignment=(j,t,e)=>j===null?'—':person(j)+' · '+t+'–'+e;
  const hint=(v)=>v>0?'up':v<0?'down':'';
  const addOption=(id,value,label)=>$(id).add(new Option(label,value));
  const names=Object.keys(methods);
  const available=['absence','base','slowdown','cluster'];
  let d, report, a='candidate', b='baseline', mode='actual', page=0, picked=0, active='small-absence', busy=false;
  const cases=new Map();
  const packages=new Map();
  const sibling=()=>active.startsWith('live-')?'live-'+twin(d.scenario):d.profile+'-'+twin(d.scenario);
  function pairButton(){
    const other=twin(d.scenario);
    $('paired').hidden=!other;
    $('paired').disabled=busy||!other;
    $('paired').textContent=other?'Giữ lịch, xem '+situations[other].toLowerCase()+' →':'';
    $('evidence').textContent=other?'Tải hai ca · JSON ↓':'Tải một ca · JSON ↓';
  }
  const size=10;
  function note(text,error=false) {
    $('status').textContent=text;
    $('status').className=error?'error':'';
  }
  function load(key) {
    try {d=audit(cases.get(key));}
    catch {note('Không đọc được ca. Chọn lại một mẫu còn đủ sổ và lịch.',true);$('result').hidden=true;$('download').disabled=$('evidence').disabled=true;$('paired').hidden=true;return;}
    active=key;
    $('sample').value=key;
    $('person').replaceChildren();
    addOption('person','all','Tất cả');
    addOption('person','waiting','Chưa phục vụ');
    d.problem.staff.forEach((s,i)=>addOption('person',i,person(i)+' · Vùng '+s.region));
    $('download').disabled=$('evidence').disabled=false;
    pairButton();
    $('result').hidden=false;
    const seed=d.seed===null?'Ví dụ tính tay':'Hạt '+d.seed;
    note([active.startsWith('live-')?'Vừa tính trên máy':'Mẫu đã chấm',situations[d.scenario],seed,
      d.n+' hồ sơ',d.problem.staff.length+' người',d.problem.horizon+' phút'].join('  ·  '));
    $('origin').textContent=seed+' · Dấu SHA-256 của đầu vào '+d.input_hash+' · Dấu quyết định '+d.decisions_hash;
    $('origin').title='Có thể đối chiếu khi chuyển giữa hai ca chậm cùng hạt và quy mô.';
    refresh();
  }
  function refresh() {
    $('methodA').value=a;
    $('methodB').value=b;
    report=compare(d,a,b);
    const x=d.methods[a], p=d.problem;
    const ranked=report.rows.slice().sort((i,j)=>Math.abs(j.diff)-Math.abs(i.diff)||i.x.id-j.x.id);
    picked=ranked[0].x.id;
    $('headline').innerHTML='<p class="brow">Chênh lệch cả ca</p><strong>'+delta(report.diff)+' <i>nghìn đồng</i></strong>'+
      '<p>'+methods[a]+' trừ '+methods[b]+' · '+report.changed+'/'+d.n+' hồ sơ khác người, giờ bắt đầu hoặc kết quả.</p>'+
      '<div class="figures">'+[['Đúng hạn',x.on_time],['Trễ hạn',x.late],['Còn chờ',x.queued]].map(([k,v])=>'<span><b>'+v+'</b>'+k+'</span>').join('')+'</div>';
    const story={
      deadline:'Thứ tự quyết định hồ sơ nào bị trừ phí trễ. Thử tính điểm khi đổi chỗ hai lượt.',
      locked:'Người nghỉ giữa ca vẫn phải hoàn thành hồ sơ đang xử lý. Một việc đã xong cũng không được chuyển.',
      spill:'So hai lịch theo thời lượng và P07. Hãy mở bảng dự kiến bên dưới. Kỳ vọng cao hơn vẫn có thể cho kết quả thấp hơn trong một ca.',
      base:'Tất cả tiếp tục làm việc. Đổi người có thể giảm trễ hẹn và phát sinh phí.',
      absence:'Người nghỉ không nhận việc mới. Kiểm tra việc đã hẹn nào phải đổi người hoặc còn chờ.',
      slowdown:'Thêm 5 phút dự kiến cho mỗi việc chưa bắt đầu. Khi chấm, thời lượng biến động độc lập.',
      cluster:'Giữ lịch như ca chậm đồng loạt cùng hạt. Khi chấm, thời lượng của các việc cùng vùng cùng biến động.'
    };
    $('context').innerHTML='<p class="brow">Chốt tại phút '+p.cut+' / '+p.horizon+'</p><strong>'+p.locked.length+' việc đã khóa</strong>'+
      '<p>'+story[d.scenario]+'</p><p>'+(p.absent.length?'Nghỉ sau việc dở · '+p.absent.map(person).join(', '):'Không ai nghỉ giữa ca')+'</p>';
    summary();
    sensitivity();
    chart();
    reset();
  }
  function summary() {
    const table=(labels,values)=>'<thead><tr>'+labels.map(t=>'<th scope="col">'+t+'</th>').join('')+'</tr></thead><tbody>'+
      [a,b,...names.filter(k=>k!==a&&k!==b)].map(k=>'<tr class="'+(k===a?'main':k===b?'other':'')+'"><th scope="row">'+methods[k]+(k===a?'<small>Đang xem</small>':k===b?'<small>Đối chứng</small>':'')+
      '</th>'+values(k).map(x=>'<td>'+x+'</td>').join('')+'</tr>').join('')+'</tbody>';
    $('comparison').innerHTML=table(['Lịch','Ròng','Giá trị','Trễ','Khác chủ','Đổi hẹn','Chờ','Đúng hạn','Còn chờ','P95 chờ¹'],k=>{
      const x=d.methods[k];return ['<b>'+cash(x.score)+'</b>',cash(x.gross),...['late_fee','owner_fee','change_fee','queue_fee'].map(f=>cash(-x[f]||0)),x.on_time,x.queued,vn(x.wait_p95)+'′'];
    });
    const x=d.methods[a];
    $('balance').innerHTML='<p><b>'+methods[a]+'</b> · '+x.moves+' hồ sơ đổi người đã hẹn, '+x.cancelled+' hẹn chưa phục vụ, '+x.added+' lượt nhận thêm. '+
      x.guarded+' trong '+x.queued+' hồ sơ chờ bị chặn lúc tới lượt.</p><p>So với '+methods[b]+', các hồ sơ được thêm điểm cộng lại '+delta(report.up)+
      ', các hồ sơ bị giảm cộng lại '+delta(report.down)+' nghìn đồng.</p><p>¹ P95 là phân vị 95% số phút chờ. Khác chủ tính theo người quản lý quan hệ. Đổi hẹn gồm chuyển người hoặc bỏ lượt đã hẹn.</p>';
    $('bounds').innerHTML=table(['Lịch','Danh nghĩa','Cận trên','Khoảng cận','Kỳ vọng độc lập'],k=>{
      const x=d.decisions[k];return [x.nominal,x.ceiling,x.gap,x.expected].map(cash);
    });
  }

  const colors={locked:['#435c68','Đã khóa'],normal:['#146558','Giữ người hẹn'],moved:['#3157a6','Đổi người'],added:['#744699','Nhận thêm'],late:['#ab3c24','Trễ hạn'],booked:['#486774','Giờ đã hẹn']};
  const shown=x=>mode==='actual'?[x.worker,x.start,x.end]:mode==='plan'?[x.scheduled,x.start_planned,x.end_planned]:[x.booked,x.appointment,x.appointment_end];
  function category(x) {
    if(mode==='original')return 'booked';
    if(mode==='actual'&&x.outcome==='late')return 'late';
    if(x.phase!=='pending')return 'locked';
    if(x.booked===null)return 'added';
    return x.booked===x.scheduled?'normal':'moved';
  }
  function chart() {
    document.querySelectorAll('[data-mode]').forEach(el=>el.setAttribute('aria-pressed',String(el.dataset.mode===mode)));
    const p=d.problem, W=1050, X=123, dx=913/p.horizon, Y=44, rowH=42, H=Y+p.staff.length*rowH;
    const px=t=>(X+dx*t).toFixed(2);
    const nTicks=p.horizon>=180?6:4;
    let svg='<svg viewBox="0 0 '+W+' '+H+'" aria-label="Thời gian phục vụ theo từng nhân viên" role="group">';
    for(let i=0;i<=nTicks;i++) {
      const t=Math.round(i*p.horizon/nTicks), x=px(t);
      svg+='<line x1="'+x+'" x2="'+x+'" y1="32" y2="'+H+'" stroke="#dce6df"/>';
      if(Math.abs(t-p.cut)*dx>36) svg+='<text x="'+x+'" y="23" text-anchor="'+(i===nTicks?'end':'middle')+'">'+t+'</text>';
    }
    const groups=p.staff.map(()=>[]);
    for(const x of d.methods[a].items) {
      const [w,t,e]=shown(x);
      if(w!==null)groups[w].push({x,t,e});
    }
    $('lineHelp').textContent=({
      original:'Giờ hẹn từ đầu ca, trước khi biết biến động. Hai lịch so sánh dùng cùng đầu vào.',
      plan:'Lịch dự kiến khi chốt lại. Việc đang làm được giữ đến thời điểm kết thúc muộn nhất.',
      actual:'Giờ xử lý sau mô phỏng. Hồ sơ còn chờ chỉ xuất hiện trong sổ bên dưới.'
    })[mode]+' Chọn một ô để đối chiếu hai lịch. Thời gian tính bằng phút từ đầu ca.';
    const used=new Set();
    groups.forEach((jobs,j)=>{
      const y=Y+j*rowH;
      svg+='<line x1="0" x2="'+W+'" y1="'+(y-3)+'" y2="'+(y-3)+'" stroke="#dce6df"/>';
      svg+='<text x="8" y="'+(y+19)+'">'+person(j)+' · '+(p.absent.includes(j)&&mode!=='original'?'Nghỉ':'V'+p.staff[j].region)+'</text>';
      jobs.sort((a,b)=>a.t-b.t).forEach(({x,t,e})=>{
        const width=Math.max((e-t)*dx-2,1), group=category(x);
        used.add(group);
        const title=code(x.id)+' · '+person(j)+' · phút '+t+'–'+e+' · '+colors[group][1];
        svg+='<g role="button" class="job'+(picked===x.id?' current':'')+'" tabindex="0" aria-label="'+title+'" data-job="'+x.id+'"><title>'+title+'</title>'+
          '<rect rx="4" x="'+px(t)+'" width="'+width.toFixed(2)+'" y="'+(y+1)+'" height="30" fill="'+colors[group][0]+'"/>'+
          (width>String(x.id).length*8+5?'<text x="'+px((e+t)/2)+'" y="'+(y+21)+'" text-anchor="middle" fill="white">'+x.id+'</text>':'')+'</g>';
      });
    });
    svg+='<text x="8" y="23">Phút</text><text x="'+px(p.cut)+'" y="23" text-anchor="middle">Chốt '+p.cut+'</text><line x1="'+px(p.cut)+'" x2="'+px(p.cut)+'" y1="30" y2="'+H+'" class="cut"/></svg>';
    $('timeline').innerHTML=svg;
    $('key').innerHTML=Object.keys(colors).filter(k=>used.has(k)).map(k=>'<span><svg width="14" height="14" aria-hidden="true"><rect width="14" height="14" rx="3" fill="'+colors[k][0]+'"/></svg>'+colors[k][1]+'</span>').join('');
    detail();
  }
  function detail() {
    const {x,y,diff}=report.rows[picked];
    const describe=(r,k)=>'<div><b>'+methods[k]+' · '+states[r.outcome]+'</b>'+
      '<p>Chốt lại · '+assignment(r.scheduled,r.start_planned,r.end_planned)+'<br>Thực hiện · '+assignment(r.worker,r.start,r.end)+'</p>'+
      '<p>'+reasons[r.reason]+'.</p><p>'+cash(r.gross)+' giá trị − '+cash(r.late_fee)+' trễ − '+cash(r.owner_fee)+' khác chủ − '+cash(r.change_fee)+' đổi hẹn − '+
      cash(r.queue_fee)+' chờ = <b>'+cash(r.net)+'</b></p></div>';
    $('pick').innerHTML='<h3>'+code(picked)+' · '+delta(diff)+' nghìn đồng</h3>'+
      '<p>Vùng '+x.region+' · Kỹ năng '+x.skill+' · Hạn phút '+x.due+' · Hẹn cũ '+assignment(x.booked,x.appointment,x.appointment_end)+' · Chủ quan hệ '+person(x.owner)+'</p>'+
      '<div class="two">'+describe(x,a)+describe(y,b)+'</div>';
  }
  function inspect(id,fromLedger) {
    picked=id;
    $('timeline').querySelectorAll('[data-job]').forEach(el=>el.classList.toggle('current',Number(el.dataset.job)===id));
    detail();
    if(fromLedger) {
      $('pick').tabIndex=-1;
      $('pick').focus({preventScroll:true});
      $('pick').scrollIntoView({block:'center'});
    }
  }

  function sensitivity() {
    const minutes=Number($('grace').value), fee=Number($('cost').value);
    const [m,n]=[a,b].map(k=>window.ShiftRead.consequence(d,k,minutes,fee));
    const desc=(k,t)=>'<b>'+methods[k]+'</b> · '+t.harmed+'/'+t.eligible+' hẹn bất lợi ('+t.dropped+' hủy, '+t.delayed+' chậm)';
    $('costRead').textContent=vn(fee)+' đồng';
    $('cost').setAttribute('aria-valuetext',vn(fee)+' đồng một hẹn');
    const result=m.adjusted-n.adjusted;
    const extra=m.harmed-n.harmed;
    const cross=extra?report.diff/extra:null;
    const explain=(!extra?'Hai lịch có cùng số hẹn bất lợi nên mức phí không làm đổi chênh lệch.':
      (cross<0?'Không có mức phí không âm nào giúp hai lịch hòa.':
        'Hai lịch hòa điểm ở khoảng '+vn(cross)+' đồng mỗi hẹn bất lợi.'));
    $('impact').innerHTML=!m.eligible?'<b>Không có lịch hẹn nào còn chờ tại lúc chốt.</b>':
      '<p>'+desc(a,m)+'<br>'+desc(b,n)+'</p><strong class="'+hint(result)+'">'+delta(result)+
      ' nghìn đồng</strong><p>Chênh sau phí · '+methods[a]+' trừ '+methods[b]+'. '+explain+'</p>';
    $('showAffected').disabled=!m.harmed;
  }
  function rows() {
    const group=$('filter').value, worker=$('person').value, query=$('query').value.trim();
    const match=({x,changed,diff})=>{
      if(worker==='waiting'?x.worker!==null:worker!=='all'&&x.worker!==Number(worker))return false;
      if(query&&(!/^[0-9]{1,3}$/.test(query)||Number(query)!==x.id))return false;
      return ({all:true,affected:!window.ShiftRead.promiseKept(x,Number($('grace').value)),diff:changed,lost:diff<0,up:diff>0,queued:x.outcome==='queued',guard:x.reason==='guard',
        late:x.outcome==='late',changed:x.booked!==null&&x.booked!==x.worker,locked:x.phase!=='pending'})[group];
    };
    const result=report.rows.filter(match).sort((i,j)=>Math.abs(j.diff)-Math.abs(i.diff)||i.x.id-j.x.id);
    const count=result.length;
    const total=Math.ceil(count/size);
    $('counter').textContent=count?count+' / '+d.n+' hồ sơ · Chênh trong nhóm '+delta(result.reduce((v,r)=>v+r.diff,0))+' nghìn đồng. Chọn mã để xem chi phí.':'Không có hồ sơ khớp. Thử bỏ lọc.';
    $('rows').innerHTML='<thead><tr>'+['Hồ sơ','Hạn',methods[a],methods[b],'Trạng thái đang xem','Chênh (nghìn đồng)'].map(t=>'<th scope="col">'+t+'</th>').join('')+
      '</tr></thead><tbody>'+result.slice(page*size,(page+1)*size).map(({x,y,diff})=>
      '<tr><td><button data-row="'+x.id+'" class="link">'+code(x.id)+'</button></td><td>'+x.due+'</td><td>'+assignment(x.worker,x.start,x.end)+'</td><td>'+
      assignment(y.worker,y.start,y.end)+'</td><td>'+states[x.outcome]+'</td><td class="'+hint(diff)+'">'+delta(diff)+'</td></tr>').join('')+'</tbody>';
    $('rows').hidden=count===0;
    $('page').hidden=total<2;
    $('pageNo').textContent=(page+1)+' / '+total;
    $('prev').disabled=page===0;
    $('next').disabled=page+1>=total;
  }
  function reset() {
    $('query').value='';
    $('filter').value=$('person').value='all';
    page=0;rows();
  }
  function bind() {
    $('sample').onchange=()=>load($('sample').value);
    $('swap').onclick=()=>{[a,b]=[b,a];refresh();};
    $('methodA').onchange=()=>{
      const target=$('methodA').value;
      if(target===b)b=a;
      a=target;refresh();
    };
    $('methodB').onchange=()=>{
      const target=$('methodB').value;
      if(target===a)a=b;
      b=target;refresh();
    };
    $('mode').onclick=e=>{
      const el=e.target.closest('[data-mode]');if(!el)return;
      mode=el.dataset.mode;chart();
    };
    $('timeline').onclick=e=>{
      const el=e.target.closest('[data-job]');if(el)inspect(Number(el.dataset.job),false);
    };
    $('timeline').onkeydown=e=>{
      if(e.target.matches('[data-job]')&&['Enter',' '].includes(e.key)){
        e.preventDefault();inspect(Number(e.target.dataset.job),false);
      }
    };
    $('rows').onclick=e=>{
      const el=e.target.closest('[data-row]');if(el)inspect(Number(el.dataset.row),true);
    };
    $('filter').onchange=$('person').onchange=$('query').oninput=()=>{page=0;rows();};
    $('prev').onclick=()=>{if(page>0){page--;rows();}};
    $('next').onclick=()=>{if(!$('next').disabled){page++;rows();}};
    $('reset').onclick=reset;
    $('cost').oninput=sensitivity;
    $('grace').onchange=()=>{sensitivity();page=0;rows();};
    $('clearCost').onclick=()=>{$('cost').value='0';$('grace').value='30';sensitivity();page=0;rows();};
    $('showAffected').onclick=()=>{
      $('query').value=''; $('person').value='all';
      $('filter').value='affected';page=0;rows();
      $('filter').focus({preventScroll:true});
      $('ledger').scrollIntoView({block:'start'});
    };
    $('paired').onclick=()=>{if(!busy&&twin(d.scenario))load(sibling());};
    $('download').onclick=()=>save(csv(d),'text/csv;charset=utf-8','csv',d.scenario);
    $('evidence').onclick=()=>save(packages.get(active),'application/json','json',twin(d.scenario)?'pair':d.scenario);
    function save(data,type,extension,tag){
      const url=URL.createObjectURL(new Blob([data],{type}));
      const link=document.createElement('a');
      link.href=url;
      link.download=['P07',d.profile,tag,d.seed??'example'].join('-')+'.'+extension;
      document.body.append(link);
      link.click();link.remove();
      setTimeout(()=>URL.revokeObjectURL(url),30000);
    }
  }

  async function solve(e) {
    e.preventDefault();
    if (busy) return;
    const seed=$('seed').valueAsNumber;
    const profile=$('size').value, scenario=$('scene').value;
    if(!Number.isInteger(seed)||seed<0||seed>2147483647||!available.includes(scenario)) {
      note('Kiểm tra hạt từ 0 đến 2.147.483.647 và tình huống.',true);
      return;
    }
    const controls=[$('sample'),$('compute'),$('size'),$('seed'),$('scene')];
    busy=true;pairButton();
    controls.forEach(el=>el.disabled=true);
    const previous=$('status').textContent;
    note('Đang tính ca với hạt '+seed+'… Bảng dưới vẫn là ca trước.');
    const controller=new AbortController();
    const cancel=setTimeout(()=>controller.abort(),100000);
    try {
      const response=await fetch('../api/shift/run',{method:'POST',cache:'no-store',credentials:'omit',
        headers:{'Content-Type':'application/json','X-RDL-Request':'shift'},body:JSON.stringify({seed,scenario,profile}),signal:controller.signal});
      if(!response.ok) {
        note(({400:'Thông số chưa đúng.',409:'Máy đang tính ca khác.',504:'Quá 90 giây, phép tính đã dừng.'})[response.status]||
          'Không xác minh được lịch mới.',true);
        $('status').textContent+=' Bảng dưới giữ nguyên. '+previous;
        return;
      }
      const raw=await response.text();
      const records=unpack(raw,{seed,profile,scenario});
      for(const el of [...$('sample').options]) if(el.value.startsWith('live-')){
        cases.delete(el.value); packages.delete(el.value); el.remove();
      }
      for(const [name,record] of Object.entries(records)) {
        const key='live-'+name;
        addOption('sample',key,seed+' · '+situations[name]+' · '+record.n+' hồ sơ');
        cases.set(key,record);
        packages.set(key,raw);
      }
      load('live-'+scenario);
    } catch {note('Chưa nhận được lịch hợp lệ. Kết quả dưới đây giữ nguyên. '+previous,true);}
    finally {clearTimeout(cancel);busy=false;controls.forEach(el=>el.disabled=false);pairButton();}
  }
  async function setupLocal() {
    if(location.protocol!=='http:'||location.hostname!=='127.0.0.1')return;
    try {
      const response=await fetch('../api/studio/status',{cache:'no-store'});
      if(!response.ok)return;
      const info=await response.json();
      if(!Array.isArray(info.workspaces)||!info.workspaces.includes('shift'))return;
      $('runhelp').textContent='Chọn quy mô và hạt. Máy sẽ lập và kiểm tra cả bốn lịch. Hai ca chậm dùng chung lịch trong một lượt tính. Nếu chạy mới, giới hạn thời gian có thể khiến bộ giải chọn lịch khác.';
      $('run').onsubmit=solve;$('run').hidden=false;
    } catch { /* The static edition always works without the local solver. */ }
  }
  try {
    const samples=window.ShiftCases;
    for(const key of ['small-absence','small-absence-19727','small-base','small-slowdown','small-cluster','deadline','locked','spill','smoke-absence','smoke-base','smoke-slowdown','smoke-cluster']) {
      const record=JSON.parse(samples[key]);
      cases.set(key,record);
      packages.set(key,snapshot(samples,key));
      addOption('sample',key,(record.seed?record.seed+' · ':'')+situations[record.scenario]+' · '+record.n+' hồ sơ');
    }
    for(const k of names) for(const id of ['methodA','methodB'])addOption(id,k,methods[k]);
    for(const key of available) addOption('scene',key,situations[key]);
    bind();
    load(active);
    setupLocal();
  } catch {note('Thiếu dữ liệu hoặc tệp giao diện. Hãy mở lại trọn bộ thư mục.',true);}
})();
