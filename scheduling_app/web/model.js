"use strict";
// Recount projected integer ledgers. Only Python verifies the large proof integers.
globalThis.ScheduleModel = (() => {
  const methods = ["v0", "v3", "screen"];
  const products = ["P02", "P03", "P04"];
  const channels = ["call", "sms", "app"];
  const scenarios = {
    initial: [100, 0, 0], exchange: [100, 0, 0], steady: [100, 0, 0],
    absence: [100, 1, 0], withdrawals: [100, 0, 10],
    contraction: [75, 0, 0], combined: [80, 1, 6]
  };
  const disclaimer = "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận";
  const unit = "đồng dự báo trong 30 ngày";
  const list = n => Array.from({length: n}, (_, i) => i);
  const sum = a => a.reduce((x, y) => x + y, 0);
  const own = (obj, key) => Object.prototype.hasOwnProperty.call(obj, key);

  function check(ok) {
    if (!ok) throw new Error("Dữ liệu không khớp lịch hoặc sai định dạng.");
  }
  function int(x, lo, hi) {
    check(Number.isSafeInteger(x) && x >= lo && x <= hi);
  }
  function array(a, lo, hi = lo) {
    check(Array.isArray(a) && a.length >= lo && a.length <= hi);
  }
  function keys(a, set) {
    check(a && typeof a === "object" && !Array.isArray(a) &&
          Object.keys(a).length === set.length && set.every(k => own(a, k)));
  }
  function equal(a, b) {
    if (a === b) return;
    if (Array.isArray(b)) {
      array(a, b.length);
      b.forEach((x, i) => equal(a[i], x));
    } else {
      check(b && typeof b === "object");
      keys(a, Object.keys(b));
      for (const k of Object.keys(b)) equal(a[k], b[k]);
    }
  }
  function ordered(a, max, minLength = 0) {
    array(a, minLength, max);
    a.forEach((x, i) => int(x, i ? a[i - 1] + 1 : 0, max - 1));
  }
  function recipe(c) {
    keys(c, ["profile", "scenario", "seed", "seconds", "budget_pct", "capacity_pct"]);
    check(["smoke", "small"].includes(c.profile) && typeof c.scenario === "string" &&
          own(scenarios, c.scenario));
    int(c.seed, 13601, 13699);
    int(c.seconds, 0, 30);
    int(c.budget_pct, 0, 100);
    int(c.capacity_pct, 0, 100);
    return c;
  }
  function limits(context, c) {
    recipe(c);
    return {
      budget: Math.floor(context.base_budget * c.budget_pct / 100),
      capacity: context.base_capacity.map(v => Math.floor(v * c.capacity_pct / 100))
    };
  }
  function qualified(person, o) {
    return person.region === o.region && person.skills.includes(o.product);
  }
  function event(before, after, withdrawn) {
    if (!before) return after ? "added" : "idle";
    if (withdrawn) return "withdrawn";
    if (!after) return "dropped";
    if (before[0] !== after[0]) return "changed";
    return before[1] === after[1] ? "kept" : "moved";
  }
  function cost(kind) {
    return kind === "dropped" ? 600 : kind === "changed" ? 200 : kind === "moved" ? 50 : 0;
  }
  function same(a, b) {
    return a === b || Boolean(a && b && a[0] === b[0] && a[1] === b[1]);
  }
  function action(p, pair) {
    if (!pair) return null;
    const [offer, worker] = pair;
    const o = p.offers[offer];
    return {offer, worker, product: products[o.product], channel: channels[o.channel]};
  }

  function ledger(p, rows, blocked, old = null) {
    array(rows, 0, p.n);
    const map = Array(p.n).fill(null), usage = [0, 0, 0], worker_minutes = p.staff.map(() => 0);
    const changes = {kept: 0, dropped: 0, added: 0, changed: 0, moved: 0, withdrawn: 0};
    let gross = 0, reserve = 0, penalty = 0, prev = -1;
    for (const row of rows) {
      array(row, 2);
      const [j, w] = row;
      int(j, prev + 1, p.offers.length - 1);
      prev = j;
      const o = p.offers[j];
      check(!map[o.client] && (!old || !blocked.has(o.client)));
      map[o.client] = row;
      if (o.channel === 0) {
        int(w, 0, p.staff.length - 1);
        check(qualified(p.staff[w], o));
        worker_minutes[w] += o.minutes;
        check(worker_minutes[w] <= (old ? p.staff[w].minutes : 60));
      } else check(w === null);
      gross += o.gain;
      reserve += o.reserve;
      usage[o.channel]++;
    }
    if (old) {
      check(reserve <= p.budget && usage.every((x, i) => x <= p.capacity[i]));
      map.forEach((pair, i) => {
        const kind = event(old[i], pair, blocked.has(i));
        if (kind !== "idle") changes[kind]++;
        penalty += cost(kind);
      });
    }
    return {map, totals: {score: gross - penalty, gross, reserve, penalty, contacts: rows.length,
      usage, minutes: sum(worker_minutes), worker_minutes, changes}};
  }

  function inspect(view, requested = null) {
    keys(view, ["summary", "problem", "plans"]);
    const {summary: s, problem: p, plans} = view;
    keys(s, ["version", "unit", "disclaimer", "problem_sha256", "signals", "degraded", "exit_code",
      "recipe", "context", "decision", "methods"]);
    check(s.version === "dispatch-case-1" && s.disclaimer === disclaimer && s.unit === unit);
    check(typeof s.problem_sha256 === "string" && /^[a-f0-9]{64}$/.test(s.problem_sha256));
    const c = recipe(s.recipe), ex = c.scenario === "exchange";
    if (requested) equal(c, requested);
    const n = c.profile === "smoke" ? 80 : 1000;
    const count = n === 80 ? 4 : 8;
    keys(p, ["n", "budget", "capacity", "staff", "offers", "blocked", "prior", "penalties"]);
    check(p.n === n);
    array(p.staff, count);
    array(p.offers, 0, 9 * n);
    equal(p.penalties, [600, 200, 50]);
    ordered(p.blocked, n);
    const [, drop, ratio] = scenarios[c.scenario];
    check(p.blocked.length === Math.floor(ratio * n / 100));
    const blocked = new Set(p.blocked), absent = [];
    p.staff.forEach((w, i) => {
      keys(w, ["region", "minutes", "skills"]);
      int(w.region, 0, 3);
      ordered(w.skills, 3, 1);
      if (w.minutes === 0) absent.push(i);
      else check(w.minutes === 60);
    });
    check(absent.length === drop);
    const clients = list(n), offers = clients.map(() => []);
    p.offers.forEach((o, j) => {
      keys(o, ["client", "product", "region", "minutes", "channel", "gain", "reserve"]);
      int(o.client, 0, n - 1);
      int(o.region, 0, 3);
      int(o.product, 0, 2);
      int(o.channel, 0, 2);
      int(o.gain, -1e9, 1e9);
      int(o.reserve, 0, 1e9);
      check(o.minutes === (o.channel === 0 ? 12 + 4 * o.product : 0));
      check(o.channel === 0 || o.product !== 2);
      const group = offers[o.client];
      for (const k of group) {
        const v = p.offers[k];
        check(o.region === v.region && (o.product !== v.product || o.channel !== v.channel));
      }
      group.push(j);
    });

    const history = !(ex || c.scenario === "initial");
    const old = ledger(p, p.prior, blocked);
    check(history || !p.prior.length);
    const base = {
      base_budget: ex ? 101 * (1000000 + (c.seed - 13601) * 1000) : 1650 * n,
      base_capacity: ex ? [1, n - 1, 0] : [10, 15, 17].map(x => Math.floor(n * x / 100))
    };
    const current = limits(base, c);
    equal(p.budget, current.budget);
    equal(p.capacity, current.capacity);
    check(old.totals.reserve <= base.base_budget &&
          old.totals.usage.every((x, i) => x <= base.base_capacity[i]));
    equal(s.context, {n, staff: count, offers: p.offers.length, blocked: blocked.size, absent,
      ...base, ...current, prior_contacts: p.prior.length, prior_score: history ? old.totals.score : null});

    keys(plans, methods);
    keys(s.methods, methods);
    const books = {prior: old};
    for (const k of methods) {
      books[k] = ledger(p, plans[k], blocked, old.map);
      const {upper, price_upper} = s.methods[k];
      int(upper, books[k].totals.score, Number.MAX_SAFE_INTEGER - 1e13);
      int(price_upper, upper, Number.MAX_SAFE_INTEGER);
    }
    check(books.v3.totals.score >= books.v0.totals.score);
    const score = Math.max(...methods.map(k => books[k].totals.score));
    const upper = Math.min(...methods.map(k => s.methods[k].upper));
    check(upper >= score);
    const tied = methods.filter(k => books[k].totals.score === score);
    const bound_sources = methods.filter(k => s.methods[k].upper === upper);
    const method = tied[0];
    const diff = k => clients.filter(i => !same(books.v0.map[i], books[k].map[i]));
    for (const k of methods) {
      const m = s.methods[k], a = books[k].totals;
      equal(m, {...a, upper: m.upper, price_upper: m.price_upper, gap: m.upper - a.score,
        gap_to_shared_upper: upper - a.score, delta_vs_v0: a.score - books.v0.totals.score,
        changed_vs_v0: diff(k).length});
    }
    const edits = diff(method).map(client => ({
      client, before: action(p, books.v0.map[client]), after: action(p, books[method].map[client])
    }));
    equal(s.decision, {method, tied, score, upper, gap: upper - score, bound_sources, edits,
      improvement: score - books.v0.totals.score, affected: edits.length});
    keys(s.signals, ["v3", "screen"]);
    const signals = s.signals;
    check(["complete", "timeout", "degraded"].includes(signals.v3) &&
          ["screened", "searched", "disabled", "timeout"].includes(signals.screen));
    check(typeof s.degraded === "boolean" && (signals.v3 !== "degraded" || s.degraded));
    check(c.seconds ? signals.screen !== "disabled" : signals.screen !== "searched");
    if (signals.screen === "screened" || !c.seconds) equal(plans.screen, plans.v0);
    if (!c.seconds && signals.screen !== "screened") equal(s.methods.screen, s.methods.v0);
    if (signals.screen === "screened") check(s.methods.screen.gap === 0);
    const interrupted = Object.values(signals).includes("timeout");
    check(s.exit_code === (interrupted ? 7 : (upper > score || s.degraded ? 3 : 0)));
    return {s, p, books, clients, offers, blocked, history};
  }

  function entries(ctx, method, ref, kind = "all", query = "") {
    check(methods.includes(method) && ["prior", "v0"].includes(ref));
    const {clients, books, blocked} = ctx, selected = books[method].map;
    const from = books[ref].map;
    return clients.filter(i => {
      if (query && String(i) !== query) return false;
      const type = event(from[i], selected[i], blocked.has(i));
      if (kind === "edits") return !same(from[i], selected[i]);
      if (kind === "blocked") return blocked.has(i);
      if (kind === "active") return Boolean(selected[i]);
      if (kind === "calls") return selected[i]?.[1] != null;
      return kind === "all" || type === kind;
    });
  }

  function constraints(ctx, method, draft) {
    const {s} = ctx;
    const sameCase = ["seed", "profile", "scenario"].every(k => s.recipe[k] === draft[k]);
    check(sameCase && methods.includes(method));
    const bound = limits(s.context, draft);
    const t = s.methods[method];
    const slack = bound.budget - t.reserve;
    const free = bound.capacity.map((max, i) => max - t.usage[i]);
    return {...bound, slack, free, ok: Math.min(slack, ...free) >= 0};
  }

  // Release this client's assignment only. Preserve all other assignments and old fees.
  function swap(ctx, method, i, j) {
    const {p, blocked, books} = ctx;
    check(methods.includes(method));
    int(i, 0, p.n - 1);
    if (j !== null) check(ctx.offers[i].includes(j));
    const book = books[method], t = book.totals;
    const before = books.prior.map[i], now = book.map[i], next = p.offers[j];
    const current = now && p.offers[now[0]];
    const funds = p.budget - t.reserve + (current?.reserve ?? 0);
    const available = p.staff.map((w, k) => w.minutes - t.worker_minutes[k] +
      (now?.[1] === k ? current.minutes : 0));
    const eligible = next?.channel === 0 ?
      list(p.staff.length).filter(k => qualified(p.staff[k], next)) : [];
    const workers = eligible.filter(k => available[k] >= next.minutes);
    const worker = next?.channel !== 0 ? null : [
      now?.[0] === j ? now[1] : null, before?.[0] === j ? before[1] : null, ...workers
    ].find(k => workers.includes(k));
    const slots = next ? p.capacity[next.channel] - t.usage[next.channel] +
      Number(current?.channel === next.channel) : null;
    const lack = Math.max(0, (next?.reserve ?? 0) - funds);
    const forbidden = blocked.has(i) && Boolean(next);
    const ok = !forbidden && !lack && slots !== 0 && worker !== undefined;
    const fee = pair => cost(event(before, pair, blocked.has(i)));
    const after = ok && next ? [j, worker] : null;
    const delta = ok ? (next?.gain ?? 0) - fee(after) - (current?.gain ?? 0) + fee(now) : null;
    return {ok, after, lack, slots, funds, eligible, available, worker, forbidden, delta,
      fee: ok ? fee(after) : null, currentFee: fee(now), current: (now?.[0] ?? null) === j};
  }

  // The external DP result applies only to this exact, ordered, projected view.
  // Fail closed when Web Crypto is unavailable (e.g. an insecure HTTP origin).
  async function originalOpen(view) {
    try {
      if (view.summary.problem_sha256 !== "46b525b89a2f8c6580f7a8f812fed71b0f4659a4ac45824f237fb72bbd62591b") {
        return false;
      }
      const bytes = new TextEncoder().encode(JSON.stringify(view));
      const digest = await globalThis.crypto.subtle.digest("SHA-256", bytes);
      const hex = Array.from(new Uint8Array(digest), x => x.toString(16).padStart(2, "0")).join("");
      return hex === "3ea195acd797f41731109b6ac5ce01e4ae40f3ab975845b201eb870f3aec0593";
    } catch {
      return false;
    }
  }

  function command(c) {
    recipe(c);
    return "python -m scheduling_app run --profile " + c.profile + " --scenario " + c.scenario +
      " --seed " + c.seed + " --budget-pct " + c.budget_pct + " --capacity-pct " + c.capacity_pct +
      " --seconds " + c.seconds + " --out runs/lich-" + c.seed + "-" + c.scenario + "-" +
      c.profile + "-" + c.budget_pct + "-" + c.capacity_pct + "-" + c.seconds;
  }
  function local(location) {
    return ["127.0.0.1", "localhost", "[::1]"].includes(location.hostname) &&
      ["http:", "https:"].includes(location.protocol) &&
      new URLSearchParams(location.search).get("local") === "1";
  }
  async function submit(location, send, input, signal) {
    check(local(location));
    const c = {...recipe(input)};
    const reply = await send("/api/scheduling/run", {
      method: "POST", mode: "same-origin", credentials: "same-origin", redirect: "error",
      cache: "no-store", signal, body: JSON.stringify(c),
      headers: {"Content-Type": "application/json", "X-RDL-Request": "schedule"}
    });
    check(reply.ok && /^application\/json(?:;|$)/i.test(reply.headers.get("content-type")));
    const raw = await reply.text();
    check(raw.length < 4 * 1024 * 1024);
    return inspect(JSON.parse(raw), c);
  }
  return {methods, products, scenarios, inspect, event, cost, same, recipe, command,
    entries, constraints, swap, local, submit, originalOpen};
})();
