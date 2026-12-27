"use strict";
const test = require("node:test");
const assert = require("node:assert/strict");
const {average,ranking} = require("./model.js");
const html = require("node:fs").readFileSync(require("node:path").join(__dirname,"../docs/roster/index.html"), "utf8");
const {rows, limits} = JSON.parse(html.match(/const data=(\{.+\});/)[1]);
const winners = (n,d) => ranking(rows,n,d).filter(r=>r.best).map(r=>r.j);
test("Both exact ties and every slider position", () => {
  assert.deepEqual(winners(...limits[0]),[1,2]);
  assert.deepEqual(winners(...limits[1]),[0,1]);
  for(let n=0;n<=1000;n++) {
    assert.deepEqual(winners(n,1000), [n<=135?2:n<=577?1:0]);
  }
  assert.deepEqual(ranking(rows,1,5).map(r=>r.value),[566.34,609.12,591.9]);
});
test("Drill down on the same 20 days for each delta", () => {
  const means = average(rows);
  assert.deepEqual(means[4][1],[468.6,1.9,279.5,0]);
  for(let i=0;i<20;i++) for(const delta of average(rows,i))
    for(const [on,late,pending,long] of delta) {
      assert.equal(on+late+pending,750);
      assert.ok(long <= on+late);
    }
  for(const delta of means) {
    assert.equal(delta.map(r=>r[0]).sort((a,b)=>a-b)[1],delta[1][0]);
  }
});
test("Out of scope", () => {
  for(const arg of [-1,NaN,1.5,11]) assert.throws(()=>ranking(rows,arg,10), RangeError);
  for(const arg of [20,-2]) assert.throws(()=>average(rows,arg),RangeError);
});
