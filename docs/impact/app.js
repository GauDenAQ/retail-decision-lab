/* Independent retail decision lab. No tracking, external requests or persisted identifiers. */
(() => {
  "use strict";
  const { methods, solveAll, score, checkInput, fees, notice } = window.Impact;
  const $ = id => document.getElementById(id);
  const make = (tag, text, cls) => {
    const n = document.createElement(tag);
    if (text !== undefined) n.textContent = text;
    if (cls) n.className = cls;
    return n;
  };
  const number = (n, digits = 0) => Number(n.toFixed(digits)).toLocaleString("vi-VN", {
    maximumFractionDigits: digits, minimumFractionDigits: digits
  });
  const cash = x => number(Math.round(x)) + " đ";
  const net = x => (Math.round(x) > 0 ? "+" : "") + cash(x);
  const percent = x => number(100*x, 1) + "%";
  const color = x => Math.round(x) > 0 ? "up" : Math.round(x) < 0 ? "down" : "";
  const actions = ["Không hỗ trợ", "Hướng dẫn số", "Hẹn hỗ trợ"];
  const labels = { T:"T · Ba hồi quy", R:"R · Học phần dư", ratio:"Lợi ích trên phí",
    risk:"Nguy cơ cao", none:"Không hỗ trợ" };
  const descriptions = {
    T:"Tối ưu tổng lợi ích sau phí theo ba dự báo riêng, mỗi cách hỗ trợ có một dự báo và một dự báo cho nhóm đối chứng.",
    R:"Tối ưu theo chênh lệch R ước lượng trực tiếp. Hai con số dự báo của T và R dựa trên hai mô hình khác nhau.",
    ratio:"Chọn theo tỷ lệ lợi ích ròng trên phí từ T. Cách này có thể bỏ lỡ một tổ hợp tốt hơn.",

    risk:"Mời hướng dẫn số theo nguy cơ rời đi từ cao xuống thấp, kể cả khi T dự báo lỗ.",
    none:"Không chi quỹ. Đây là mốc so sánh để đo phần đóng góp tăng thêm nhờ hỗ trợ."
  };
  const captions = {
    future:"Dùng phản ứng ở kỳ mới của mô phỏng. Mỗi phương án giữ nguyên các liên hệ đã chọn.",
    shock:"Hiệu quả mỗi can thiệp giảm 0,8 trên thang log-odds. Nhóm không hỗ trợ giữ nguyên xác suất ban đầu.",
    null:"Mọi hỗ trợ đều vô hiệu. Xác suất duy trì không đổi, toàn bộ phí trở thành khoản lỗ."
  };
  const offline = window.ImpactExamples;
  const local = !offline && document.documentElement.dataset.catalog === "local";
  const size = 8;
  const slug = k => k === "R" ? "R" : "T";
  let data, plans, scores, outcomes, method = "T", mode = "future", busy = false;
  let index = 0, page = 0, filtered = [], points = [], epoch = 0;
  const inputs = {}, stats = {};
  const choice = () => plans[method];
  const action = (i, k = method) => Number(plans[k].actions[i]);
  const benefits = row => row[slug(method).toLowerCase()];
  const risk = row => 1 - row[slug(method)][0];
  // A reference is a frozen allocation, never a future response.
  let reference = null, settledReference = null;
  const different = i => reference && reference.actions[i] !== choice().actions[i];
  function unpin() {
    reference = settledReference = null;
    $("compare").hidden = $("observed").hidden = true;
    for (const key of ["pinned","move","estimate","observed"]) $(key).replaceChildren();
    if ($("filter").value === "diff") $("filter").value = "change";
    $("diff").disabled = true;
    $("pin").textContent = "Ghim mốc so sánh";
  }
  function refreshPin() {
    const current = choice(), locked = busy || !!scores;
    $("pin").disabled = $("clearPin").disabled = locked;
    $("less").disabled = locked || !current.budget;
    $("extra").disabled = locked || current.budget >= 6144000;
    $("diff").disabled = !reference;
    if (!reference) return;
    $("compare").hidden = false;
    $("pinned").textContent = labels[reference.method] + " · " + cash(reference.budget);
    let enters = 0, exits = 0, switched = 0, base = 0;
    for (let i = 0; i < data.rows.length; ++i) {
      const before = +reference.actions[i], after = action(i);
      if (before) base += benefits(data.rows[i])[before-1];
      if (before === after) continue;
      if (!before) ++enters;
      else if (!after) ++exits;
      else ++switched;
    }
    $("pin").textContent = "Ghim mốc mới";
    $("inspect").disabled = !(enters + exits + switched);
    $("move").textContent = "So với mốc ghim, thêm " + number(enters) + ", bỏ " + number(exits)
      + ", đổi kênh " + number(switched) + ". Chi phí " + net(current.spend - reference.spend) + ".";
    $("estimate").textContent = "Chênh lệch ròng khi chấm cả hai theo "
      + slug(method) + " là " + net(current.projection - base) + ".";
  }
  function step(delta) {
    if (!plans || busy || scores) return;
    const next = choice().budget + delta;
    if (next >= 0 && next <= 6144000) {
      $("budget").value = next;
      recalculate();
    }
  }
  function compareRevealed() {
    if (!settledReference) return;
    const prior = settledReference[mode], current = scores[method][mode];
    $("observed").textContent = "Lịch mới so với mốc ghim “" + labels[reference.method]
      + "” ở quỹ " + cash(reference.budget) + ". Chênh lệch kỳ vọng "
      + net(current.score - prior.score) + ", chênh lệch trong một lượt "
      + net(current.realized - prior.realized) + ". Tính chênh lệch trước khi làm tròn.";
    $("observed").hidden = false;
  }
  $("less").onclick = () => step(-4000);
  $("extra").onclick = () => step(4000);
  $("pin").onclick = () => {
    if (!plans || busy || scores) return;
    reference = choice();
    refreshPin();
    page = 0;
    renderTable();
  };
  $("clearPin").onclick = () => {
    if (!plans || busy || scores) return;
    unpin();
    refreshPin();
    renderTable();
    $("pin").focus();
  };
  $("inspect").onclick = () => {
    if (!reference) return;
    $("filter").value = "diff";
    page = 0;
    renderTable();
    if (filtered.length) {
      index = filtered[0];
      person();
      renderTable();
    }
    $("filter").focus();
    $("tableTitle").scrollIntoView?.({block:"start"});
  };

  function setLoading(on) {
    busy = on;
    if (plans) refreshPin();
    $("lock").disabled = on || !!scores;
    $("initial").disabled = $("budget").disabled = on || !!scores;
    for (const input of Object.values(inputs)) input.disabled = on || !!scores;
    $("lock").firstChild.textContent = on ? "Đang tính… " : scores ? "Đã chốt " : "Chốt và xem kết quả ";
  }

  function error(message) {
    $("error").textContent = message;
    $("error").hidden = false;
  }
  async function get(seed, after) {
    const name = seed + (after ? "-outcomes" : "");
    if (offline) return offline[name];
    const path = local ? "/api/impact/" + (after ? "outcomes/" : "case/") + seed
                       : "examples/" + name + ".json";
    const reply = await fetch(path, { cache:"no-store", credentials:"omit", signal:AbortSignal.timeout(30000) });
    if (!reply.ok) throw new Error("Dữ liệu chưa sẵn sàng.");
    return reply.json();
  }
  function clearResults() {
    scores = outcomes = settledReference = null;
    $("observed").textContent = "";
    $("observed").hidden = true;
    $("reveal").hidden = true;
    for (const id of ["ranking","summary","why","cost","chosen","worldText"]) $(id).replaceChildren();
    for (const button of $("world").children) button.setAttribute("aria-pressed", "false");
  }
  async function select() {
    const request = ++epoch, seed = Number($("sample").value);
    $("panel").hidden = $("error").hidden = $("reveal").hidden = true;
    $("loading").hidden = false;
    $("population").textContent = "Đang chuẩn bị…";
    clearResults();
    data = plans = null;
    unpin();
    for (const id of ["columns","clients","detail","person","explain","listinfo","count","amount",
        "model","breakdown","scale"]) $(id).replaceChildren();
    for (const field of Object.values(stats)) field.replaceChildren();
    $("plot").width = 0;
    index = page = 0;
    filtered = [];
    points = [];
    setLoading(true);
    try {
      const before = await get(seed, false);
      if (request !== epoch) return;
      checkInput(before);
      if (before.seed !== seed) throw new Error("Sai danh mục");
      data = before;
      $("population").textContent = number(data.rows.length) + " / 4.096 hồ sơ đủ điều kiện";
      $("budget").value = data.budget;
      $("panel").hidden = false;
      recalculate();
    } catch {
      if (request !== epoch) return;
      $("panel").hidden = true;
      $("population").textContent = "Chưa có dữ liệu";
      error("Không thể kiểm tra danh mục. Hãy tải lại trang hoặc chọn một danh mục khác.");
    } finally {
      if (request === epoch) {
        setLoading(false);
        $("loading").hidden = true;
      }
    }
  }

  async function lock() {
    if (!plans || busy || scores) return;
    const request = ++epoch, committed = plans;
    $("error").hidden = true;
    setLoading(true);
    try {
      const after = await get(data.seed, true);
      if (request !== epoch || plans !== committed) return;
      const result = Object.fromEntries(methods.map(k => [k,score(data,after,committed[k])]));
      settledReference = reference ? score(data,after,reference) : null;
      outcomes = after;
      scores = result;
      mode = "future";
      $("reveal").hidden = false;
      renderResult();
      $("resultTitle").focus();
      $("reveal").scrollIntoView?.({block:"start"});
    } catch {
      if (request !== epoch) return;
      clearResults();
      renderTable();
      person();
      error("Chưa ghép được kết quả với danh sách đã chốt. Hãy thử lại hoặc đổi danh mục.");
    } finally {
      if (request === epoch) setLoading(false);
    }
  }
  function reset() {
    clearResults();
    $("error").hidden = true;
    setLoading(false);
    renderTable();
    person();
    inputs[method].focus();
    $("work").scrollIntoView?.({block:"start"});
  }
  function renderResult() {
    compareRevealed();
    const current = scores[method][mode];
    const k = choice();
    $("chosen").textContent = labels[method] + " · " + number(k.counts[1]+k.counts[2])
      + " liên hệ · Chi " + cash(k.spend) + " từ quỹ " + cash(k.budget) + ".";
    for (const b of $("world").children) b.setAttribute("aria-pressed", String(mode === b.dataset.mode));
    $("worldText").textContent = captions[mode];
    $("ranking").replaceChildren();
    const order = methods.slice().sort((a,b) => scores[b][mode].score - scores[a][mode].score);

    for (const key of order) {
      const n = scores[key][mode].score;
      const row = make("div",undefined,"rank line" + (key === method ? " winner" : ""));
      row.append(make("span",(key === method ? "✓ " : "") + labels[key]),make("b",net(n),color(n)));
      $("ranking").append(row);
    }
    const diff = Math.round(current.score) - k.projection;
    $("why").textContent = Math.round(current.score) === 0
      ? "Hòa vốn so với không hỗ trợ"
      : "Kỳ vọng " + (current.score > 0 ? "tăng " : "giảm ") + cash(Math.abs(current.score));
    $("summary").replaceChildren();
    for (const [name, value] of [
      ["Dự báo trước chốt", net(k.projection)], ["Kỳ vọng trừ dự báo", net(diff)],
      ["Một lượt mô phỏng", net(current.realized)],
      ["Khách duy trì tăng ròng kỳ vọng", number(current.lift, 2)],
      ["Giảm xác suất duy trì", number(current.harmed)],
      ["Số liên hệ có lãi ròng ≤ 0", number(current.uncovered)]
    ]) {
      const row = make("div");
      row.append(make("dt",name),make("dd",value));
      $("summary").append(row);
    }
    $("cost").textContent = "Trong một lượt, " + number(current.helped)
      + " khách chuyển sang duy trì và " + number(current.lost)
      + " khách theo chiều ngược lại so với khi không hỗ trợ.";
    renderTable();
    person();
  }
  function metric(id, name, val) {
    const part = make("div",name);
    part.append(make("b",val));
    $(id).append(part);
  }

  function recalculate() {
    const limit = Number($("budget").value);
    plans = solveAll(data, limit);
    $("amount").textContent = cash(limit);
    $("budget").setAttribute("aria-valuetext", cash(limit));
    for (const k of methods) {
      const v = plans[k].projection;
      stats[k].textContent = net(v);
      stats[k].className = color(v);
    }
    update();
  }
  function update() {
    refreshPin();
    const p = choice();
    inputs[method].checked = true;
    $("scale").textContent = "Theo " + slug(method);
    $("model").textContent = descriptions[method];
    $("breakdown").replaceChildren();
    metric("breakdown","Hướng dẫn số",number(p.counts[1]));
    metric("breakdown","Hẹn hỗ trợ",number(p.counts[2]));
    metric("breakdown","Chi sau xếp",cash(p.spend));
    page = 0;
    const preferred = data.rows.findIndex((row,i) => action(i,"T") !== action(i,"R") && matches(i));
    if (preferred >= 0) index = preferred;
    else if (!matches(index) || !data.rows[index]) index = Math.max(0, data.rows.findIndex((_,i) => matches(i)));
    renderTable();
    person();
  }
  function person() {
    const row = data.rows[index], a = action(index), best = Math.max(...benefits(row));
    $("person").textContent = "#" + row.id + " · " + actions[a];
    const different = action(index,"T") !== action(index,"R");
    const context = different ? "T chọn “" + actions[action(index,"T")] + "”, R chọn “"
      + actions[action(index,"R")] + "”. " : "T và R cùng chọn “" + actions[action(index,"T")] + "”. ";
    const why = best <= 0 ? "Cả hai cách hỗ trợ đều không có lãi dự báo."

      : !a ? "Có phương án dự báo lãi nhưng danh sách bạn chọn bỏ qua hồ sơ này."
      : benefits(row)[a-1] <= 0 ? "Phương án được chọn không sinh lãi theo dự báo."
      : "Phương án được chọn dự báo lãi " + cash(benefits(row)[a-1]) + ".";
    $("explain").textContent = context + why;
    $("detail").replaceChildren();
    metric("detail","Nguy cơ",percent(risk(row)));
    metric("detail","Hướng dẫn số",net(benefits(row)[0]));
    metric("detail","Hẹn hỗ trợ",net(benefits(row)[1]));
    if (scores) {
      const p = outcomes.rows[index][mode];
      metric("detail","Duy trì nếu bỏ qua",percent(p[0]));
      metric("detail","Nếu theo lịch",percent(p[a]));
      metric("detail","Ròng kỳ vọng",net(row.margin * (p[a] - p[0]) - fees[a]));
    }
    draw();
  }

  // Keep the benefit origin visible for every seed and budget. Values are in dong.
  function draw() {
    const canvas = $("plot"), w = canvas.clientWidth, h = canvas.clientHeight;
    if (!plans || !w || !h) return;
    const ratio = Math.min(window.devicePixelRatio || 1, 3);
    canvas.width = Math.round(w*ratio);
    canvas.height = Math.round(h*ratio);
    const ctx = canvas.getContext("2d");
    ctx.scale(ratio,ratio);
    const left = 42, bottom = h-40, top = 29, right = w-17;
    const values = data.rows.map(row => Math.max(...benefits(row))/1000);
    const step = Math.max(5,Math.ceil((Math.max(...values,0)-Math.min(...values,0))/25)*5);

    const high = Math.max(1, Math.ceil(Math.max(...values)/step))*step;
    const low = Math.min(-1, Math.floor(Math.min(...values)/step))*step;
    const y = v => bottom-(v-low)/(high-low)*(bottom-top);
    const x = v => left+v*(right-left);
    ctx.fillStyle = "#fbf2e7";
    ctx.fillRect(left,y(0),right-left,bottom-y(0));
    ctx.font = '12px "Segoe UI",sans-serif';
    ctx.fillStyle = "#425d67";
    ctx.fillText("Ròng dự báo tốt nhất (nghìn đồng)", 2, 13);
    ctx.textAlign = "right";
    ctx.fillText("Nguy cơ rời đi", right, h-2);
    const line = (x1,y1,x2,y2,strong = false) => {
      ctx.strokeStyle = strong ? "#647c83" : "#dde6e4";
      ctx.beginPath();
      ctx.moveTo(x1,y1);
      ctx.lineTo(x2,y2);
      ctx.stroke();
    };
    for (let n = 0; n <= 100; n += 25) {
      const X = x(n/100);
      line(X,top,X,bottom);
      ctx.textAlign = "center";
      ctx.fillText(n+"%",X,bottom+16);
    }
    ctx.textAlign = "right";
    for (let v = low; v <= high; v += step) {
      line(left,y(v),right,y(v),v===0);
      ctx.fillText(String(v),left-9,y(v)+4);
    }
    points = data.rows.map((r,i) => [x(risk(r)),y(values[i]),action(i)]);
    const paint = ["#81919c","#007b68","#ce5b1f"];
    for (const a of [0,1,2]) {
      ctx.fillStyle = paint[a];
      ctx.globalAlpha = a ? .8 : .47;

      for (const [X,Y,i] of points) {
        if (a !== i) continue;
        ctx.beginPath();
        ctx.arc(X,Y,a ? 3 : 2.3,0,Math.PI*2);
        ctx.fill();
      }
    }
    ctx.globalAlpha = 1;
    const [X,Y,c] = points[index];
    ctx.strokeStyle = "#102f39";
    ctx.fillStyle = "white";
    ctx.lineWidth = 2.4;
    ctx.beginPath(); ctx.arc(X,Y,7,0,2*Math.PI); ctx.fill(); ctx.stroke();
    ctx.fillStyle = paint[c];
    ctx.beginPath(); ctx.arc(X,Y,4,0,2*Math.PI); ctx.fill();
  }
  function matches(i) {
    switch ($("filter").value) {
      case "diff": return !!different(i);
      case "risk": return !!action(i,"risk") && !action(i,"T");
      case "change": return action(i,"T") !== action(i,"R");
      case "yes": return !!action(i);
      case "no": return !action(i);
      default: return true;
    }
  }
  function expected(i) {
    const p = outcomes.rows[i][mode], a = action(i);
    return (p[a] - p[0])*data.rows[i].margin - fees[a];
  }
  function renderTable() {
    filtered = data.rows.map((_,i) => i).filter(matches);
    const n = filtered.length;
    const pages = Math.max(1,Math.ceil(n/size));
    page = Math.max(0,Math.min(page,pages-1));
    $("listinfo").textContent = number(n) + " hồ sơ · Nguy cơ và tiền ròng theo "
      + slug(method) + " · CSV chứa tất cả các dòng đã lọc.";
    $("count").textContent = n ? "Trang " + number(page+1) + " / " + number(pages) : "Không có hồ sơ";

    $("back").disabled = !page;
    $("more").disabled = page+1 >= pages;
    $("csv").disabled = !n;
    const head = make("tr");
    const labels = ["Hồ sơ","Nguy cơ","Hướng dẫn số","Hẹn hỗ trợ","T","R","Đang chọn"];
    if (reference) labels.push("Mốc ghim");
    if (scores) labels.push("Kỳ vọng");
    labels.forEach(v => {
      const th = make("th",v);
      th.scope = "col";
      head.append(th);
    });
    $("columns").replaceChildren(head);
    $("clients").replaceChildren();
    for (const i of filtered.slice(page*size,(page+1)*size)) {
      const row = data.rows[i];
      const tr = make("tr",undefined,i === index ? "active" : "");
      const id = make("td");
      const view = make("button","#"+row.id,"plain");
      view.type = "button";
      view.setAttribute("aria-label","Xem hồ sơ "+row.id);
      view.onclick = () => {
        index = i;
        renderTable();
        person();
        $("next").focus();
      };
      id.append(view);
      tr.append(id,make("td",percent(risk(row))));
      for (const v of benefits(row)) tr.append(make("td",net(v),color(v)));
      for (const key of ["T","R",method]) tr.append(make("td", actions[action(i,key)]));
      if (reference) tr.append(make("td", actions[Number(reference.actions[i])]));
      if (scores) tr.append(make("td",net(expected(i)),color(expected(i))));
      $("clients").append(tr);
    }
  }
  function download() {
    const head = ["notice","seed","policy","budget_vnd","id","model","exit_probability",
      "margin_vnd","guidance_net_vnd","appointment_net_vnd","T_action","R_action",
      "chosen_action","fee_vnd","p_stay_0","p_stay_1","p_stay_2"];

    if (reference) head.push("pin_policy","pin_budget_vnd","pin_action");
    if (settledReference) head.push("pin_expected_net_vnd");
    if (scores) head.push("world","sim_p0","sim_chosen","sim_expected_net_vnd");
    const rows = [head];
    for (const i of filtered) {
      const r = data.rows[i], a = action(i);
      const record = [notice,data.seed,method,choice().budget,r.id,slug(method),risk(r),
        r.margin,...benefits(r),action(i,"T"),action(i,"R"),a,fees[a],...r[slug(method)]];
      if (reference) record.push(reference.method,reference.budget,+reference.actions[i]);
      if (settledReference) {
        const base = +reference.actions[i], p = outcomes.rows[i][mode];
        record.push((p[base]-p[0])*r.margin-fees[base]);
      }
      if (scores) {
        const p = outcomes.rows[i][mode];
        record.push(mode,p[0],p[a],expected(i));
      }
      rows.push(record);
    }
    // Strings are drawn only from fixed metadata. Numbers are validated above.
    const csv = rows.map(row => row.map(v => '"' + String(v).replaceAll('"','""') + '"').join(",")).join("\r\n");
    const link = make("a");
    link.download = ["P10",data.seed,method,choice().budget,$("filter").value,scores ? mode : "plan"].join("-") + ".csv";
    const url = URL.createObjectURL(new Blob(["\uFEFF" + csv + "\r\n"],{ type:"text/csv;charset=utf-8" }));
    link.href = url;
    link.click();
    setTimeout(() => URL.revokeObjectURL(url),30000);
  }

  for (const k of methods) {
    const input = make("input");
    input.type = "radio";
    input.name = "method";
    input.value = k;
    input.onchange = () => {
      if (busy || scores || !input.checked) return;
      method = k;
      update();
    };
    inputs[k] = input;
    stats[k] = make("b");
    const option = make("label",undefined,"pick");
    option.append(input,make("span",labels[k]),stats[k]);
    $("choices").append(option);
  }

  $("sample").onchange = select;
  $("budget").oninput = () => { if (!busy && !scores) recalculate(); };
  $("initial").onclick = () => {
    $("budget").value = data.budget;
    recalculate();
  };
  $("next").onclick = () => {
    index = (index+1)%data.rows.length;
    renderTable();
    person();
  };
  $("lock").onclick = lock;
  $("reset").onclick = reset;
  $("filter").onchange = () => { page = 0; renderTable(); };
  $("back").onclick = () => { --page; renderTable(); };
  $("more").onclick = () => { ++page; renderTable(); };
  $("csv").onclick = download;
  for (const b of $("world").children) {
    b.onclick = () => {
      if (!scores) return;
      mode = b.dataset.mode;
      renderResult();
    };
  }
  $("plot").onclick = event => {
    let best = 18*18, nearest = -1;
    points.forEach(([x,y],i) => {
      const d = (x - event.offsetX)**2 + (y - event.offsetY)**2;
      if (d < best) {
        best = d;
        nearest = i;
      }
    });
    if (nearest < 0) return;
    index = nearest;
    person();
    renderTable();
  };
  new ResizeObserver(draw).observe($("plot"));
  for (let k = 8801; k <= (local ? 8832 : 8803); ++k) {
    $("sample").append(new Option("Danh mục " + k, String(k)));
  }

  $("scope").textContent = (local ? "Bản cục bộ huấn luyện lại với 32 danh mục phát triển."
    : "Bản này có ba danh mục phát triển kèm dự báo đã tính sẵn.")
    + " Thuật toán xếp chạy ở trình duyệt. Kết quả được ẩn đến khi chốt để bạn tự thử, không phải cơ chế bảo mật."
    + " Đổi quỹ là một bài tập thêm. Nghiên cứu xác nhận dùng đúng 3.072.000 đồng mỗi danh mục."
    + " Mã hành động trong CSV là 0 (bỏ qua), 1 (hướng dẫn số), 2 (hẹn hỗ trợ).";
  select();
})();
