/* Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận */
(function (root, factory) {
  "use strict";
  if (typeof module === "object" && module.exports) module.exports = factory();
  else root.DeskAudit = factory();
})(typeof window === "object" ? window : globalThis, function () {
  "use strict";
  const names = ["protect", "value", "incremental", "density", "rebuild", "candidate"];
  const events = ["dropped", "changed", "moved", "kept", "added", "withdrawn"];
  const channelFees = [3000, 700, 180];
  const scenarios = new Map([
    ["absence", [100, 1, 0]], ["withdrawals", [100, 0, 10]],
    ["contraction", [75, 0, 0]], ["combined", [80, 1, 6]],
  ]);
  const notice = "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận";

  function requireThat(condition, reason) {
    if (!condition) throw new Error(reason);
  }

  function fields(obj, keys, why) {
    requireThat(obj && typeof obj === "object" && !Array.isArray(obj) &&
      Object.keys(obj).length === keys.length &&
      keys.every(k => Object.prototype.hasOwnProperty.call(obj, k)), why);
  }

  function integer(x, low, high, why) {
    requireThat(Number.isSafeInteger(x) && x >= low && x <= high, why);
  }

  function vector(xs, expected, why) {
    requireThat(Array.isArray(xs) && xs.length === expected.length &&
      expected.every((x, i) => xs[i] === x), why);
  }

  function ordered(xs, limit, maxLength, why) {
    requireThat(Array.isArray(xs) && xs.length <= maxLength, why);
    let last = -1;
    for (const x of xs) {
      integer(x, last + 1, limit - 1, why);
      last = x;
    }
  }

  function hash(x) {
    requireThat(typeof x === "string" && /^[0-9a-f]{64}$/.test(x), "Dấu kiểm không hợp lệ");
  }

  // Synchronous SHA-256 for a single short ASCII priority string. No file, network or WebCrypto.
  const initial = [0x6a09e667, 0xbb67ae85, 0x3c6ef372, 0xa54ff53a,
    0x510e527f, 0x9b05688c, 0x1f83d9ab, 0x5be0cd19];
  const rounds = [
    0x428a2f98, 0x71374491, 0xb5c0fbcf, 0xe9b5dba5, 0x3956c25b, 0x59f111f1, 0x923f82a4, 0xab1c5ed5,
    0xd807aa98, 0x12835b01, 0x243185be, 0x550c7dc3, 0x72be5d74, 0x80deb1fe, 0x9bdc06a7, 0xc19bf174,
    0xe49b69c1, 0xefbe4786, 0x0fc19dc6, 0x240ca1cc, 0x2de92c6f, 0x4a7484aa, 0x5cb0a9dc, 0x76f988da,
    0x983e5152, 0xa831c66d, 0xb00327c8, 0xbf597fc7, 0xc6e00bf3, 0xd5a79147, 0x06ca6351, 0x14292967,
    0x27b70a85, 0x2e1b2138, 0x4d2c6dfc, 0x53380d13, 0x650a7354, 0x766a0abb, 0x81c2c92e, 0x92722c85,
    0xa2bfe8a1, 0xa81a664b, 0xc24b8b70, 0xc76c51a3, 0xd192e819, 0xd6990624, 0xf40e3585, 0x106aa070,
    0x19a4c116, 0x1e376c08, 0x2748774c, 0x34b0bcb5, 0x391c0cb3, 0x4ed8aa4a, 0x5b9cca4f, 0x682e6ff3,
    0x748f82ee, 0x78a5636f, 0x84c87814, 0x8cc70208, 0x90befffa, 0xa4506ceb, 0xbef9a3f7, 0xc67178f2,
  ];
  const rotate = (x, r) => (x >>> r) | (x << (32 - r));

  function priority(text) {
    requireThat(text.length <= 55, "Mã xếp thứ tự quá dài");
    const w = new Uint32Array(64);
    for (let i = 0; i <= text.length; i++) {
      const code = i === text.length ? 128 : text.charCodeAt(i);
      w[i >> 2] |= code << (24 - 8 * (i % 4));
    }
    w[15] = 8 * text.length;
    for (let i = 16; i < 64; i++) {
      const x = w[i - 15], y = w[i - 2];
      w[i] = w[i - 16] + (rotate(x, 7) ^ rotate(x, 18) ^ (x >>> 3))
        + w[i - 7] + (rotate(y, 17) ^ rotate(y, 19) ^ (y >>> 10));
    }
    let [a, b, c, d, e, f, g, h] = initial;
    for (let i = 0; i < 64; i++) {
      const u = h + (rotate(e, 6) ^ rotate(e, 11) ^ rotate(e, 25))
        + ((e & f) ^ (~e & g)) + rounds[i] + w[i];
      const v = (rotate(a, 2) ^ rotate(a, 13) ^ rotate(a, 22))
        + ((a & b) ^ (a & c) ^ (b & c));
      h = g; g = f; f = e; e = (d + u) >>> 0;
      d = c; c = b; b = a; a = (u + v) >>> 0;
    }
    return [a, b, c, d, e, f, g, h].map((x, i) =>
      ((x + initial[i]) >>> 0).toString(16).padStart(8, "0")).join("");
  }

  const remembered = new Map();
  function prefix(seed, stream, size, count) {
    if (!count) return [];
    if (remembered.get(stream)?.seed !== seed) {
      const rows = Array.from({ length: size }, (_, i) =>
        [priority("redispatch/" + stream + "/" + seed + "/" + i), i]);
      rows.sort(([a, i], [b, j]) => a === b ? i - j : a < b ? -1 : 1);
      remembered.set(stream, { seed, order: rows.map(([, i]) => i) });
    }
    return remembered.get(stream).order.slice(0, count);
  }

  function validateFrame(ex) {
    fields(ex, ["schema", "code", "notice", "recipe", "input_hash", "change", "n",
      "capacity", "original_budget", "budget", "staff", "penalties", "original",
      "reference", "recommendation", "ceiling", "strategy", "plans"], "Sai cấu trúc bài tập");
    requireThat(ex.schema === "rdl.rehearsal.1" && ex.notice === notice, "Sai phiên bản hoặc cảnh báo");
    hash(ex.code);
    hash(ex.input_hash);
    requireThat(ex.n === 1000 && ex.original_budget === 1650000, "Sai quy mô hoặc quỹ ban đầu");
    vector(ex.capacity, [100, 150, 170], "Sai hạn mức kênh");
    vector(ex.penalties, [600, 200, 50], "Sai phí điều chỉnh");
    integer(ex.ceiling, -Number.MAX_SAFE_INTEGER, Number.MAX_SAFE_INTEGER, "Cận không nguyên");
    requireThat(typeof ex.strategy === "string" && /^[a-z0-9_]{1,48}$/.test(ex.strategy),
      "Sai mã chiến lược");
    fields(ex.plans, names, "Sai danh sách phương án");

    const r = ex.recipe;
    const custom = r?.scenario === "custom";
    const keys = custom ? ["pct", "absent", "exclude", "withdraw"] : [];
    fields(r, ["seed", "scenario", ...keys], "Sai tham số kịch bản");
    integer(r.seed, 0, 2147483647, "Sai hạt dữ liệu");
    let pct, absent, withdraw, excluded = [];
    if (custom) {
      integer(r.pct, 0, 100, "Sai tỷ lệ ngân sách");
      integer(r.withdraw, 0, 100, "Sai tỷ lệ rút đồng ý");
      ordered(r.exclude, 1000, 100, "Sai danh sách loại thêm");
      ordered(r.absent, 8, 8, "Sai danh sách vắng");
      pct = r.pct;
      absent = r.absent;
      withdraw = r.withdraw;
      excluded = r.exclude;
    } else {
      requireThat(scenarios.has(r.scenario), "Kịch bản không hợp lệ");
      const settings = scenarios.get(r.scenario);
      pct = settings[0];
      absent = prefix(r.seed, "staff", 8, settings[1]);
      withdraw = settings[2];
    }
    fields(ex.change, ["pct", "absent", "blocked"], "Sai mô tả biến động");
    requireThat(ex.change.pct === pct && Math.floor(ex.original_budget * pct / 100) === ex.budget,
      "Sai ngân sách điều chỉnh");
    const blocked = new Set([...prefix(r.seed, "withdraw", 1000, 10 * withdraw), ...excluded]);
    vector(ex.change.blocked, Array.from(blocked).sort((a, b) => a - b), "Sai danh sách chặn");
    vector(ex.change.absent, absent, "Sai danh sách vắng");
    requireThat(Array.isArray(ex.staff) && ex.staff.length === 8, "Sai số nhân viên");
    for (let j = 0; j < 8; j++) {
      const s = ex.staff[j];
      fields(s, ["minutes", "region", "skills"], "Sai thông tin nhân viên");
      requireThat(s.region === j % 4 && s.minutes === (absent.includes(j) ? 0 : 60),
        "Sai vùng hoặc phút của nhân viên");
      vector(s.skills, j % 3 === 1 ? [0, 1] : [0, 1, 2], "Sai kỹ năng nhân viên");
    }
    return blocked;
  }

  // Same client + product + channel identifies an offer. Worker assignments can move.
  function differences(before, after, blocked, penalties) {
    const old = new Map(before.map(row => [row[0], row]));
    const next = new Map(after.map(row => [row[0], row]));
    const clients = Array.from(new Set([...old.keys(), ...next.keys()])).sort((a, b) => a - b);
    return clients.map(client => {
      const a = old.get(client), b = next.get(client);
      let event;
      if (blocked.has(client)) event = "withdrawn";
      else if (!a) event = "added";
      else if (!b) event = "dropped";
      else if (a[1] !== b[1] || a[3] !== b[3]) event = "changed";
      else if (a[4] !== b[4]) event = "moved";
      else event = "kept";
      const fee = penalties[events.indexOf(event)] ?? 0;
      return { client, before: a ? a.slice() : null, after: b ? b.slice() : null, event, fee };
    });
  }

  const offerKey = row => (row[0] * 3 + row[1]) * 3 + row[3];

  function checkPlan(ex, plan, context, original) {
    fields(plan, ["rows", "checksum", "changes", "friction", "gain", "score",
      "reserve", "contacts", "usage", "loads"], "Sai cấu trúc lịch");
    const rows = plan.rows;
    hash(plan.checksum);
    requireThat(Array.isArray(rows) && rows.length <= ex.n && rows.length === plan.contacts,
      "Sai số lượt liên hệ");
    const usage = [0, 0, 0], loads = Array(8).fill(0);
    let last = -1, gain = 0, reserve = 0;
    for (const row of rows) {
      requireThat(Array.isArray(row) && row.length === 8, "Sai cấu trúc dòng");
      const [client, product, region, channel, worker, minutes, value, amount] = row;
      integer(client, last + 1, ex.n - 1, "Mã khách sai, trùng hoặc không tăng");
      last = client;
      requireThat(original || !context.blocked.has(client), "Liên hệ khách bị chặn");
      integer(product, 0, 2, "Sai sản phẩm");
      integer(region, 0, 3, "Sai vùng khách");
      integer(channel, 0, 2, "Sai kênh liên hệ");
      requireThat(product !== 2 || channel === 0, "Rà soát phải dùng cuộc gọi");
      requireThat(minutes === (channel === 0 ? 12 + 4 * product : 0), "Sai số phút");
      if (channel === 0) {
        integer(worker, 0, 7, "Sai mã người gọi");
        const staff = ex.staff[worker];
        requireThat(staff.region === region && staff.skills.includes(product), "Sai vùng hoặc kỹ năng");
        loads[worker] += minutes;
        requireThat(loads[worker] <= (original ? 60 : staff.minutes), "Vượt số phút khả dụng");
      } else {
        requireThat(worker === null, "Kênh tự động không cần người gọi");
      }
      integer(value, -channelFees[channel], 1e9, "Sai giá trị dự báo");
      integer(amount, channelFees[channel], 1e9, "Sai tiền giữ chỗ");
      requireThat(product !== 2 || amount === 15000, "Sai chi phí rà soát");
      const prior = context.byOffer.get(offerKey(row));
      requireThat(!prior || (prior[6] === value && prior[7] === amount), "Cùng đề xuất khác giá");
      const oldRegion = context.regions.get(client);
      requireThat(oldRegion === undefined || oldRegion === region, "Khách có nhiều vùng");
      context.byOffer.set(offerKey(row), row);
      context.regions.set(client, region);
      gain += value;
      reserve += amount;
      usage[channel]++;
      requireThat(usage[channel] <= ex.capacity[channel], "Vượt hạn mức kênh");
    }

    vector(plan.usage, usage, "Sai tổng lượt theo kênh");
    vector(plan.loads, loads, "Sai tổng phút theo người");
    requireThat(reserve <= (original ? ex.original_budget : ex.budget) && plan.reserve === reserve,
      "Sai hạn mức giữ chỗ");
    const movements = differences(original ? [] : ex.original.rows, rows,
      original ? new Set() : context.blocked, ex.penalties);
    const counts = Object.fromEntries(events.map(k => [k, 0]));
    let friction = 0;
    for (const change of movements) {
      counts[change.event]++;
      friction += change.fee;
    }
    fields(plan.changes, events, "Sai nhóm biến động");
    requireThat(events.every(k => counts[k] === plan.changes[k]), "Sai số lượt thay đổi");
    requireThat(gain === plan.gain && friction === plan.friction && plan.score === gain - friction,
      "Sai lợi ích, phí hoặc điểm dự báo");
    requireThat(original || plan.score <= ex.ceiling, "Điểm vượt cận");
    const assignment = JSON.stringify(rows);
    requireThat((!context.hashes.has(plan.checksum) || context.hashes.get(plan.checksum) === assignment) &&
      (!context.rows.has(assignment) || context.rows.get(assignment) === plan.checksum) &&
      (rows.length || plan.checksum === priority("[]")), "Mâu thuẫn dấu lịch");
    context.hashes.set(plan.checksum, assignment);
    context.rows.set(assignment, plan.checksum);
    return movements;
  }

  // Conservative line bounds only. The display omits customer-level draws and raw amounts.
  function ranges(rows) {
    let minSpend = 0, maxSpend = 0, minGross = 0, maxGross = 0;
    for (const row of rows) {
      const fee = channelFees[row[3]], review = row[1] === 2;
      const value = row[6] + fee, reserved = row[7] - fee;
      const factor = review ? 5 : 3; // expected payout weights in fifths
      minSpend += review ? row[7] : fee;
      maxSpend += row[7];
      const low = 5 * (value - 1) + factor * Math.max(0, reserved - 1);
      const high = 5 * (value + 1) + factor * reserved;
      minGross += Math.max(0, Math.floor(3 * low / 50));
      maxGross += Math.ceil(2 * high / 5);
    }
    return { minSpend, maxSpend, minGross, maxGross };
  }

  function settlement(plans, results) {
    fields(results, names, "Thiếu hoặc thừa phương án quyết toán");
    const previous = [];
    for (const name of names) {
      const plan = plans[name], account = results[name];
      fields(account, ["gross", "spend", "realized"], "Sai cấu trúc quyết toán");
      const { gross, spend, realized } = account;
      const possible = ranges(plan.rows);
      integer(gross, possible.minGross, possible.maxGross, "Lợi ích gộp ngoài phạm vi");
      integer(spend, possible.minSpend, possible.maxSpend, "Thực chi ngoài phạm vi");
      requireThat(realized === gross - spend - plan.friction, "Sai điểm quyết toán");
      // Drop the intersection: identical offers use identical labels regardless of worker.
      const selected = new Map(plan.rows.map(row => [offerKey(row), row]));
      for (const other of previous) {
        const here = ranges(plan.rows.filter(row => !other.selected.has(offerKey(row))));
        const there = ranges(other.rows.filter(row => !selected.has(offerKey(row))));
        integer(gross - other.gross, here.minGross - there.maxGross,
          here.maxGross - there.minGross, "Lợi ích giữa các lịch mâu thuẫn");
        integer(spend - other.spend, here.minSpend - there.maxSpend,
          here.maxSpend - there.minSpend, "Thực chi giữa các lịch mâu thuẫn");
      }
      previous.push({ selected, gross, spend, rows: plan.rows });
    }
  }

  function examine(exercise) {
    const blocked = validateFrame(exercise);
    const context = { blocked, byOffer: new Map(), regions: new Map(),
      hashes: new Map(), rows: new Map() };
    checkPlan(exercise, exercise.original, context, true);
    const plans = exercise.plans, comparisons = new Map();
    let best = names[0];
    for (const name of names) {
      comparisons.set(name, checkPlan(exercise, plans[name], context, false));
      if (name !== "candidate" && plans[name].score > plans[best].score) best = name;
    }
    const chosen = plans.candidate.score > plans[best].score ? "candidate" : best;
    requireThat(exercise.reference === best, "Sai đối chứng hoặc thứ tự phá hòa");
    requireThat(exercise.recommendation === chosen, "Sai khuyến nghị trước quyết toán");
    return comparisons;
  }

  function check(exercise, outcomes = null) {
    examine(exercise);
    if (outcomes !== null) settlement(exercise.plans, outcomes);
    return true;
  }

  function compare(exercise, method) {
    requireThat(names.includes(method), "Phương án không hợp lệ");
    return examine(exercise).get(method);
  }

  return Object.freeze({ check, compare });
});
