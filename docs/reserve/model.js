"use strict";

const Reserve = (() => {
  const options = {
    conditional: ["Theo vùng", "Giới hạn vốn khi lần lượt từng vùng tăng nhu cầu. Hiệu chỉnh độ lệch chung trên mẫu riêng."],
    scalar: ["Đệm đều", "Giảm trần vốn tổng và từng vùng theo cùng một tỷ lệ. Hiệu chỉnh tỷ lệ này trên mẫu riêng."],
    reference: ["Đệm 5%", "Chỉ phân bổ trong 95% trần vốn tổng và trần từng vùng."],
    fixed_10: ["Đệm 10%", "Chỉ phân bổ trong 90% hai loại trần vốn."],
    baseline: ["Không ép đệm", "Bộ giải gốc được dùng đủ trần. Dư vốn do chọn các khoản nguyên vẫn có thể xảy ra."],
    candidate: ["Bảo vệ một vùng", "Phương án cũ xét cú sốc chung và tối đa một vùng tăng thêm. Đây là đối chứng phụ."],
    scenario_v2: ["Năm kịch bản", "Cân nhắc phí và phần thiếu kỳ vọng qua năm trạng thái, có so với các lịch dự phòng cũ."],
    saturation: ["Xác suất dùng 100%", "Phương án lùi đặt xác suất sử dụng bằng 1 khi kiểm vốn cho từng khoản tăng."],
    keep: ["Không hành động", "Không chọn hành động mới. Mô hình vẫn trừ 2% trên toàn phần vốn chừa."],
  };
  const standard = Object.keys(options).filter(name => name !== "keep");
  const families = ["conditional", "scalar"];
  for (const family of families) {
    for (const k of ["02", "03", "04"]) {
      options[family + "_" + k] = [options[family][0] + " · α " + Number(k) + "%",
        "Giữ dãy " + options[family][0].toLowerCase() + ", đổi ngưỡng hiệu chỉnh sang " + Number(k) +
        "%. Chỉ dùng để xem độ nhạy."];
    }
  }
  const methods = Object.keys(options);
  const scenes = {score: "Đều ba thế giới", base: "Cơ sở", shift: "Nhu cầu tăng", reversal: "Nhu cầu giảm"};
  const finite = Number.isFinite;
  const need = (ok, why) => { if (!ok) throw Error(why); };
  const own = (obj, key) => Object.prototype.hasOwnProperty.call(obj, key);
  const close = (x, y) => finite(x) && finite(y) && Math.abs(x - y) <= 1e-7;

  function ledger(method, scene) {
    need(own(scenes, scene), "Thế giới không hợp lệ.");
    const prefix = scene === "score" ? "avg" : scene;
    return {
      net: method[prefix + "_net_k"], fee: method.fee_k,
      loss: method[prefix + "_shortfall_k"], score: method[scene],
      tail: method.aux_es95_k, reserve: method.reserve_pct, freq: method.aux_union,
    };
  }

  function select(data, source) {
    if (source === "approved") {
      need(data.approved?.mode === "trial", "Chưa có bản tổng hợp được duyệt.");
      return data.approved;
    }
    if (source === "dry") return data.dry;
    need(/^(?:[1-9]|10)$/.test(source), "Mã diễn tập không hợp lệ.");
    return {mode: "example", n: 1, methods: data.dry.cases[Number(source) - 1].methods};
  }

  function pair(panel, a, b, scene) {
    need(own(options, a) && own(options, b) && a !== b, "Hãy chọn hai phương án khác nhau.");
    const A = ledger(panel.methods[a], scene), B = ledger(panel.methods[b], scene);
    const delta = Object.fromEntries(Object.keys(A).map(k => [k, A[k] - B[k]]));
    const sign = (x, more, less, same) => x > 1e-8 ? more : x < -1e-8 ? less : same;
    const title = sign(delta.score, "Điểm cao hơn", "Điểm thấp hơn", "Điểm ngang nhau") +
      sign(delta.tail, ", đuôi thiếu vốn nặng hơn", ", đuôi thiếu vốn nhẹ hơn", ", mức thiếu ở đuôi ngang nhau");
    return {A, B, delta, title};
  }

  function tradeoff(score, tail, units) {
    need(Number.isFinite(score) && Number.isFinite(tail) && Number.isInteger(units)
      && units >= 0 && units <= 1000, "Phí nằm ngoài thang minh họa.");
    const adjusted = score - tail * units / 1000;
    const cross = tail === 0 ? null : score / tail;
    return {adjusted, cross: cross !== null && Number.isFinite(cross) && cross >= 0 ? cross : null,
            tied: tail === 0 && score === 0};
  }

  function plot(panel, a, b, scene) {
    const points = [...new Set([...standard, a, b])].map(key => ({
      key, x: panel.methods[key].aux_es95_k, y: panel.methods[key][scene]
    }));
    const hi = Math.max(1, ...points.map(d => d.x));
    const min = Math.min(...points.map(d => d.y)), max = Math.max(...points.map(d => d.y));
    const margin = .18 * Math.max(1, max - min);
    return {points, xMax: hi * 1.08, yMin: min - margin, yMax: max + margin};
  }

  function path(data, index, family, level) {
    need(Number.isInteger(index) && index >= 1 && index <= 10 && families.includes(family)
         && own(data.rules.cutoff, level), "Dãy hiệu chỉnh không hợp lệ.");
    const item = data.dry.cases[index-1];
    const start = family === "conditional" ? 22 : 1;
    const plans = item.plans.slice(start, start+21);
    const trace = item.traces[family][level];
    const visited = plans.map((p, i) => ({
      ...p, count: trace.counts[i] ?? null, active: trace.selected === p.key,
      state: i < trace.passed ? "pass" : i < trace.counts.length ? "stop" : "skip"
    }));
    const safe = {...item.plans[0], state:"fallback", count:null, active:trace.selected === "saturation"};
    return {trace, visited, safe, selected:visited.findIndex(v => v.active)};
  }

  // CDF of Bin(1000, 0.05) by successive nonnegative terms. The exact decision
  // uses the precomputed integer cutoff, never the displayed probability.
  function probability(k) {
    need(Number.isInteger(k) && k >= 0 && k <= 1000, "Số lần vượt phải từ 0 đến 1.000.");
    let term = .95 ** 1000, total = term;
    for (let i = 1; i <= k; i++) {
      term *= (1001-i) / (19*i);
      total += term;
    }
    return Math.min(1, total);
  }

  function gates(rules, a, b, mean, sd) {
    const p = [probability(a), probability(b)];
    need(finite(sd) && sd >= 0 && sd <= 1000000 && finite(mean) && Math.abs(mean) <= 1000000,
         "Nhập trung bình và độ lệch chuẩn trong phạm vi một triệu. Độ lệch chuẩn không âm.");
    const first = Math.max(a, b) <= rules.risk;
    const lower = first && sd > 0 ? mean - rules.t * (sd / Math.sqrt(1000)) : null;
    return {p, first, lower, second: !first ? "NOT_OPENED" : sd === 0 ? "ZERO_VARIANCE" :
      lower > 0 ? "PASS" : "FAIL"};
  }

  function parse(text) {
    const s = String(text).trim();
    if (s.length > 20 || !/^[+-]?\d+(?:[.,]\d+)?$/.test(s)) throw Error("Cần nhập đủ bốn số, không dùng dấu tách hàng nghìn.");
    return Number(s.replace(",", "."));
  }

  function checkMetrics(values) {
    need(Object.keys(values).length === methods.length, "Thiếu đối chứng.");
    for (const name of methods) {
      const m = values[name];
      need(m && Object.values(m).every(finite), "Có ô dữ liệu sai kiểu.");
      for (const s of Object.keys(scenes)) {
        const x = ledger(m, s);
        need(close(x.score, x.net - x.fee - x.loss) && x.loss >= 0 && x.tail >= 0, "Sai sổ điểm.");
      }
      need(close(m.score, (m.base + m.shift + m.reversal)/3)
           && close(m.fee_k, .02*(165000 - m.plan_capital_k))
           && close(m.reserve_pct, 100*(165000 - m.plan_capital_k)/165000)
           && m.plan_capital_k <= 165000 + 1e-7 && m.plan_el_k <= 15000 + 1e-7
           && m.reviews_count <= 60 && finite(m.increases_count), "Sai sổ dự báo.");
      for (const k of ["event", "fallback", "aux_union", "aux_el_over", "aux_double_hot",
                       "aux_correlated", "aux_lower_caps", "aux_more_use"]) {
        need(m[k] >= 0 && m[k] <= 1, "Tỷ lệ ngoài phạm vi.");
      }
    }
  }

  function validate(data) {
    need(data.version === "RDL106/v1" &&
      data.notice === "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận",
      "Sai phiên bản hoặc ghi chú nguồn.");
    const rules = data.rules;
    need(rules.cap === 165000 && rules.regional === 51150 && rules.el === 15000 && rules.risk === 38 &&
         rules.t === 1.646380345427535 && ["02", "03", "04", "05"].every(
           (a,i) => rules.cutoff[a] === [11,19,28,37][i]), "Ngưỡng khác giao thức.");
    const dry = data.dry;
    need(dry.mode === "dry" && dry.n === 10 && dry.cases.length === 10 &&
         dry.gates.risk.status === "DISABLED" && dry.gates.economic.status === "DISABLED",
         "Diễn tập phải khóa cả hai phép kiểm.");
    for (const panel of data.approved === null ? [dry] : [dry, data.approved]) {
      checkMetrics(panel.methods);
      need([panel.hash, panel.tail].every(v => /^[a-f0-9]{64}$/.test(v)) &&
           panel.primary.n === panel.n && close(panel.primary.mean,
           panel.methods.conditional.score - panel.methods.scalar.score), "Tóm tắt cặp chính sai.");
    }
    for (const [i, item] of dry.cases.entries()) {
      checkMetrics(item.methods);
      need(item.plans.length === 43 && item.plans.every(
        p => finite(p.value) && finite(p.upper) && p.value <= p.upper + 1e-7), "Cận dự báo sai.");
      for (const family of families) {
        for (const level of ["02", "03", "04", "05"]) {
          const {trace, visited, safe} = path(data, i+1, family, level);
          const n = trace.passed;
          need(Number.isInteger(n) && n >= 0 && n <= 21 && trace.cutoff === rules.cutoff[level]
            && trace.counts.length === Math.min(n+1, 21) && trace.counts.every((c,j) =>
              Number.isInteger(c) && c >= 0 && c <= 1024 && (c <= trace.cutoff) === (j < n)),
            "Sai điểm dừng.");
          const best = [...visited.slice(0,n), safe].reduce((a,b) => a.value >= b.value ? a : b);
          need(best.active, "Sai quy tắc chọn sau hiệu chỉnh.");
        }
      }
    }
    if (data.approved !== null) {
      const p = data.approved, q = p.gates, m = p.primary;
      need(p.n === 1000 && p.mode === "trial", "Thiếu danh mục xác nhận.");
      const arms = families.map(k => q.risk.arms[k]);
      const v = gates(rules, arms[0].events, arms[1].events, m.mean, m.sd);
      need(q.risk.status === (v.first ? "PASS" : "FAIL") && q.economic.status === v.second
           && (v.lower === null ? q.economic.lower95 === null : close(v.lower, q.economic.lower95))
           && arms.every((r,i) => close(r.p, v.p[i]) && close(r.events/1000, p.methods[families[i]].event)),
           "Hai cổng không khớp dữ liệu được nạp.");
    }
    return true;
  }

  return {options, methods, families, scenes, ledger, select, pair, tradeoff, plot, path, probability, gates, parse, validate};
})();
if (typeof module !== "undefined") module.exports = Reserve;
