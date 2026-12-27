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
 <div class="panel scroll"><table><thead><tr><th>Quyết định</th><th>Quy mô</th><th class="right">Đối chứng</th><th class="right">Đề xuất</th><th class="right">Chênh lệch</th><th class="right">Tổng thời gian</th><th class="right">Vi phạm</th></tr></thead><tbody>
 ${catalog.projects.map(p=>{
  const v=initial(p)
  return `<tr><td><a href="#${p.pid}"><span class="id">${p.pid}</span><div>${p.title}<small>${v.unit} · ${status(v.methods.solve.status)}</small></div></a></td>
    <td>${fmt(v.n)}</td><td class="right">${fmt(v.methods.baseline.kpi)}</td><td class="right">${fmt(v.methods.solve.kpi)}</td>
    <td class="right ${cls(v.delta)}"><b>${sign(v.delta)}</b></td><td class="right">${fmt(v.wall,3)} s</td><td class="right">${v.violations}</td></tr>`
 }).join('')}</tbody></table></div>
 <p class="notice">Cỡ small, seed 42. Kết quả một lượt chỉ để trình diễn. Chọn tên bài để kiểm tra chi tiết và mở bằng chứng.</p>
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
function showResult(v){
 const pid=v.project
 const labels={...methods,baseline:comparisons[pid][0],solve:comparisons[pid][1]}
 const suggested=v.methods.solve
 const ref=v.evidence||`runs/${v.run}/${pid}/metrics.json`
 const switches=Object.entries(v.params).filter(([k])=>k in catalog.projects.find(p=>p.pid===pid).controls)
 const command=`python lab.py run ${pid} --profile ${v.profile} --seed ${v.seed} ${switches.map(([k,v])=>'--set '+k+'='+v).join(' ')}`
 document.querySelector('#results').innerHTML=`
 <div class="line"><div><span class="kicker">${v.evidence?'Kết quả đã lưu':'Vừa chạy bộ giải'} · seed ${v.seed} · n = ${fmt(v.n)}</span>
 <h2>${v.kpi}</h2><p class="lead">${v.unit}</p></div></div>
 <div class="kpis">${metric('Chênh lệch với đối chứng',sign(v.delta),cls(v.delta))}${metric('Vi phạm ràng buộc',v.violations)}${metric('Thời gian toàn lượt',fmt(v.wall,3)+' s')}</div>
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
 ${!local?`<details open><summary>Chạy bộ giải trên máy</summary><code>python lab.py demo</code><a class="fine" href="${gh}#readme">Hướng dẫn cài đặt ↗</a></details>`:''}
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
   showResult(selected.result);note.textContent="Đã đọc lượt chạy "+selected.result.run.slice(0,15)
   return
  }
  f.querySelectorAll('button,input').forEach(el=>el.disabled=true)
  note.textContent="Đang giải và kiểm tra quyết định…"
  try{
   const r=await fetch('api/run',{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({project:p.pid,params,seed})})
   const v=await r.json()
   if(!r.ok)throw new Error(v.error)
   if(f.isConnected)showResult(v)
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
function navigate(){
 const hash=location.hash.slice(1)||'home'
 const p=catalog.projects.find(p=>p.pid===hash)
 document.querySelectorAll('nav a').forEach(a=>a.classList.toggle("active",a.hash==='#'+(p?'P01':hash)))
 if(p)sandbox(p)
 else if(hash==='results')results()
 else if(hash==='flow')flow()
 else if(hash==='practice')practice()
 else home()
 window.scrollTo(0,0)
}
async function start(){
 const r=await fetch('catalog.json')
 catalog=await r.json()
 if(['localhost','127.0.0.1'].includes(location.hostname)){
  try{local=(await (await fetch('api/status')).json()).local===true}catch{}
  if(local){
   const link=document.querySelector('#studio')
   try{if(!(await (await fetch('api/studio/status')).json()).studio)throw Error()}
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
