"use strict";
const $ = (id) => document.getElementById(id);
const repo = "https://github.com/GauDenAQ/retail-decision-lab/tree/main/studies/";
const nf = new Intl.NumberFormat("vi-VN", { maximumFractionDigits: 2 });
const num = (value) => nf.format(value);
const signed = (x) => (x > 0 ? "+" : "") + num(x);
const tone = (x) => (x > 1e-8 ? "good" : x < -1e-8 ? "bad" : "");
const pct = (x) => num(100 * x) + "%";
const info = {
  queueing: {
    q: "Có nên đổi ca khi hồ sơ đến sớm?",
    lead: "68 người xử lý 750 hồ sơ trong ngày. Sau 30 phút đầu, trưởng ca có thể chuyển giờ làm của tối đa 24 người. Tổng giờ công giữ nguyên.",
    shift: "Đến sớm 2 giờ",
    n: "750 hồ sơ",
    names: ["Điều chỉnh ca và ưu tiên", "Lịch tối ưu cũ", "Lịch cố định"],
    extra: [
      ["p95_wait_min", "Chờ P95 (phút)"],
      ["moved_staff", "Người đổi ca"],
    ],
    note: "Một hồ sơ phải hoàn tất cả lần sửa trước hạn. Hai lịch đối chứng đều ưu tiên hạn gần nhất. Phương án mới dùng lượng hồ sơ đến sớm để đổi giờ làm và ưu tiên một số hồ sơ đã chờ lâu. P95 là thời gian chờ mà 95% hồ sơ không vượt quá trong ngày. Bảng lấy trung bình qua 100 ngày.",
    lesson: (m, s) =>
      s === "shift"
        ? "Với đỉnh đến sớm, lịch cố định cũng làm tốt. Lợi thế còn " +
          signed(m.candidate.score - m.baseline.score) +
          " hồ sơ so với lịch này và cần chuyển ca trung bình " +
          num(m.candidate.moved_staff) +
          " người mỗi ngày. Cùng quyền đổi ca, cách ưu tiên hạn gần nhất còn xử lý thêm " +
          num(m.adaptive_edf.score - m.candidate.score) + " hồ sơ so với phương án mới. Chưa trừ chi phí đổi ca."
        : "Ngày thường, phương án mới không chuyển ca nào trong mẫu. Khi áp dụng quy tắc ưu tiên mới, số hồ sơ đúng hạn giảm " +
          num(m.reference.score - m.candidate.score) +
          " mỗi ngày so với lịch tối ưu cũ.",
  },
  inventory: {
    q: "Nên tiếp thêm bao nhiêu tiền cho máy?",
    lead: "Lập lịch tiếp quỹ cho 180 máy trong 14 ngày từ 42 ngày lịch sử. Tối đa 604 lượt xe. Thử xem điều gì xảy ra khi cầu thực tế thấp hơn dự kiến.",
    shift: "Cầu còn 60%",
    n: "180 máy",
    names: ["Lịch theo nhiều kịch bản", "Thêm hai bó mỗi lần", "Lịch dự báo gốc"],
    extra: [
      ["fill_rate", "Tỷ lệ đáp ứng", pct],
      ["shortage_bundles", "Số bó thiếu"],
    ],
    note: "Điểm là số đối của tổng chi phí vận chuyển, giữ tiền, thiếu tiền và hụt cuối kỳ. Điểm tăng nghĩa là tốn ít hơn. Cú giảm cầu xảy ra sau khi đã chốt lịch. Tỷ lệ đáp ứng chỉ đo số bó đã giao cho người rút.",
    lesson: (m, s) =>
      s === "base"
        ? "Với cầu cơ sở, lịch mới đáp ứng " +
          pct(m.candidate.fill_rate) +
          " lượng rút so với " +
          pct(m.reference.fill_rate) +
          " khi thêm hai bó. Hãy thử giảm cầu trước khi kết luận."
        : "Lượng rút giảm khiến quỹ dư đắt hơn. Chi phí lịch mới cao hơn lịch dự báo gốc " +
          num(m.baseline.score - m.candidate.score) +
          " nghìn đồng mỗi kỳ, dù tỷ lệ đáp ứng đạt " +
          pct(m.candidate.fill_rate) +
          ".",
  },
  capital: {
    q: "Giữ lại 5% vốn có luôn hợp lý?",
    lead: "So sánh ba cách lập kế hoạch hạn mức cho 3.000 hồ sơ dưới trần vốn chung và trần từng vùng. Chấm lại khi mức sử dụng thực tế thay đổi.",
    shift: "Xác suất dùng × 1,10",
    n: "3.000 hồ sơ",
    names: ["Tối ưu theo kịch bản", "Dự phòng 5%", "Tối ưu gốc"],
    extra: [
      ["over_count", "Lượt vượt vốn", (v) => num(Math.round(v * 100)) + "/100"],
      ["excess_k", "Mức vượt TB"],
    ],
    note: "Điểm bằng thu sau rủi ro trừ phí 2% phần vốn chưa phân bổ và trừ phần vượt vốn sau biến động theo trọng số 1. Mức vượt lấy giá trị lớn hơn giữa vượt tổng và tổng vượt từng vùng. Cả hai hệ số chỉ là giả định. Đây là bài đánh giá danh mục giả lập.",
    lesson: (m) =>
      "Phương án mới vượt vốn sau biến động trong " +
      Math.round(100 * m.candidate.over_count) +
      "/100 lượt, so với " +
      Math.round(100 * m.reference.over_count) +
      "/100 lượt khi giữ 5%. Một kế hoạch hợp lệ lúc lập vẫn có thể thiếu vốn khi chi trả.",
  },
  portfolio: {
    q: "Điểm tốt hơn có đi kèm lợi nhuận cao hơn?",
    lead: "Phân bổ vốn dựa trên 800 quan sát lịch sử. Kiểm tra từng phương án trên 1.200 tình huống mới sau khi chốt tỷ trọng.",
    shift: "Cú sốc chung tăng",
    n: "800 quan sát",
    names: ["Nhân tố có phòng vệ", "Tối ưu CVaR cũ", "Chia đều có sửa"],
    extra: [
      ["profit", "Lãi sau phí"],
      ["penalty", "Phạt rủi ro"],
    ],
    note: "Điểm đã trừ phí và phạt rủi ro. CVaR đo mức lỗ trung bình ở phần đuôi xấu của phân phối. Hệ số của cú sốc chung tăng từ 0,38 trong lịch sử lên 0,60 ở cơ sở hoặc 0,90 khi thay đổi. Đây là mô phỏng danh mục, chưa có dữ liệu thị trường.",
    lesson: (m) =>
      "So với tối ưu CVaR cũ, lợi nhuận sau phí thay đổi " +
      signed(m.candidate.profit - m.reference.profit) +
      " triệu đồng. Phần phạt thay đổi " +
      signed(m.candidate.penalty - m.reference.penalty) +
      " triệu đồng quy đổi. Hãy tách hai khoản trước khi đánh giá.",
  },
  retention: {
    q: "Ai thực sự hưởng lợi từ hỗ trợ?",
    lead: "So sánh cách chọn người có nguy cơ rời bỏ với cách dự đoán một hỗ trợ cụ thể có thể thay đổi hành vi ra sao trên 5.000 hồ sơ.",
    shift: "Hỗ trợ kém hiệu quả",
    n: "5.000 hồ sơ",
    names: ["Ước lượng tác động DR", "Ba hồi quy theo nhánh", "Xếp nguy cơ rời bỏ"],
    extra: [
      ["treated", "Được hỗ trợ"],
      ["harmful", "Phản tác dụng"],
    ],
    note: "Điểm lấy lợi ích tăng thêm kỳ vọng trong 90 ngày theo xác suất ẩn của mô phỏng trừ chi phí. DR kết hợp mô hình kết quả và xác suất phân nhóm thử nghiệm. Tác động thật trên từng cá nhân ngoài đời không quan sát được trực tiếp. Khi thử độ nhạy, log-odds của cả hai hỗ trợ giảm 0,8 sau khi chọn.",
    lesson: (m, s) =>
      s === "shift"
        ? "Cả ba phương án đều âm. Với hàm chấm này, không hỗ trợ có điểm 0 và tốt hơn. Hơn một đối chứng thua lỗ chưa đủ để quyết định mở rộng."
        : "Đề nghị nhầm có thể làm giảm xác suất duy trì hoạt động. Hãy xem số trường hợp phản tác dụng khi hiệu quả hỗ trợ thay đổi.",
  },
  coordination: {
    q: "Chọn kênh trước hay xếp lịch cùng lúc?",
    lead: "Chọn tối đa một đề nghị cho mỗi khách, đồng thời dành chỗ cho người phụ trách đủ kỹ năng. Thử giảm số chuyên viên từ 40 xuống 4.",
    shift: "Chỉ còn 4 người",
    n: "1.000 hồ sơ",
    names: ["Tối ưu đồng thời", "Lịch cũ tốt hơn theo dự báo", "Sửa lịch từng bộ phận"],
    extra: [
      ["forecast", "Dự báo"],
      ["calls", "Cuộc gọi"],
    ],
    note: "Đối chứng chính chọn giữa sửa lịch và phản hồi ba vòng theo giá trị dự báo. Phương án mới tối ưu giá trị dự báo dưới trần công suất, ngân sách và nhân sự. Điểm cuối lấy giá trị thực hiện trong mô phỏng. Khoảng cách cận chỉ phản ánh mục tiêu dự báo. Vòng đầu dừng do độ chính xác của cận, nhóm dùng trọn 100 hạt mới sau sửa.",
    lesson: (m) =>
      "Chênh lệch dự báo so với lịch cũ là " +
      signed(m.candidate.forecast - m.reference.forecast) +
      " nghìn đồng. Khi chấm sau quyết định còn " +
      signed(m.candidate.score - m.reference.score) +
      " nghìn đồng. Tối ưu dự báo chưa bảo đảm phần thu thêm.",
  },
};
const keys = ["candidate", "reference", "baseline"];
let studies,
  selected,
  scenario,
  comparator,
  sorted,
  local = false,
  noticeTimer;
function fill(id, text) {
  $(id).textContent = text;
}
function node(tag, text, cls) {
  const el = document.createElement(tag);
  if (text !== undefined) el.textContent = text;
  if (cls) el.className = cls;
  return el;
}
function notify(message) {
  fill("toast", message);
  $("toast").hidden = false;
  clearTimeout(noticeTimer);
  noticeTimer = setTimeout(() => ($("toast").hidden = true), 3000);
}
function go(name, mode = "base", rival = "reference") {
  const target = "#" + [name, mode, rival].join("/");
  if (location.hash !== target) location.hash = target;
  else render();
}
function svg(tag, attrs, content) {
  const el = document.createElementNS("http://www.w3.org/2000/svg", tag);
  for (const [key, v] of Object.entries(attrs)) el.setAttribute(key, v);
  if (content !== undefined) el.textContent = content;
  return el;
}

function chart() {
  if (!sorted) return;
  const W = Math.max(220, $("chart").clientWidth),
    H = W > 540 ? 195 : 178;
  const chart = svg("svg", {
    width: W,
    height: H,
    viewBox: "0 0 " + W + " " + H,
    role: "img",
    "aria-label": "100 cột chênh lệch, từ " + signed(sorted[0].gain) + " đến " + signed(sorted[99].gain),
  });
  const x0 = 52,
    dx = (W - x0 - 4) / 100;
  const lo = Math.min(0, sorted[0].gain),
    hi = Math.max(0, sorted[99].gain);
  const step = (hi - lo || 1) / 4;
  const mag = Math.pow(10, Math.floor(Math.log10(step)));
  const tick = ([1, 2, 2.5, 5, 10].find((v) => v * mag >= step) || 10) * mag;
  const a = Math.floor(lo / tick),
    b = Math.ceil(hi / tick) || (!lo ? 1 : 0);
  const y = (v) => 12 + ((H - 24) * (b * tick - v)) / ((b - a) * tick);
  for (let i = a; i <= b; i++) {
    const v = i * tick,
      base = y(v);
    chart.append(
      svg(
        "text",
        { x: x0 - 9, y: base + 4, fill: "#50696f", "font-size": 11.5, "text-anchor": "end" },
        num(v),
      ),
    );
    chart.append(
      svg("line", {
        x1: x0,
        y1: base,
        x2: W,
        y2: base,
        stroke: i === 0 ? "#92a7a9" : "#e0e8e8",
        "stroke-dasharray": i === 0 ? "0" : "4 3",
      }),
    );
  }
  sorted.forEach(({ gain }, i) => {
    chart.append(
      svg("rect", {
        x: x0 + i * dx,
        y: Math.min(y(gain), y(0)),
        width: Math.max(0.85, dx * 0.8),
        height: Math.max(1, Math.abs(y(gain) - y(0))),
        rx: 0.7,
        fill: tone(gain) === "good" ? "#008479" : tone(gain) === "bad" ? "#c35b2d" : "#718d94",
      }),
    );
  });
  chart.append(
    svg("rect", {
      id: "cursor",
      width: Math.max(2, dx),
      y: 1,
      height: H - 2,
      stroke: "#112c36",
      fill: "#112c36",
      "fill-opacity": 0.09,
      "stroke-opacity": 0.65,
      rx: 2,
    }),
  );
  function move(e) {
    const i = Math.floor((e.clientX - chart.getBoundingClientRect().left - x0) / dx);
    if (i >= 0 && i < 100) {
      $("rank").value = i;
      readPoint();
    }
  }
  chart.addEventListener("pointerdown", move);
  chart.addEventListener("pointermove", (e) => {
    if (e.pointerType === "mouse") move(e);
  });
  $("chart").replaceChildren(chart);
  readPoint();
}
function readPoint() {
  const i = Number($("rank").value);
  const item = sorted[i],
    row = item.data;
  const w = Math.max(220, $("chart").clientWidth);
  $("cursor").setAttribute("x", 52 + ((w - 56) * i) / 100);
  const choice = comparator === "reference" ? 3 : 2;
  const cells = [
    ["Hạt mô phỏng", row[0]],
    ["Điểm mới", num(row[4])],
    ["Đối chứng", num(row[choice])],
    ["Chênh", signed(item.gain), tone(item.gain)],
  ];
  const view = cells.map(([label, v, cls]) => {
    const c = node("div", label);
    c.append(node("strong", v, cls));
    return c;
  });
  const btn = node("button", "Dùng hạt này ↓");
  btn.onclick = () => {
    $("seed").value = row[0];
    command();
    $("seed").focus();
    $("rerun").scrollIntoView({ block: "center" });
  };
  $("rank").setAttribute("aria-valuetext", "Hạt " + row[0] + ", chênh " + signed(item.gain));
  $("reading").replaceChildren(...view, btn);
}
function table(a, t) {
  const head = node("thead"),
    title = node("tr"),
    body = node("tbody");
  for (const text of ["Phương án", "Điểm TB", ...t.extra.map((x) => x[1])])
    title.append(node("th", text));
  head.append(title);
  keys.forEach((k, i) => {
    const tr = node("tr"),
      v = a.means[k];
    tr.append(node("td", t.names[i]), node("td", num(v.score)));
    for (const [field, _, f] of t.extra) tr.append(node("td", (f || num)(v[field])));
    body.append(tr);
  });
  $("summary").replaceChildren(head, body);
}
function command() {
  const seed = $("seed").valueAsNumber;
  fill(
    "command",
    $("seed").validity.valid
      ? "python studio.py run " + selected + " --seed " + seed + " --scenario " + scenario
      : "Nhập số nguyên từ 0 đến 2147483647.",
  );
}

function render() {
  const [k, s, c] = location.hash.slice(1).split("/");
  selected = Object.hasOwn(info, k) ? k : "queueing";
  scenario = s === "shift" ? "shift" : "base";
  comparator = c === "baseline" ? "baseline" : "reference";
  const t = info[selected],
    model = studies[selected],
    a = model.summary[scenario];
  const stat = a.paired[comparator];
  for (const link of $("rail").children) {
    if (link.dataset.key === selected) link.setAttribute("aria-current", "true");
    else link.removeAttribute("aria-current");
  }
  $("choose").value = selected;
  fill("question", t.q);
  fill("intro", t.lead);
  fill("kicker", model.id + "  /  " + t.n + "  /  100 cặp mỗi kịch bản");
  $("source").href = repo + selected;
  fill("shift", t.shift);
  for (const v of ["base", "shift"]) $(v).setAttribute("aria-pressed", String(scenario === v));
  $("rival").replaceChildren(new Option(t.names[1], "reference"), new Option(t.names[2], "baseline"));
  $("rival").value = comparator;
  fill("policy", t.names[0] + " so với");
  fill("delta", signed(stat.mean));
  $("delta").className = "primary " + tone(stat.mean);
  fill("unit", a.unit);
  fill("ci", stat.ci95 ? stat.ci95.map(signed).join(" đến ") : "Mẫu hằng");
  const primary = scenario === "base" && comparator === "reference";
  fill(
    "sig",
    primary
      ? "p Holm " +
          (model.holm_p === null
            ? "—"
            : model.holm_p < 0.001
              ? "< 0,001"
              : "= " + model.holm_p.toPrecision(3).replace(".", ","))
      : "Phép so sánh bổ sung",
  );
  fill("count", [stat.wins, stat.ties, stat.losses].join(" · "));
  $("tally").replaceChildren(
    ...[stat.wins, stat.ties, stat.losses].map((n) => {
      const p = node("i");
      p.style.width = n + "%";
      return p;
    }),
  );
  const col = comparator === "reference" ? 3 : 2;
  sorted = model.rows
    .filter((r) => r[1] === scenario)
    .map((r) => ({ data: r, gain: r[4] - r[col] }))
    .sort((x, y) => x.gain - y.gain);
  chart();
  fill("finding", t.lesson(a.means, scenario));
  fill("units", "Trung bình trên 100 lượt. Điểm cao hơn tốt hơn, đơn vị " + a.unit + ".");
  table(a, t);
  fill(
    "fineprint",
    "Đối chứng chính là “" +
      t.names[1] +
      "”. Có " +
      a.violations +
      " vi phạm ràng buộc lúc lập kế hoạch. Các chỉ tiêu thực hiện được chấm riêng.",
  );
  $("notes").replaceChildren(
    node("p", t.note),
    node(
      "p",
      "Trung vị chênh lệch " +
        signed(stat.median) +
        ", phân vị 10% là " +
        signed(stat.p10) +
        ", độ lệch chuẩn " +
        num(stat.sd) +
        ". Cùng một hạt được dùng ở cả hai kịch bản. Khoảng t 95% tính theo cặp, riêng cho từng phép so sánh.",
    ),
    node(
      "p",
      "Chỉ sáu phép so sánh cơ sở với đối chứng chính có p hai phía hiệu chỉnh Holm. Mẫu mô phỏng không chứng minh hiệu quả ở ngân hàng. Các điểm thuộc các bài khác nhau không cộng được.",
    ),
  );
  fill("runResult", "");
  command();
}
function download() {
  const head =
    "study,scenario,seed,baseline,reference,candidate,comparator,difference,solve_s,audit_s,record_hash";
  const rows = sorted.map(({ data: r, gain }) =>
    [selected, scenario, r[0], r[2], r[3], r[4], comparator, gain, r[6], r[7], r[8]].join(","),
  );
  const url = URL.createObjectURL(
    new Blob([[head, ...rows].join("\r\n") + "\r\n"], { type: "text/csv;charset=utf-8" }),
  );
  const a = node("a");
  a.href = url;
  a.download = selected + "-" + scenario + "-" + comparator + ".csv";
  document.body.append(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 5000);
}
async function launch(e) {
  e.preventDefault();
  if (!local) {
    try {
      await navigator.clipboard.writeText($("command").textContent);
      notify("Đã chép lệnh Python.");
    } catch {
      notify("Chọn dòng lệnh phía dưới để sao chép.");
    }
    return;
  }
  const req = { study: selected, scenario, seed: $("seed").valueAsNumber };
  $("runBtn").disabled = true;
  fill("runResult", "Đang tạo dữ liệu, giải và kiểm lại quyết định…");
  try {
    const response = await fetch("../api/studio/run", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(req),
    });
    const data = await response.json();
    if (req.study !== selected || req.scenario !== scenario) return;
    if (!response.ok) throw Error(data.error || "Lỗi khi chạy.");
    const record = data.record,
      m = record.methods;
    const line = node("p", "Hạt " + record.seed + " · " + record.unit + " · Đã kiểm · " + data.run_id);
    const scores = node(
      "p",
      keys.map((k, i) => info[selected].names[i] + " " + num(m[k].score)).join("  /  "),
    );
    $("runResult").replaceChildren(line, scores, node("p", record.explanation));
    for (const [f, n] of [
      ["record.json.gz", "Quyết định (.gz)"],
      ["run_manifest.json", "Nhật ký (.json)"],
    ]) {
      const a = node("a", n);
      a.href = "../api/studio/files/" + encodeURIComponent(data.run_id) + "/" + f;
      a.download = f;
      $("runResult").append(a);
    }
  } catch (err) {
    fill("runResult", err.message);
  } finally {
    $("runBtn").disabled = false;
  }
}

async function main() {
  const r = await fetch("data.json");
  if (!r.ok) throw Error("Không thể đọc dữ liệu");
  const payload = await r.json();
  studies = payload.studies;
  for (const key of Object.keys(info)) {
    const d = studies[key];
    if (d.rows.length !== 200) throw Error("Dữ liệu chưa đủ.");
    const link = node("a", undefined, "rail-link");
    link.dataset.key = key;
    link.href = "#" + key + "/base/reference";
    link.append(node("b", key === "coordination" ? "01+07" : d.id), node("span", d.title));
    $("rail").append(link);
    $("choose").append(new Option(d.id + " · " + d.title, key));
  }
  if (["127.0.0.1", "localhost"].includes(location.hostname)) {
    try {
      local = (await (await fetch("../api/studio/status")).json()).studio === true;
    } catch {}
  }
  fill("mode", local ? "Máy cục bộ · có thể tính lại" : "Bản công khai · số liệu đã lưu");
  fill(
    "runHelp",
    local
      ? "Nhập một hạt mới hoặc chọn hạt trên biểu đồ. Máy của bạn sẽ tạo lại dữ liệu, chạy các phương án và kiểm quyết định."
      : "Để chạy một hạt mới, dùng lệnh sau trong bản đã cài trên máy. Bạn cũng có thể thử bài xếp lịch ngay trên web.",
  );
  fill("runBtn", local ? "Chạy và kiểm tra" : "Chép lệnh");
  $("runForm").onsubmit = launch;
  $("rank").oninput = readPoint;
  $("seed").oninput = command;
  $("choose").onchange = () => go($("choose").value);
  for (const v of ["base", "shift"]) $(v).onclick = () => go(selected, v, comparator);
  $("rival").onchange = () => go(selected, scenario, $("rival").value);
  $("csv").onclick = download;
  $("copy").onclick = async () => {
    try {
      await navigator.clipboard.writeText(location.href);
      notify("Đã chép liên kết đến lựa chọn hiện tại.");
    } catch {
      notify("Sao chép đường dẫn trên thanh địa chỉ.");
    }
  };
  $("screen").hidden = false;
  render();
  $("loading").hidden = true;
  window.addEventListener("hashchange", render);
  window.addEventListener("resize", chart);
}
main().catch((err) => {
  $("screen").hidden = true;
  fill(
    "loading",
    "Chưa mở được bảng kết quả. Hãy thử tải lại hoặc mở bằng Open_Lab.cmd. " + err.message,
  );
});
