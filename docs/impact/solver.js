/* Native, deterministic browser implementation. Inputs are synthetic and contain
 * no outcome probabilities. All allocation arithmetic uses exact integer đồng. */
(function (scope) {
  "use strict";
  const notice = "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận";
  const fees = Object.freeze([0, 4000, 12000]);
  const methods = Object.freeze(["T", "R", "ratio", "risk", "none"]);
  const scenes = Object.freeze(["future", "shock", "null"]);
  const check = (condition, problem) => { if (!condition) throw new Error(problem); };
  const integer = Number.isSafeInteger;
  const between = (n, lo, hi) => Number.isFinite(n) && n >= lo && n <= hi;
  const probs = p => Array.isArray(p) && p.length === 3 && p.every(t => between(t, 0, 1));
  const fields = (o, keys) => !!o && typeof o === "object" && !Array.isArray(o)
    && Object.keys(o).length === keys.length && keys.every(k => Object.hasOwn(o, k));
  function metadata(data, input) {
    const keys = ["version", "seed", "notice", "rows"];
    if (input) keys.push("budget");
    check(fields(data, keys) && data.notice === notice && data.version === 1
      && integer(data.seed) && between(data.seed, 8801, 8832)
      && Array.isArray(data.rows) && between(data.rows.length, 1, 4096),
      "Sai phiên bản hoặc dữ liệu bài tập.");
  }
  function checkInput(data) {
    metadata(data, true);
    check(data.budget === 3072000, "Quỹ ban đầu không khớp.");
    let previous = -1;
    for (const row of data.rows) {
      check(fields(row, ["id", "margin", "T", "R", "t", "r"]) && integer(row.id)
        && row.id > previous && between(row.margin, 70000, 270000),
        "Sai mã hoặc giá trị đóng góp.");
      previous = row.id;
      for (const model of ["T", "R"]) {
        const values = row[model.toLowerCase()], p = row[model];
        check(probs(p) && Array.isArray(values) && values.length === 2,
          "Thiếu dự báo theo từng kênh.");
        for (let j = 0; j < 2; ++j) {
          const raw = (row.margin / 1000 * (p[j + 1] - p[0]) - fees[j + 1] / 1000) * 1000;
          const a = Math.floor(raw);
          const b = raw - a === 0.5 ? a + Math.abs(a % 2) : Math.round(raw);
          // Values are serialized in dong after converting the margin from kVND.
          // The authoritative rounded integer is also bundled with the forecasts.
          check(integer(values[j]) && (values[j] === b ||
            (Math.abs(raw - a - 0.5) < 1e-8 && Math.abs(values[j] - raw) < 0.50000001)),
            "Điểm ròng và xác suất không khớp.");
        }
      }
    }
  }
  function validateBudget(budget) {
    check(integer(budget) && between(budget, 0, 6144000), "Quỹ ngoài phạm vi bài học.");
  }
  function checkOutcomes(data, result) {
    metadata(result, false);
    check(data.seed === result.seed && data.rows.length === result.rows.length,
      "Kết quả đến từ lô khác.");
    result.rows.forEach((r, i) => {
      check(fields(r, ["id", "u", ...scenes]) && r.id === data.rows[i].id &&
        Number.isFinite(r.u) && r.u >= 0 && r.u < 1 && scenes.every(s => probs(r[s])) &&
        r.null.every(p => p === r.future[0]) && r.shock[0] === r.future[0],
        "Kết quả không khớp thứ tự hoặc giả định mô phỏng.");
      // In this experiment shock subtracts 0.8 from treated logits only.
      // Equivalent probability formula also works at the boundaries 0 and 1.
      for (const j of [1, 2]) {
        const p = r.future[j];
        const expected = p / (p + (1 - p) * Math.exp(.8));
        check(Math.abs(r.shock[j] - expected) <= 1e-14,
          "Sai mức giảm hiệu quả ở kịch bản bất lợi.");
      }
    });
  }

  // Traverse capacities from right to left. Both predecessors still describe
  // the previous person, so two contacts can never be assigned to the same ID.
  function exact(rows, key, budget) {
    const capacity = Math.min(3 * rows.length, Math.floor(budget / 4000));
    const width = capacity + 1;
    const picks = new Uint8Array(width * rows.length);
    const value = new Int32Array(width);
    for (let i = 0, base = 0; i < rows.length; ++i, base += width) {
      const [small, large] = rows[i][key];
      for (let b = capacity; b > 0; --b) {
        let best = value[b];
        if (small > 0 && value[b - 1] + small > best) {
          best = value[b - 1] + small;
          picks[base + b] = 1;
        }
        if (large > 0 && b >= 3 && value[b - 3] + large > best) {
          best = value[b - 3] + large;
          picks[base + b] = 2;
        }
        value[b] = best;
      }
    }
    const actions = new Uint8Array(rows.length);
    for (let i = rows.length - 1, b = capacity; i >= 0; --i) {
      const action = picks[i * width + b];
      actions[i] = action;
      b -= fees[action] / 4000;
    }
    return { actions, optimum: value[capacity] };
  }
  function heuristic(rows, method, budget) {
    const actions = new Uint8Array(rows.length);
    if (method === "risk") {
      const order = rows.map((_, i) => i).sort((i, j) => rows[i].T[0] - rows[j].T[0] || i - j);
      for (const i of order.slice(0, Math.floor(budget / 4000))) actions[i] = 1;
    }
    if (method === "ratio") {
      const queue = [];
      rows.forEach((row, i) => {
        row.t.forEach((gain, j) => { if (gain > 0) queue.push({i, action: j + 1, gain}); });
      });
      queue.sort((a, b) => b.gain * fees[a.action] - a.gain * fees[b.action]
        || a.i - b.i || a.action - b.action);
      for (const {i, action} of queue) {
        if (!actions[i] && fees[action] <= budget) {
          actions[i] = action;
          budget -= fees[action];
        }
      }
    }
    return { actions };
  }
  function solveAll(data, budget) {
    checkInput(data);
    validateBudget(budget);
    const byMethod = {};
    for (const method of methods) {
      const key = method === "R" ? "r" : "t";
      const {actions, optimum} = method === "T" || method === "R"
        ? exact(data.rows, key, budget) : heuristic(data.rows, method, budget);
      let projection = 0;
      const counts = [0, 0, 0];
      actions.forEach((a, i) => {
        counts[a]++;
        if (a) projection += data.rows[i][key][a - 1];
      });
      const spend = counts[1] * fees[1] + counts[2] * fees[2];
      check(spend <= budget && (optimum === undefined || optimum === projection),
        "Không khôi phục được phương án.");
      byMethod[method] = Object.freeze({
        method, budget, seed:data.seed, spend, counts:Object.freeze(counts), projection,
        actions: actions.join("")
      });
    }
    return Object.freeze(byMethod);
  }
  function score(data, outcomes, proposal) {
    checkInput(data);
    checkOutcomes(data, outcomes);
    const {method, budget, seed, actions} = proposal;
    check(methods.includes(method) && seed === data.seed, "Sai lô hoặc chính sách.");
    const original = solveAll(data, budget)[method];
    check(typeof actions === "string" && actions === original.actions
      && original.spend === proposal.spend && original.projection === proposal.projection,
      "Quyết định đã thay đổi.");
    const scores = {};
    for (const scene of scenes) {
      let score = 0, realized = 0, lift = 0, harmed = 0, helped = 0, lost = 0, uncovered = 0;
      for (let i = 0; i < actions.length; i++) {
        const a = Number(actions[i]);
        if (!a) continue;
        const row = outcomes.rows[i], margin = data.rows[i].margin;
        const [p0, p] = [row[scene][0], row[scene][a]];
        const gain = margin * (p - p0) - fees[a];
        const step = Number(row.u < p) - Number(row.u < p0);
        score += gain;
        lift += p - p0;
        harmed += Number(p < p0);
        uncovered += Number(gain <= 0);
        helped += Number(step > 0);
        lost += Number(step < 0);
        realized += margin * step - fees[a];
      }
      scores[scene] = Object.freeze({score, realized, lift, harmed, uncovered, helped, lost});
    }
    return Object.freeze(scores);
  }

  const api = Object.freeze({fees, scenes, methods, notice, solveAll, score, checkInput, checkOutcomes});
  if (typeof module === "object" && module.exports) module.exports = api;
  else scope.Impact = api;
})(globalThis);
