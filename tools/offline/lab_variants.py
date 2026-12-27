"""The archived lab used a single baseline. Keep the historical ZIP reproducible.

Each substitution must be unique and the resulting complete script remains
subject to the original SHA-256 checks in build.py. A new portable edition
can use the reverse direction after verifying its complete input.
"""

from hashlib import sha256


def before_example_commands(text: str) -> str:
    """Restore the locked offline source. Those pages omit replay commands entirely."""
    start, stop = "// BEGIN REPLAY COMMANDS\n", "// END REPLAY COMMANDS\n"
    if start not in text and stop not in text:
        return text
    if text.count(start) != 1 or text.count(stop) != 1:
        raise ValueError("Unexpected snapshot replay block")
    a, b = text.index(start), text.index(stop) + len(stop)
    pin = "3a7bba3447a605348ca9e9a28c2cd512183b778afce85decd562db0caca7ad64"
    if sha256(text[a:b].encode("utf-8")).hexdigest() != pin:
        raise ValueError("Unreviewed snapshot replay source")
    text = text[:a] + text[b:]
    changes = (
        ("""function showResult(v,request){
 const command=replayCommand(v,request)
 if(!command){
  document.querySelector('#results').innerHTML='<p role="alert">Không thể đối chiếu tham số với lượt chạy. Hãy tải lại trang.</p>'
  return false
 }
""", "function showResult(v){\n"),
        (""" const ref=v.evidence||`runs/${v.run}/${pid}/metrics.json`
""", """ const ref=v.evidence||`runs/${v.run}/${pid}/metrics.json`
 const switches=Object.entries(v.params).filter(([k])=>k in catalog.projects.find(p=>p.pid===pid).controls)
 const command=`python lab.py run ${pid} --profile ${v.profile} --seed ${v.seed} ${switches.map(([k,v])=>'--set '+k+'='+v).join(' ')}`
"""),
        ("<code>python studio.py serve --start home --port 0</code>", "<code>python lab.py demo</code>"),
        ('note.textContent=selected&&showResult(selected.result)!==false?"Đã đọc lượt chạy "+selected.result.run.slice(0,15):"Không thể đọc lượt chạy."',
         'showResult(selected.result);note.textContent="Đã đọc lượt chạy "+selected.result.run.slice(0,15)'),
        ("if(f.isConnected&&showResult(v,{project:p.pid,params,seed})===false)throw new Error('Thông tin lượt chạy không khớp.')",
         "if(f.isConnected)showResult(v)"),
    )
    for current, original in changes:
        if text.count(current) != 1:
            raise ValueError("Unexpected snapshot replay binding")
        text = text.replace(current, original, 1)
    return text


_VARIANTS = (
    (r''' <div class="panel scroll"><table><thead><tr><th>Quyết định</th><th>Quy mô</th><th class="right">Đối chứng</th><th class="right">Đề xuất</th><th class="right">Chênh lệch</th><th class="right">Tổng thời gian</th><th class="right">Vi phạm</th></tr></thead><tbody>
''', r''' <div class="panel scroll"><table><thead><tr><th>Quyết định</th><th>Quy mô</th><th class="right">Quy tắc gốc</th><th class="right">Đề xuất</th><th class="right">So với gốc</th><th class="right">So với cách khác tốt nhất</th><th class="right">Tổng thời gian</th><th class="right">Vi phạm khi chốt</th></tr></thead><tbody>
'''),
    (r'''  const v=initial(p)
''', r'''  const v=initial(p), top=alternative(v)
'''),
    (r'''    <td>${fmt(v.n)}</td><td class="right">${fmt(v.methods.baseline.kpi)}</td><td class="right">${fmt(v.methods.solve.kpi)}</td>
    <td class="right ${cls(v.delta)}"><b>${sign(v.delta)}</b></td><td class="right">${fmt(v.wall,3)} s</td><td class="right">${v.violations}</td></tr>`
''', r'''    <td>${fmt(v.n)}</td><td class="right">${fmt(v.methods.baseline.kpi)}<small>${esc(comparisons[p.pid][0])}</small></td><td class="right">${fmt(v.methods.solve.kpi)}</td>
    <td class="right ${cls(v.delta)}"><b>${sign(v.delta)}</b></td>
    <td class="right ${cls(top.gap)}"><b>${sign(top.gap)}</b><small>${esc(top.name)}</small></td><td class="right">${fmt(v.wall,3)} s</td><td class="right">${v.violations}</td></tr>`
'''),
    (r''' <p class="notice">Cỡ small, seed 42. Kết quả một lượt chỉ để trình diễn. Chọn tên bài để kiểm tra chi tiết và mở bằng chứng.</p>
''', r''' <p class="notice">Cỡ small, seed 42. Chênh lệch là điểm đề xuất trừ điểm so sánh. Cách khác tốt nhất được chọn sau khi chấm từng lượt, gồm cả quy tắc gốc. Vi phạm được tính lúc lập phương án. Mở P04 để xem mức vượt trần sau biến động.</p>
'''),
    (r'''function showResult(v){
''', r'''function alternative(v){
 const ranked=Object.entries(v.methods).filter(([k])=>k!=='solve')
 const [key,best]=ranked.reduce((a,b)=>a[1].kpi>=b[1].kpi?a:b)
 return {name:key==='baseline'?comparisons[v.project][0]:(methods[key]||key),gap:v.methods.solve.kpi-best.kpi}
}
function realizedP04(m){
 if(![m.excess_loss,m.excess_capital].every(Number.isFinite))return '<p class="note">Thiếu dữ liệu sau biến động.</p>'
 return `<div class="note"><p><b>Sau biến động mô phỏng</b> · Đề xuất vượt trần tổn thất ${fmt(m.excess_loss)} và vượt trần vốn ${fmt(m.excess_capital)} nghìn đồng. Hai mức vượt xét sau khi chốt. Việc đáp ứng giới hạn dự báo không bảo đảm đáp ứng dưới cú sốc.</p></div>`
}
function showResult(v){
'''),
    (r''' const suggested=v.methods.solve
''', r''' const suggested=v.methods.solve,top=alternative(v)
'''),
    (r''' <div class="kpis">${metric('Chênh lệch với đối chứng',sign(v.delta),cls(v.delta))}${metric('Vi phạm ràng buộc',v.violations)}${metric('Thời gian toàn lượt',fmt(v.wall,3)+' s')}</div>
''', r''' <div class="kpis">${metric('So với gốc · '+esc(labels.baseline),sign(v.delta),cls(v.delta))}${metric('So với cách khác tốt nhất · '+esc(top.name),sign(top.gap),cls(top.gap))}${metric('Thời gian toàn lượt',fmt(v.wall,3)+' s')}</div>
 <p class="fine">Vi phạm khi chốt · ${fmt(v.violations)}. Hai hiệu lấy điểm đề xuất trừ điểm từng cách được nêu. Cách so sánh tốt nhất được chọn sau khi chấm lượt này.</p>
 ${pid==='P04'?realizedP04(suggested):''}
'''),
)


def transform(text, *, modern: bool):
    """Translate only the baseline, comparator and post-decision disclosures."""
    for old, current in _VARIANTS:
        before, after = (old, current) if modern else (current, old)
        if text.count(before) != 1:
            raise ValueError("Unrecognized lab comparison fragment")
        text = text.replace(before, after)
    return text
