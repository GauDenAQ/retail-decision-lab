"use strict";
/* A single Node test runner. Python only supplies a synthetic publication pair. */
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");
const crypto = require("node:crypto");
const { spawnSync } = require("node:child_process");
const { test } = require("node:test");
const ROOT = path.resolve(__dirname, "../..");
const SITE = path.join(ROOT, "docs/adaptive");
const M = require(path.join(SITE, "model.js"));
const local = path.join(ROOT, ".venv", process.platform === "win32" ? "Scripts/python.exe" : "bin/python");
const python = process.env.RDL_PYTHON || (fs.existsSync(local) ? local : "python");
const result = spawnSync(python, ["-B", "-m", "quality.adaptive_ui.fixture"], {
  cwd: ROOT,
  encoding: "utf-8",
  timeout: 30000,
  maxBuffer: 4e6,
});
if (result.status !== 0) throw new Error("Could not generate UI test fixture. " + result.stderr);
const F = JSON.parse(result.stdout);
const data = M.rowsFromCSV(F.csv);
const clone = (x) => JSON.parse(JSON.stringify(x));
const near = (a, b, scale = 1e-10) =>
  assert.ok(Math.abs(a - b) <= scale * Math.max(1, Math.abs(b)), a + " vs " + b);
const [header, first, second, ...rest] = F.csv.trimEnd().split("\n");
const checksum = (text) => crypto.createHash("sha256").update(text).digest("hex");
const resetLine = (...starts) => [header, ...starts, ...rest].join("\n") + "\n";
const tamper = (line, index, value) => {
  const parts = line.split(",");
  parts[index] = value;
  return parts.join(",");
};

test("all 8,700 generated scores match the independent Python reference", async () => {
  const pair = await M.read(F.csv, F.summary);
  assert.equal(pair.hashChecked, true);
  assert.equal(F.summary.fixture, true);
  assert.equal(F.summary.rows, 8700);
  assert.equal(M.STUDIES.length, 5);
  for (const name of M.STUDIES) {
    assert.equal(pair.data[name].size, 100);
    const pub = F.summary.studies[name];
    const v = M.compare(data, name, "reference");
    assert.equal(v.primary, true);
    near(v.active.mean, pub.primary.mean);
    near(v.worst.mean, pub.worst.mean);
    assert.ok(v.ranked.every((x, i, a) => !i || a[i - 1].weighted <= x.weighted));
    for (const c of M.ROSTER[name].slice(1)) {
      const custom = M.compare(data, name, c, [1, 213, 86], "weighted");
      assert.equal(custom.primary, false);
      const worst = M.compare(data, name, c, [100, 100, 100], "worst");
      assert.equal(worst.primary, false);
      assert.ok(worst.ranked.every((x, i, a) => !i || a[i - 1].worst <= x.worst));
      for (const row of custom.ranked) {
        const orig = data[name].get(row.seed);
        const changes = [];
        let a = Infinity,
          b = Infinity;
        for (const s of M.CASES) {
          const x = orig[s].scores.candidate,
            y = orig[s].scores[c];
          a = Math.min(a, x);
          b = Math.min(b, y);
          changes.push(x - y);
        }
        near(row.weighted, (changes[0] + 213 * changes[1] + 86 * changes[2]) / 300);
        near(row.worst, a - b);
        near(row.minChange, Math.min(...changes));
        near(row.totals[0] - row.totals[1], row.weighted);
      }
    }
  }
  assert.equal(F.summary.studies.deposits.holm_p, null);
  const flat = M.compare(data, "deposits", "reference");
  assert.equal(flat.active.ties, 100);
  assert.equal(flat.active.sd, 0);
  assert.equal(M.compare(data, "shifts", "reference").active.losses, 100);
  assert.equal(M.compare(data, "reserves", "reference").active.wins, 100);
});

test("three linked scenarios are one sample, with distinct lower-tail quantities", () => {
  const scores = [
    [-10, 20],
    [50, -40],
    [0, 0],
  ];
  const record = Object.fromEntries(
    M.CASES.map((c, i) => [c, { scores: { candidate: scores[i][0], reference: scores[i][1] } }]),
  );
  const r = M.contrast("70000001", record, "reference", M.even());
  assert.equal(r.weighted, 20);
  assert.equal(r.worst, 30);
  assert.equal(r.minChange, -30);
  for (const [i, d] of [-30, 90, 0].entries()) {
    const w = M.adjust(M.even(), i, 300);
    assert.equal(M.contrast("70000001", record, "reference", w).weighted, d);
  }
  assert.deepEqual(M.stats([-2, -1, 0, 1, 2]), {
    n: 5,
    mean: 0,
    min: -2,
    max: 2,
    median: 0,
    p10: -1.6,
    sd: Math.sqrt(2.5),
    wins: 2,
    ties: 1,
    losses: 2,
  });
  assert.equal(M.stats([-1e-8, 1e-8, 0, 1.001e-8, -1.001e-8]).ties, 3);
  assert.equal(M.stats([-1e18, 3, 1e18]).mean, 1);
  assert.throws(() => M.stats([NaN, 0]));
  assert.throws(() => M.stats([0]));
});

test("a valid weight simplex survives all slider positions and single-scenario limits", () => {
  for (let i = 0; i < 3; i++)
    for (let k = 0; k <= 300; k++) {
      for (const start of [
        [300, 0, 0],
        [0, 0, 300],
        [0, 300, 0],
        [97, 3, 200],
        [100, 100, 100],
      ]) {
        const w = M.adjust(start, i, k);
        assert.equal(w[i], k);
        assert.equal(
          w.reduce((a, b) => a + b, 0),
          300,
        );
        assert.ok(w.every((x) => x >= 0 && Number.isInteger(x)));
      }
    }
  assert.deepEqual(M.adjust([0, 0, 300], 2, 100), M.even());
  assert.deepEqual(M.adjust([0, 240, 60], 0, 100), [100, 160, 40]);
  for (const w of [[0, 0, 0], [100, 100, 99], [200, 120, -20], [0.5, 0.5, 299], ["100", 100, 100], null]) {
    assert.equal(M.verifiedWeights(w), false);
    assert.throws(() => M.compare(data, "pricing", "reference", w));
  }
  for (const method of ["candidate", "__proto__", "naive", "constructor", ""]) {
    assert.throws(() => M.compare(data, "pricing", method));
  }
  assert.throws(() => M.compare(data, "reserves", "baseline", M.even(), "risk"));
  assert.throws(() => M.adjust(M.even(), 0, 301));
});

test("paired t values include degenerate, symmetric and very small tails", () => {
  assert.equal(M.tail99(0, 0), null);
  assert.equal(M.tail99(0, 1), 1);
  for (const [t, p] of [
    [1, 0.319748474139301],
    [2, 0.048239693372633],
    [10, 1.09397570079922e-16],
    [40, 6.3850851602872e-63],
    [1000, 4.8401723705885e-200],
  ]) {
    for (const sign of [-1, 1]) near(M.tail99(t * sign, 10) / p, 1, 2e-12);
  }
});

test("CSV rejects missing, malformed, duplicated, mismatched or hard-violation records", () => {
  for (const [field, value] of [
    [0, "other"],
    [0, "constructor"],
    [1, "4301"],
    [1, "2e8"],
    [1, "00000000"],
    [1, "2147483648"],
    [2, "later"],
    [3, "arbitrary"],
    [4, "baseline"],
    [5, "1e500"],
    [5, "Infinity"],
    [5, ""],
    [5, " 0"],
    [5, "5,05"],
    [6, "1"],
    [6, "0.0"],
    [7, "not a hash"],
    [7, "a".repeat(64)],
  ]) {
    assert.throws(() => M.rowsFromCSV(resetLine(tamper(first, field, value), second)));
  }
  assert.throws(() => M.rowsFromCSV(resetLine(second)));
  assert.throws(() => M.rowsFromCSV(resetLine(first, second, first)));
  assert.throws(() => M.rowsFromCSV(F.csv.replace(header, header.toUpperCase())));
  assert.throws(() => M.rowsFromCSV(F.csv.replaceAll("70001000", "70000000")));
  const list = F.csv.trimEnd().split("\n");
  assert.throws(() =>
    M.rowsFromCSV(list.filter((x) => !x.startsWith("pricing,70000005,shift,")).join("\n")),
  );
  assert.throws(() => M.rowsFromCSV(F.csv.replaceAll(first.split(",")[7], second.split(",")[7])));
  assert.equal(M.rowsFromCSV("\uFEFF" + F.csv.replaceAll("\n", "\r\n")).pricing.size, 100);
});

test("CSV and summary mismatches block publication, even with a recomputed checksum", async () => {
  const raw = resetLine(tamper(first, 5, "100000000"), second);
  await assert.rejects(M.read(raw, F.summary), /SHA-256/);
  await assert.rejects(M.read(raw, { ...F.summary, observations_sha256: checksum(raw) }));
  await M.read(F.csv.replaceAll("\n", "\r\n"), F.summary);
  const edits = [
    (x) => {
      x.disclaimer = "";
    },
    (x) => {
      x.rows--;
    },
    (x) => {
      delete x.studies.shifts;
    },
    (x) => {
      x.studies.refill.unit = "VND";
    },
    (x) => {
      x.studies.pricing.n = 100;
    },
    (x) => {
      x.studies.deposits.timing.audit_s = -1;
    },
    (x) => {
      x.studies.pricing.holm_p = 0.001;
    },
    (x) => {
      x.studies.pricing.primary.p_two_sided = 0.00001;
    },
    (x) => {
      x.studies.reserves.primary.p_two_sided = 0;
    },
    (x) => {
      x.studies.deposits.holm_p = 0;
    },
    (x) => {
      x.studies.deposits.primary.ci95 = [0, 0];
    },
    (x) => {
      x.studies.reserves.worst.ci95[0]++;
    },
    (x) => {
      x.studies.deposits.worst.mean = 1;
    },
    (x) => {
      x.studies.refill.primary.n = 300;
    },
    (x) => {
      x.studies.shifts.primary.losses--;
    },
    (x) => {
      x.studies.pricing.scenarios.shift.means.baseline++;
    },
    (x) => {
      x.studies.shifts.scenarios.reversal.paired.staged.median++;
    },
    (x) => {
      x.studies.shifts.scenarios.base.indicators.reference.negative_scores++;
    },
    (x) => {
      x.studies.deposits.scenarios.reversal.indicators.baseline.mean.score++;
    },
    (x) => {
      x.studies.deposits.scenarios.reversal.indicators.baseline.mean.violations = 1;
    },
    (x) => {
      x.studies.refill.scenarios.shift.indicators.naive.mean.fill_rate = Infinity;
    },
    (x) => {
      x.studies.refill.scenarios.base.paired.naive.p10++;
    },
    (x) => {
      delete x.studies.pricing.scenarios.shift.paired.guard;
    },
  ];
  for (const edit of edits) {
    const s = clone(F.summary);
    edit(s);
    assert.throws(() => M.verify(data, s));
  }
});

test("selected export preserves numeric precision, contextual weights and the research warning", () => {
  const v = M.compare(data, "shifts", "staged", [25, 175, 100], "worst");
  const lines = M.selection(v)
    .trimEnd()
    .split("\r\n")
    .map((x) => x.split(","));
  const columns = lines.shift();
  assert.equal(lines.length, 100);
  assert.equal(new Set(lines.map((row) => row[1])).size, 100);
  for (const [i, row] of lines.entries()) {
    assert.equal(row.length, columns.length);
    assert.equal(row.at(-1), M.NOTICE);
    assert.equal(Number(row[columns.indexOf("weighted_delta")]), v.ranked[i].weighted);
    assert.equal(Number(row[columns.indexOf("difference_of_minima")]), v.ranked[i].worst);
    assert.equal(Number(row[columns.indexOf("minimum_delta")]), v.ranked[i].minChange);
    assert.deepEqual(row.slice(3, 6).map(Number), [25, 175, 100]);
  }
  assert.equal(
    M.command("shifts", "70003009", "shift"),
    "python -m workbench.revision run shifts --seed 70003009 --scenario shift --out runs/shifts-70003009-shift",
  );
  for (const seed of ["70001001;echo", "../test", "abc", "-1", "4303", "2147483648", "1e8"]) {
    assert.throws(() => M.command("pricing", seed, "base"));
  }
  assert.throws(() => M.command("../shifts", "70000008", "base"));
  assert.throws(() => M.command("shifts", "70000008", "x|y"));
});

/* Script-level integration with a small DOM adapter, no browser, HTTP or network. */
async function screen(url = "https://example.invalid/adaptive/", status = "valid", portable) {
  const ids = new Map(),
    requests = [],
    copied = [];
  let phase = status;
  class Element {
    constructor(tag) {
      this.tagName = tag.toUpperCase();
      this.listeners = {};
      this.children = [];
      this.attributes = {};
      this.value = "";
      this.text = "";
      this.hidden = false;
      this.disabled = false;
    }
    set id(v) {
      this.key = v;
      ids.set(v, this);
    }
    get id() {
      return this.key;
    }
    set textContent(v) {
      this.text = String(v);
      this.children = [];
    }
    get textContent() {
      return this.text + this.children.map((x) => (typeof x === "string" ? x : x.textContent)).join("");
    }
    setAttribute(k, v) {
      this.attributes[k] = String(v);
    }
    removeAttribute(k) {
      delete this.attributes[k];
    }
    append(...xs) {
      this.children.push(...xs);
    }
    remove() {
      this.removed = true;
    }
    replaceChildren(...xs) {
      this.text = "";
      this.children = xs;
    }
    addEventListener(k, fn) {
      this.listeners[k] = fn;
    }
    fire(k, e = {}) {
      return this.listeners[k]({ preventDefault() {}, ...e });
    }
    click() {
      if (!this.disabled) return this.listeners.click?.({});
    }
    getBoundingClientRect() {
      return { left: 20, width: 900 };
    }
    focus() {
      this.focused = true;
    }
    scrollIntoView() {
      this.scrolled = true;
    }
  }
  const file = (name) => portable ? portable[name] : fs.readFileSync(path.join(SITE, name), "utf8");
  for (const [, tag, attrs, id] of file("index.html").matchAll(
    /<([\w-]+)\s+([^>]*\bid="([^"]+)"[^>]*)>/g,
  )) {
    const element = new Element(tag);
    element.id = id;
    element.hidden = /\bhidden\b/.test(attrs);
  }
  const get = (id) => ids.get(id);
  const doc = {
    getElementById: get,
    body: new Element("body"),
    createElement: (tag) => new Element(tag),
    createElementNS: (_, tag) => new Element(tag),
  };
  const env = vm.createContext({
    document: doc,
    URL,
    URLSearchParams,
    Blob,
    TextEncoder,
    AbortController,
    location: new URL(url),
    setTimeout: () => 0,
    clearTimeout: () => {},
    navigator: { clipboard: { writeText: async (x) => copied.push(x) } },
    fetch: async (path, opts) => {
      requests.push(path);
      assert.equal(opts.credentials, "omit");
      assert.equal(opts.redirect, "error");
      if (phase === "timeout") throw Object.assign(new Error(), { name: "AbortError" });
      if (path === "./observations.csv") return { ok: phase !== "missing", text: async () => F.csv };
      if (path === "./summary.json")
        return {
          ok: true,
          json: async () => (phase === "corrupt" ? { ...F.summary, rows: 1 } : F.summary),
        };
      throw Error("unexpected URL " + path);
    },
  });
  for (const f of ["model.js", "app.js"]) vm.runInContext(file(f), env, { filename: f });
  await new Promise((r) => setImmediate(r));
  return { get, doc, requests, copied, setPhase: (p) => (phase = p) };
}

test("interactive view changes studies, weights, lower-tail mode and linked seeds", async () => {
  const { get, requests, copied, doc } = await screen();
  assert.deepEqual(requests, ["./observations.csv", "./summary.json"]);
  assert.equal(get("workspace").hidden, false, get("loadMessage").textContent);
  assert.equal(get("pending").hidden, true);
  assert.equal(get("switch").children.length, 5);
  assert.equal(get("scales").children.length, 3);
  assert.equal(
    get("chart").children.filter((e) => e.tagName === "RECT" && e.attributes.class.startsWith("bar "))
      .length,
    100,
  );
  assert.equal(get("mode").textContent, "Phép so chính");
  assert.match(get("test").textContent, /Holm/);
  assert.equal(get("gain").textContent, "+4,5");
  get("w-base").value = "150";
  get("w-base").fire("input");
  assert.equal(get("share-base").textContent, "50%");
  assert.equal(get("share-shift").textContent, "25%");
  assert.equal(get("mode").textContent, "Chỉ mô tả");
  assert.doesNotMatch(get("test").textContent, /Holm|95%/);
  get("only-reversal").click();
  assert.equal(get("share-reversal").textContent, "100%");
  assert.equal(get("effectCase").value, "reversal");
  assert.match(get("operations").textContent, /Số khách dự kiến/);
  assert.equal(get("share-base").textContent, "0%");
  get("worst").click();
  assert.equal(get("worst").attributes["aria-pressed"], "true");
  assert.equal(get("mode").textContent, "Chỉ mô tả");
  get("reset").click();
  assert.equal(get("mode").textContent, "Phép so chính");
  get("rival").value = "guard";
  get("rival").fire("change");
  assert.equal(get("mode").textContent, "Chỉ mô tả");
  assert.equal(get("restore").hidden, false);
  get("restore").click();
  assert.equal(get("rival").value, "reference");
  get("best").click();
  assert.equal(get("rank").value, "100");
  assert.equal(get("next").disabled, true);
  get("prev").click();
  assert.equal(get("rank").value, "99");
  get("lowest").click();
  assert.equal(get("prev").disabled, true);
  get("nextLoss").click();
  assert.equal(get("rank").value, "2");
  get("chart").fire("click", { clientX: 920 });
  assert.equal(get("rank").value, "100");
  get("rank").value = "51";
  get("rank").fire("input");
  assert.equal(get("position").textContent, "51 / 100");
  get("seed").value = "70001073";
  get("finder").fire("submit");
  assert.equal(get("studySelect").value, "deposits");
  assert.equal(get("detailTitle").textContent, "Hạt 70001073");
  assert.equal(get("nextLoss").disabled, true);
  assert.equal(get("ties").textContent, "100");
  assert.match(get("test").textContent, /Không tính/);
  get("seed").value = "70009999";
  get("finder").fire("submit");
  assert.equal(get("seedError").hidden, false);
  assert.equal(get("detailTitle").textContent, "Hạt 70001073");
  get("copy").click();
  assert.equal(copied[0], M.command("deposits", "70001073", "base"));
  get("switch").children[3].click();
  assert.equal(get("studySelect").value, "shifts");
  assert.match(get("operations").textContent, /Nhân viên chuyển ca/);
  get("effectCase").value = "shift";
  get("effectCase").fire("change");
  assert.equal(get("case").value, "shift");
  assert.match(get("command").textContent, /--scenario shift/);
  assert.equal(get("losses").textContent, "100");
  assert.match(get("test").textContent, /thấp hơn/);
  get("studySelect").value = "refill";
  get("studySelect").fire("change");
  assert.match(get("operations").textContent, /Tỷ lệ đáp ứng theo bó/);
  assert.match(get("operations").textContent, /52/);
  assert.equal(get("rival").children.length, 5);
  const row = get("matrix").children[1].children[2];
  row.children[0].children[0].click();
  assert.equal(get("rival").value, "simple");
  get("case").value = "shift";
  get("case").fire("change");
  get("share").click();
  const shared = new URL(copied[1]);
  assert.equal(shared.searchParams.get("vs"), "simple");
  assert.equal(shared.searchParams.get("scenario"), "shift");
  assert.equal(shared.searchParams.get("seed"), get("seed").value);
  get("export").click();
  assert.match(doc.body.children.at(-1).download, /P13-simple-/);
  assert.equal(doc.body.children.at(-1).removed, true);
  const again = await screen(shared.href);
  assert.equal(again.get("command").textContent, get("command").textContent);
  assert.equal(again.get("focusLink").textContent, get("focusLink").textContent);
});

function sliders(get) {
  const values = () => M.CASES.map((c) => Number(get("w-" + c).value));
  const set = (index, value) => {
    const el = get("w-" + M.CASES[index]);
    el.value = String(value);
    el.fire("input");
    return values();
  };
  return { values, set };
}

test("slow slider and single keyboard steps match direct input around the P04 crossover", async () => {
  const { get, copied } = await screen("https://example.invalid/adaptive/?study=reserves");
  const { set } = sliders(get);
  const original = get("gain").textContent;
  for (let x = 99; x >= 64; x--) {
    assert.deepEqual(set(1, x), M.adjust(M.even(), 1, x));
  }
  assert.deepEqual(set(1, 64), [118, 64, 118]);
  get("share").click();
  assert.equal(new URL(copied.at(-1)).searchParams.get("w"), "118,64,118");
  set(1, 65);
  assert.deepEqual(set(1, 66), [117, 66, 117]);
  const stepped = get("gain").textContent;
  get("reset").click();
  assert.deepEqual(set(1, 66), [117, 66, 117]);
  assert.equal(get("gain").textContent, stepped);
  assert.deepEqual(set(1, 100), M.even());
  assert.equal(get("gain").textContent, original);
  assert.equal(get("mode").textContent, "Phép so chính");
});

test("unequal weights use the original split until another slider or the 100% button is selected", async () => {
  const { get } = await screen("https://example.invalid/adaptive/?w=40,100,160");
  const { set, values } = sliders(get);
  // A temporary excursion to a slider endpoint must be reversible.
  for (const x of [298, 299, 300, 0, 17, 80, 64]) {
    assert.deepEqual(set(1, x), M.adjust([40, 100, 160], 1, x));
  }
  assert.deepEqual(values(), [47, 64, 189]);
  for (const x of [48, 49, 50, 51, 52]) {
    assert.deepEqual(set(0, x), M.adjust([47, 64, 189], 0, x));
  }
  const switched = values();
  assert.deepEqual(set(1, 150), M.adjust(switched, 1, 150));
  get("only-shift").click();
  assert.deepEqual(values(), [0, 300, 0]);
  assert.deepEqual(set(1, 64), [118, 64, 118]);
  get("only-base").click();
  assert.deepEqual(set(0, 100), M.even());
});

test("reset, restore and switching studies clear the previous proportions", async () => {
  const { get } = await screen();
  const { set } = sliders(get);
  for (const trigger of ["reset", "restore", "studySelect"]) {
    set(0, 170);
    set(1, 180);
    if (trigger === "studySelect") {
      get(trigger).value = "refill";
      get(trigger).fire("change");
    } else get(trigger).click();
    assert.deepEqual(set(1, 64), [118, 64, 118]);
  }
});

test("changing comparator, metric or inspected scenario starts from the visible proportions", async () => {
  for (const id of ["rival", "worst", "case", "effectCase"]) {
    const { get } = await screen("https://example.invalid/adaptive/?study=reserves&w=20,100,180");
    const { set } = sliders(get);
    assert.deepEqual(set(1, 299), [0, 299, 1]);
    if (id === "worst") get(id).click();
    else {
      get(id).value = id === "rival" ? "fixed_10" : "reversal";
      get(id).fire("change");
    }
    assert.deepEqual(set(1, 100), [0, 100, 200]);
    assert.equal(get("weighted").attributes["aria-pressed"], "true");
  }
});

test("rejected publication, missing file and retry leave no invented score", async () => {
  for (const mode of ["corrupt", "missing", "timeout"]) {
    const sim = await screen("https://example.invalid/adaptive/", mode);
    assert.equal(sim.get("workspace").hidden, true);
    assert.equal(sim.get("tools").hidden, true);
    assert.equal(sim.get("retry").hidden, false);
    assert.equal(sim.get("gain").textContent, "");
    sim.get("switch").children[2].click();
    sim.setPhase("valid");
    await sim.get("retry").click();
    assert.equal(sim.get("workspace").hidden, false, sim.get("loadMessage").textContent);
    assert.equal(sim.get("wins").textContent, "100");
    assert.match(sim.get("test").textContent, /cao hơn/);
  }
  const direct = await screen("file:///adaptive/index.html");
  assert.equal(direct.requests.length, 0);
  assert.match(direct.get("loadMessage").textContent, /file:/);
});

test("invalid query cannot become a command or an unregistered comparator", async () => {
  const sim = await screen(
    "https://example.invalid/adaptive/?study=__proto__&seed=red&scenario=shell&vs=alias&w=0,0,0",
  );
  assert.equal(sim.get("workspace").hidden, false);
  assert.equal(sim.get("studySelect").value, "pricing");
  assert.equal(sim.get("rival").value, "reference");
  assert.match(sim.get("command").textContent, /--seed 700000\d\d --scenario base/);
  assert.equal(sim.get("mode").textContent, "Phép so chính");
});

test("P04 separates post-decision capital breaches from feasibility of the plan", async () => {
  const sim = await screen("https://example.invalid/adaptive/?study=reserves&scenario=shift");
  const { get } = sim;
  assert.equal(get("workspace").hidden, false, get("loadMessage").textContent);
  assert.match(get("effectNote").textContent, /0 lỗi ràng buộc/);
  assert.match(get("effectNote").textContent, /31 và 97 trên 100/);
  assert.match(get("operations").textContent, /Tỷ lệ hạt vượt vốn/);
  const broken = clone(F.summary);
  broken.studies.reserves.scenarios.shift.indicators.candidate.mean.over_count = 1.01;
  assert.throws(() => M.verify(data, broken), /tỷ lệ hạt vượt vốn/);
  const double = clone(F.summary);
  double.studies.reserves.scenarios.shift.indicators.candidate.mean.penalty_k *= 2;
  assert.throws(() => M.verify(data, double), /Điểm P04/);
});

test("P13 reports negative costs as signed scores, with savings or extra expenditure", async () => {
  const { get } = await screen("https://example.invalid/adaptive/?study=refill&scenario=shift");
  assert.equal(get("workspace").hidden, false, get("loadMessage").textContent);
  assert.match(get("effectNote").textContent, /tiết kiệm/);
  assert.match(get("operations").textContent, /Tổng chi phí/);
  assert.match(get("operations").textContent, /Hạt có chi phí dương/);
  assert.doesNotMatch(get("operations").textContent, /hạt lỗ/i);
  get("only-reversal").click();
  assert.match(get("effectNote").textContent, /tốn thêm/);
  for (const mode of M.CASES) {
    const rec = F.summary.studies.refill.scenarios[mode].indicators;
    assert.equal(rec.candidate.negative_scores, 100);
    assert.equal(rec.reference.negative_scores, 100);
  }
  const broken = clone(F.summary);
  broken.studies.refill.scenarios.base.indicators.candidate.mean.transport_k -= 25;
  assert.throws(() => M.verify(data, broken), /phí chuyến/);
  const wrong = clone(F.summary);
  wrong.studies.refill.scenarios.reversal.indicators.naive.mean.terminal_cost_k++;
  assert.throws(() => M.verify(data, wrong), /bốn khoản/);
  const positive = F.csv.replace(
    /^(refill,[^\n]+?,candidate,candidate,)([^,]+)/m,
    (_whole, prefix) => prefix + "1",
  );
  assert.throws(() => M.rowsFromCSV(positive), /âm tổng chi phí/);
});

test("offline edition loads the published table without a request and shares a web address", async () => {
  const packed = spawnSync(python, ["-B", "-c",
    "from tools.portable_adaptive import payload; import sys; sys.stdout.buffer.write(payload()['adaptive/index.html'])"
  ], {cwd: ROOT, encoding: "utf8", maxBuffer: 5e6, timeout: 30000});
  assert.equal(packed.status, 0, packed.stderr);
  const html = packed.stdout;
  const scripts = Array.from(html.matchAll(/<script>([\s\S]*?)<\/script>/g), m => m[1]);
  assert.equal(scripts.length, 2);
  for (const script of scripts) {
    const digest = crypto.createHash("sha256").update(script).digest("base64");
    assert.ok(html.includes("'sha256-" + digest + "'"));
  }
  const file = { "index.html": html, "model.js": scripts[0], "app.js": scripts[1] };
  const { get, requests, copied } = await screen("file:///offline/example/index.html", "missing", file);
  assert.deepEqual(requests, []);
  assert.equal(get("workspace").hidden, false, get("loadMessage").textContent);
  assert.equal(get("gain").textContent, "−594,38");
  get("studySelect").value = "reserves";
  get("studySelect").fire("change");
  assert.equal(get("gain").textContent, "+257,35");
  get("worst").click();
  assert.equal(get("gain").textContent, "−376,72");
  get("share").click();
  const link = new URL(copied[0]);
  assert.equal(link.origin + link.pathname, "https://gaudenaq.github.io/retail-decision-lab/adaptive/");
  assert.equal(link.searchParams.get("study"), "reserves");
  assert.equal(link.searchParams.get("track"), "worst");
  assert.ok(!link.href.includes("offline"));
});
