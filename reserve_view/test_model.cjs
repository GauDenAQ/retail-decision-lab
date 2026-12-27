"use strict";
// Offline numeric checks, including every available comparison and calibration option.
// Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận
const {test} = require("node:test");
const assert = require("node:assert/strict");
const {readFileSync} = require("node:fs");
const {join} = require("node:path");
const {runInNewContext} = require("node:vm");
const api = require("./model.js");
const data = JSON.parse(JSON.stringify(runInNewContext(
  readFileSync(join(__dirname,"data.js"), "utf8") + "\nRESERVE_DATA"
)));
const {dry, rules}=data;
const near = (a,b,eps=1e-7) => assert.ok(Number.isFinite(a) && Math.abs(a-b) < eps, a+" ≠ "+b);
const clone = x => JSON.parse(JSON.stringify(x));

test("Đúng bản diễn tập và 15 nhánh, hai cổng tắt", () => {
  assert.equal(api.validate(data),true);
  assert.equal(dry.cases.length,10);
  assert.equal(api.methods.length,15);
  assert.equal(dry.gates.risk.status,"DISABLED");
  assert.equal(dry.gates.economic.status,"DISABLED");
  if (!data.approved) assert.throws(()=>api.select(data,"approved"));
  for (const k of ["NaN", "4.2", "0", "11", "__proto__"]) assert.throws(()=>api.select(data,k));
  assert.throws(()=>api.pair(dry,"keep","keep","score"));
  assert.throws(()=>api.pair(dry,"invalid","scalar","score"));
  assert.throws(()=>api.pair(dry,"conditional","scalar","__proto__"));
});

test("So mọi cặp ở bốn cách tính điểm, không đổi ES của từng phương án", () => {
  for (const source of ["dry", ...dry.cases.map((_,i)=>String(i+1))]) {
    const panel=api.select(data,source);
    for (const a of api.methods) {
      for (const b of api.methods) {
        if (a===b) continue;
        for (const scene of Object.keys(api.scenes)) {
          const out=api.pair(panel,a,b,scene);
          near(out.delta.score,out.delta.net-out.delta.loss-out.delta.fee);
          near(out.delta.tail,panel.methods[a].aux_es95_k-panel.methods[b].aux_es95_k);
          near(out.delta.score,-api.pair(panel,b,a,scene).delta.score);
          const p=api.plot(panel,a,b,scene);
          assert.ok(p.points.every(d=>d.x >= 0 && d.x <= p.xMax && d.y >= p.yMin && d.y <= p.yMax));
          assert.ok(p.points.find(d=>d.key===a) && p.points.find(d=>d.key===b));
          assert.equal(new Set(p.points.map(d=>d.key)).size,p.points.length);
        }
      }
    }
  }
});

test("Ví dụ tiền tệ, đảo dấu rủi ro và không trừ EL hai lần", () => {
  const main=api.pair(dry,"conditional","scalar","score");
  near(main.delta.score,103.506842990497);
  near(main.delta.tail,349.841744347504);
  assert.ok(main.delta.fee < 0 && main.delta.net > 0);
  const cost=api.pair(dry,"conditional","reference","score");
  assert.ok(cost.delta.score < 0 && cost.delta.tail < 0 && cost.delta.net < 0);
  const fallback=api.ledger(dry.methods.keep,"score");
  assert.equal(fallback.net,0);
  assert.equal(fallback.score,-3300);
  const best=api.pair(dry,"conditional_02","saturation","score");
  assert.equal(best.delta.tail,0);
  near(best.delta.score,0);
});

test("80 dãy hiệu chỉnh, sát điểm dừng, phương án lùi và điểm dự báo", () => {
  let fallbacks=0;
  for (let i=1;i<=10;i++) {
    for (const family of api.families) {
      for (const level of ["02","03","04","05"]) {
        const p=api.path(data,i,family,level);
        const rows=p.visited;
        const kept=rows.filter(d=>d.state==="pass");
        assert.equal(kept.length,p.trace.passed);
        assert.ok(kept.every(d=>d.count <= p.trace.cutoff));
        if (kept.length < 21) {
          assert.ok(rows[kept.length].count > p.trace.cutoff);
          assert.ok(rows.slice(kept.length+1).every(d=>d.count===null));
        }
        const permitted=[...kept,p.safe];
        const top=Math.max(...permitted.map(d=>d.value));
        assert.equal(permitted.find(d=>d.value===top).key,p.trace.selected);
        if (p.selected<0) fallbacks++;
        assert.equal(p.safe.active,p.selected<0);
      }
    }
  }
  assert.ok(fallbacks>0);
  assert.throws(()=>api.path(data,0,"scalar","05"));
  assert.throws(()=>api.path(data,10,"candidate","05"));
});

test("Đuôi trái theo tổ hợp nguyên. Sai một lượt 38 sang 39 đủ đóng cổng", () => {
  let sum=0n, coeff=1n;
  for (let j=0;j<=100;j++) {
    sum+=coeff*19n**BigInt(1000-j);
    coeff=coeff*BigInt(1000-j)/BigInt(j+1);
    near(api.probability(j),Number(sum*10n**15n / 20n**1000n)/1e15,1e-12);
    assert.equal(sum*20n<=20n**1000n,j<=38);
  }
  const x=api.gates(rules,38,38,4,50);
  assert.equal(x.second,"PASS");
  near(x.lower,4-1.646380345427535*50/Math.sqrt(1000));
  for (const [a,b] of [[38,39],[39,0],[0,1000],[1000,1000]]) {
    const y=api.gates(rules,a,b,10000,10);
    assert.equal(y.first,false);
    assert.equal(y.lower,null);
    assert.equal(y.second,"NOT_OPENED");
  }
  assert.equal(api.gates(rules,0,0,0,1).second,"FAIL");
  assert.equal(api.gates(rules,0,0,rules.t,Math.sqrt(1000)).second,"FAIL");
  assert.equal(api.gates(rules,0,0,100,0).second,"ZERO_VARIANCE");
  assert.equal(api.gates(rules,0,0,-1,10).second,"FAIL");
});

test("Từ chối số đếm ngoài miền, số mũ, mẫu trống và số không hữu hạn", () => {
  for (const count of [true,1.5,-1,1001,NaN,Infinity]) assert.throws(()=>api.gates(rules,count,38,10,1));
  for (const sd of [-1,Infinity,"5",1e9]) assert.throws(()=>api.gates(rules,0,0,10,sd));
  for (const raw of ["", " ", "NaN", "0,1,2", "1e2", "2%", "1.00.000", "1 000"]) assert.throws(()=>api.parse(raw));
  near(api.parse(" -3,75 "),-3.75);
  near(api.parse("+0.1"),.1);
});

test("Dữ liệu sai bằng chứng, sai điểm hoặc mở cổng quá sớm bị chặn", () => {
  for (const edit of [
    d=>d.rules.risk++,
    d=>d.dry.gates.risk.status="PASS",
    d=>d.dry.methods.conditional.score++,
    d=>d.dry.methods.scalar.aux_el_over=1.2,
    d=>d.dry.cases.pop(),
    d=>d.dry.cases[0].plans[0].upper=-99999,
    d=>d.dry.cases[0].traces.conditional["05"].passed=0,
    d=>d.dry.cases[0].traces.scalar["05"].selected="saturation",
    d=>d.approved=clone(d.dry),
  ]) {
    const d=clone(data);
    edit(d);
    assert.throws(()=>api.validate(d));
  }
});
