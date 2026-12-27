"use strict";
const {test} = require("node:test");
const assert = require("node:assert/strict");
const {fees, notice, methods, scenes, solveAll, score, checkInput} = require("../../docs/impact/solver.js");
const golden = require("../../impact/golden.json");
const clone = x => JSON.parse(JSON.stringify(x));
const ids = [8801,8802,8803];
const budgets = [0,4000,52000,768000,1536000,2304000,3072000,4608000,6144000];
const load = seed => require("../../docs/impact/examples/" + seed + ".json");
const after = seed => require("../../docs/impact/examples/" + seed + "-outcomes.json");

test("135 Python fixtures cover all decisions and 405 scores", () => {
  assert.equal(golden.length, ids.length * budgets.length * methods.length);
  for (const seed of ids) {
    const data = load(seed), outcomes = after(seed);
    const before = JSON.stringify([data,outcomes]);
    for (const budget of budgets) {
      const plans = solveAll(data, budget);
      for (const method of methods) {
        const expected = golden.find(r => r.seed===seed && r.budget===budget && r.method===method);
        const plan = plans[method];
        for (const key of ["actions","spend","projection"]) assert.equal(plan[key], expected[key]);
        const results = score(data, outcomes, plan);
        for (const s of scenes) assert.ok(Math.abs(results[s].score - expected.scores[s]) < 1e-5);
        assert.equal(results.null.score + plan.spend,0);
        assert.equal(results.null.realized + plan.spend,0);
        assert.equal(results.null.harmed,0);
        assert.equal(results.null.lift,0);
        assert.ok(Object.isFrozen(plan) && Object.isFrozen(results));
      }
    }
    assert.equal(before, JSON.stringify([data,outcomes]));
  }
});

// A third implementation enumerates all 3^n assignments, including ties and
// the option to spend less than the allowance. Integer rewards include costs.
function person(id,x,y) {
  const T = [0.5, 0.5+(x+4000)/100000, 0.5+(y+12000)/100000];
  const R = [0.5, 0.5+(y+4000)/100000, 0.5+(x+12000)/100000];
  return {id,margin:100000,T,R,t:[x,y],r:[y,x]};
}
function small(rows) {
  return {version:1, notice, seed:8801, budget:3072000,rows};
}
function oracle(rows,key,budget) {
  let best = {gain:-Infinity};
  for (let code=0; code<3**rows.length; ++code) {
    let j=code, gain=0, spend=0, actions="";
    for (const row of rows) {
      const a = j%3;
      actions+=a;
      j = Math.floor(j/3);
      spend+=fees[a];
      if(a) gain+=row[key][a-1];
    }
    if (spend<=budget && gain>best.gain) best={gain,spend,actions};
  }
  return best;
}
test("1,200 exact comparisons against independent enumeration with ties", () => {
  let code=9527;
  const draw=() => ((code = Math.imul(1664525,code)+1013904223>>>0) % 19)-9;
  for(let i=0; i<600; ++i){
    const data=small(Array.from({length:i%7+1},(_,j)=>person(j,draw(),draw())));
    const budget=(i%17)*4000+(i%3 ? 3999 : 0);
    const plans=solveAll(data,budget);
    for(const m of ["T","R"]){
      const proof=oracle(data.rows,m.toLowerCase(),budget);
      assert.equal(plans[m].projection,proof.gain);
      assert.equal(plans[m].spend,proof.spend);
      assert.equal(plans[m].actions,proof.actions);
    }
  }
});
test("a client cannot get two offers when one would displace the best", () => {
  const d=small([person(1,11000,32000),person(2,1500,-2000)]);
  const p=solveAll(d,12000);
  assert.equal(p.T.actions,"20");
  assert.equal(p.ratio.actions,"11");
  assert.equal(p.T.projection-p.ratio.projection,19500);
  assert.equal(solveAll(d,16000).T.actions,"21");
});
test("unsafe or incompatible numbers, mismatched rows and altered plans are rejected", () => {
  const d=load(8801);
  for(const b of [true,NaN,-1,0.5,Infinity,6144001,"4000"]) assert.throws(()=>solveAll(d,b));
  for(const mutate of [
    z=>z.notice="", z=>z.version=true, z=>z.rows.pop() && z.rows.push(z.rows[0]),
    z=>z.rows[0].id=false,z=>z.rows[0].margin=NaN, z=>z.rows[0].T[0]=-1,
    z=>z.rows[0].r[0]+=2, z=>z.rows[0].future=[0,1,0],
  ]) {
    const data=clone(d);
    mutate(data);
    assert.throws(()=>checkInput(data));
  }
  const plan=solveAll(d,3072000).T;
  assert.throws(()=>score(d,after(8802),plan));
  assert.throws(()=>score(d,after(8801),{...plan,actions:"0".repeat(d.rows.length)}));
  const z=clone(after(8801));
  z.rows[0].u=1;
  assert.throws(()=>score(d,z,plan));
});

