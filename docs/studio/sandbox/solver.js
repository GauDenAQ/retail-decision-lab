/* Pure functions for the offline practice page. No browser APIs required. */
"use strict";

const ServiceLab = (() => {
  const disclaimer = "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận";
  const skills = ["Thẻ", "Tiền gửi"];
  const people = ["An", "Bình"];
  const limits = {
    budget: [0, 120, 1],
    capacity: [0, 120, 10],
    points: [-50, 300, 1],
    cost: [0, 30, 1],
    minutes: [10, 120, 10],
  };

  function preset(kind = "standard") {
    if (!["standard", "tight", "ample"].includes(kind)) throw new Error("Tình huống không hợp lệ.");
    const ample = kind === "ample";
    return {
      budget: ample ? 60 : kind === "tight" ? 10 : 40,
      staff: [
        { capacity: ample ? 120 : 60, skills: [true, true] },
        { capacity: ample ? 120 : 60, skills: [true, ample] },
      ],
      clients: [
        [[0, 100, 10, 30], [1, 95, 7, 20]],
        [[1, 90, 10, 30]],
        [[0, 85, 10, 30]],
        [[1, 80, 10, 30]],
        [[0, 62, 6, 20]],
        [[1, 48, 4, 10]],
      ].map((offers, id) => ({
        id: String.fromCharCode(65 + id),
        consent: true,
        offers: offers.map(([skill, points, cost, minutes]) => ({ skill, points, cost, minutes })),
      })),
    };
  }

  function validNumber(key, value) {
    const [min, max, step] = limits[key];
    return Number.isSafeInteger(value) && value >= min && value <= max && (value - min) % step === 0;
  }
  const index = (value, size) => Number.isSafeInteger(value) && value >= 0 && value < size;

  function checkInput(data) {
    function require(ok, message) { if (!ok) throw new Error(message); }
    require(data && validNumber("budget", data.budget), "Ngân sách phải từ 0 đến 120.");
    require(Array.isArray(data.staff) && data.staff.length === 2, "Cần hai chuyên viên.");
    for (const worker of data.staff) {
      require(worker && validNumber("capacity", worker.capacity), "Số phút của ca không hợp lệ.");
      require(Array.isArray(worker.skills) && worker.skills.length === 2 &&
        typeof worker.skills[0] === "boolean" && typeof worker.skills[1] === "boolean",
        "Kỹ năng không hợp lệ.");
    }
    require(Array.isArray(data.clients) && data.clients.length >= 5 && data.clients.length <= 8,
      "Cần từ 5 đến 8 hồ sơ.");
    const ids = new Set();
    for (const c of data.clients) {
      require(c && typeof c.id === "string" && /^[A-H]$/.test(c.id) && !ids.has(c.id),
        "Mã hồ sơ thiếu hoặc trùng.");
      ids.add(c.id);
      require(typeof c.consent === "boolean" && Array.isArray(c.offers) &&
        c.offers.length >= 1 && c.offers.length <= 2, "Hồ sơ không hợp lệ.");
      const used = new Set();
      for (const offer of c.offers) {
        require(offer && index(offer.skill, 2) && !used.has(offer.skill) &&
          ["points", "minutes", "cost"].every(k => validNumber(k, offer[k])),
          "Đề nghị sai hoặc trùng kỹ năng.");
        used.add(offer.skill);
      }
    }
  }

  // Actions are triples (customer index, offer index, employee index).
  function choices(data) {
    return data.clients.map((client, i) => {
      const actions = [];
      if (client.consent) client.offers.forEach((offer, j) => {
        if (offer.points <= 0) return;
        data.staff.forEach((staff, w) => {
          if (staff.skills[offer.skill]) actions.push({ i, j, w, ...offer });
        });
      });
      return actions;
    });
  }

  function schedule(data, actions) {
    const used = [0, 0];
    const covered = new Set();
    let score = 0;
    let spend = 0;
    const rows = actions.map(a => {
      const id = data.clients[a.i].id;
      const start = used[a.w];
      covered.add(id);
      used[a.w] += a.minutes;
      score += a.points;
      spend += a.cost;
      return { id, offer: a.j, staff: a.w, start, end: used[a.w] };
    });
    const waiting = data.clients.filter(c => !covered.has(c.id)).map(c => c.id);
    return { score, spend, used, rows, waiting };
  }

  function greedy(data, available) {
    const list = available.flat().sort((a,b) =>
      b.points - a.points || a.i - b.i || a.j - b.j || a.w - b.w);
    const assigned = new Set();
    let money = data.budget;
    const left = data.staff.map(person => person.capacity);
    const chosen = [];
    for (const a of list) {
      if (assigned.has(a.i) || money < a.cost || left[a.w] < a.minutes) continue;
      chosen.push(a);
      money -= a.cost;
      left[a.w] -= a.minutes;
      assigned.add(a.i);
    }
    return schedule(data, chosen);
  }

  function better(x, y) {
    if (x.score !== y.score) return x.score > y.score;
    if (x.spend !== y.spend) return x.spend < y.spend;
    if (x.count !== y.count) return x.count > y.count;
    return x.minutes < y.minutes;
  }

  function optimum(data, available) {
    const memo = new Map();
    const empty = { score: 0, spend: 0, count: 0, minutes: 0, action: null, next: null };
    function solve(i, money, a, b) {
      if (i === available.length || a + b === 0) return empty;
      // The tuple has a unique integer encoding on the validated input domain.
      const key = ((i * 121 + money) * 13 + a / 10) * 13 + b / 10;
      if (memo.has(key)) return memo.get(key);
      let best = solve(i + 1, money, a, b);
      for (const action of available[i]) {
        const { w, minutes, cost, points } = action;
        if (money < cost || (w === 0 ? a : b) < minutes) continue;
        const next = solve(i + 1, money - cost, w === 0 ? a - minutes : a, w === 1 ? b - minutes : b);
        const plan = {
          score: points + next.score, spend: cost + next.spend, count: 1 + next.count,
          minutes: minutes + next.minutes, action, next,
        };
        if (better(plan, best)) best = plan;
      }
      memo.set(key, best);
      return best;
    }
    const selected = [];
    let node = solve(0, data.budget, data.staff[0].capacity, data.staff[1].capacity);
    while (node.action) {
      selected.push(node.action);
      node = node.next;
    }
    return { plan: schedule(data, selected), states: memo.size };
  }

  // Replay the saved agenda using original offers, without calling either optimizer.
  function audit(data, plan) {
    try { checkInput(data); } catch (error) { return [error.message]; }
    const n = data.clients.length;
    if (!plan || !Array.isArray(plan.rows) || plan.rows.length > n ||
        !Array.isArray(plan.waiting) || plan.waiting.length > n ||
        !Array.isArray(plan.used) || plan.used.length !== 2) return ["Thiếu bảng phân công."];
    const errors = [];
    const seen = new Set();
    const slots = data.staff.map(s => Array(s.capacity / 10).fill(false));
    let score = 0;
    let spend = 0;
    for (const row of plan.rows) {
      const profile = row && data.clients.find(c => c.id === row.id);
      if (!profile || !index(row.offer, profile.offers.length) || !index(row.staff, 2)) {
        errors.push("Không tìm thấy hồ sơ, dịch vụ hoặc nhân viên.");
        continue;
      }
      const offer = profile.offers[row.offer];
      const employee = data.staff[row.staff];
      if (seen.has(profile.id)) errors.push("Hồ sơ bị xếp hai lần.");
      seen.add(profile.id);
      if (!profile.consent) errors.push("Khách chưa đồng ý.");
      if (!employee.skills[offer.skill]) errors.push("Sai kỹ năng.");
      if (offer.points <= 0) errors.push("Điểm không dương.");
      if (!Number.isSafeInteger(row.start) || !Number.isSafeInteger(row.end) ||
          row.start < 0 || row.start % 10 || row.end - row.start !== offer.minutes ||
          row.end > employee.capacity) {
        errors.push("Thời lượng ngoài ca hoặc không khớp đề nghị.");
      } else {
        for (let tick = row.start / 10; tick < row.end / 10; tick++) {
          if (slots[row.staff][tick]) errors.push("Lịch bị chồng.");
          slots[row.staff][tick] = true;
        }
      }
      score += offer.points;
      spend += offer.cost;
    }
    if (spend > data.budget) errors.push("Vượt ngân sách.");
    if (score !== plan.score || spend !== plan.spend) errors.push("Tổng điểm hoặc tiền sai.");
    for (let w = 0; w < 2; w++) {
      if (plan.used[w] !== slots[w].filter(Boolean).length * 10) errors.push("Tổng phút sai.");
    }
    const waiting = new Set(plan.waiting);
    if (waiting.size !== plan.waiting.length || seen.size + waiting.size !== n ||
        data.clients.some(c => seen.has(c.id) === waiting.has(c.id))) {
      errors.push("Hồ sơ chưa xếp bị thiếu hoặc trùng.");
    }
    return errors;
  }

  function analyze(data) {
    checkInput(data);
    const available = choices(data);
    const first = greedy(data, available);
    const exact = optimum(data, available);
    const checks = { greedy: audit(data, first), optimal: audit(data, exact.plan) };
    const gain = exact.plan.score - first.score;
    if (checks.greedy.length || checks.optimal.length || gain < 0) {
      throw new Error("Không thể xác minh kết quả. Hãy đặt lại tình huống.");
    }
    return {
      version: "service-lab/1", disclaimer, units: { points: "điểm ròng", budget: "nghìn đồng", time: "phút" },
      people: [...people], skills: [...skills], input: JSON.parse(JSON.stringify(data)),
      greedy: first, optimal: exact.plan, gain, states: exact.states, checks,
    };
  }
  return { analyze, audit, preset, skills, people, limits, disclaimer, validNumber };
})();

if (typeof module !== "undefined" && module.exports) module.exports = ServiceLab;
