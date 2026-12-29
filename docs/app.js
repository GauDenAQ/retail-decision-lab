'use strict'
const main=document.querySelector('#main')
const gh="https://github.com/GauDenAQ/retail-decision-lab"
const fmt=(n,d=2)=>Number(n).toLocaleString('vi-VN',{maximumFractionDigits:d})
const sign=x=>(x>0?'+':'')+fmt(x)
const cls=x=>x<0?'neg':x>0?'pos':'neutral'
const esc=x=>String(x).replace(/[<>&"']/g,c=>({'<':'&lt;','>':'&gt;','&':'&amp;','"':'&quot;',"'":'&#39;'}[c]))
const methods={
  greedy:"Tham lam",separate:"Từng gói riêng",coordinate:"Tìm kiếm tọa độ",large_balance:"Số dư lớn",marginal:"Lợi ích biên",
  density:"Lợi ích trên vốn",per_minute:"Hiệu quả mỗi phút",best_flat:"Tỷ lệ phẳng tốt nhất",mean_only:"Theo trung bình",
  response:"Xác suất phản hồi",safe_risk:"Nguy cơ có lọc",neyman:"Theo phương sai",interim:"Đánh giá giữa kỳ",roster_edf:"Tối ưu ca, gần hạn trước",variance:"Theo phương sai",edf:"Gần hạn nhất"
}
const comparisons={
  P01:["Theo phản hồi","Phân bổ có ràng buộc"],P02:["Biểu phí cố định","Tối ưu danh mục"],P03:["Đồng loạt","Tối ưu theo nhóm"],
  P04:["Theo bảng bậc","Tối ưu danh mục"],P05:["Đến trước","Phân bổ thời gian"],P06:["Hoàn phẳng","Tìm theo lưới"],
  P07:["Chia đều","Ghép có công suất"],P08:["Tỷ trọng cố định","Tối ưu CVaR"],P09:["Đến trước","Lịch điều phối"],
  P10:["Theo nguy cơ","Theo tác động"],P11:["Đại trà","Theo ngân sách"],P12:["Chia đều","Phân bổ đề xuất"]
}
let catalog,local=false
const initial=p=>p.snapshots.find(s=>s.default).result
const status=(s)=>({OPTIMAL:"Tối ưu theo mô hình",FEASIBLE:"Khả thi",TIME_LIMIT_FEASIBLE:"Khả thi khi hết giờ"}[s]||s)
const disclaimer=()=>`<div class="notice">${catalog.disclaimer}</div>`
function network(s){
  const rows=[["Gói dịch vụ","P02",42],["Tái tục","P03",126],["Rà soát","P04",210]]
  return `<svg viewBox="0 0 466 266" role="img" aria-label="Gói dịch vụ, tái tục và rà soát qua bộ phân bổ, loại liên hệ trùng và phân công">
   <defs><pattern id="grid" width="17" height="17" patternUnits="userSpaceOnUse"><circle cx="1" cy="1" r=".9" fill="#94d4c5" opacity=".22"/></pattern></defs>
   <rect width="466" height="266" fill="url(#grid)"/>
   ${rows.map(([name,tag,y],i)=>`<path d="M126 ${y} C 191 ${y}, 163 126, 221 126" stroke="${i===1?'#ffbf61':'#8fd5c2'}" opacity=".82" stroke-width="2.3" fill="none"/>
     <circle cx="126" cy="${y}" r="4" fill="#a1e5cc"/><text x="4" y="${y-8}" fill="#92bcbf" font-size="12">${tag}</text><text x="4" y="${y+13}" font-size="16" fill="white" font-weight="600">${name}</text>`).join('')}
   <path d="M245 126 H369" stroke="#8fd5c2" stroke-width="2.5"/>
   <circle cx="236" cy="126" r="42" fill="#163f47" stroke="#8fd5c2" stroke-width="1.6"/>
   <text text-anchor="middle" x="236" y="133" font-size="20" font-weight="bold" fill="#b0f2cd">P01</text>
   <text text-anchor="middle" x="236" y="194" font-size="14" fill="#daebec">Phân bổ</text>
   <circle cx="399" cy="126" r="59" fill="#b0f2cd"/>
   <text text-anchor="middle" x="399" y="128" font-size="31" font-weight="bold" fill="#113740">${fmt(s.joint.contacts)}</text>
   <text text-anchor="middle" x="399" y="148" font-size="13" fill="#113740">liên hệ</text>
   <text text-anchor="middle" x="399" y="209" font-size="14" fill="#daebec">P07 · Phân công</text>
   <text text-anchor="middle" x="236" y="32" font-size="14" fill="#ffcb84">${s.independent.duplicates} khách trùng</text>
   <path d="M236 44 V75" stroke="#ffcb84" stroke-dasharray="3 4" stroke-width="1.5"/>
   </svg>`
}
function home(){
 const s=catalog.scenarios[0]
 main.innerHTML=`<section class="hero"><div><span class="kicker">Ngân hàng bán lẻ &nbsp; / &nbsp; Khoa học quyết định</span>
 <h1>Mỗi khách hàng,<br><em>một quyết định.</em></h1>
 <p>Ba nhóm cùng muốn tiếp cận ${fmt(s.n)} khách hàng giả lập. Chọn đề xuất nào khi ngân sách, số lượt gọi và thời gian của chuyên viên đều có hạn?</p>
 <div class="actions"><a class="btn" href="#flow">Xem cách điều phối →</a><a class="link" href="#P01">Thử thay ngân sách ↗</a></div>
 </div>${network(s)}</section>
 ${disclaimer()}
 <div class="line section"><div><h2>${catalog.projects.length} bài toán chính</h2><p>Mỗi dòng có đơn vị và kỳ đo riêng. <a href="#results">Đối chiếu cả ${Object.keys(catalog.comparison||catalog.projects).length} bài trên nhiều lượt chạy →</a></p></div>
 <a href="${gh}/blob/main/RESEARCH.md" target="_blank" rel="noopener">Căn cứ nghiên cứu ↗</a></div>
 <div class="panel scroll"><table><thead><tr><th>Quyết định</th><th>Quy mô</th><th class="right">Quy tắc gốc</th><th class="right">Đề xuất</th><th class="right">So với gốc</th><th class="right">So với cách khác tốt nhất</th><th class="right">Tổng thời gian</th><th class="right">Vi phạm khi chốt</th></tr></thead><tbody>
 ${catalog.projects.map(p=>{
  const v=initial(p), top=alternative(v)
  return `<tr><td><a href="#${p.pid}"><span class="id">${p.pid}</span><div>${p.title}<small>${v.unit} · ${status(v.methods.solve.status)}</small></div></a></td>
    <td>${fmt(v.n)}</td><td class="right">${fmt(v.methods.baseline.kpi)}<small>${esc(comparisons[p.pid][0])}</small></td><td class="right">${fmt(v.methods.solve.kpi)}</td>
    <td class="right ${cls(v.delta)}"><b>${sign(v.delta)}</b></td>
    <td class="right ${cls(top.gap)}"><b>${sign(top.gap)}</b><small>${esc(top.name)}</small></td><td class="right">${fmt(v.wall,3)} s</td><td class="right">${v.violations}</td></tr>`
 }).join('')}</tbody></table></div>
 <p class="notice">Cỡ small, seed 42. Chênh lệch là điểm đề xuất trừ điểm so sánh. Cách khác tốt nhất được chọn sau khi chấm từng lượt, gồm cả quy tắc gốc. Vi phạm được tính lúc lập phương án. Mở P04 để xem mức vượt trần sau biến động.</p>
 <div class="actions"><a class="btn" href="#results">Đối chiếu nhiều lượt →</a><a href="#practice">Giải thử bằng tay</a><a href="${gh}#readme">Chạy trên máy cá nhân ↗</a></div>`
}
function bars(values){
 const lo=Math.min(0,...values.map(v=>v[1])),hi=Math.max(0,...values.map(v=>v[1]))
 const span=hi-lo||1
 return `<div class="visual">${values.map(([name,x,focus])=>`<div class="row">
   <span>${name}</span><div class="track" style="--zero:${-lo/span*100}%">
   <i class="${x<0?'minus':focus?'best':''}" style="left:${(Math.min(0,x)-lo)/span*100}%;width:${Math.abs(x)/span*100}%"></i></div>
   <b>${fmt(x)}</b></div>`).join('')}</div>`
}
function metric(title,text,c=''){
 return `<div><small>${title}</small><b class="big ${c}">${text}</b></div>`
}
// BEGIN REPLAY COMMANDS
// Generated from the verified evidence files by python -m publication.portal.commands --write.
// BEGIN SNAPSHOT OPTIONS
const snapshotOptions={
 P01: {"cash_per_client":["1","2.5","5"],"call_pct":["0","6","12"]},
 P02: {"elasticity":["0.5","1.0","1.8"],"waiver_scale":["0.7","1.0","1.4"]},
 P03: {"budget_bp":["0","5","10"],"market_bp":["-50","0","50"]},
 P04: {"capital_each":["20","55","125"],"pd_shock":["1.0","2.0","4.0"]},
 P05: {},
 P06: {},
 P07: {},
 P08: {},
 P09: {},
 P10: {},
 P11: {},
 P12: {}
}
// END SNAPSHOT OPTIONS
function replayCommand(v,request){
 if(!v)return null
 const pid=v.project
 if(typeof pid!=='string'||!Object.hasOwn(snapshotOptions,pid)||v.profile!=='small'||
    !Number.isSafeInteger(v.seed)||v.seed<0||v.seed>2147483647||!v.params||
    typeof v.run!=='string'||!/^\d{8}T\d{6}Z_(?:demo|snapshot)_[a-f0-9]{8}$/.test(v.run))return null
 const project=catalog.projects.find(p=>p.pid===pid)
 if(!project)return null
 const args=['python','lab.py','run',pid,'--profile','small','--seed',String(v.seed)]
 const index=project.snapshots.findIndex(s=>s.result===v)
 const saved=index>=0
 if(saved){
  if(request||v.evidence!=='evidence/'+pid+index+'.json'||v.seed!==42||!v.run.includes('_snapshot_'))return null
  const params=project.snapshots[index].params
  if(!params||Object.keys(params).length!==Object.keys(snapshotOptions[pid]).length)return null
  for(const [key,[,defaultValue]] of Object.entries(project.controls)){
   if(v.params[key]!==(Object.hasOwn(params,key)?params[key]:defaultValue))return null
  }
 }else if(!local||Object.hasOwn(v,'evidence')||!request||request.project!==pid||request.seed!==v.seed){
  return null
 }
 // Snapshots override only grid coordinates. A local form sends every visible field.
 const keys=Object.keys(saved?snapshotOptions[pid]:project.controls)
 for(const key of keys){
  if(!/^[a-z][a-z0-9_]*$/.test(key)||!Object.hasOwn(project.controls,key))return null
  const x=v.params[key], [,,lo,hi]=project.controls[key]
  if(!Number.isFinite(x)||x<lo||x>hi)return null
  let literal=String(x)
  if(saved){
   if(project.snapshots[index].params[key]!==x)return null
   literal=snapshotOptions[pid][key].find(s=>Number(s)===x)
  }else if(request.params[key]!==x)return null
  if(typeof literal!=='string'||!/^-?\d+(?:\.\d+)?$/.test(literal))return null
  args.push('--set',key+'='+literal)
 }
 return args.join(' ')
}
// END REPLAY COMMANDS
function alternative(v){
 const ranked=Object.entries(v.methods).filter(([k])=>k!=='solve')
 const [key,best]=ranked.reduce((a,b)=>a[1].kpi>=b[1].kpi?a:b)
 return {name:key==='baseline'?comparisons[v.project][0]:(methods[key]||key),gap:v.methods.solve.kpi-best.kpi}
}
function realizedP04(m){
 if(![m.excess_loss,m.excess_capital].every(Number.isFinite))return '<p class="note">Thiếu dữ liệu sau biến động.</p>'
 return `<div class="note"><p><b>Sau biến động mô phỏng</b> · Đề xuất vượt trần tổn thất ${fmt(m.excess_loss)} và vượt trần vốn ${fmt(m.excess_capital)} nghìn đồng. Hai mức vượt xét sau khi chốt. Việc đáp ứng giới hạn dự báo không bảo đảm đáp ứng dưới cú sốc.</p></div>`
}
function showResult(v,request){
 const command=replayCommand(v,request)
 if(!command){
  document.querySelector('#results').innerHTML='<p role="alert">Không thể đối chiếu tham số với lượt chạy. Hãy tải lại trang.</p>'
  return false
 }
 const pid=v.project
 const labels={...methods,baseline:comparisons[pid][0],solve:comparisons[pid][1]}
 const suggested=v.methods.solve,top=alternative(v)
 const ref=v.evidence||`runs/${v.run}/${pid}/metrics.json`
 document.querySelector('#results').innerHTML=`
 <div class="line"><div><span class="kicker">${v.evidence?'Kết quả đã lưu':'Vừa chạy bộ giải'} · seed ${v.seed} · n = ${fmt(v.n)}</span>
 <h2>${v.kpi}</h2><p class="lead">${v.unit}</p></div></div>
 <div class="kpis">${metric('So với gốc · '+esc(labels.baseline),sign(v.delta),cls(v.delta))}${metric('So với cách khác tốt nhất · '+esc(top.name),sign(top.gap),cls(top.gap))}${metric('Thời gian toàn lượt',fmt(v.wall,3)+' s')}</div>
 <p class="fine">Vi phạm khi chốt · ${fmt(v.violations)}. Hai hiệu lấy điểm đề xuất trừ điểm từng cách được nêu. Cách so sánh tốt nhất được chọn sau khi chấm lượt này.</p>
 ${pid==='P04'?realizedP04(suggested):''}
 ${bars(Object.entries(v.methods).map(([k,m])=>[labels[k]||k,m.kpi,k==='solve']))}
 <p class="lead fine">${status(suggested.status)} · Thời gian giải ${fmt(suggested.runtime_s*1000,2)} ms${suggested.gap!=null?' · Khoảng cách tới cận '+fmt(suggested.gap*100,5)+'%':''}. Thanh so sánh thể hiện điểm chấm. Trạng thái bộ giải áp dụng cho hàm mục tiêu dự báo.</p>
 <div class="note"><p>${esc(v.example.selected)}</p><p>${esc(v.example.rejected)}</p></div>
 <div class="line"><a href="${ref}" rel="noopener" target="_blank">Mở bằng chứng JSON ↗</a>
 <a href="${gh}/tree/main/projects/${pid}" rel="noopener" target="_blank">Mô hình và kiểm thử ↗</a></div>
 <details><summary>Lệnh tái tạo và phiên bản</summary><code>${esc(command)}</code><small>SHA-256 mã nguồn · ${v.code_hash.slice(0,14)}…<br>Dữ liệu · ${v.data_hash.slice(0,14)}…</small></details>`
}
function sandbox(p){
 const inputs=Object.entries(p.controls).filter(([k])=>local||k in p.grid)
 main.innerHTML=`<div class="pager">${catalog.projects.map(v=>`<a class="${v.pid===p.pid?'active':''}" href="#${v.pid}">${v.pid}</a>`).join('')}</div>
 <h1>${p.title}</h1>${disclaimer()}
 <div class="columns"><form class="panel pad" id="controls">
 <h3>Thiết lập kịch bản</h3><p class="fine lead">${local?'Thay đổi đầu vào và chạy lại mô hình trên máy này.':
 (inputs.length?'Chọn một tổ hợp đã đo. Trang công khai đọc số liệu lưu sẵn.':'Bản công khai dùng lượt chạy mặc định.')} </p>
 ${inputs.map(([k,[label,def,lo,hi,step]])=>`<label>${label}${local?
  `<input name="${k}" type="number" min="${lo}" max="${hi}" step="${step}" required value="${def}">`:
  `<select name="${k}">${p.grid[k].map(v=>`<option ${v===def?'selected':''} value="${v}">${fmt(v)}</option>`).join('')}</select>`}</label>`).join('')}
 ${local?'<label>Seed<input type="number" min="0" max="2147483647" name="seed" value="42" required></label>':''}
 ${inputs.length?`<div class="actions"><button type="submit">${local?'Chạy lại':'Xem kết quả'}</button><button type="reset" class="secondary">Đặt lại</button></div>`:''}
 <p id="alert" class="lead fine" role="status"></p>
 ${!local?`<details open><summary>Chạy bộ giải trên máy</summary><code>python studio.py serve --start home --port 0</code><a class="fine" href="${gh}#readme">Hướng dẫn cài đặt ↗</a></details>`:''}
 </form><section class="panel pad" id="results" aria-live="polite"></section></div>`
 showResult(initial(p))
 const f=document.querySelector('#controls'),note=document.querySelector('#alert')
 f.onreset=()=>{showResult(initial(p));note.textContent=''}
 f.onsubmit=async e=>{
  e.preventDefault()
  const params=Object.fromEntries([...new FormData(f)].map(([k,v])=>[k,Number(v)]))
  const seed=params.seed??42
  delete params.seed
  if(!local){
   const selected=p.snapshots.find(s=>Object.keys(params).every(k=>params[k]===s.params[k]))
   note.textContent=selected&&showResult(selected.result)!==false?"Đã đọc lượt chạy "+selected.result.run.slice(0,15):"Không thể đọc lượt chạy."
   return
  }
  f.querySelectorAll('button,input').forEach(el=>el.disabled=true)
  note.textContent="Đang giải và kiểm tra quyết định…"
  try{
   const r=await fetch('api/run',{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({project:p.pid,params,seed})})
   const v=await r.json()
   if(!r.ok)throw new Error(v.error)
   if(f.isConnected&&showResult(v,{project:p.pid,params,seed})===false)throw new Error('Thông tin lượt chạy không khớp.')
   note.textContent="Đã lưu lượt chạy mới và kiểm tra tệp quyết định."
  }catch(err){note.textContent="Không cập nhật được kết quả. "+err.message}
  finally{f.querySelectorAll('button,input').forEach(el=>el.disabled=false)}
 }
}
function flow(i=0){
 const s=catalog.scenarios[i],a=s.repaired,b=s.joint
 const row=(label,k)=>`<tr><td>${label}</td><td class="right">${fmt(a[k])}</td><td class="right">${fmt(b[k])}</td></tr>`
 main.innerHTML=`<div class="line"><h1>Điều phối liên phòng</h1>
 <label>Kịch bản đã lưu <select id="scenarios">${catalog.scenarios.map((z,j)=>`<option value="${j}" ${i===j?'selected':''}>${z.label}</option>`).join('')}</select></label></div>
 ${disclaimer()}
 <section class="hero smallhero"><div><span class="kicker">Kỳ 30 ngày · ${fmt(s.n)} hồ sơ · seed 42</span>
 <h2>${s.independent.proposals} đề xuất cho ${s.independent.distinct} khách hàng</h2>
 <p>${fmt(s.independent.conflict_rate*100,1)}% khách được nhiều nhóm cùng chọn. Danh sách còn trùng chỉ dùng để phát hiện xung đột.</p>
 <span class="kicker">Quỹ cam kết · ${fmt(s.budget)} nghìn đồng</span></div>${network(s)}</section>
 <div class="sub section"><article class="panel pad"><h2>Giá trị ròng dự báo</h2><p class="lead">Nghìn đồng trong 30 ngày</p><div class="kpis">${metric('Thay đổi sau phối hợp',sign(b.net-a.net),cls(b.net-a.net))}${metric('Khách trùng còn lại',b.remaining_conflicts)}</div>
 ${bars([["Xử lý trùng sau",a.net],["Phối hợp",b.net,true]])}
 <p class="note">${b.net===a.net?'Hai lịch có cùng giá trị. Khi nguồn lực dư, chọn tốt nhất cho từng người đã đủ.':s.preferred==='joint'?'Phương án phối hợp có giá trị dự báo cao hơn.':'Lịch xử lý trùng tốt hơn, nên giữ lịch này.'} Chỉ các cuộc gọi bố trí được chuyên viên mới được ghi nhận.</p>
 <a href="${gh}/blob/main/docs/INTEGRATION.md">Xem công thức và ca phối hợp thua ↗</a></article>
 <article class="panel scroll"><table><thead><tr><th>Chỉ tiêu</th><th class="right">Sửa trùng</th><th class="right">Phối hợp</th></tr></thead>
 <tbody>${row("Khách liên hệ","contacts")}${row("Cam kết tối đa","reserve")}${row("Chi phí kỳ vọng","expected_cost")}${row("Thực chi giả lập","simulated_spend")}${row("Ròng sau mô phỏng","simulated_net")}${row("Vi phạm","violations")}</tbody></table>
 <p class="pad fine">Tiền tính bằng nghìn đồng. Số chi và thu sau mô phỏng dùng cùng một lần rút ngẫu nhiên cho mỗi hồ sơ ở cả hai lịch. Không gộp doanh thu của các bài riêng.</p></article></div>`
 document.querySelector('#scenarios').onchange=e=>flow(Number(e.target.value))
}
function practice(){
 main.innerHTML=`<span class="kicker">Bài thực hành P01</span><h1>Ai nên nhận cuộc gọi?</h1>${disclaimer()}
 <div class="sub"><div class="panel pad"><h2>Ba khách, hai kênh</h2>
 <p class="lead">Nhập giá trị ròng tương ứng với mỗi kênh, tính bằng nghìn đồng. Có thể không liên hệ. Mỗi khách nhận tối đa một hành động.</p>
 <form id="lesson"><div class="row"><b>Khách</b><b>Gọi</b><b>Nhắn</b></div>
 ${[['A',100,95],['B',90,10],['C',65,40],['Số suất',1,2]].map(([name,v,w],i)=>`<div class="row"><b>${name}</b>${[v,w].map((x,j)=>`<input required type="number" min="${i===3?0:-99999}" max="${i===3?3:99999}" value="${x}" aria-label="${name} ${j?'nhắn':'gọi'}">`).join('')}</div>`).join('')}
 <div class="actions"><button type="submit">Tìm phương án</button><button type="reset" class="secondary">Đặt lại</button></div></form></div>
 <div id="answer" class="panel pad" aria-live="polite"></div></div>`
 const f=document.querySelector('#lesson'),a=document.querySelector('#answer')
 f.onreset=()=>{a.innerHTML='<h2>Thử chọn trước khi xem lời giải</h2><p class="lead">Ai mất nhiều giá trị nhất nếu chuyển cuộc gọi của họ sang tin nhắn?</p>'}
 f.onreset()
 f.onsubmit=e=>{
  e.preventDefault()
  const nums=[...f.querySelectorAll('input')].map(x=>Number(x.value)),caps=nums.slice(-2)
  let greedy=0,best=0,plan=[-1,-1,-1],seen=new Set(),free=caps.slice()
  nums.slice(0,6).map((v,i)=>[v,Math.floor(i/2),i%2]).sort((a,b)=>b[0]-a[0]).forEach(([v,i,k])=>{
   if(v>0&&!seen.has(i)&&free[k]){seen.add(i);free[k]--;greedy+=v}
  })
  for(let code=0;code<27;code++){
   const actions=[0,1,2].map(i=>Math.floor(code/3**i)%3-1)
   if(caps.some((cap,k)=>actions.filter(j=>j===k).length>cap))continue
   const score=actions.reduce((s,k,i)=>s+(k===-1?0:nums[2*i+k]),0)
   if(score>best){best=score;plan=actions}
  }
  a.innerHTML=`<h2>Đối chiếu 27 khả năng</h2><div class="kpis">${metric("Tốt nhất",fmt(best),"pos")}${metric("Tham lam",fmt(greedy))}</div>
  ${bars([["Tham lam",greedy],["Tốt nhất",best,true]])}<div class="note">${plan.map((k,i)=>['A','B','C'][i]+' · '+['không liên hệ','gọi','nhắn'][k+1]).join('<br>')}</div>
  <p>${best>greedy?'Chọn giá trị lớn nhất trước có thể chiếm mất suất của khách có ít phương án thay thế.':'Ở cấu hình này cách tham lam cũng đạt nghiệm tốt nhất.'}</p>
  <code>python lab.py exercise P01 --new</code>`
 }
}
// PUBLIC DIRECTORY
let workspaces = []
function verifyDirectory(snapshot) {
  const node = document.getElementById('portfolio-data')
  if (!node) throw Error('Vui lòng tải lại trang để nhận bảng số liệu mới nhất.')
  const index=JSON.parse(node.textContent)
  if(index.notice!==snapshot.disclaimer||index.projects.length!==16||
      new Set(index.projects.map(p=>p.project)).size!==16||
      Object.keys(snapshot.comparison).length!==16||
      index.projects.some(p=>{
        const t=snapshot.comparison?.[p.project]
        return !t || t.pid!==p.project || ['title','n','unit','kpi'].some(k=>t[k]!==p[k]) ||
          !equalSheet(t.mean,p.means) || !equalSheet(t.paired,p.paired) ||
          !equalSheet(t.seeds,p.runs.map(r=>r.seed)) || !equalSheet(t.scores,p.runs.map(r=>r.scores))
      })) throw Error('Dữ liệu và mục lục khác phiên bản. Hãy tải lại trang.')
}
function equalSheet(a,b){
  if(a===b)return true
  if(!a || !b || typeof a!=='object' || typeof b!=='object' || Array.isArray(a)!==Array.isArray(b))return false
  return Object.keys(a).length===Object.keys(b).length &&
    Object.keys(b).every(k=>Object.hasOwn(a,k)&&equalSheet(a[k],b[k]))
}
// The classic catalogue still runs independently at #lab, #P01, #flow and #results.
const directory = (() => {
  const raw = document.getElementById('portfolio-data')
  if (!raw) return () => false
  let evidence
  try { evidence = JSON.parse(raw.textContent) } catch { return () => false }
  if (!evidence || !Array.isArray(evidence.projects)) return () => false
  const {summary, projects, archive} = evidence
  const label = {BETTER:'Tốt hơn', MIXED:'Hỗn hợp', NO_GAIN:'Hòa', WORSE:'Kém hơn'}
  const words = {baseline:'Quy tắc gốc', buffered:'Nạp có dự phòng', unique:'Phủ khách duy nhất',
    planned:'Theo dòng tiền đã biết', value_first:'Lợi ích ròng trước'}
  const buttons = {P01:'Phân bổ',P07:'Phân công',P09:'Xếp ca',P13:'Tiếp quỹ'}
  const lens = Object.keys(buttons)
  const labels = (id, key) => key === 'baseline' ? (comparisons[id]?.[0] ||
    ({P13:'Lịch định kỳ',P14:'Mật độ',P15:'Ngưỡng cố định',P16:'Xếp theo ROI'})[id]) : methods[key]||words[key]||key
  const item = id => projects.find(p => p.project === id)
  const details = (p, seed) => '#evidence/'+p.project+(seed?'/'+seed:'')
  const digit = v => v === 0 ? '0' : fmt(v,Math.abs(v)<.1 ? 5 : 2)
  const delta = v => (v>0?'+':'') + digit(v)
  const source = path => gh+'/blob/main/'+path
  const study = id => catalog.comparison[id]
  const safeStudio = path => local && !workspaces.includes(path.split('/')[0])
    ? 'https://gaudenaq.github.io/retail-decision-lab/' : './'
  let selected = 'P13', group = 'ALL', query = ''
  const tag = p => `<span class="pd-label pd-${p.outcome}">${label[p.outcome]}</span>`
  const head = (index,title,caption) => `<div class="pd-intro"><div>
    <span class="pd-index">${index}</span><h2>${title}</h2></div><p>${caption}</p></div>`
  const chapters = [
    ['impact/','01','Giữ chân','Một lời mời có đáng tiền?', 'Ghim lịch, tăng quỹ 4.000 đồng và tìm hồ sơ làm kỳ vọng đổi chiều.'],
    ['desk/','02','Điều phối','Khi một nhân viên vắng mặt', 'Thay người, hủy việc hoặc đổi kênh. Tính cả phí sửa lịch trước khi chốt.'],
    ['studio/','03','Decision Studio','Đổi đối chứng, đổi kết luận', 'So sánh hai tình huống ghép cặp trên 600 hạt thuộc sáu nghiên cứu.'],
    ['adaptive/','04','Kiểm tra độ bền','Điều gì xảy ra khi dự báo sai?', 'Thử thay giả định về tiền gửi, phí, nguồn lực và hiệu quả liên hệ.']
  ]
  const files = [
    ['Giữ chân khách hàng','impact/word/Impact_Review','impact/slides/Impact_Brief','Tác động, học phần dư và quy hoạch động'],
    ['Điều phối lại','dispatch/word/Dispatch_Review','dispatch/slides/Dispatch_Brief','Lịch 30 ngày, phí đổi việc và phê duyệt'],
    ['Kiểm tra độ bền','adaptive/word/Adaptive_Review','adaptive/slides/Adaptive_Brief','Thử chính sách khi dự báo thay đổi'],
    ['Decision Studio','studio/Decision_Studio','studio/Decision_Studio','Sáu nghiên cứu ghép cặp'],
    ['Danh mục gốc','Retail_Decision_Lab','Retail_Decision_Lab','16 bài toán và kịch bản liên thông']
  ]

  // EXTENDED STUDIES
  chapters.push(
    ['scheduling/','05','Lập lại lịch','Quỹ giảm 1% thì sao?', 'Đổi một tin lấy hai, xem ai rời lịch và kiểm lại cận trên của điểm.'],
    ['stress/','06','Ba quyết định','Khi nào nên dừng?', 'Thử đổi người tham gia gói, ngày cần vốn và mức phục vụ của mạng ATM.'],
    ['practice/','07','Bảo vệ quyết định','Lập luận của bạn đủ chặt chưa?', 'Chốt phương án, mở dữ liệu mới và đối chiếu 62 phép tính trong 12 tình huống.'],
    ['reserve/','08','Dự phòng vốn','Phí nào làm đổi lựa chọn?', 'So hai cách chừa vốn trên 1.000 danh mục. Thay phí cho phần thiếu hụt lớn nhất rồi xem khi nào điểm đảo chiều.'],
    ['refill/','09','Tiếp quỹ ATM','Mạng đạt 98%, máy nào cạn tiền?', 'Theo dõi từng ngày tại 180 máy. Đổi lịch tiếp quỹ, xem số bó thiếu và chi phí trong 32 kỳ.'],
    ['shift/','10','Điều phối tại quầy','Đổi lịch giữa ca có đáng không?', 'Giữ các việc đã bắt đầu, thử hai kiểu chậm trên cùng lịch và đo chi phí hủy hoặc lùi hẹn.'],
    ['roster/','11','Xếp ca sớm','Nên bố trí bao nhiêu người khi hồ sơ dồn sớm?', 'Thử ba lịch cho 68 người. Thay trọng số rồi xem 750 hồ sơ mỗi ngày được xử lý ra sao.'],
    ['scale/','12','Liên hệ theo khối','Quỹ được cấp dần thì lịch thay đổi ra sao?', 'So lịch tại 100 nghìn, một triệu và 10 triệu hồ sơ. Đọc mức tăng giá trị riêng với mức thu hẹp khoảng cận.'],
    ['replay/','13','Điểm hòa chi phí','Đổi phí đến đâu thì đổi kết luận?', 'Giữ nguyên 60 lịch và so từng hạt. Tách giá trị phục vụ khỏi phí đổi người, liên hệ hoặc thiếu tiền tại ATM.'],
    ['settlement/','14','Đối soát khoản thu','Đơn cùng giá thì ghép thế nào?', 'Đổi cách ghép, đợi bản ghi đến muộn và kiểm năm phương án trên 1.800 tuần giả lập.']
  )
  files.unshift(
    ['Tổng kết 16 bài','portfolio/word/Portfolio_Review','portfolio/slides/Portfolio_Brief','Ba quyết định nên diễn thử và các trường hợp cần dừng'],
    ['Giữ hẹn P07','appointment/word/Appointment_Review','appointment/slides/Appointment_Brief','Vì sao 54 ca tăng điểm vẫn có thêm hẹn bất lợi?'],
    ['Lịch liên hệ P01','scale_study/word/Scale_Review','scale_study/slides/Scale_Brief','Khi nào một lịch đủ quỹ cuối kỳ vẫn vượt trần chi giữa kỳ?'],
    ['Đổi lịch giữa ca P07','shift/word/Shift_Review','shift/slides/Shift_Brief','Điểm tiền tăng có thể đi cùng nhiều hẹn bị hủy hoặc lùi giờ hơn'],
    ['Tiếp quỹ ATM P13','refill/word/Refill_Review','refill/slides/Refill_Brief','Lịch giữ được mục tiêu toàn mạng vẫn có máy thiếu tiền'],
    ['Dự phòng vốn','reserve/word/Reserve_Review','reserve/slides/Reserve_Brief','Đánh đổi giữa điểm kinh tế và thiếu vốn trong 5% lượt xấu nhất'],
    ['Bảo vệ quyết định','practice/word/Defense_Workbook','practice/slides/Defense_Brief','Tập phiếu 12 đề và bốn tình huống phản biện có hướng dẫn'],
    ['Ba quyết định bán lẻ','stress/word/Stress_Review','stress/slides/Stress_Brief','Gói dịch vụ, tái tục và tiếp quỹ khi giả định thay đổi'],
    ['Lập lại lịch P01','scheduling/word/Scheduling_Review','scheduling/slides/Scheduling_Brief','63 đề, ba ví dụ và cách nhận biết lịch đã tối ưu']
  )
  // END EXTENDED STUDIES
  const series = (data,ref) => data.scores.map(s=>s.solve-s[ref])
  function graph(data, ref, key) {
    const values = series(data,ref)
    const positives = Math.max(0,...values), negatives = Math.min(0,...values)
    const height = 113, bottom=137, pitch=450/values.length
    const scale = height/((positives-negatives)||1), base=bottom+scale*negatives
    const marks = values.map((v,i) => {
      const x=25+(i+.5)*pitch, y=base-scale*v, w=Math.min(38,pitch*.6)
      const emph=String(key)===String(data.seeds[i])
      const peak=(v!==0 && (v===positives||v===negatives) && values.indexOf(v)===i)
      return `<g><title>Hạt ${data.seeds[i]} · ${delta(v)}</title>
        <rect x="${x-w/2}" y="${Math.min(base,y)}" width="${w}" height="${Math.max(1,Math.abs(y-base))}" fill="${v<0?'var(--loss)':'var(--win)'}" rx="2"/>
        ${peak?`<text x="${Math.min(424,Math.max(66,x))}" y="${v>0?17:157}" font-weight="600">${delta(v)}</text>`:''}
        <text x="${x}" y="179" font-weight="${emph?700:400}">${data.seeds[i]}</text>
        ${emph?`<path d="M${x-13} 185h26" stroke="currentColor" stroke-width="2"/>`:''}
        </g>`
    }).join('')
    return `<svg viewBox="0 0 490 194" class="pd-plot" role="img" aria-label="Đề xuất trừ đối chứng theo hạt. ${data.seeds.map((s,i)=>s+' đạt '+delta(values[i])).join('. ')}">
      ${[24,52,80,109,137].map(y=>`<path d="M25 ${y}h450" stroke="currentColor" stroke-dasharray="2 5" opacity=".22"/>`).join('')}
      <path d="M25 ${base}h450" stroke="currentColor" opacity=".6"/>
      <text x="9" y="${base+4}">0</text>
      ${marks}</svg>`
  }

  function spotlight() {
    const p=item(selected), data=study(selected)
    const ref=p.comparator, v=data.paired[ref], scope=document.getElementById('pd-live')
    scope.innerHTML=`<div class="pd-align"><b>${selected} / ${buttons[selected]}</b><a href="${details(p)}">Kiểm từng hạt ↗</a></div>
      <div class="pd-diff"><strong class="${v.mean<0?'amber':''}">${delta(v.mean)}</strong> ${esc(p.unit)}</div>
      <p>Chênh lệch bình quân với “${labels(selected,ref)}”</p>
      ${graph(data,ref)}
      <div class="pd-align pd-bound"><span>${v.wins} thắng · ${v.ties} hòa · ${v.losses} thua</span><span>Theo hạt mô phỏng</span></div>`
    document.querySelectorAll('[data-focus-case]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.focusCase===selected)))
  }
  const fold = v=>v.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g,'').replaceAll('đ','d').trim()
  function cards() {
    const needle=fold(query)
    const visible=projects.filter(p=>(group==='ALL'||p.outcome===group)&&fold([p.project,p.title,p.method,p.kpi].join(' ')).includes(needle))
    document.getElementById('pd-count').textContent=visible.length+' / '+projects.length+' đề tài'
    document.getElementById('pd-list').innerHTML=visible.map(p=>{
      const data=study(p.project), d=data.paired[p.comparator]
      return `<a class="pd-result" href="${details(p)}">
        <span class="pd-code">${p.project}</span>
        <span class="pd-title"><b>${esc(p.title)}</b><small>${esc(p.method)}</small></span>
        <span class="pd-cmp">${labels(p.project,p.comparator)}<small>${d.n} hạt · ${d.wins} thắng</small></span>
        <span class="pd-value"><b class="${cls(d.mean)}">${delta(d.mean)}</b><small>${esc(p.unit)}</small></span>
        ${tag(p)}<span class="pd-arr" aria-hidden="true">→</span></a>`
    }).join('') || '<p class="pd-empty">Không có đề tài phù hợp. Thử đổi từ khóa hoặc chọn tất cả.</p>'
    document.querySelectorAll('[data-filter]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.filter===group)))
  }
  function reports(){
    return `<section id="pd-reports">${head('03 / Tài liệu','Báo cáo và trình chiếu',
      'Các bộ tài liệu đi kèm mã dựng, số liệu nguồn và hướng dẫn kiểm. Mở trên GitHub rồi tải về để chỉnh sửa.')}
      <div class="pd-papers">${files.map(([name,doc,ppt,d])=>`<div>
        <span><b>${name}</b><small>${d}</small></span>
        <a href="${source('reports/'+doc+'.docx')}" aria-label="Word · ${name}">Word ↗</a>
        <a href="${source('reports/'+ppt+'.pptx')}" aria-label="Slide · ${name}">Slide ↗</a></div>`).join('')}</div>
      <div class="pd-foot"><a href="${source('publication/claims/README.md')}">Đính chính và kiểm số liệu</a>
        <a href="${source('RESEARCH.md')}">Nguồn nghiên cứu</a><a href="${gh}/releases">Các bản phát hành</a></div>
    </section>`
  }

  function showcase(){
    main.innerHTML=`<section class="pd-hero">
      <div class="pd-explain">
        <span class="pd-index">Ngân hàng bán lẻ &nbsp; / &nbsp; AI &amp; Tối ưu hóa</span>
        <h1>Quyết định nào<br> <em>tốt hơn?</em></h1>
        <p>Thay đổi ngân sách, xếp lại lịch và so sánh thuật toán trên cùng dữ liệu mô phỏng. Mỗi kết quả đều có thể kiểm đến từng lượt chạy.</p>
        <div class="pd-actions"><a href="${safeStudio('impact/')}impact/">Thử phân bổ hỗ trợ →</a><a href="#projects">Xem 16 đề tài ↓</a></div>
      </div>
      <section class="pd-chart" aria-label="So sánh theo hạt">
        <div class="pd-picks" role="group" aria-label="Chọn ví dụ">${lens.map(id=>`<button type="button" data-focus-case="${id}">${buttons[id]}</button>`).join('')}</div>
        <div id="pd-live" aria-live="polite"></div>
      </section>
    </section>
    <p class="pd-disclaimer">${esc(evidence.notice)}</p>
    <div class="pd-numbers">
      ${[[summary.projects,'đề tài có mã chạy'],[summary.pairs,'cặp đề tài và hạt'],[summary.decisions,'phương án đã chấm'],[summary.outcomes.BETTER,'đề xuất xếp loại tốt hơn']].map(([n,t])=>`<div><strong>${n}</strong>${t}</div>`).join('')}
    </div>
    <section class="pd-section">
      ${head('01 / Thực hành','Tự đưa ra quyết định','Chọn phương án trước khi xem kết quả. Tất cả kịch bản dưới đây chạy trực tiếp trong trình duyệt.')}
      <div class="pd-shelves">${chapters.map(([path,n,kind,title,d])=>
        `<a href="${safeStudio(path)+path}${path==='scheduling/' && local && workspaces.includes('scheduling') ? '?local=1' : ''}"><span class="pd-index">${kind}<i aria-hidden="true">↗</i></span>
        <h3>${title}</h3><p>${d}</p></a>`).join('')}</div>
      <div class="pd-foot"><a href="#lab">Mở bản thực hành gốc</a><a href="#flow">Xem luồng phối hợp</a><a href="#practice">Giải bài tập phân bổ</a></div>
    </section>
    <section id="pd-projects">
      ${head('02 / Nghiên cứu','16 bài toán ngân hàng bán lẻ',
        'Điểm cao hơn tốt hơn. Đề xuất trừ đối chứng có điểm trung bình cao nhất trong từng bài. Đối chứng được chọn sau khi xem điểm.')}
      <div class="pd-summary"><p><b>${summary.positive} đề tài có điểm trung bình cao hơn, ${summary.zero} hòa và ${summary.negative} thấp hơn.</b>
        Chỉ xếp loại tốt hơn khi vượt mọi đối chứng ở từng hạt. P04 không vi phạm tại lúc chốt nhưng vượt trần vốn sau biến động ở 6 trong 10 lượt.</p>
        <a href="${source('publication/evidence/README.md')}">Cách tính và giới hạn ↗</a></div>
      <div class="pd-filters"><div class="pd-toggles" role="group" aria-label="Lọc theo kết quả">
        ${Object.entries({ALL:'Tất cả',...label}).map(([id,name])=>`<button type="button" data-filter="${id}">${name}${id==='ALL'?'':' · '+summary.outcomes[id]}</button>`).join('')}</div>
        <div class="pd-search"><span id="pd-count" role="status"></span>
        <input id="pd-find" type="search" aria-label="Tìm đề tài" placeholder="Tìm theo mã, tên, thuật toán…" autocomplete="off"></div></div>
      <div class="pd-roster"><div class="pd-result pd-column"><span>Mã</span><span>Đề tài và phương pháp</span><span>Đối chứng</span><span>Chênh lệch</span><span>Xếp loại</span></div><div id="pd-list"></div></div>
      <p class="pd-small">Quy mô chuẩn. Mỗi dòng có đơn vị và kỳ đo riêng. Phân loại giữ nguyên theo đợt đầu tiên. Chọn tên đề tài để xem dữ liệu và các đính chính.</p>
    </section>
    ${reports()}
    <aside class="pd-trail">
      <div><span class="pd-index">04 / Tái lập</span><h2>Tự chấm lại 335 phương án</h2>
      <p>Tải gói dữ liệu kèm bản phát hành và mở thư mục mã đã cài thư viện. Đặt gói cạnh tệp lab.py rồi chạy lệnh bên dưới để chấm trên dữ liệu đã lưu. Muốn sinh lại dữ liệu từ hạt, xem điều kiện về phiên bản và hệ điều hành trong hướng dẫn.</p></div>
      <div class="pd-foot"><a href="${gh}/releases/download/v2.4.0/${archive.name}">${archive.name} · ${fmt(archive.bytes/1000000,1)} MB ↓</a>
        <a href="${source('publication/evidence/README.md')}">Xem hướng dẫn ↗</a></div>
      <code>python -m publication.evidence --check --archive ${archive.name}</code>
      <small>SHA-256 &nbsp; ${archive.sha256}</small>
    </aside>`
    document.querySelectorAll('[data-focus-case]').forEach(b=>b.onclick=()=>{
      selected=b.dataset.focusCase
      spotlight()
    })
    const find=document.getElementById('pd-find')
    find.value=query
    find.oninput=()=>{query=find.value;cards()}
    document.querySelectorAll('[data-filter]').forEach(b=>b.onclick=()=>{
      group=b.dataset.filter
      cards()
    })
    spotlight()
    cards()
  }

  const explain = {
    BETTER:'Đề xuất vượt mọi đối chứng trên từng hạt.',
    NO_GAIN:'Đề xuất hòa với đối chứng mạnh nhất trên từng hạt.',
    WORSE:'Đề xuất thua đối chứng mạnh nhất ở tất cả các hạt.',
    MIXED:'Kết quả không thỏa điều kiện tốt hơn, hòa hoặc kém hơn trên toàn bộ mẫu.'
  }
  function detail(p,seed,method) {
    const id=p.project, data=study(id), refs=Object.keys(data.paired)
    const i=data.seeds.findIndex(s=>String(s)===seed)
    const focus=i<0 ? 0 : i, row=p.runs[focus], raw=data.scores[focus]
    const ref=refs.includes(method) ? method : p.comparator
    const diffs=series(data,ref), d=data.paired[ref]
    const dropped=diffs.map((_,index)=>diffs.filter((v,j)=>j!==index).reduce((a,v)=>a+v,0)/(d.n-1))
    const fileLink=(path,title)=>`<a href="${source(path)}">${title} ↗</a>`
    const links=[[p.readme,'Đề bài'],[p.code,'Mã thuật toán'],[p.evidence,'Kết quả gốc'],[p.review,'Kiểm độc lập']]
    const prefix=details(p)+'/'
    const alt = ref!==p.comparator
    const result=+raw.solve-raw[ref]
    const pos=projects.indexOf(p)
    const sample = p.command.replace(/--seed \d+$/, '--seed '+row.seed)
    main.innerHTML=`<div class="pd-align pd-crumb">
      <a href="#projects">← Danh mục đề tài</a>
      <select aria-label="Chuyển đề tài" id="pd-select">${projects.map(q=>
        `<option value="${q.project}"${id===q.project?' selected':''}>${q.project} · ${esc(q.title)}</option>`).join('')}</select>
      </div>
      <section class="pd-profile">
        <div><span class="pd-index">${id} / Dữ liệu giả lập · Quy mô chuẩn</span>
        <h1>${esc(p.title)}</h1><p>${esc(p.method)} · ${fmt(p.n)} ${esc(p.n_unit)} mỗi hạt</p>
        <div class="pd-foot">${links.map(l=>fileLink(...l)).join('')}</div>
        </div>
        <aside><b>${tag(p)} Xếp loại gốc</b><p>${explain[p.outcome]} ${esc(p.warning)}</p>
          ${fileLink(p.warning_path,'Căn cứ và giới hạn')}</aside>
      </section>
      <p class="pd-disclaimer">${esc(evidence.notice)}</p>
      <section class="pd-pair">
        <article class="pd-card">
          <span class="pd-index">So sánh ghép cặp · ${d.n} hạt</span>
          <h2>${esc(p.kpi)}</h2>
          <label class="pd-picker">Đổi đối chứng
            <select id="pd-method">${refs.map(k=>`<option value="${k}"${ref===k?' selected':''}>${labels(id,k)}${k===p.comparator?' · mạnh nhất':''}</option>`).join('')}</select>
          </label>
          <div class="pd-diff"><strong class="${cls(d.mean)}">${delta(d.mean)}</strong> ${esc(p.unit)}</div>
          <p>Đề xuất trừ đối chứng, trung bình trên cùng tập hạt.</p>
          ${graph(data,ref,row.seed)}
          <div class="pd-align pd-tally"><b>${d.wins} thắng</b><b>${d.ties} hòa</b><b>${d.losses} thua</b></div>
        </article>
        <article class="pd-card">
          <span class="pd-index">Độ bất định</span><h2>Nếu bỏ một lượt?</h2>
          <dl class="pd-metrics">
          ${[
            ['Điểm đề xuất',digit(data.mean.solve)],
            ['Điểm đối chứng',digit(data.mean[ref])],
            ['Khoảng t 95% của chênh lệch',d.sd===0?'Mẫu không biến thiên':d.ci95.map(delta).join(' đến ')],
            ['Chênh lệch thấp nhất',delta(d.worst)],
            ['Chênh lệch cao nhất',delta(d.best)],
            ['Trung bình khi bỏ lần lượt từng hạt',delta(Math.min(...dropped))+' đến '+delta(Math.max(...dropped))]
          ].map(([k,v])=>`<div><dt>${k}</dt><dd>${v}</dd></div>`).join('')}</dl>
          <p class="pd-small">Đơn vị là ${esc(p.unit)}. Khoảng t dùng các hiệu ghép cặp. Mẫu nhỏ và việc chọn đối chứng sau quan sát hạn chế khả năng suy rộng. Dải bỏ một lượt là phân tích độ nhạy.</p>
          <p class="pd-caption">${alt?'Bạn đã đổi đối chứng. Phân loại gốc vẫn dùng tất cả đối chứng và từng hạt.':'Đối chứng đang chọn có điểm trung bình cao nhất ngoài phương án đề xuất. Chênh lệch trong 10⁻⁸ được coi là hòa.'}</p>
        </article>
      </section>
      <section class="pd-ledger">
        <div class="pd-align"><h2>Kiểm từng lượt chạy</h2>
          <a href="${gh}/releases/download/v2.4.0/${archive.name}">Tải dữ liệu gốc ↓</a>
        </div>
        <p>Chọn một hạt để xem lệnh tái tạo và mã băm. Điểm đã làm tròn sau khi tính hiệu.</p>
        <div class="pd-verify">
        <div id="pd-rows"><div class="pd-run pd-column"><span>Hạt</span><span>Đối chứng</span><span>Đề xuất</span><span>Chênh lệch</span></div>
        ${data.seeds.map((s,j)=>`<a class="pd-run" href="${prefix+s+'/'+ref}" ${j===focus?'aria-current="true"':''}>
          <b>${s}</b><span>${digit(data.scores[j][ref])}</span><span>${digit(data.scores[j].solve)}</span>
          <b class="${cls(diffs[j])}">${delta(diffs[j])}</b></a>`).join('')}</div>
        <article class="pd-runfile"><div class="pd-align"><h3>Hạt ${row.seed}</h3><small>${fmt(row.wall_s,3)} giây</small></div>
          <p>${status(row.status)} · ${row.violations} vi phạm khi chốt</p>
          <strong>${digit(raw.solve)} − (${digit(raw[ref])}) ≈ ${delta(result)}</strong>
          <p>Lệnh chạy mới</p>
          <code>${esc(sample)}</code>
          <p>Đối chiếu với thư mục trong gói dữ liệu gốc</p>
          <code>runs/${esc(p.run)}/${row.seed}/${id}/</code>
          <details><summary>SHA-256 của đầu vào và hai quyết định</summary>
            ${[['input',row.input_hash],['solve',row.decision_hashes.solve],[ref,row.decision_hashes[ref]]].map(([field,value])=>`<p>${field}.json</p><code>${value}</code>`).join('')}
          </details>
          <small>Dấu băm dùng cho dữ liệu gốc. Kết quả giải lại có thể khác theo thư viện, giới hạn thời gian và cấu hình máy.</small>
        </article></div>
        <div class="pd-foot"><a href="${source('publication/evidence/README.md')}">Hướng dẫn kiểm</a>
          ${pos<12?`<a href="#${id}">Thử cỡ nhỏ →</a>`:''}
          <a href="${details(projects[(pos+1)%projects.length])}">Đề tài tiếp theo →</a></div>
      </section>`
    document.getElementById('pd-select').onchange=e=>{
      location.hash='#evidence/'+e.target.value
    }
    document.getElementById('pd-method').onchange=e=>{
      location.hash=prefix+row.seed+'/'+e.target.value
    }
  }

  function navigation(section) {
    const links = [['home','Tổng quan'],['projects','Đề tài'],['lab','Thử nghiệm'],['flow','Điều phối'],['reports','Báo cáo']]
    const nav=document.querySelector('header nav')
    const studio=nav.querySelector('#studio')
    nav.replaceChildren(...links.map(([href,label])=>{
      const a=document.createElement('a')
      a.textContent=label
      a.href='#'+href
      if(section===href){a.className='active';a.setAttribute('aria-current','page')}
      return a
    }),studio)
  }
  const original=document.title
  let active='', lastSeed
  return hash => {
    const [name,code,seed,ref]=hash.split('/')
    const p=name==='evidence'&&item(code)
    const route=['home','projects','reports'].includes(name)
    const key = seed ?? (p ? String(p.runs[0].seed) : '')
    if (name==='evidence' && (!p || hash.split('/').length>4 ||
        !p.runs.some(r=>String(r.seed)===key) ||
        (ref!==undefined && !Object.hasOwn(study(p.project).paired,ref)))) {
      active=''
      main.classList.add('pd')
      navigation('projects')
      document.title='Kiểm lại đường dẫn | Retail Decision Lab'
      main.innerHTML='<p role="alert">Đường dẫn không khớp đề tài, hạt hoặc đối chứng đã công bố. <a href="#projects">Mở lại danh mục</a></p>'
      window.scrollTo(0,0)
      return true
    }
    const same = !!p&&active===p.project
    navigation(p?'projects':route?name:name==='flow'?'flow':'lab')
    document.title=p?p.project+' · '+p.title+' | Retail Decision Lab':original
    main.classList.toggle('pd', !!(p||route))
    if(!p&&!route){
      active=''
      return false
    }
    if(p){
      const where=document.activeElement?.id==='pd-select' ? 'pd-select' :
        same ? (lastSeed===key?'pd-method':'pd-rows') : ''
      const old=where&&document.getElementById(where)
      const y=old?old.getBoundingClientRect().top:0
      detail(p,seed,ref)
      active=p.project
      lastSeed=key
      if (where){
        const control=where!=='pd-rows'?document.getElementById(where):document.querySelector('.pd-run[aria-current]')
        if(control)control.focus({preventScroll:true})
        if(old)window.scrollBy(0,document.getElementById(where).getBoundingClientRect().top-y)
      } else window.scrollTo(0,0)
    } else {
      showcase()
      active=name
      if(name==='home')window.scrollTo(0,0)
      else document.getElementById('pd-'+name).scrollIntoView()
    }
    return true
  }
})()
// END DIRECTORY
function navigate(){
 const hash=location.hash.slice(1)||'home'
 const p=catalog.projects.find(p=>p.pid===hash)
 document.querySelectorAll('nav a').forEach(a=>a.classList.toggle("active",a.hash==='#'+(p?'P01':hash)))
 if(directory(hash))return
 if(p)sandbox(p)
 else if(hash==='results')results()
 else if(hash==='flow')flow()
 else if(hash==='practice')practice()
 else home()
 window.scrollTo(0,0)
}
async function start(){
 const r=await fetch('catalog.json')
 // CHECK DIRECTORY
 if(!r.ok)throw Error('Thiếu tệp catalog.json.')
 // END CHECK
 catalog=await r.json()
 // VERIFY DIRECTORY
 verifyDirectory(catalog)
 // END VERIFY
 if(['localhost','127.0.0.1'].includes(location.hostname)){
  try{local=(await (await fetch('api/status')).json()).local===true}catch{}
  if(local){
   const link=document.querySelector('#studio')
   try{
    const status=await (await fetch('api/studio/status')).json()
    if(!status.studio)throw Error()
    workspaces=Array.isArray(status.workspaces)?status.workspaces:['studio','adaptive']
   }
   catch{link.href='https://gaudenaq.github.io/retail-decision-lab/studio/';link.textContent='Studio ↗'}
  }
 }
 document.querySelector('#mode').textContent=local?'Máy cục bộ · có thể chạy lại':'Bản công khai · kết quả lưu sẵn'
 window.addEventListener('hashchange',navigate)
 navigate()
}
start().catch(e=>{main.textContent='Không tải được kết quả. Hãy mở bằng python lab.py demo. '+e.message})

// Paired comparisons use only exported results. No policy is reselected within a seed.
function results(pid='P01', reference){
 const all=catalog.comparison
 if(!all){main.innerHTML='<p>Chưa có dữ liệu đánh giá. Chạy python tools/explorer.py tại gốc kho.</p>';return}
 const p=all[pid], ids=Object.keys(all), keys=Object.keys(p.paired)
 const strongest=keys.reduce((a,b)=>p.mean[b]>p.mean[a]?b:a)
 const chosen=keys.includes(reference)?reference:strongest
 const d=p.paired[chosen], ext=Number(pid.slice(1))>12
 const labels={...methods,baseline:comparisons[pid]?.[0]||({P13:'Lịch định kỳ',P14:'Mật độ',P15:'Ngưỡng cố định',P16:'Xếp theo ROI'})[pid],
    buffered:'Nạp có dự phòng',planned:'Theo dòng tiền đã biết',unique:'Phủ khách duy nhất',value_first:'Lợi ích ròng trước'}
 const path=ext?'reports/extended/'+pid+'.json':'reports/evaluation.json'
 const selectors=list=>list.map(id=>`<button type="button" title="${esc(all[id].title)}" data-pid="${id}" aria-pressed="${id===pid}">${id}</button>`).join('')
 const diff=p.scores.map(s=>s.solve-s[chosen])
 main.innerHTML=`<section class="compare">
  <div class="line"><div><span class="kicker">Báo cáo thực nghiệm</span><h1>Đổi đối chứng, kiểm lại kết luận</h1></div>
  <a class="btn" href="${gh}/blob/main/FINAL.md" target="_blank" rel="noopener">Báo cáo đầy đủ ↗</a></div>
  <p class="lede">Từng cặp dùng chung dữ liệu và nguồn lực. Chọn bài và cách so sánh để xem cả những lần phương án đề xuất kém hơn.</p>
  ${disclaimer()}
  <div class="pager" role="group" aria-label="Chọn bài">${selectors(ids.slice(0,12))}
   ${ids.length>12?' <small style="align-self:center">Mở rộng</small>'+selectors(ids.slice(12)):''}</div>
  <div class="columns">
   <div class="pad panel">
    <div class="badge">${pid} · ${fmt(p.n)} đơn vị mỗi lượt</div>
    <h2>${esc(p.title)}</h2>
    <label>Chọn đối chứng<select id="reference">${keys.map(k=>`<option value="${k}" ${chosen===k?'selected':''}>${esc(labels[k]||k)}${k===strongest?' • cao nhất':''}</option>`).join('')}</select></label>
    <p class="fine detail">Mặc định là đối chứng có điểm trung bình cao nhất sau khi xem toàn bộ mẫu. Giữ cùng một quy tắc cho mọi lượt.</p>
    <div class="kpis">${metric('Trung bình đối chứng',fmt(p.mean[chosen]))}${metric('Trung bình đề xuất',fmt(p.mean.solve))}</div>
    <p class="fine">${p.kpi} · ${p.unit}. Điểm cao hơn được ưu tiên.</p>
    <div class="actions"><a href="${gh}/tree/main/projects/${pid}">Đọc mô hình ↗</a><a href="${gh}/blob/main/${path}">Xem tệp gốc ↗</a></div>
   </div>
   <div class="pad panel" aria-live="polite">
    <h3>Chênh lệch từng lượt</h3>
    <div class="kpis">${metric('Đề xuất trừ đối chứng',sign(d.mean),cls(d.mean))}${metric('Thắng / hòa / thua',d.wins+' / '+d.ties+' / '+d.losses)}${metric('Thấp nhất',sign(d.worst),cls(d.worst))}</div>
    ${bars(diff.map((v,i)=>['Seed '+p.seeds[i],v,true]))}
    <p class="detail">Khoảng mô tả 95% cho chênh lệch trung bình từ <strong>${fmt(d.ci95[0])}</strong> đến <strong>${fmt(d.ci95[1])}</strong> ${p.unit}.</p>
    <p class="fine">Khoảng t ghép cặp từ ${diff.length} lượt chỉ phản ánh biến động của mô phỏng. Mẫu nhỏ và việc chọn đối chứng sau quan sát hạn chế khả năng suy rộng.</p>
   </div>
  </div>
  ${p.study?frontier(p):''}
  <div class="actions"><a href="${gh}/raw/main/reports/Retail_Decision_Lab.docx">Tải báo cáo Word</a><a href="${gh}/raw/main/reports/Retail_Decision_Lab.pptx">Tải PowerPoint</a>
    <small>12 bài chính và phụ lục 4 nghiên cứu mở rộng.</small></div>
 </section>`
 main.querySelectorAll('[data-pid]').forEach(button=>button.onclick=()=>{
   results(button.dataset.pid); main.querySelector('[aria-pressed=true]').focus({preventScroll:true})
 })
 main.querySelector('#reference').onchange=e=>{results(pid,e.target.value);main.querySelector('#reference').focus({preventScroll:true})}
}

function frontier(p){
 const a=p.study, values=a.rows.map(r=>r.value), times=a.rows.map(r=>Math.log10(r.ms))
 const x=v=>83+380*(Math.log10(v)-Math.min(...times))/(Math.max(...times)-Math.min(...times)||1)
 const lo=Math.min(...values),hi=Math.max(...values)
 const y=v=>209-162*(v-lo)/(hi-lo||1)
 const place=a.rows.map(r=>[x(r.ms),y(r.value)])
 // Points stay at their measurements. Move the number away from near-coincident points.
 const notes=place.map(([u,v],i)=>{
    const near=place.findIndex(([m,n],j)=>j!==i&&Math.hypot(m-u,n-v)<37)
    const dx=near===-1?0:(u<place[near][0]?-13:13),dy=near<i?-16:17
    return [u+dx,v+dy]
 })
 return `<div class="line section"><div><h2>Đánh đổi giữa thời gian, nguồn lực và kết quả</h2>
  <p>Thử trong quá trình phát triển, tách khỏi phần đánh giá phía trên. Mỗi cấu hình lấy trung bình ${a.seeds.length} seed ở cỡ ${fmt(a.n)}.</p></div>
  <a href="${gh}/blob/main/projects/${p.pid}/study.csv">Toàn bộ thí nghiệm ↗</a></div>
  <div class="sub"><div class="pad panel"><h3>${p.kpi}</h3><p class="fine">${p.unit} · Điểm càng cao càng tốt</p>
   <div class="chart"><svg viewBox="0 0 516 272" role="img" aria-label="Các điểm thể hiện thời gian giải và điểm trung bình. Bảng số bên dưới.">
   ${[lo,(lo+hi)/2,hi].map(v=>`<path d="M62 ${y(v)}H488" stroke="#cfdfdd" stroke-dasharray="4 4"/><text x="55" y="${y(v)+5}" text-anchor="end" font-size="14" fill="#506970">${fmt(v,0)}</text>`).join('')}
   <path d="M62 19V232H488" stroke="#739592" fill="none"/>
   ${[Math.min(...times),(Math.min(...times)+Math.max(...times))/2,Math.max(...times)].map(t=>`<text x="${x(10**t)}" y="253" text-anchor="middle" font-size="14" fill="#506970">${fmt(10**t,1)} ms</text>`).join('')}
   ${place.map(([u,v],i)=>`<g><title>${a.rows[i].name}, ${fmt(a.rows[i].ms)} ms, ${fmt(a.rows[i].value)}</title><path d="M${u} ${v} L${notes[i][0]} ${notes[i][1]}" stroke="#558c7f"/><circle cx="${u}" cy="${v}" r="5" fill="#007158" stroke="white"/><text x="${notes[i][0]}" y="${notes[i][1]+5}" fill="#143239" stroke="#fff" paint-order="stroke" stroke-width="4" font-size="16" font-weight="600" text-anchor="middle">${i+1}</text></g>`).join('')}
   </svg></div><p class="fine">Trục ngang dùng thang logarit theo mili giây. Thời gian đo phần giải, phụ thuộc máy và thứ tự chạy.</p></div>
   <div class="panel pad"><h3>Cấu hình và nguồn lực</h3><p class="fine">Seed ${a.seeds.join(', ')}</p><div class="detail">
   ${a.rows.map((r,i)=>`<div class="key"><b>${i+1}</b><span>${r.name} · ${fmt(r.value)} ${p.unit}<small>${fmt(r.ms,3)} ms · ${fmt(r.cost)} ${a.unit}</small></span></div>`).join('')}</div>
   <p class="fine">${({P01:'Giữ ít đề xuất giảm số biến, nhưng có thể bỏ mất cách đổi kênh tốt.',P02:'Duyệt có lưu và duyệt trực tiếp xét cùng lưới. So thời gian để thấy tác động của việc tái sử dụng phép tính.',P03:'Nới quỹ làm tăng giá trị có thể đạt, đồng thời tăng mức phải dự phòng.',P04:'Nhiều vốn giúp mở rộng lựa chọn. Cần xem riêng tổn thất khi rủi ro thực tế cao hơn dự báo.'})[p.pid]}</p></div></div>`
}
