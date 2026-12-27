"use strict";

// Exercise the generated HTML offline. This DOM double checks data and event handlers,
// not browser layout. It neither opens a server nor writes the simulated CSV to disk.
const assert = require("node:assert/strict");
const { createHash } = require("node:crypto");
const fs = require("node:fs");
const path = require("node:path");
const { test } = require("node:test");
const vm = require("node:vm");

const read = file => fs.readFileSync(path.resolve(__dirname, "..", file), "utf8").replaceAll("\r\n", "\n");
const hash = (text, encoding = "hex") => createHash("sha256").update(text).digest(encoding);
const html = read("docs/replay/index.html");
const raw = read("quality/decision_replay/results.json");
const ledger = JSON.parse(raw);
const published = JSON.parse(read("publication/evidence/index.json")).projects;
const notice = "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận";
const scripts = page => Array.from(page.matchAll(/<script>([\s\S]*?)<\/script>/g), match => match[1]);
const embedded = scripts(html);
const config = {
  P07: {
    price: 18000, max: 36000, unit: "ca", comparator: "greedy", label: "Tham lam",
    note: "1.024", terms: ["Giá trị phục vụ", "Phí đổi người"],
    counts: ["Số lần đổi người", "Hồ sơ đã phục vụ", "Đã phục vụ trễ", "Còn chờ cuối ca"],
  },
  P01: {
    price: 0, max: 6000, unit: "kỳ", comparator: "greedy", label: "Tham lam",
    note: "10 triệu", terms: ["Lợi ích gộp", "Phí liên hệ", "Quà kỳ vọng",
      "Chuyển dịch", "Tổn thất", "Chi phí thêm"],
    counts: ["Số lượt liên hệ", "Lượt có xác suất mua giảm", "Lượt có giá trị ròng âm ban đầu"],
  },
  P13: {
    price: 12000, max: 24000, unit: "kỳ", comparator: "buffered", label: "Có dự phòng",
    note: "5 triệu", terms: ["Tiền giữ tồn", "Vận chuyển", "Phạt tồn cuối kỳ", "Thiếu khi rút"],
    counts: ["Số bó thiếu khi rút", "Bó khách rút được", "Máy phục vụ dưới 90%", "Bó hụt mục tiêu cuối kỳ"],
  },
};
const cases = p => ledger.projects[p].cases;
const comparator = (p, ref) => ref === "base" ? "baseline" : config[p].comparator;

test("Trang công bố khớp mã nguồn, sổ chấm và dấu mã của hai trang HTML độc lập", () => {
  assert.equal(hash(raw), "10182112c915f72c324cef19df84c7e7ccb295319f221113e6e55c38127e0d22");
  assert.ok(html.includes(hash(raw)));
  assert.equal(ledger.notice, notice);
  assert.deepEqual(embedded, [read("replay_view/model.js"), read("replay_view/app.js")]);
  assert.equal(html.match(/<style>([\s\S]*?)<\/style>/)[1], read("replay_view/replay.css"));

  // Check both sets of inline script digests without importing or starting the local server.
  const server = read("schedule_web/server.py");
  for (const page of ["replay", "roster"]) {
    const pins = server.match(new RegExp('"' + page + '"\\s*:\\s*\\(\\s*"sha256-[^)]*\\)'));
    assert.ok(pins, page);
    const expected = scripts(read("docs/" + page + "/index.html")).map(s => "sha256-" + hash(s, "base64"));
    assert.deepEqual(pins[0].match(/sha256-[a-zA-Z0-9+/=]+/g), expected, page);
  }
});

// Re-price each saved method before averaging, starting with its published score.
// Reconstruct counts independently of the fields used to build the HTML.
const sum = values => values.reduce((total, x) => total + x, 0);
const mean = values => sum(values) / values.length;
function close(actual, expected, tolerance = 1e-8) {
  assert.ok(Number.isFinite(actual) && Math.abs(actual - expected) <= tolerance,
    String(actual) + " vs " + expected);
}
function score(p, m, fee, terminal) {
  let terms, counts;
  if (p === "P01") {
    terms = [m.gross_k, -m.fees_k, -m.expected_gifts_k, -m.shift_k, -m.loss_k];
    counts = [sum(m.loads), m.harmful, m.negative_net_contacts];
  } else if (p === "P07") {
    terms = [m.gross_k];
    counts = [m.switch_cost_k / 18, 1800 - m.queued, m.late_count - m.queued, m.queued];
  } else {
    const end = m.terminal_shortfall_bundles;
    terms = [-m.idle_bundle_days, -25 * m.trips, terminal ? -12 * end : 0];
    counts = [m.demand_bundles - m.fulfilled_bundles, m.demand_bundles - m.shortage_bundles,
      m.machines_below_90pct, end];
  }
  const units = counts[0];
  const refund = p === "P13" && !terminal ? 12 * m.terminal_shortfall_bundles : 0;
  const total = m.published_k + (config[p].price - fee) * units / 1000 + refund;
  terms.push(-fee * units / 1000);
  close(sum(terms), total);
  return { terms, counts, units, total, original: m.published_k, cells: [...terms, total, ...counts] };
}

test("Đủ 20 cặp và 60 quyết định, đúng hạt, đơn vị và nguồn từng cột", () => {
  const data = JSON.parse(html.match(/<script id="data" type="application\/json">([^<]+)<\/script>/)[1]);
  assert.deepEqual(Object.keys(data).sort(), ["P01", "P07", "P13"]);
  let schedules = 0;
  for (const [p, cfg] of Object.entries(config)) {
    const project = published.find(row => row.project === p);
    assert.equal(project.comparator, cfg.comparator);
    assert.equal(project.unit, "nghìn đồng / " + cfg.unit);
    assert.deepEqual(data[p].map(r => r.seed), project.seeds);
    assert.deepEqual(cases(p).map(r => r.seed), project.seeds);
    for (const [i, row] of cases(p).entries()) {
      const run = project.runs[i];
      assert.equal(row.seed, run.seed);
      assert.equal(row.input_sha256, run.input_hash);
      assert.deepEqual(row.decision_sha256, run.decision_hashes);
      const roles = { choice: "solve", base: "baseline", reference: cfg.comparator };
      for (const [role, method] of Object.entries(roles)) {
        const expected = score(p, row.methods[method], cfg.price, true);
        const record = data[p][i][role];
        assert.equal(record.original, run.scores[method]);
        assert.equal(record.original, expected.original);
        assert.equal(record.units, expected.units);
        assert.deepEqual(record.signals, expected.counts.slice(1));
        assert.deepEqual(record.parts, expected.terms.slice(0, -1));
        schedules++;
      }
    }
  }
  assert.equal(schedules, 60);
});

// Every test gets a clean page. Links and object URLs exist only inside this fixture.
function loadPage(hash = "") {
  const el = Object.create(null);
  let download;
  class Element {
    constructor(tag) {
      this.tag = tag;
      this.children = [];
      this.attributes = {};
      this.dataset = {};
      this.style = {};
      this.hidden = this.checked = false;
      this.value = this.textContent = "";
    }
    set value(x) { this.raw = String(x); }
    get value() { return this.raw; }
    get lastChild() { return this.children.at(-1); }
    append(...children) { this.children.push(...children); }
    replaceChildren() { this.children = []; this.value = ""; }
    setAttribute(key, value) { this.attributes[key] = String(value); }
    click() {
      if (this.tag !== "a") return this.onclick();
      assert.equal(this.href, download.url);
      assert.equal(download.revoked, false);
      download.name = this.download;
    }
    change(value) { this.value = value; this.onchange(); }
    input(value) { this.value = value; this.oninput(); }
  }

  for (const [, tag, id] of html.matchAll(/<([a-zA-Z]+)[^>]*\bid="([^"]+)"/g)) {
    assert.ok(!el[id], "Trùng id " + id);
    el[id] = new Element(tag);
  }
  for (const id of ["data", "notice", "download"]) {
    el[id].textContent = html.match(new RegExp('id="' + id + '"[^>]*>([^<]+)<'))[1];
  }
  const pages = Array.from(html.matchAll(/<button data-page="(\w+)"/g), match => {
    const button = new Element("button");
    button.dataset.page = match[1];
    return button;
  });
  const document = {
    getElementById(id) { assert.ok(el[id], id); return el[id]; },
    createElement(tag) { return new Element(tag); },
    querySelectorAll(query) { assert.equal(query, "[data-page]"); return pages; },
  };
  class Blob {
    constructor(parts, options) {
      assert.match(options.type, /^text\/csv;charset=utf-8$/i);
      this.csv = parts.join("");
    }
  }
  const URL = {
    createObjectURL(blob) {
      download = { url: "blob:offline", csv: blob.csv, revoked: false };
      return download.url;
    },
    revokeObjectURL(url) { assert.equal(url, download.url); download.revoked = true; },
  };
  const context = vm.createContext({ document, Blob, URL, location: {hash}, setTimeout: callback => callback() });
  for (const source of embedded) new vm.Script(source).runInContext(context);
  assert.equal(el.notice.textContent, notice);
  assert.deepEqual(pages.map(page => page.dataset.page), ["P07", "P01", "P13"]);
  return {
    el, pages,
    save() {
      download = undefined;
      el.download.click();
      assert.ok(download.revoked);
      return download;
    },
  };
}

function expected(p, ref, fee, terminal, rows) {
  const pairs = rows.map(({ methods }) => [
    score(p, methods.solve, fee, terminal),
    score(p, methods[comparator(p, ref)], fee, terminal),
  ]);
  const cells = pairs[0][0].cells.map((_, i) =>
    [0, 1].map(k => mean(pairs.map(pair => pair[k].cells[i]))));
  const difference = mean(pairs.map(([a, b]) => a.total - b.total));
  const original = mean(pairs.map(([a, b]) => a.original - b.original));
  const slope = mean(pairs.map(([a, b]) => b.units - a.units));
  return { cells, difference, original, slope, equal: fee - 1000 * difference / slope };
}

function vi(value) {
  const normalized = String(value).replaceAll(".", "").replace(",", ".").replace("−", "-");
  assert.match(normalized, /^[+-]?\d+(\.\d+)?$/);
  return Number(normalized);
}
const sign = x => Math.abs(x) <= 1e-8 ? 0 : Math.sign(x);
const color = x => ["low", "flat", "high"][sign(x) + 1];

function shown(value, x) {
  // The screen rounds to 0.001 thousand VND. A rounded sign change is never acceptable.
  const n = vi(value);
  close(n, x, 0.000500002);
  assert.equal(sign(n), sign(x));
}

function verifyTable(el, cfg, cells, label) {
  const rows = el.details.children;
  const names = [...cfg.terms, "Điểm số", ...cfg.counts];
  assert.equal(rows.length, names.length);
  assert.equal(el.bars.children.length, cfg.terms.length);
  const diffs = cells.slice(0, cfg.terms.length).map(([a, b]) => a - b);
  const max = Math.max(0.001, ...diffs.map(Math.abs));
  for (const [i, [a, b]] of cells.entries()) {
    const [name, left, right, delta] = rows[i].children;
    assert.equal(name.textContent, names[i]);
    assert.equal(name.scope, "row");
    assert.deepEqual([left, right, delta].map(cell => cell.dataset.title), ["Đề xuất", label, "Hiệu"]);
    shown(left.textContent, a);
    shown(right.textContent, b);
    shown(delta.textContent, a - b);
    assert.equal(delta.className, color(a - b));
    if (i >= diffs.length) continue;
    const bar = el.bars.children[i];
    assert.equal(bar.children[0].textContent, names[i]);
    assert.equal(bar.className, "term " + color(a - b));
    shown(bar.lastChild.textContent, a - b);
    const style = bar.children[1].children[0].style;
    const start = parseFloat(style.left), width = parseFloat(style.width);
    close(width, 50 * Math.abs(diffs[i]) / max);
    close(start + (diffs[i] < 0 ? width : 0), 50);
    assert.ok(start >= -1e-9 && start + width <= 100.000001);
  }
}

function verifyView(el, p, ref, fee, terminal, index) {
  const cfg = config[p], rows = cases(p);
  const selected = index ? [rows[index - 1]] : rows;
  const q = expected(p, ref, fee, terminal, selected);
  const seed = index ? String(selected[0].seed) : "";
  const group = index ? "Hạt " + seed : "Trung bình " + rows.length + " hạt";
  const label = ref === "base" ? "Quy tắc gốc" : cfg.label;
  assert.equal(el.ref.value, ref);
  assert.equal(el.labelRef.textContent, label);
  assert.equal(el.seed.value, seed);
  assert.equal(el.selection.textContent, group);
  assert.ok(el.context.textContent.includes(group));
  assert.equal(el.unit.textContent, "nghìn đồng / " + cfg.unit);
  assert.equal(el.penalty.hidden, p !== "P13");
  assert.equal(el.terminal.checked, terminal);
  if (p === "P13") {
    const price = terminal ? "12.000" : "0";
    assert.ok(el.context.textContent.includes("Phạt tồn cuối kỳ " + price + " đồng mỗi bó hụt."));
  } else {
    assert.ok(!el.context.textContent.includes("Phạt tồn cuối kỳ"));
  }
  assert.equal(vi(el.shown.textContent), fee);
  assert.equal(el.fee.attributes["aria-valuetext"], el.shown.textContent + " đồng");
  assert.equal(el.delta.className, color(q.difference));
  shown(el.delta.textContent, q.difference);
  const verdicts = ["Đối chứng có điểm cao hơn", "Hai lịch bằng điểm", "Đề xuất có điểm cao hơn"];
  assert.ok(el.verdict.textContent.startsWith(verdicts[sign(q.difference) + 1]));
  shown(el.verdict.textContent.match(/là ([+\-−0-9.,]+) nghìn đồng/)[1], q.original);

  const insight = el.breakeven.textContent;
  const inside = q.equal >= 0 && q.equal <= cfg.max;
  assert.equal(el.near.hidden, !inside);
  if (inside) {
    close(+el.near.value, q.equal, 0.5000001);
    close(vi(insight.match(/khoảng ([\d.,]+) đồng/)[1]), q.equal, 0.0050001);
  } else {
    assert.match(insight, /Không có mức hòa/);
  }
  const [, direction, slope] = insight.match(/(tăng|giảm) ([\d.,]+) nghìn/);
  assert.equal(direction, q.slope > 0 ? "tăng" : "giảm");
  shown(slope, Math.abs(q.slope));
  verifyTable(el, cfg, q.cells, label);

  const counts = [0, 0, 0]; // Higher, tied, lower
  assert.equal(el.seeds.children.length, rows.length + 1);
  for (const [i, button] of el.seeds.children.entries()) {
    const part = i ? [rows[i - 1]] : rows;
    const { difference } = expected(p, ref, fee, terminal, part);
    assert.equal(button.attributes["aria-pressed"], String(i === index));
    assert.equal(button.className, color(difference));
    shown(button.lastChild.textContent, difference);
    if (i) counts[1 - sign(difference)]++;
  }
  assert.deepEqual(el.totals.textContent.match(/\d+/g).slice(0, 3).map(Number), counts);
  return inside;
}

function checkCsv(ui, p, ref, fee, terminal) {
  const { name, csv } = ui.save();
  const penalty = p === "P13" && terminal ? 12000 : 0;
  const suffix = p === "P13" ? "-terminal-" + penalty : "";
  assert.equal(name, "RDL-" + p + "-" + ref + "-" + fee + "-VND" + suffix + ".csv");
  assert.ok(csv.startsWith("\uFEFF") && csv.endsWith("\r\n"));
  // This export has only quoted identifiers, numbers, and the known disclaimer.
  const fields = csv.slice(1, -2).split("\r\n").map(line => {
    assert.match(line, /^"[^"]+"(?:,"[^"]+")*$/);
    return line.slice(1, -1).split('","');
  });
  const header = [
    "project", "seed", "method", "charge_vnd", "terminal_vnd", "units",
    ...config[p].terms.map((_, i) => "term_" + (i + 1) + "_k"),
    "score_k", "original_k", "solve_minus_comparator_k", "notice",
  ];
  assert.deepEqual(fields.shift(), header);
  assert.equal(fields.length, 2 * cases(p).length);
  const differences = [];
  for (const [i, row] of cases(p).entries()) {
    const { difference } = expected(p, ref, fee, terminal, [row]);
    for (const [k, method] of ["solve", comparator(p, ref)].entries()) {
      const cells = fields[2 * i + k];
      const m = score(p, row.methods[method], fee, terminal);
      assert.equal(cells.length, header.length);
      assert.deepEqual(cells.slice(0, 6), [p, row.seed, method, fee, penalty, m.units].map(String));
      m.terms.forEach((amount, j) => close(+cells[6 + j], amount));
      close(+cells.at(-4), m.total);
      close(+cells.at(-3), m.original);
      close(+cells.at(-2), difference);
      assert.equal(cells.at(-1), notice);
    }
    differences.push(+fields[2 * i].at(-2)); // One difference per seed, not per CSV row.
  }
  close(mean(differences), expected(p, ref, fee, terminal, cases(p)).difference);
  return fields.length;
}

test("Đổi bài, đối chứng, hạt và mức phí qua cả hai phía điểm hòa", t => {
  const ui = loadPage(), { el, pages } = ui;
  const coverage = { views: 0, inRange: 0, csvRows: 0 };
  for (const page of [...pages, pages[0]]) {
    // Returning to P07 also checks that the P13 selection and penalty do not leak.
    const p = page.dataset.page;
    const { price, max, note } = config[p];
    page.click();
    for (const button of pages) assert.equal(button.attributes["aria-pressed"], String(button === page));
    assert.ok(el.note.textContent.includes(note));
    assert.ok(el.caption.textContent.includes("nghìn đồng"));
    assert.equal(el.download.textContent, "Tải CSV tất cả hạt");
    assert.equal(+el.fee.max, max);
    assert.equal(el.zero.hidden, !price);
    const check = (ref, fee, terminal, index) => {
      try {
        if (verifyView(el, p, ref, fee, terminal, index)) coverage.inRange++;
        coverage.views++;
      } catch (err) {
        err.message += " " + JSON.stringify({ p, ref, fee, terminal, index });
        throw err;
      }
    };
    check("reference", price, true, 0);
    for (const ref of ["reference", "base"]) {
      el.ref.change(ref);
      for (const terminal of p === "P13" ? [true, false] : [true]) {
        el.terminal.checked = terminal;
        el.terminal.onchange();
        for (const [i, choice] of el.seeds.children.entries()) {
          choice.click();
          const rows = i ? [cases(p)[i - 1]] : cases(p);
          const { equal } = expected(p, ref, price, terminal, rows);
          const fees = new Set([0, 1, max, max - 1, price, Math.floor(equal), Math.ceil(equal)]);
          for (const fee of fees) {
            if (fee < 0 || fee > max) continue;
            el.fee.input(fee);
            check(ref, fee, terminal, i);
            if (!i || rows[0].seed === 9001) coverage.csvRows += checkCsv(ui, p, ref, fee, terminal);
          }
          for (const [button, amount] of [[el.near, +el.near.value], [el.zero, 0], [el.normal, price]]) {
            if (!button.hidden) {
              button.click();
              check(ref, amount, terminal, i);
            }
          }
        }
      }
    }
    el.reset.click();
    check("reference", price, true, 0);
  }
  assert.deepEqual(coverage, { views: 547, inRange: 296, csvRows: 1320 });
  t.diagnostic(notice);
  t.diagnostic(JSON.stringify(coverage));
});

test("P13 ghi riêng phí cuối kỳ ngay cả khi chọn cùng hạt và giữ nguyên phí thiếu tiền", () => {
  const { el, pages, save } = loadPage();
  pages[2].click();
  const all = save();
  el.seed.change(9001);
  assert.equal(vi(el.delta.textContent), -889);
  assert.deepEqual(save(), all); // The CSV always includes every seed.
  el.terminal.checked = false;
  el.terminal.onchange();
  assert.equal(vi(el.delta.textContent), -1);
  const noEndFee = save();
  assert.notEqual(noEndFee.name, all.name);
  assert.notEqual(noEndFee.csv, all.csv);
  pages[0].click();
  verifyView(el, "P07", "reference", 18000, true, 0);
});

test("P01 dùng đúng số lượt liên hệ kể cả khi phí ban đầu bằng 0", () => {
  const { el, pages } = loadPage();
  pages[1].click();
  el.seed.change(3127);
  el.fee.input(3000);
  // Independent anchor: the fee applies to 2,899 vs 1,839 contacts.
  shown(el.delta.textContent, 2502.580286194847 - (2899 - 1839) * 3);
  el.reset.click();
  verifyView(el, "P01", "reference", 0, true, 0);
});

test("Mở đúng 20 cặp đã lưu và bỏ qua đường dẫn trỏ sai hạt hoặc dự án", () => {
  for (const p of Object.keys(config)) {
    for (const row of cases(p)) {
      const {el,pages}=loadPage("#"+p+"/"+row.seed);
      assert.equal(el.seed.value, String(row.seed));
      assert.equal(pages.find(b=>b.dataset.page===p).attributes["aria-pressed"],"true");
      shown(el.delta.textContent, row.methods.solve.published_k-row.methods[config[p].comparator].published_k);
    }
  }
  for (const key of ["#P13/0","#P13/09001","#P07/661","#P16/9001","#P01/42/x","#P13/9001/0"]) {
    const {el,pages}=loadPage(key);
    assert.equal(el.seed.value,"");
    assert.equal(pages.find(b=>b.dataset.page==="P07").attributes["aria-pressed"], "true");
  }
});
