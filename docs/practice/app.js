"use strict";

(() => {
  const el = id => document.getElementById(id);
  const {problems, notice} = WORKBOOK;
  const codes = Object.keys(problems);
  const attempts = new Map();
  const topic = el("topic");
  let current;
  for (const code of codes) topic.add(new Option(code+" · "+problems[code].topic,code));

  function updateProgress() {
    const n = Array.from(attempts.values()).filter(x=>x.phase==="finished").length;
    el("progress").textContent = n+" / "+codes.length+" bài đã đối chiếu";
    el("track").replaceChildren(...codes.map(code=>{
      const cell = document.createElement("span");
      cell.className = (attempts.get(code)?.phase==="finished" ? "filled " : "")+
                       (current===code ? "now" : "");
      return cell;
    }));
  }

  function show(code, moveTo="") {
    current = code;
    const p = problems[code];
    if (!attempts.has(code)) attempts.set(code,Practice.fresh(p));
    const a = attempts.get(code);
    const choosing = a.phase==="choose", done = a.phase==="finished";
    const hidden = choosing && p.reveal;
    const until = hidden ? p.lock : p.fields.length;
    const marks = Practice.score(p,a);
    topic.value = code;
    document.title = code+" · "+p.topic+" · Retail Decision Lab";
    updateProgress();
    el("next").href = "#"+codes[(codes.indexOf(code)+1)%codes.length];
    el("next").textContent = code===codes.at(-1) ? "Về bài đầu →" : "Bài tiếp theo →";
    el("again").hidden = choosing;
    el("export").hidden = !done;
    el("feedback").textContent = "";
    el("explain").hidden = !done;
    el("explain").replaceChildren();
    // Only the checked, generated workbook supplies markup. User text goes into form values.
    el("problem").innerHTML =
      '<article><div class="tag">'+code+' &nbsp; / &nbsp; '+p.topic+'</div>'+
      '<h2>'+p.title+'</h2>'+p.ask+
      (hidden ? '<p class="pending">Còn một phiếu dữ liệu. Hãy chốt quyết định trước khi mở.</p>' :
       p.reveal ? '<section class="reveal" tabindex="-1" id="reveal"><h3>Dữ liệu sau khi chốt</h3>'+p.reveal+'</section>' : '')+
      '</article><form id="submission" autocomplete="off" novalidate>'+
      '<p class="overline">'+(done ? "Đã đối chiếu" : hidden ? "Phần 1 / 2" : p.reveal ? "Phần 2 / 2" : "Bài làm")+'</p>'+
      '<h3>'+(done ? "Kết quả từng ô" : "Bạn quyết định thế nào?")+'</h3>'+
      '<label for="note">'+p.decision+'</label>'+
      '<textarea id="note" maxlength="1600" rows="4" required placeholder="Phương án và lý do…"></textarea>'+
      (!choosing ? '<small>Đã khóa lựa chọn ban đầu.</small>' : '')+
      (until && !done ? '<p class="hint">Nhập số hoặc phân số như −1,5 hoặc 2/3. Không tách hàng nghìn. So sánh chính xác theo đơn vị từng ô.</p>' : '')+
      '<div id="numbers"></div>'+
      (done ? '<a class="jump" href="#explain">Xem lập luận mẫu ↓</a>' :
       '<p role="alert" id="error"></p><button type="submit">'+(hidden ? "Khóa và mở phiếu" : "Đối chiếu phép tính")+'</button>'+
       '<small>'+(hidden ? "Sau khi mở phiếu, chỉ có thể sửa lựa chọn bằng cách thử lại từ đầu." :
       "So với phương án chuẩn. Bạn tự đối chiếu lập luận.")+'</small>')+'</form>';
    const note = el("note");
    note.value = a.note;
    note.readOnly = !choosing;
    if (choosing) note.oninput = ()=>{ if (a.phase==="choose") a.note = note.value; };
    for (let i=0; i<until; i++) {
      const f = p.fields[i];
      const locked = done || (!choosing && i<p.lock);
      const row = document.createElement("div");
      row.className = "field"+(done ? marks[i] ? " correct" : " wrong" : "");
      row.innerHTML = '<label for="q'+i+'">'+f.label+'<small>'+f.unit+'</small></label>'+
        '<input id="q'+i+'" type="text" maxlength="64" spellcheck="false" required>'+
        (done ? '<span>'+(marks[i] ? "Đúng" : "Lệch")+' · Đáp án '+f.answer+'</span>' : "");
      const input = row.querySelector("input");
      input.value = a.responses[i];
      input.readOnly = locked;
      if (!locked) input.oninput = ()=>{
        if (a.phase!=="finished" && (a.phase==="choose" || i>=p.lock)) a.responses[i] = input.value;
      };
      el("numbers").append(row);
    }
    el("submission").onsubmit = event=>{
      event.preventDefault();
      if (done || attempts.get(code)!==a || current!==code) return;
      for (const input of el("submission").querySelectorAll("input, textarea")) {
        input.removeAttribute("aria-invalid");
        input.removeAttribute("aria-describedby");
        if (input.readOnly) continue;
        if (input.id==="note") a.note = input.value;
        else a.responses[Number(input.id.slice(1))] = input.value;
      }
      const result = Practice.advance(p,a);
      if (result.invalid) {
        el("error").textContent = result.message;
        const invalid = el(result.invalid);
        invalid.setAttribute("aria-invalid","true");
        invalid.setAttribute("aria-describedby","error");
        invalid.focus();
      } else show(code, result.phase==="unlocked" ? "reveal" : "feedback");
    };
    if (done) {
      const count = marks.filter(Boolean).length;
      el("feedback").textContent = "Đúng "+count+" / "+marks.length+" phép tính theo phương án chuẩn.";
      el("explain").innerHTML = '<p class="overline">'+code+' · Sau quyết định</p><h2>Đối chiếu lập luận</h2>'+
        p.answer+'<label for="learning">Bạn sẽ đổi giả định hoặc quyết định nào sau khi đọc?</label>'+
        '<textarea id="learning" maxlength="2400" rows="3" placeholder="Ghi lại điều bạn muốn kiểm tra thêm…"></textarea>';
      el("learning").value = a.learning;
      el("learning").oninput = e=>{ a.learning=e.target.value; };
    }
    if (moveTo) {
      const target = el(moveTo);
      target.focus({preventScroll:true});
      target.scrollIntoView({block:"start"});
    }
  }

  function route(initial=false) {
    const key = location.hash.slice(1);
    const code = codes.includes(key) ? key : codes[0];
    show(code, initial ? "" : "problem");
    if (key!==code) history.replaceState(null,"","#"+code);
  }
  // Focus in-page sections without losing the shareable case hash.
  document.addEventListener("click",e=>{
    const link=e.target.closest("a.skip, a.jump");
    if (!link) return;
    e.preventDefault();
    const target = el(link.hash.slice(1));
    target.focus();
    target.scrollIntoView();
  });
  topic.onchange = ()=>{ location.hash = topic.value; };
  window.addEventListener("hashchange",()=>route());
  el("again").onclick = ()=>{
    if (!window.confirm("Xóa câu trả lời và ghi chú của riêng bài "+current+" để thử lại?")) return;
    attempts.delete(current);
    show(current,"problem");
  };
  el("export").onclick = ()=>{
    const a = attempts.get(current);
    if (a.phase!=="finished") return;
    const answer = Practice.printable(current,problems[current],a,notice);
    const url = URL.createObjectURL(new Blob(["\uFEFF",answer],{type:"text/plain;charset=utf-8"}));
    const link = document.createElement("a");
    link.href = url;
    link.download = "Retail-Lab-"+current+".txt";
    document.body.append(link);
    link.click();
    link.remove();
    setTimeout(()=>URL.revokeObjectURL(url),1500);
  };
  route(true);
})();
