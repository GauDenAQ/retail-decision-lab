"use strict";
// Plain helper tests only. No browser, rendered page, event dispatch or real downloads.
const { test } = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");
const folder = path.join(__dirname, "..", "..", "docs", "desk");
const D = require(path.join(folder, "audit.js"));
const read = name => fs.readFileSync(path.join(folder, name), "utf8");
const source = read("app.js");
const html = read("index.html");
const sample = stem => JSON.parse(read("examples/" + stem + ".json"));
const exercise = sample("3701-combined");
const outcomes = sample("3701-combined-outcomes");

function section(from, to) {
  const start = source.indexOf(from);
  const end = source.indexOf(to, start + from.length);
  assert.ok(start >= 0 && end > start, "Recheck client helpers after source refactor");
  return source.slice(start, end);
}

function helpers(row, method = "candidate") {
  // Run the actual input conversion, filtering and export functions with in-memory
  // value providers and a text capture in place of the download helper.
  const values = {
    case: { value: "custom" }, customSeed: { value: "3701" }, seed: { value: "3702" },
    pct: { value: "74" }, withdraw: { value: "0" }, exclude: { value: "" },
    team: { querySelectorAll: () => [{value: "1"}, {value: "6"}] },
    staff: { value: "all" }, event: { value: "all" }, client: { value: "" },
  };
  let file;
  const env = {
    $: id => values[id],
    save: (type, text, suffix) => { file = { type, text, suffix }; },
    selected: method, documentRow: row, movements: D.compare(row.exercise, method),
  };
  vm.runInNewContext([
    section("const customer =", "const SIZE ="),
    section("function filtered()", "function table()"),
    section("function recipe()", "function confirmChoice("),
    section("function exportData()", "function bind()"),
    "current = documentRow; focus = selected; changes = movements;",
  ].join("\n"), env);
  return {
    values, recipe: () => JSON.parse(JSON.stringify(env.recipe())),
    csv: () => { env.exportRows(); assert.equal(file.suffix, "csv"); return file.text; },
    json: () => { env.exportData(); assert.equal(file.suffix, "json"); return JSON.parse(file.text); },
  };
}

test("Mã 0001–1000 khớp chỉ số 0–999 và không chấp nhận số trùng", () => {
  const helper = helpers({exercise});
  helper.values.exclude.value = "1000, 0001, 0007";
  assert.deepEqual(helper.recipe(), {
    scenario:"custom", seed:3701, pct:74, withdraw:0, absent:[1,6], exclude:[0,6,999],
  });
  for (const invalid of ["0001,1", "0000", "1001", "2,,3", "7,", "-1", "0.5"]) {
    helper.values.exclude.value = invalid;
    assert.throws(helper.recipe);
  }
  helper.values.case.value = "absence";
  assert.deepEqual(helper.recipe(), {scenario:"absence",seed:3702});
});

test("Có đủ chỗ cho 100 mã theo cách trình bày của app", () => {
  const helper = helpers({exercise});
  const ids = Array.from({length:100}, (_,i) => String(i+1).padStart(4, "0"));
  const text = ids.join(", ");
  const input = html.match(/<input\b[^>]*\bid="exclude"[^>]*>/)[0];
  const cap = input.match(/maxlength="(\d+)"/);
  assert.ok(!cap || Number(cap[1]) >= text.length);
  helper.values.exclude.value = text;
  assert.equal(helper.recipe().exclude.length,100);
  helper.values.exclude.value += ", 0101";
  assert.throws(helper.recipe);
});

test("JSON trước chốt không có kết quả, sau chốt phân biệt lựa chọn và lịch đang xem", () => {
  const first = helpers({exercise, version:1,choice:null},"protect").json();
  assert.deepEqual(first, {exercise, version:1, choice:null,viewed:"protect"});
  assert.doesNotMatch(JSON.stringify(first), /"(gross|spend|realized|outcomes|truth|methods)":/);
  const final = helpers({exercise, outcomes,version:2,choice:"value"},"protect").json();
  assert.deepEqual(final,{exercise, outcomes,version:2,choice:"value",viewed:"protect"});
  const hold = helpers({exercise, outcomes,version:2,choice:"hold_cost"},"rebuild").json();
  assert.equal(hold.choice,"hold_cost");
  assert.equal(hold.viewed,"rebuild");
  assert.ok(!Object.hasOwn(hold.outcomes,hold.choice));
});

function cells(csv) {
  assert.match(csv, /^\uFEFF"Hạt"/);
  return csv.trim().split("\r\n").slice(1).map(r => r.slice(1,-1).split('","'));
}

test("CSV có mọi hàng sau lọc, không hạn chế ở 12 hàng đầu", () => {
  const helper = helpers({exercise, version:1, choice:null});
  const all = cells(helper.csv());
  assert.equal(all.length,339);
  assert.ok(all.every(r => r.length === 11 && r[10] === exercise.notice));
  const sum = col => all.reduce((a,r) => a+Number(r[col]),0);
  assert.equal(sum(7),exercise.plans.candidate.friction);
  assert.equal(sum(8),exercise.plans.candidate.reserve);
  assert.equal(sum(9),exercise.plans.candidate.gain);
  helper.values.event.value="withdrawn";
  const excluded=cells(helper.csv());
  assert.equal(excluded.length,16);
  assert.ok(excluded.every(r => r[4]==="Buộc dừng" && r[7]==="0"));
  helper.values.event.value="moved";
  helper.values.staff.value="6";
  const moved=cells(helper.csv());
  assert.equal(moved.length,2);
  assert.ok(moved.every(r => r[5].endsWith("NV07") && r[6].endsWith("NV03") && r[7]==="50"));
  helper.values.client.value="0092";
  assert.deepEqual(cells(helper.csv()).map(r => r[3]),["KH0092"]);
});

test("Đối soát 12 cặp mẫu đúng và 132 cặp ghép nhầm", () => {
  const entries = fs.readdirSync(path.join(folder, "examples")).filter(
    name => name.endsWith(".json") && !name.includes("-outcomes")
  ).map(name => name.slice(0, -5));
  assert.equal(entries.length, 12);
  const results = entries.map(name => sample(name + "-outcomes"));
  for (const [i, stem] of entries.entries()) {
    const x = sample(stem);
    for (const [j, pay] of results.entries()) {
      if (i === j) assert.equal(D.check(x, pay), true);
      else assert.throws(() => D.check(x, pay));
    }
  }
});
