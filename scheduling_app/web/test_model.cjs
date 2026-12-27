"use strict";
const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
require("./model.js");
require("./cases.js");
const M = globalThis.ScheduleModel;
const samples = globalThis.ScheduleCases;

test("decisions distinguish a shared bound, a gain and an open interval", () => {
  const {s} = M.inspect(samples.combined);
  assert.equal(s.methods.v0.gap, 808);
  assert.equal(s.methods.v0.gap_to_shared_upper, 0);
  assert.deepEqual(s.decision.bound_sources, ["v3", "screen"]);
  assert.equal(s.decision.method, "v0");
  assert.equal(s.methods.v0.penalty, 400);
  const ex = M.inspect(samples.exchange);
  assert.equal(ex.s.decision.improvement, 4874999);
  assert.deepEqual(M.entries(ex, "v3", "v0", "edits"), [0, 1, 998]);
  assert.equal(M.swap(ex, "v0", 998, 998).lack, 1000000);
  assert.equal(M.swap(ex, "v3", 1, null).delta, -5099999);
  const open = M.inspect(samples.open);
  assert.equal(open.s.decision.gap, 141);
  assert.equal(open.s.exit_code, 3);
  assert.equal(M.entries(open, "v0", "prior", "blocked").length, 60);
  assert.equal(M.entries(open, "v0", "prior", "calls").length, 9);
  assert.equal(M.entries(open, "v0", "prior", "withdrawn").length, 24);
  assert.equal(M.entries(open, "v0", "prior", "edits").length, 56);
});

// Independent oracle: recreate an entire plan and apply the model constraints.
// This never calls the UI ledger, penalty table, feasibility or person selector.
function oracle(p, rows) {
  const current = new Map();
  const minutes = p.staff.map(w => w.minutes), caps = p.capacity.slice();
  const blocked = new Set(p.blocked);
  let benefit = 0, funds = p.budget;
  for (const [j, w] of rows) {
    const {client, product, channel, region, minutes: used, gain, reserve} = p.offers[j];
    if (current.has(client) || blocked.has(client)) return null;
    current.set(client, [j, w]);
    if (channel === 0) {
      const employee = p.staff[w];
      if (!employee || employee.region !== region || !employee.skills.includes(product)) return null;
      minutes[w] -= used;
      if (minutes[w] < 0) return null;
    } else if (w !== null) return null;
    caps[channel]--;
    funds -= reserve;
    if (caps[channel] < 0 || funds < 0) return null;
    benefit += gain;
  }
  for (const [j, a] of p.prior) {
    const client = p.offers[j].client;
    if (blocked.has(client)) continue;
    const now = current.get(client);
    if (!now) benefit -= 600;
    else if (now[0] !== j) benefit -= 200;
    else if (now[1] !== a) benefit -= 50;
  }
  return benefit;
}

for (const [key, sample] of Object.entries(samples)) {
  test("exhaustive one-client swaps, all three schedules, all persons: " + key, () => {
    const ctx = M.inspect(sample);
    const p = ctx.p;
    for (const [k, rows] of Object.entries(sample.plans)) {
      const base = oracle(p, rows);
      assert.equal(base, ctx.s.methods[k].score);
      for (let i = 0; i < p.n; i++) {
        const remaining = rows.filter(pair => p.offers[pair[0]].client !== i);
        for (const j of [...ctx.offers[i], null]) {
          const x = M.swap(ctx, k, i, j);
          const scores = j === null ? [oracle(p, remaining)] :
            [null, ...p.staff.keys()].map(w => oracle(p, [...remaining, [j, w]])).filter(s => s !== null);
          assert.equal(x.ok, Boolean(scores.length));
          if (!x.ok) {
            assert.equal(x.delta, null);
            continue;
          }
          const schedule = x.after ? [...remaining, x.after] : remaining;
          const result = oracle(p, schedule);
          assert.equal(x.delta + base, result);
          if (!x.current) assert.equal(result, Math.max(...scores));
          else assert.equal(x.delta, 0);
        }
      }
    }
  });
}

test("individual checks cover released resources, negative scores, absence, ties and skills", () => {
  const p = {
    n: 2, blocked: [], prior: [[0, 1], [2, 0]], penalties: [600, 200, 50],
    offers: [
      {client: 0, region: 0, product: 0, channel: 0, reserve: 2, gain: -150, minutes: 12},
      {client: 0, region: 0, product: 2, channel: 0, reserve: 2, gain: 1, minutes: 20},
      {client: 1, region: 0, product: 0, channel: 0, reserve: 1, gain: 2, minutes: 12}
    ],
    budget: 3, capacity: [2, 0, 0],
    staff: [{minutes: 32, region: 0, skills: [0, 2]}, {minutes: 0, region: 0, skills: [0, 2]},
      {minutes: 60, region: 1, skills: [2]}, {minutes: 60, region: 0, skills: [1]}]
  };
  const rows = [[0, 0], [2, 0]];
  const ctx = {p, offers: [[0, 1], [2]], blocked: new Set(),
    books: {prior: {map: p.prior}, v0: {map: rows,
      totals: {reserve: 3, usage: [2, 0, 0], worker_minutes: [24, 0, 0, 0]}}}};
  const x = M.swap(ctx, "v0", 0, 1);
  assert.equal(x.ok, true);
  assert.equal(x.funds, 2);
  assert.equal(x.slots, 1);
  assert.equal(x.available[0], 20);
  assert.equal(x.worker, 0);
  assert.deepEqual(x.eligible, [0, 1]);
  assert.equal(x.fee, 200);
  assert.equal(x.currentFee, 50);
  assert.equal(x.delta, 1);
  assert.equal(x.delta, oracle(p, [x.after, rows[1]]) - oracle(p, rows));
  p.staff[0].minutes--;
  assert.equal(M.swap(ctx, "v0", 0, 1).ok, false);
  assert.throws(() => M.swap(ctx, "v0", 1, 0));
});

test("budget and cap floors, zero and already-full conditions", () => {
  const ctx = M.inspect(samples.exchange), c = ctx.s.recipe;
  const at = (a, b) => M.constraints(ctx, "v3", {...c, budget_pct: a, capacity_pct: b});
  assert.equal(at(100, 100).ok, true);
  assert.equal(at(99, 100).slack, -1010000);
  assert.deepEqual(at(100, 99).free, [-1, 987, 0]);
  assert.deepEqual(at(0, 0).capacity, [0, 0, 0]);
  assert.equal(at(0, 0).slack, -101000000);
  assert.throws(() => at(98.8, 100));
  assert.throws(() => M.constraints(ctx, "v3", {...c, seed: 13602}));
});

test("malformed data, changed labels or arithmetic, mixed schedules and invalid assignments", () => {
  for (const edit of [
    v => { v.summary.context.staff = 99; },
    v => { v.summary.context.base_budget++; },
    v => { v.summary.decision.method = "v3"; },
    v => { v.summary.decision.edits.push({}); },
    v => { v.summary.decision.bound_sources = []; },
    v => { v.summary.problem_sha256 = "<img>"; },
    v => { v.summary.methods.screen.changes.kept--; },
    v => { v.summary.methods.v3.price_upper = Number.MAX_SAFE_INTEGER + 1; },
    v => { v.summary.methods.v0.score++; },
    v => { v.summary.exit_code = 0; },
    v => { v.summary.disclaimer = ""; },
    v => { v.problem.budget++; },
    v => { v.problem.capacity[0]--; },
    v => { v.problem.penalties[0]--; },
    v => { v.problem.blocked.push(v.problem.blocked.at(-1)); },
    v => { v.problem.offers[0].gain = true; },
    v => { v.problem.offers[0].minutes--; },
    v => { v.problem.offers.push(v.problem.offers[0]); },
    v => { v.problem.staff[0].region = 1; },
    v => { v.plans.v3.push(v.plans.v3[0]); },
    v => { v.plans.screen[0][0] = false; },
    v => { v.plans.v0 = v.problem.prior; },
    v => { v.plans.v0.find(x => x[1] != null)[1] = 5; },
    v => { v.summary.signals.screen = "searched"; },
    v => { v.problem.offers[v.plans.v3[0][0]].reserve = 1e9; }
  ]) {
    const view = structuredClone(samples.open);
    edit(view);
    assert.throws(() => M.inspect(view), edit.toString());
  }
});

test("only allowed CLI arguments, exact method, fixed loopback origin and explicit opt-in", async () => {
  const c = samples.open.summary.recipe;
  for (const tweak of [{seed: true}, {seed: 13600}, {seed: 13700}, {scenario: "__proto__"},
    {scenario: "combined;extra"}, {profile: "smoke\n"}, {seconds: 31}, {seconds: -1},
    {capacity_pct: "100"}, {budget_pct: 0.9}, {path: "custom"}]) {
    assert.throws(() => M.command({...c, ...tweak}));
  }
  assert.equal(M.command(c), "python -m scheduling_app run --profile small --scenario combined" +
    " --seed 13603 --budget-pct 80 --capacity-pct 100 --seconds 0 --out runs/lich-13603-combined-small-80-100-0");
  let sent = 0;
  const noop = async () => { sent++; };
  for (const address of ["file:///index.html?local=1", "https://localhost.invalid/?local=1",
    "https://example.org/?local=1", "http://127.0.0.1/path", "http://localhost/?local=0"]) {
    await assert.rejects(M.submit(new URL(address), noop, c));
  }
  assert.equal(sent, 0);
  const local = new URL("http://localhost:8766/?local=1");
  for (const [ok, type, data] of [
    [false, "application/json", samples.open],
    [true, "text/html", samples.open],
    [true, "application/json", samples.exchange],
    [true, "application/json", {summary: samples.open.summary}]
  ]) {
    await assert.rejects(M.submit(local, async () => ({ok, headers: new Headers({"Content-Type": type}),
      text: async () => JSON.stringify(data)}), c));
  }
});

test("standalone page has only local assets and no executable HTML sinks", () => {
  const read = file => fs.readFileSync(path.join(__dirname, file), "utf8");
  const html = read("index.html");
  assert.match(html, /default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'/);
  assert.ok(html.includes(samples.exchange.summary.disclaimer));
  assert.doesNotMatch(html, /<script(?![^>]*src=)|\son\w+\s*=|\sstyle\s*=/i);
  assert.doesNotMatch(read("app.css"), /url\s*\(|@import|https?:/i);
  const assets = [...html.matchAll(/(?:src|href)="([^"]+)"/gu)].map(m => m[1]);
  assert.deepEqual(assets.filter(x => !x.startsWith("#")),
    ["./app.css", "./cases.js", "./model.js", "./app.js"]);
  for (const id of assets.filter(x => x.startsWith("#"))) assert.ok(html.includes('id="' + id.slice(1) + '"'));
  for (const file of ["app.js", "model.js", "cases.js"]) {
    assert.doesNotMatch(read(file), /innerHTML|outerHTML|insertAdjacentHTML|eval\s*\(|new Function|document\.write|XMLHttpRequest|https?:\/\//);
  }
  const css = read("app.css");
  assert.equal((css.match(/{/g) || []).length, (css.match(/}/g) || []).length);
  assert.match(css, /max-width:420px/);
});
