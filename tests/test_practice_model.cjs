"use strict";

// node --test tests/test_practice_model.cjs
// Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận
const assert = require("node:assert/strict");
const {readFileSync} = require("node:fs");
const {join} = require("node:path");
const {test} = require("node:test");
const vm = require("node:vm");

// Load as two classic scripts in page order. No module, document or browser globals.
const sandbox = vm.createContext({});
for (const file of ["exercises.js", "model.js"]) {
  vm.runInContext(readFileSync(join(__dirname, "..", "docs", "practice", file), "utf8"),
                  sandbox, {filename: file, timeout: 2000});
}
const {Practice: api, WORKBOOK: book} = vm.runInContext("({Practice, WORKBOOK})", sandbox);
const notice = "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận";
const note = "Chọn lịch A.\nGiữ phương án B để so chi phí.";
const cut = {P08: 4, P09: 0, P10: 2, P13: 4};

// Explicit answer key in calculation order, independent of the generated JS fixture.
const answers = {
  P05: ["0,5", "0,15", "0,25", "0,5", "0,1"],
  P06: ["15000", "10000", "45000", "15000", "10000"],
  P07: ["176,5", "100", "60", "110", "10"],
  P08: ["2", "5", "4", "3", "8", "1"],
  P09: ["353", "6", "361", "1", "2"],
  P10: ["2", "4", "1/1875", "0,01", "-2", "4", "6"],
  P11: ["10", "4", "14", "8"],
  P12: ["5", "119/7200", "119", "120", "59/60"],
  P13: ["1", "3", "13", "0", "1", "3", "27", "35"],
  P14: ["2", "1", "3", "80"],
  P15: ["1", "-3", "-2,2"],
  P16: ["42", "45", "3", "48", "3"]
};

function asFraction(value) {
  // Only parse literal solutions above. Scale to large unreduced fractions so a Number
  // comparison or a string comparison would be insufficient for the nearby wrong answer.
  const [a, b = "1"] = value.split("/");
  const [whole, decimals = ""] = a.split(",");
  const k = 1000000000000000001n;
  const n = BigInt(whole + decimals) * k;
  const d = BigInt(b) * 10n ** BigInt(decimals.length) * k;
  return [n, d];
}

function equivalent(value) {
  const [n, d] = asFraction(value);
  return `  ${n < 0n ? "−" : "+"}${n < 0n ? -n : n} / ${d}\t`;
}

function offByOne(value) {
  const [n, d] = asFraction(value);
  return `${n + 1n}/${d}`;
}

test("Tải đúng bộ đề, đáp án và các mốc khóa trước mở dữ kiện", () => {
  assert.equal(book.notice, notice);
  assert.deepEqual(Object.keys(book.problems), Object.keys(answers));
  assert.equal(Object.values(answers).flat().length, 62);
  for (const [code, key] of Object.entries(answers)) {
    const problem = book.problems[code];
    assert.deepEqual(Array.from(problem.fields, f => f.answer), key, code);
    assert.equal(problem.lock, cut[code] ?? key.length, code);
    assert.equal(Boolean(problem.reveal), code in cut, code);
  }
});

test("Số hợp lệ gồm số nguyên, thập phân đủ chữ số hai bên hoặc phân số mẫu nguyên dương", () => {
  const good = [
    ["0", "−0,000"], ["0005", "+5"], ["  −02,20 ", "-11 / 5"], ["-2.2", "-2,2000"],
    ["\t−003 / 0006\n", "-0.5"], ["  +002 / 003750 ", "1/1875"],
    ["+0.125", "1/8"], ["\u00a0000,010\u00a0", "1/100"],
    ["1,000", "1"], ["1.000", "1"], ["119 / 7200", "238/14400"],
    ["9".repeat(64), "9".repeat(64)], ["0." + "0".repeat(61) + "1", "0," + "0".repeat(61) + "1"]
  ];
  for (const [left, right] of good) {
    assert.ok(api.rational(left), left);
    assert.equal(api.same(left, right), true, left);
    assert.equal(api.same(right, left), true, right);
  }
  for (const [left, right] of [
    ["9007199254740992", "9007199254740993"], ["1,000", "1000"],
    ["-2,2", "2,2"], ["1/1875", "0,00053333"], ["119/7200", "0,01653"],
    ["59/60", "0.9833333333333333"], ["0." + "0".repeat(61) + "1", "0"]
  ]) assert.equal(api.same(left, right), false, left);
});

test("Từ chối ô trống, số thiếu, dấu trộn, số mũ, đơn vị, mẫu sai, dữ liệu quá 64 ký tự", () => {
  const invalid = [
    null, undefined, true, false, 0, 1, 5n, NaN, Infinity, [], {}, ["1"],
    "", " ", "\t\n", "+", "−", "− 1", "- 3", "++2", "+-3", "3-", ".25", ",2", "4.", "4,",
    "1 000", "1\u00a0000", "1.000,50", "1,000.50", "0,0,5", "2, 5", "0x10", "3e2", "1E-4",
    "12%", "2 nghìn", "1+1", "NaN", "Infinity", "½", "1:2", "1/0", "2/000", "0/0",
    "1/-3", "1/+3", "2/−3", "2/", "/2", "1//2", "1/2/3", "1,5/3", "4/2.0", "−",
    "9".repeat(65), "1".padEnd(65), "1/" + "2".repeat(63)
  ];
  for (const value of invalid) {
    assert.equal(api.rational(value), null, String(value));
    assert.equal(api.same(value, value), false, String(value));
    assert.equal(api.same("0", value), false, String(value));
  }
});

function notMarked(code, p, a) {
  assert.equal(api.score(p, a), null);
  assert.throws(() => api.printable(code, p, a, notice), /chưa chốt/);
}

function blocked(p, a, field) {
  const phase = a.phase;
  const result = api.advance(p, a);
  assert.equal(result.invalid, field);
  assert.ok(result.message.trim());
  assert.equal(a.phase, phase);
  assert.equal(api.score(p, a), null);
  return result.message;
}

function step(p, a, phase) {
  assert.equal(api.advance(p, a).phase, phase);
  assert.equal(a.phase, phase);
}

function finish(code, values) {
  const p = book.problems[code];
  const a = api.fresh(p);
  a.note = note;
  const end = cut[code] ?? values.length;
  for (let i = 0; i < end; i++) a.responses[i] = values[i];
  if (code in cut) step(p, a, "unlocked");
  for (let i = end; i < values.length; i++) a.responses[i] = values[i];
  step(p, a, "finished");
  return a;
}

function locked(a, n) {
  assert.equal(Reflect.set(a, "note", "Đổi quyết định"), false);
  assert.equal(Reflect.set(a, "responses", []), false);
  assert.equal(Reflect.deleteProperty(a, "note"), false);
  assert.equal(Reflect.deleteProperty(a, "responses"), false);
  for (let i = 0; i < n; i++) {
    assert.equal(Reflect.set(a.responses, i, "123456"), false);
    assert.equal(Reflect.deleteProperty(a.responses, i), false);
  }
}

for (const [code, key] of Object.entries(answers)) {
  const p = book.problems[code];
  test(code + " · chặn ô trống, mở đúng lúc, không trả điểm hay xuất sớm", () => {
    const a = api.fresh(p);
    const untouched = api.fresh(p);
    assert.notEqual(a.responses, untouched.responses);
    assert.equal(a.phase, "choose");
    assert.equal(a.note, "");
    assert.equal(a.learning, "");
    assert.deepEqual(Array.from(a.responses), key.map(() => ""));
    notMarked(code, p, a);
    blocked(p, a, "note");
    a.note = "  \t\u00a0\n";
    blocked(p, a, "note");
    a.note = note;

    function fill(start, end) {
      for (let i = start; i < end; i++) {
        assert.ok(blocked(p, a, "q" + i).includes(p.fields[i].label));
        a.responses[i] = "1 / 0";
        blocked(p, a, "q" + i);
        a.responses[i] = key[i];
      }
    }
    const end = cut[code] ?? key.length;
    fill(0, end);
    if (code in cut) {
      step(p, a, "unlocked");  // P09 opens on a nonempty decision alone.
      locked(a, end);
      assert.deepEqual(Array.from(a.responses).slice(0, end), key.slice(0, end));
      assert.equal(a.note, note);
      notMarked(code, p, a);
      fill(end, key.length);
    }
    notMarked(code, p, a);
    step(p, a, "finished");
    locked(a, key.length);
    assert.deepEqual(Array.from(api.score(p, a)), key.map(() => true));
    const before = JSON.stringify(a);
    assert.deepEqual(Object.keys(api.advance(p, a)), []);
    assert.equal(JSON.stringify(a), before);
    assert.equal(untouched.note, "");
    assert.deepEqual(Array.from(untouched.responses), key.map(() => ""));
    assert.equal(untouched.phase, "choose");
  });

  test(code + " · phân số tương đương và xuất bài tiếng Việt đúng đơn vị", () => {
    const values = key.map(equivalent);
    const a = finish(code, values);
    assert.deepEqual(Array.from(api.score(p, a)), key.map(() => true));
    const text = api.printable(code, p, a, notice);
    assert.ok(text.startsWith(notice + "\n"));
    assert.ok(text.includes("Tự học " + code + "\n" + p.title));
    assert.ok(text.includes(note));
    assert.ok(text.includes(`Đúng ${key.length}/${key.length} phép tính`));
    assert.ok(text.includes("Ghi chú sau khi đối chiếu\nChưa ghi"));
    assert.ok(text.includes("Lập luận chưa có người chấm."));
    assert.ok(!text.includes("<p>"));
    assert.ok(!text.includes("Lệch ·"));
    assert.deepEqual(text.split("\n").filter(line => line.startsWith("Đúng ·")),
      key.map((v, i) => `Đúng · ${p.fields[i].label} (${p.fields[i].unit}) · đã nhập ${values[i]} · đáp án ${v}`));
    a.learning = "  Đã đối chiếu chi phí và điểm hòa.  ";
    const after = api.printable(code, p, a, notice);
    assert.equal(after, text.replace("Chưa ghi", a.learning.trim()));
    assert.equal(Buffer.from(after, "utf8").toString("utf8"), after);
  });

  test(code + " · lần lượt sai đúng một ô, kể cả sai số nhỏ hơn độ phân giải Number", () => {
    for (let j = 0; j < key.length; j++) {
      const values = key.slice();
      values[j] = offByOne(key[j]);
      const a = finish(code, values);
      assert.deepEqual(Array.from(api.score(p, a)), key.map((_, i) => i !== j), "q" + j);
      const text = api.printable(code, p, a, notice);
      assert.ok(text.includes(`Đúng ${key.length - 1}/${key.length} phép tính`));
      assert.equal(text.split("\n").filter(line => line.startsWith("Đúng ·")).length, key.length - 1);
      assert.deepEqual(text.split("\n").filter(line => line.startsWith("Lệch ·")),
        [`Lệch · ${p.fields[j].label} (${p.fields[j].unit}) · đã nhập ${values[j]} · đáp án ${key[j]}`]);
    }
  });
}
