/* Paired observations only. No defaults for a missing comparison or publication. */
(function (root) {
  "use strict";
  const NOTICE = "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận";
  const CASES = ["base", "shift", "reversal"];
  const LABELS = ["Cơ sở", "Dịch chuyển", "Đảo chiều"];
  const ROSTER = {
    pricing: ["candidate", "reference", "baseline", "guard", "worst"],
    deposits: ["candidate", "reference", "baseline", "balance", "uniform", "marginal"],
    reserves: ["candidate", "reference", "baseline", "scenario_v2", "fixed_10"],
    shifts: ["candidate", "reference", "baseline", "threshold", "old_candidate", "staged", "delayed"],
    refill: ["candidate", "reference", "baseline", "simple", "state", "naive"],
  };
  const SIZES = {
    pricing: [1000, "nghìn đồng / 12 tháng"],
    deposits: [8000, "nghìn đồng / toàn kỳ hạn"],
    reserves: [3000, "nghìn đồng / 12 tháng"],
    shifts: [750, "hồ sơ đúng hạn tương đương/ngày"],
    refill: [180, "nghìn đồng / 14 ngày"],
  };
  const STUDIES = Object.keys(ROSTER);
  const EPS = 1e-8;
  const HEADER = "study,seed,scenario,method,role,score,violations,sha256";
  const HASH = /^[a-f0-9]{64}$/i;
  const DECIMAL = /^-?(?:0|[1-9]\d*)(?:\.\d+)?(?:[eE][+-]?\d+)?$/;
  const even = () => [100, 100, 100];
  function check(ok, message = "Dữ liệu công bố không hợp lệ.") {
    if (!ok) throw new Error(message);
  }
  const exact = (obj, keys) =>
    obj &&
    typeof obj === "object" &&
    !Array.isArray(obj) &&
    keys.length === Object.keys(obj).length &&
    keys.every((k) => Object.hasOwn(obj, k));
  const outcome = (value) => (value > EPS ? 1 : value < -EPS ? -1 : 0);
  const same = (a, b) =>
    Number.isFinite(a) && Number.isFinite(b) && Math.abs(a - b) <= 1e-10 * Math.max(Math.abs(b), 1);
  const isSeed = (s) => typeof s === "string" && /^[1-9]\d{7,9}$/.test(s) && Number(s) < 2 ** 31;
  function sum(values) {
    // Keep the rounding residual when positive and negative gains nearly cancel.
    let total = 0,
      rest = 0;
    for (const x of values) {
      const next = total + x;
      rest += Math.abs(total) >= Math.abs(x) ? total - next + x : x - next + total;
      total = next;
    }
    return total + rest;
  }
  const mean = (xs) => sum(xs) / xs.length;

  function stats(xs) {
    const n = xs.length;
    check(n >= 2 && xs.every(Number.isFinite), "Dãy điểm thiếu hoặc không hữu hạn.");
    const sorted = xs.slice().sort((a, b) => a - b),
      center = mean(sorted);
    const wins = xs.filter((x) => outcome(x) > 0).length,
      losses = xs.filter((x) => outcome(x) < 0).length;
    const q = Math.floor((n - 1) / 10),
      w = (n - 1) % 10;
    const sd =
      sorted[0] === sorted[n - 1] ? 0 : Math.sqrt(sum(sorted.map((x) => (x - center) ** 2)) / (n - 1));
    check(Number.isFinite(center) && Number.isFinite(sd), "Điểm nằm ngoài miền tính toán.");
    return {
      n,
      mean: center,
      sd,
      median: (sorted[Math.floor((n - 1) / 2)] + sorted[Math.floor(n / 2)]) / 2,
      p10: ((10 - w) * sorted[q] + w * sorted[q + 1]) / 10,
      min: sorted[0],
      max: sorted[n - 1],
      wins,
      ties: n - wins - losses,
      losses,
    };
  }

  // The published CI and p are displayed verbatim in the primary view.
  // Check the t tail independently at df=99, via the binomial series for B_x.
  function tail99(center, sd) {
    if (sd === 0) return null;
    const t2 = (center / (sd / 10)) ** 2;
    const small = t2 < 2,
      x = small ? t2 / (99 + t2) : 99 / (99 + t2);
    const a = small ? 0.5 : 49.5,
      b = 50 - a;
    let beta = Math.PI;
    for (let i = 1; i < 50; i++) beta *= (i - 0.5) / i;
    let coef = 1,
      acc = 1 / a;
    for (let k = 1; k < 4096; k++) {
      coef *= ((k - b) * x) / k;
      acc += coef / (a + k);
      if (Math.abs(coef / (a + k)) < acc * 1e-17) break;
    }
    const part = x === 0 ? 0 : Math.exp(a * Math.log(x) + Math.log(acc / beta));
    return small ? 1 - part : part;
  }
  function verifyStats(report, xs, label) {
    const expected = stats(xs);
    const err = "Báo cáo và CSV khác nhau ở " + label + ".";
    check(report && expected.n === 100, err);
    for (const [key, value] of Object.entries(expected)) {
      check(
        ["n", "wins", "losses", "ties"].includes(key) ? report[key] === value : same(report[key], value),
        err,
      );
    }
    const { sd, mean: center } = expected;
    const p = report.p_two_sided;
    if (sd === 0) {
      check(report.ci95 === null && p === null, err);
    } else {
      const half = 1.984216951508683 * (sd / 10);
      const widthTolerance = 1e-9 * Math.max(1, Math.abs(center), half);
      check(
        Array.isArray(report.ci95) &&
          report.ci95.length === 2 &&
          report.ci95.every(
            (x, i) => Number.isFinite(x) && Math.abs(x - (center + (i ? half : -half))) <= widthTolerance,
          ) &&
          report.ci95[0] <= report.ci95[1],
        err,
      );
      const expectedP = tail99(center, sd);
      check(
        Number.isFinite(p) &&
          p >= 0 &&
          p <= 1 &&
          Math.abs(p - expectedP) <= Math.max(1e-8 * expectedP, 1e-306),
        err,
      );
    }
  }
  function rowsFromCSV(raw) {
    const lines = raw
      .replace(/^\uFEFF/, "")
      .replace(/\r\n/g, "\n")
      .split("\n");
    if (lines[lines.length - 1] === "") lines.pop();
    check(lines.shift() === HEADER, "CSV thiếu tiêu đề theo giao thức.");
    const byStudy = Object.fromEntries(STUDIES.map((name) => [name, new Map()]));
    const owners = new Map(),
      seen = new Set();
    for (const [index, line] of lines.entries()) {
      const error = "Dòng CSV " + (index + 2) + " không khớp giao thức.";
      const fields = line.split(",");
      check(fields.length === 8, error);
      const [name, seed, scenario, method, role, score, violations, hash] = fields;
      check(STUDIES.includes(name) && isSeed(seed) && CASES.includes(scenario), error);
      check(
        ROSTER[name].includes(method) &&
          role === (["candidate", "reference"].includes(method) ? method : "alternative"),
        error,
      );
      check(DECIMAL.test(score) && Number.isFinite(Number(score)) && HASH.test(hash), error);
      if (name === "refill") check(Number(score) <= 0, "P13 dùng âm tổng chi phí làm điểm.");
      check(violations === "0", "Bản ghi không xác nhận tính khả thi ở dòng " + (index + 2) + ".");
      check(!owners.has(seed) || owners.get(seed) === name, "Hạt trùng giữa các nghiên cứu.");
      owners.set(seed, name);
      const group = byStudy[name];
      if (!group.has(seed)) group.set(seed, Object.create(null));
      const record = group.get(seed),
        digest = hash.toLowerCase();
      if (!record[scenario]) {
        check(!seen.has(digest), "Mã băm bị dùng lại cho nhiều bản ghi.");
        seen.add(digest);
        record[scenario] = { digest, scores: Object.create(null) };
      }
      const event = record[scenario];
      check(digest === event.digest && !Object.hasOwn(event.scores, method), error);
      event.scores[method] = Number(score);
    }
    for (const name of STUDIES) {
      const group = byStudy[name];
      check(group.size === 100, "Cần đủ 100 hạt riêng cho mỗi nghiên cứu.");
      for (const seed of group.values()) {
        check(
          CASES.every((c) => exact(seed[c]?.scores, ROSTER[name])),
          "Thiếu tình huống hoặc phương án trong CSV.",
        );
      }
    }
    return byStudy;
  }
  function verifiedWeights(w) {
    return (
      Array.isArray(w) &&
      w.length === 3 &&
      w.every((x) => Number.isInteger(x) && x >= 0 && x <= 300) &&
      sum(w) === 300
    );
  }
  function adjust(w, index, next) {
    check(
      verifiedWeights(w) && [0, 1, 2].includes(index) && Number.isInteger(next) && next >= 0 && next <= 300,
      "Trọng số ngoài phạm vi.",
    );
    const out = w.slice();
    const [a, b] = [0, 1, 2].filter((i) => i !== index);
    const rest = 300 - next;
    out[index] = next;
    out[a] = w[a] + w[b] === 0 ? Math.round(rest / 2) : Math.round((rest * w[a]) / (w[a] + w[b]));
    out[b] = rest - out[a];
    return out;
  }
  function combine(values, w) {
    if (w.every((x) => x === 100)) return mean(values);
    const pure = w.indexOf(300);
    return pure >= 0 ? values[pure] : sum(values.map((x, i) => x * w[i])) / 300;
  }
  function contrast(seed, record, method, w) {
    const a = CASES.map((c) => record[c].scores.candidate);
    const b = CASES.map((c) => record[c].scores[method]);
    const changes = a.map((x, i) => x - b[i]);
    const minimum = [Math.min(...a), Math.min(...b)];
    const totals = [combine(a, w), combine(b, w)];
    return {
      seed,
      a,
      b,
      changes,
      minimum,
      totals,
      weighted: combine(changes, w),
      worst: minimum[0] - minimum[1],
      minChange: Math.min(...changes),
    };
  }
  function compare(byStudy, name, method, w = even(), track = "weighted") {
    check(
      STUDIES.includes(name) && ROSTER[name].slice(1).includes(method),
      "Đối chứng không thuộc nghiên cứu.",
    );
    check(verifiedWeights(w) && ["weighted", "worst"].includes(track), "Bộ lọc không hợp lệ.");
    const rows = Array.from(byStudy[name], ([seed, r]) => contrast(seed, r, method, w));
    const summaries = CASES.map((_, i) => stats(rows.map((r) => r.changes[i])));
    const weighted = stats(rows.map((r) => r.weighted));
    const worst = stats(rows.map((r) => r.worst));
    const ranked = rows.sort((l, r) => l[track] - r[track] || Number(l.seed) - Number(r.seed));
    return {
      name,
      method,
      w: w.slice(),
      track,
      ranked,
      summaries,
      weighted,
      worst,
      active: track === "weighted" ? weighted : worst,
      primary: track === "weighted" && method === "reference" && w.every((v) => v === 100),
    };
  }
  function operationalChecks(name, m) {
    const checkMoney = (a, b) => Math.abs(a - b) <= 1e-7 + 1e-10 * Math.max(Math.abs(a), Math.abs(b));
    const all = (...keys) => keys.every((k) => Object.hasOwn(m, k));
    if (name === "reserves") {
      // Post-shock breaches are *outcomes*. The CSV flag covers planning only.
      if (all("over_count"))
        check(
          m.over_count >= 0 &&
            m.over_count <= 1 &&
            same(m.over_count * 100, Math.round(m.over_count * 100)),
          "Sai tỷ lệ hạt vượt vốn tổng ở P04.",
        );
      if (all("net_k", "fee_k", "penalty_k", "shortfall_k")) {
        check(
          m.fee_k >= 0 &&
            m.shortfall_k >= 0 &&
            checkMoney(m.penalty_k, m.shortfall_k) &&
            checkMoney(m.score, m.net_k - m.fee_k - m.penalty_k),
          "Điểm P04 không khớp thu và hai khoản phạt.",
        );
      }
    }
    if (name === "refill") {
      if (all("fill_rate")) check(m.fill_rate >= 0 && m.fill_rate <= 1, "Tỷ lệ đáp ứng P13 ngoài miền.");
      if (all("trips", "empty_trips", "transport_k"))
        check(
          m.trips <= 604 &&
            m.empty_trips >= 0 &&
            m.empty_trips <= m.trips &&
            checkMoney(m.transport_k, 25 * m.trips),
          "Số chuyến hoặc phí chuyến P13 không khớp.",
        );
      const keys = ["transport_k", "holding_k", "shortage_cost_k", "terminal_cost_k"];
      if (all(...keys))
        check(
          keys.every((k) => m[k] >= 0) && checkMoney(-m.score, sum(keys.map((k) => m[k]))),
          "Điểm P13 không khớp bốn khoản chi phí.",
        );
    }
  }
  function verify(byStudy, report) {
    check(
      report.disclaimer === NOTICE && exact(report.studies, STUDIES),
      "Thiếu cảnh báo hoặc danh sách nghiên cứu.",
    );
    check(report.rows === 8700, "Tổng số dòng công bố không khớp.");
    const family = [];
    for (const name of STUDIES) {
      const pub = report.studies[name],
        methods = ROSTER[name];
      const [n, unit] = SIZES[name];
      check(
        pub && pub.unit === unit && pub.n === n && exact(pub.scenarios, CASES),
        "Sai đơn vị, cỡ mẫu hoặc tình huống.",
      );
      check(
        ["solve_s", "audit_s", "peak_mib"].every(
          (k) => Number.isFinite(pub.timing?.[k]) && pub.timing[k] >= 0,
        ),
        "Thiếu thông tin đo thời gian hoặc bộ nhớ.",
      );
      const reference = compare(byStudy, name, "reference");
      verifyStats(
        pub.primary,
        reference.ranked.map((r) => r.weighted),
        name + " / chính",
      );
      verifyStats(
        pub.worst,
        reference.ranked.map((r) => r.worst),
        name + " / cực tiểu",
      );
      if (pub.primary.p_two_sided === null)
        check(pub.holm_p === null, "Không thể kiểm định khi phương sai bằng 0.");
      else family.push(pub);
      const data = Array.from(byStudy[name].values());
      for (const c of CASES) {
        const one = pub.scenarios[c];
        check(
          exact(one?.means, methods) && exact(one?.paired, methods.slice(1)),
          "Thiếu kết quả một phương án.",
        );
        if (one.indicators !== undefined)
          check(exact(one.indicators, methods), "Thiếu chỉ báo một phương án.");
        for (const m of methods) {
          check(same(one.means[m], mean(data.map((r) => r[c].scores[m]))), "Trung bình khác CSV.");
          if (one.indicators !== undefined) {
            const rec = one.indicators[m];
            check(
              rec &&
                rec.mean &&
                rec.mean.violations === 0 &&
                same(rec.mean.score, one.means[m]) &&
                Object.values(rec.mean).every(Number.isFinite) &&
                rec.negative_scores === data.filter((r) => r[c].scores[m] < 0).length,
              "Chỉ báo thực thi không khớp bảng điểm.",
            );
            operationalChecks(name, rec.mean);
          }
          if (m !== "candidate")
            verifyStats(
              one.paired[m],
              data.map((r) => r[c].scores.candidate - r[c].scores[m]),
              [name, c, m].join(" / "),
            );
        }
      }
    }
    family.sort((a, b) => a.primary.p_two_sided - b.primary.p_two_sided);
    let adjusted = 0;
    family.forEach((p, i) => {
      adjusted = Math.min(1, Math.max(adjusted, (STUDIES.length - i) * p.primary.p_two_sided));
      check(
        Number.isFinite(p.holm_p) &&
          p.holm_p >= 0 &&
          p.holm_p <= 1 &&
          Math.abs(p.holm_p - adjusted) <= 1e-10 * adjusted,
        "Giá trị p sau hiệu chỉnh Holm không khớp.",
      );
    });
  }
  async function read(raw, report) {
    check(
      typeof raw === "string" && raw.length < 4e6 && report && typeof report === "object",
      "Thiếu dữ liệu.",
    );
    const digest = report.observations_sha256;
    check(typeof digest === "string" && HASH.test(digest), "Thiếu mã băm CSV.");
    const subtle = root.crypto?.subtle;
    if (subtle) {
      const bytes = new TextEncoder().encode(raw.replace(/\r\n/g, "\n"));
      const hash = Array.from(new Uint8Array(await subtle.digest("SHA-256", bytes)), (v) =>
        v.toString(16).padStart(2, "0"),
      ).join("");
      check(
        hash === digest.toLowerCase(),
        "Mã SHA-256 của CSV khác báo cáo. Hãy tải lại cả hai tệp cùng phiên bản.",
      );
    }
    const data = rowsFromCSV(raw);
    verify(data, report);
    return { data, report, hashChecked: Boolean(subtle) };
  }
  function selection(view) {
    const rows = [
      [
        "study",
        "seed",
        "comparator",
        "weight_base_300",
        "weight_shift_300",
        "weight_reversal_300",
        "candidate_base",
        "candidate_shift",
        "candidate_reversal",
        "other_base",
        "other_shift",
        "other_reversal",
        "delta_base",
        "delta_shift",
        "delta_reversal",
        "weighted_delta",
        "difference_of_minima",
        "minimum_delta",
        "unit",
        "disclaimer",
      ],
    ];
    for (const row of view.ranked)
      rows.push([
        view.name,
        row.seed,
        view.method,
        ...view.w,
        ...row.a,
        ...row.b,
        ...row.changes,
        row.weighted,
        row.worst,
        row.minChange,
        SIZES[view.name][1],
        NOTICE,
      ]);
    return rows.map((line) => line.join(",")).join("\r\n") + "\r\n";
  }
  function command(name, seed, scenario) {
    check(STUDIES.includes(name) && isSeed(seed) && CASES.includes(scenario), "Khóa chạy không hợp lệ.");
    return (
      "python -m workbench.revision run " +
      name +
      " --seed " +
      seed +
      " --scenario " +
      scenario +
      " --out runs/" +
      name +
      "-" +
      seed +
      "-" +
      scenario
    );
  }
  const api = {
    NOTICE,
    CASES,
    LABELS,
    ROSTER,
    SIZES,
    STUDIES,
    EPS,
    HEADER,
    even,
    stats,
    tail99,
    rowsFromCSV,
    verifiedWeights,
    adjust,
    contrast,
    compare,
    verify,
    read,
    command,
    selection,
    outcome,
  };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else root.RetailPilot = Object.freeze(api);
})(globalThis);
