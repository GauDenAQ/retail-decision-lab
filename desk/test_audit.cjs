"use strict";

const test = require("node:test");
const assert = require("node:assert/strict");
const { createHash } = require("node:crypto");
const { readFileSync } = require("node:fs");
const { join } = require("node:path");
const { runInNewContext } = require("node:vm");
const audit = require("../docs/desk/audit.js");
const root = join(__dirname, "..", "docs", "desk");
const methods = ["protect", "value", "incremental", "density", "rebuild", "candidate"];
const sha = text => createHash("sha256").update(text).digest("hex");

function fixture(seed = 3701, scenario = "combined") {
  const stem = join(root, "examples", seed + "-" + scenario);
  const load = suffix => JSON.parse(readFileSync(stem + suffix + ".json", "utf8"));
  return [load(""), load("-outcomes")];
}

function freeze(obj) {
  if (obj && typeof obj === "object") {
    for (const item of Object.values(obj)) freeze(item);
    Object.freeze(obj);
  }
  return obj;
}

for (const seed of [3701, 3702, 3703]) {
  for (const scenario of ["absence", "contraction", "withdrawals", "combined"]) {
    test("Lịch và quyết toán " + seed + " " + scenario, () => {
      const [ex, paid] = freeze(fixture(seed, scenario));
      assert.equal(audit.check(ex), true);
      assert.equal(audit.check(ex, paid), true);
      for (const method of methods) {
        const changes = audit.compare(ex, method);
        const plan = ex.plans[method];
        assert.deepEqual(changes.filter(x => x.before).map(x => x.before), ex.original.rows);
        assert.deepEqual(changes.filter(x => x.after).map(x => x.after), plan.rows);
        assert.equal(changes.reduce((s, x) => s + x.fee, 0), plan.friction);
        for (const [kind, n] of Object.entries(plan.changes)) {
          assert.equal(changes.filter(x => x.event === kind).length, n);
        }
      }
    });
  }
}

test("Giao diện global trong ngữ cảnh JS không có require hay Web Crypto", () => {
  const context = { window: {} };
  runInNewContext(readFileSync(join(root, "audit.js"), "utf8"), context);
  const D = context.window.DeskAudit;
  assert.deepEqual(Object.keys(D).sort(), ["check", "compare"]);
  const [ex, paid] = fixture();
  assert.equal(D.check(ex, paid), true);
  assert.equal(D.compare(ex, "candidate").length, 339);
});

test("Đủ sáu loại biến động, sao chép dòng và bỏ phí khi mất quyền liên hệ", () => {
  const [ex] = freeze(fixture());
  const changes = audit.compare(ex, "candidate");
  const expected = { added: 4, changed: 6, dropped: 1, kept: 310, moved: 2, withdrawn: 16 };
  const fees = { added: 0, changed: 200, dropped: 600, kept: 0, moved: 50, withdrawn: 0 };
  let previous = -1;
  for (const m of changes) {
    assert.deepEqual(Object.keys(m).sort(), ["after", "before", "client", "event", "fee"]);
    assert.ok(m.client > previous);
    previous = m.client;
    assert.equal(m.before === null, m.event === "added");
    assert.equal(m.after === null, ["withdrawn", "dropped"].includes(m.event));
    assert.equal(m.event === "withdrawn", ex.change.blocked.includes(m.client));
    assert.equal(m.fee, fees[m.event]);
    if (m.before) {
      assert.equal(m.before[0], m.client);
      m.before[0] = -999;
    }
    if (m.after) {
      assert.equal(m.after[0], m.client);
      m.after[0] = -999;
    }
    expected[m.event]--;
  }
  assert.ok(Object.values(expected).every(n => n === 0));
  assert.equal(audit.check(ex), true);
  assert.throws(() => audit.compare(ex, "original"), /Phương án/);
});

function emptyCase(seed, withdraw, exclude = []) {
  // Independently calculate the deterministic prefix using Node's built-in digest.
  const [ex] = fixture();
  const sequence = Array.from({ length: 1000 }, (_, i) => [sha("redispatch/withdraw/" + seed + "/" + i), i]);
  sequence.sort();
  const mask = new Set(sequence.slice(0, withdraw * 10).map(row => row[1]).concat(exclude));
  const absent = Array.from({ length: 8 }, (_, i) => i);
  ex.recipe = { seed, scenario: "custom", pct: 0, withdraw, absent, exclude };
  ex.change = { pct: 0, absent, blocked: [...mask].sort((a, b) => a - b) };
  ex.staff.forEach(s => { s.minutes = 0; });
  ex.budget = 0;
  ex.reference = ex.recommendation = "protect";
  const withdrawn = ex.original.rows.filter(row => mask.has(row[0])).length;
  const dropped = ex.original.contacts - withdrawn;
  const friction = 600 * dropped;
  ex.ceiling = -friction;
  const paid = {};
  for (const name of methods) {
    ex.plans[name] = {
      checksum: sha("[]"), rows: [], contacts: 0, gain: 0, score: -friction, reserve: 0, friction,
      changes: { withdrawn, dropped, added: 0, kept: 0, moved: 0, changed: 0 },
      usage: [0, 0, 0], loads: Array(8).fill(0),
    };
    paid[name] = { gross: 0, spend: 0, realized: -friction };
  }
  return [ex, paid];
}

for (const [seed, rate] of [[0, 0], [1, 100], [3701, 21], [2147483647, 63]]) {
  test("Quỹ bằng 0, mọi nhân viên vắng, hạt " + seed, () => {
    const [ex, paid] = emptyCase(seed, rate, [1, 6, 155, 999]);
    assert.equal(audit.check(ex, paid), true);
    assert.ok(audit.compare(ex, "candidate").every(m => !m.after));
    ex.reference = "density";
    assert.throws(() => audit.check(ex), /phá hòa/);
    ex.reference = "protect";
    ex.recommendation = "candidate";
    assert.throws(() => audit.check(ex), /khuyến nghị/);
  });
}

test("Tùy chỉnh có giao nhau với tập rút đồng ý", () => {
  const [ex, paid] = fixture();
  ex.recipe = { ...ex.recipe, scenario: "custom", pct: 80, withdraw: 6, absent: [6], exclude: [15, 31] };
  assert.equal(audit.check(ex, paid), true);
  ex.recipe.exclude.push(32);
  assert.throws(() => audit.check(ex), /chặn/);
});

const corruptions = [
  ["thiếu cảnh báo", ex => delete ex.notice],
  ["sai cảnh báo", ex => ex.notice = ""],
  ["sai phiên bản", ex => ex.schema += "x"],
  ["lộ nhãn", ex => ex.outcomes = {}],
  ["lộ điểm sau chốt", ex => ex.plans.protect.realized = 5],
  ["dấu lỗi", ex => ex.input_hash = "G".repeat(64)],
  ["mã không hợp lệ", ex => ex.strategy = "mip ok"],
  ["thiếu phương án", ex => delete ex.plans.value],
  ["thừa phương án", ex => ex.plans.spare = ex.original],
  ["hạt không khớp", ex => ex.recipe.seed++],
  ["tỷ lệ khác kịch bản", ex => { ex.change.pct = 90; ex.budget = 1485000; }],
  ["quỹ ban đầu", ex => ex.original_budget++],
  ["quỹ sau sửa", ex => ex.budget--],
  ["sai tỷ lệ loại", ex => ex.change.blocked.pop()],
  ["thay người bị chặn", ex => ex.change.blocked[0] = 14],
  ["đảo thứ tự chặn", ex => ex.change.blocked.reverse()],
  ["thay nhân sự vắng", ex => {
    ex.staff[6].minutes = 60;
    ex.staff[5].minutes = 0;
    ex.change.absent = [5];
  }],
  ["bỏ vắng", ex => ex.staff[6].minutes = 60],
  ["thêm kỹ năng", ex => ex.staff[1].skills.push(2)],
  ["sai vùng nhân viên", ex => ex.staff[1].region++],
  ["phí hủy", ex => ex.penalties[0]++],
  ["thay hạn mức", ex => ex.capacity[1]++],
  ["khách lặp lại", ex => ex.original.rows[1][0] = ex.original.rows[0][0]],
  ["khách ngoài tập", ex => ex.plans.value.rows.at(-1)[0] = 1000],
  ["đảo thứ tự", ex => ex.plans.rebuild.rows.reverse()],
  ["chèn trường vào dòng", ex => ex.original.rows[0].push(0)],
  ["dùng bool thay số", ex => ex.original.rows[0][0] = false],
  ["kênh không tồn tại", ex => ex.original.rows[0][3] = 3],
  ["thiếu người gọi", ex => ex.original.rows.find(r => r[3] === 0)[4] = null],
  ["thêm người cho ứng dụng", ex => ex.original.rows[0][4] = 0],
  ["người gọi sai vùng", ex => ex.original.rows.find(r => r[0] === 6)[4] = 0],
  ["người gọi thiếu kỹ năng", ex => ex.original.rows.find(r => r[0] === 83)[4] = 7],
  ["gán người đã vắng", ex => ex.plans.candidate.rows.find(r => r[0] === 91)[4] = 6],
  ["quá phút lịch cũ", ex => ex.original.rows.find(r => r[0] === 6)[4] = 5],
  ["giảm số phút gọi", ex => ex.original.rows.find(r => r[0] === 6)[5]--],
  ["vượt lượt ứng dụng", ex => {
    const row = ex.original.rows.find(r => r[0] === 6);
    row[3] = 2;
    row[4] = null;
    row[5] = 0;
  }],
  ["rà soát qua tin nhắn", ex => {
    const row = ex.original.rows.find(r => r[0] === 83);
    row[3] = 1;
    row[4] = null;
    row[5] = 0;
  }],
  ["vượt quỹ gốc", ex => ex.original.rows[0][7] = 1e9],
  ["đổi số lượt thống kê", ex => ex.plans.candidate.contacts++],
  ["đổi phút thống kê", ex => ex.original.loads[0]++],
  ["đổi tổng kênh", ex => ex.plans.protect.usage[2]--],
  ["sai phí", ex => ex.plans.rebuild.friction++],
  ["sai tiền giữ chỗ", ex => ex.plans.value.reserve--],
  ["sai lượt chuyển người", ex => ex.plans.incremental.changes.moved++],
  ["đổi lợi ích", ex => ex.original.gain++],
  ["sai điểm", ex => ex.plans.density.score--],
  ["ngoài miền số nguyên", ex => ex.ceiling = 2 ** 53],
  ["điểm vượt cận", ex => ex.ceiling = ex.plans.candidate.score - 1],
  ["cận lẻ", ex => ex.ceiling += 0.1],
  ["đổi đối chứng", ex => ex.reference = "candidate"],
  ["chọn theo hậu nghiệm", ex => ex.recommendation = "rebuild"],
  ["dấu trùng cho lịch khác nhau", ex => ex.plans.density.checksum = ex.plans.value.checksum],
  ["cùng đề xuất khác giá", ex => {
    const p = ex.plans.candidate;
    p.rows.find(r => r[0] === 91)[6]--;
    p.gain--;
    p.score--;
  }],
];
for (const [description, mutate] of corruptions) {
  test("Từ chối " + description, () => {
    const [ex] = fixture();
    mutate(ex);
    assert.throws(() => audit.check(ex), { name: "Error" });
  });
}

test("Không chuyển khách bị chặn sang liên hệ tự động", () => {
  const [ex] = fixture();
  const rows = ex.plans.candidate.rows;
  const row = rows.find(r => r[0] > 15);
  row[0] = 15;
  assert.throws(() => audit.compare(ex, "candidate"), /bị chặn/);
});

test("Soi quyết toán sau khi đã chọn", () => {
  const [ex, paid] = fixture();
  assert.ok(paid.rebuild.realized > paid.candidate.realized);
  assert.equal(ex.recommendation, "candidate");
  for (const name of methods) {
    for (const k of ["gross", "spend", "realized"]) {
      const invalid = structuredClone(paid);
      invalid[name][k]++;
      assert.throws(() => audit.check(ex, invalid));
    }
  }
  for (const invalid of [false, {}, [], { ...paid, extra: {} }]) {
    assert.throws(() => audit.check(ex, invalid));
  }
  for (const [gross, spend] of [[0, 0], [1e15, 1], [NaN, 0], [paid.value.gross, ex.plans.value.reserve + 1]]) {
    const realized = gross - spend - ex.plans.value.friction;
    assert.throws(() => audit.check(ex, { ...paid, value: { gross, spend, realized } }));
  }
});

test("Cùng các đề xuất không được thay tổng giao dịch đã chấm", () => {
  const [ex, paid] = fixture();
  ex.plans.candidate = structuredClone(ex.plans.value);
  ex.recommendation = ex.reference;
  paid.candidate = structuredClone(paid.value);
  assert.equal(audit.check(ex, paid), true);
  paid.candidate.spend++;
  paid.candidate.realized--;
  assert.throws(() => audit.check(ex, paid), /mâu thuẫn/);
});
