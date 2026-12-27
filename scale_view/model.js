"use strict";

// Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận
const Scale = (() => {
  const notice = "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận";
  const stages = [
    {n:100000, count:30, seconds:180, memory:512, disk:16},
    {n:1000000, count:3, seconds:600, memory:768, disk:32},
    {n:10000000, count:1, seconds:7200, memory:1024, disk:128}
  ];
  const dev = [[1000,250], [20000,10000], [50000,10000]];
  const approved = "5d5a7e7bc2b64476a3e2b695e2e54bc07cd9e3d75fa2f68d0b4c4007382b6d96";
  const valid = value => { if (!value) throw new Error("Tệp số liệu không khớp giao thức P01."); };
  const count = x => Number.isSafeInteger(x) && x >= 0;
  const positive = x => Number.isFinite(x) && x > 0;
  const sum = array => array.reduce((a,b) => a + b, 0);
  function gap(lower, upper) {
    const g0 = upper.v0 - lower.v0, g1 = upper.nested - lower.pooled;
    valid(count(g0) && count(g1));
    const gain = lower.pooled - lower.v0, cut = upper.v0 - upper.nested;
    const enough = 5n * BigInt(g1) <= 4n * BigInt(g0);
    return {g0,g1,gain,cut,enough,hit:g0 > 0 && enough && gain >= 0,
      improvement:lower.v0 ? 100 * gain / lower.v0 : null,
      change:g0 ? 100 * ((g0-g1) / g0) : null};
  }
  function means(group) {
    const ratios = group.rows.map(r=>gap(r.lower,r.upper));
    const avg = key => ratios.some(r=>r[key] === null) ? null :
      sum(ratios.map(r=>r[key]))/ratios.length;
    return {hits:ratios.filter(r=>r.hit).length, improvement:avg("improvement"), change:avg("change")};
  }
  function precision(group,row) {
    // Whole ticks exceed JS safe integers in the largest case. Round outwards
    // to 1e-9 percentage points only after taking the two extreme ratios.
    valid(Array.isArray(row.ticks) && row.ticks.length === 2);
    const names = ["v0","pooled"], slots = sum(cap(group.n).slice(0,3));
    const [a,b] = row.ticks.map((x,i) => {
      valid(typeof x === "string" && /^[1-9][0-9]{0,19}$/.test(x) &&
        BigInt(x)/1000000n === BigInt(row.lower[names[i]]));
      return BigInt(x);
    });
    const [ca,cb] = names.map(k=>BigInt(slots-sum(row.slack[k].slice(0,3))));
    const floor = (v,d) => v/d - (v%d < 0n ? 1n : 0n);
    const scale = 100n*10n**9n;
    const lo = floor((b-a-ca)*scale,a+ca), hi = -floor((a-b-cb)*scale,a);
    valid(lo <= hi && [lo,hi].every(x => Number.isSafeInteger(Number(x))));
    return [Number(lo)/1e9,Number(hi)/1e9];
  }
  function walk(group,row) {
    const steps = row.steps;
    valid(Array.isArray(steps) && steps.length === group.n/group.block);
    const path = [0];
    let highest = 0, lowest = 0, negative = 0;
    steps.forEach((v,i)=>{
      valid(Number.isSafeInteger(v) && Number.isSafeInteger(path[i]+v));
      path.push(path[i]+v);
      if (v > steps[highest]) highest = i;
      if (v < steps[lowest]) lowest = i;
      if (v < 0) negative++;
    });
    valid(path.at(-1) === row.g0-row.g1);
    return {path,highest:highest+1,lowest:lowest+1,negative};
  }
  function cap(n) {
    return [6,15,22].map(k => Math.floor(n*k/100)).concat(2500*n);
  }
  function block(group, row, i) {
    const end = group.block*i;
    valid(count(i) && i > 0 && end <= group.n);
    return {first:end-group.block+1, end, capacity:cap(end),
      stops:row.stopped.filter(stop => stop[0] === i)};
  }
  // Exact one-sided tail at the null boundary. Convert to Number only for display.
  function choose(n,k) {
    let v = 1n;
    for (let i=1n; i<=BigInt(k); i++) v = v * (n-i+1n) / i;
    return v;
  }
  const half = 2n ** 61n, total = choose(2n*half,30);
  const terms = Array.from({length:31}, (_,i) => choose(half,i) * choose(half,30-i));
  function gate(h) {
    valid(count(h) && h <= 30);
    const num = terms.slice(h).reduce((a,b) => a+b,0n);
    // Both binomial coefficients exceed Number.MAX_VALUE. Divide as integers first.
    const scale = 10n**28n;
    const p = Number((num*scale + total/2n)/total)/1e28;
    return {pass:h >= 20 && 20n*num <= total, p};
  }
  function checkRow(group, row, stage) {
    const {lower:l,upper:u,free_blocks:v,free_max:m} = row;
    const blocks = group.n/group.block;
    for (const val of [l.v0,l.pooled,l.free,u.v0,u.nested,u.shared]) {
      valid(count(val) && val <= group.n * 10000000);
    }
    const calc = gap(l,u);
    valid(row.g0 === calc.g0 && row.g1 === calc.g1 && row.hit === calc.hit);
    valid(count(v) && v < blocks && m.length === 4 && m.every(count) && Boolean(v) === m.some(Boolean));
    for (const policy of ["prefix","final"]) {
      const a = row[policy], prefix = policy === "prefix";
      const methods = prefix && v ? ["v0","pooled"] : ["v0","pooled","free"];
      const best = Math.max(...methods.map(k => l[k]));
      const limit = Math.min(u.v0, u.shared, prefix ? u.nested : Infinity);
      valid(methods.includes(a.winner) && l[a.winner] === best && a.lower_vnd === best &&
            a.upper_vnd === limit && a.gap_vnd === limit-best && best <= limit);
    }
    valid(row.loss[0] === Math.max(0,row.final.lower_vnd-row.prefix.upper_vnd) &&
          row.loss[1] === row.final.upper_vnd-row.prefix.lower_vnd);
    const maxima = cap(group.n), initial = cap(group.block);
    valid(m.every((v,j) => v <= maxima[j]-initial[j]) && m[3]%50 === 0);
    const seen = new Set();
    for (const [i,name,code,rounds] of row.stopped) {
      valid(count(i) && i >= 1 && i <= blocks && ["v0","pooled","free"].includes(name));
      valid([1,2].includes(code) && count(rounds) && rounds <= 25 && !seen.has(i+name));
      seen.add(i+name);
    }
    for (const k of ["v0","pooled","free"]) {
      const s = row.search_codes[k], slack = row.slack[k];
      valid(s.length === 4 && s.every(count) && sum(s) === blocks);
      for (const code of [1,2]) valid(s[code] === row.stopped.filter(r => r[1]===k && r[2]===code).length);
      valid(slack.length === 4 && slack.every((v,j) => count(v) && v <= maxima[j]) && slack[3]%50 === 0);
      valid(sum(maxima.slice(0,3))-sum(slack.slice(0,3)) <= Math.min(group.n,row.edges));
      if (k === "free") valid(m.every((value,j)=>value <= maxima[j]-slack[j]));
    }
    valid(count(row.edges) && row.edges <= 18*group.n && count(row.attempts) && row.attempts >= 1);
    valid(positive(row.elapsed) && row.elapsed <= stage.seconds && positive(row.peak) && row.peak <= stage.memory);
    valid(count(row.bytes) && count(row.temp) && Math.min(row.bytes,row.temp) > 0 &&
          row.bytes + row.temp <= stage.disk*2**20 && typeof row.complete === "boolean");
    valid(row.cpu === null || (Number.isFinite(row.cpu) && row.cpu >= 0));
    valid(row.parts.length === 5 && row.parts.every(x => Number.isFinite(x) && x >= 0) &&
          Math.abs(sum(row.parts)-row.elapsed) < 1e-7);
  }
  function validate(data) {
    const units = data.units;
    valid(data.schema === 1 && data.notice === notice && units.bounds === "VND" && units.money === "VND" &&
          units.memory === "MiB" && units.disk === "bytes" && units.time === "seconds" &&
          units.rows === "profiles" && units.capacity.join(",") === "call,sms,app,VND");
    for (const mode of ["development","reviewed"]) {
      const source = data[mode], dry = mode === "development";
      if (source === null && !dry) continue;
      valid(/^[\da-f]{64}$/.test(source.digest));
      valid(dry ? source.groups.length === 3 && positive(source.command) && !("primary" in source) :
        source.groups.length >= 1 && source.groups.length <= 3);
      const extended = !dry && source.digest === approved;
      if (extended) {
        valid(source.groups.length === 3 && Object.keys(source.receipts).length === 4);
        for (const file of ["10m-independent.json","scale-10m.json","extended_cases.csv","extended_claims.json"]) {
          valid(/^[\da-f]{64}$/.test(source.receipts[file]));
        }
      } else valid(!("receipts" in source));
      source.groups.forEach((group, i) => {
        const stage = stages[i];
        const [n,b] = dry ? dev[i] : [stage.n,10000];
        valid(group.n === n && group.block === b && group.rows.length === (dry ? 3 : stage.count));
        group.rows.forEach((row,j) => {
          valid(dry ? row.seed === [17,42,59][j] : !("seed" in row));
          checkRow(group,row,stage);
          if (extended) {
            precision(group,row);
            walk(group,row);
          } else valid(!("ticks" in row) && !("steps" in row));
        });
      });
      if (!dry) {
        const rows = source.groups[0].rows, p = source.primary;
        const h = rows.filter(r=>r.hit).length, exact = gate(h);
        valid(h === p.hits && p.zero === rows.filter(r=>r.g0 === 0).length &&
              typeof p.p_value === "number" && Math.abs(exact.p-p.p_value) < 1e-14 &&
              exact.pass === p.confirmed && /^[\da-f]{64}$/.test(source.head) &&
              /^[\da-f]{64}$/.test(source.registration));
      }
    }
  }
  return {notice, stages, validate, gap, gate, block, cap, means, precision, walk};
})();
if (typeof module !== "undefined") module.exports = Scale;
