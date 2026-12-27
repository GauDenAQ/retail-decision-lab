"use strict";
const assert = require("node:assert/strict");
const fs=require("node:fs");
const path=require("node:path");
const test=require("node:test");
const vm=require("node:vm");
const read = name => fs.readFileSync(path.resolve(__dirname, "..",name),"utf8").replaceAll("\r\n","\n");
const html = read("docs/replay/index.html");
const book=JSON.parse(html.match(/application\/json">([^<]+)<\/script>/)[1]);
const snapshot=JSON.parse(read("quality/decision_replay/results.json"));
const sources=Array.from(html.matchAll(/<script>([\s\S]*?)<\/script>/g),m=>m[1]);
const {replay,exportRows,plans,scoreSign}=require("./model.js");

test("the tie band includes both endpoints and rejects missing scores", () => {
  for (const x of [0, -0, 1e-9, -1e-9, 1e-8, -1e-8]) assert.equal(scoreSign(x), 0);
  for (const x of [1.000001e-8, 1]) {
    assert.equal(scoreSign(x), 1);
    assert.equal(scoreSign(-x), -1);
  }
  for (const invalid of [NaN, Infinity, undefined, null, "0"]) {
    assert.throws(() => scoreSign(invalid), TypeError);
  }
});
const close=(a,b)=>assert.ok(Number.isFinite(a) && Math.abs(a-b)<1e-7, a+" vs "+b);

test("both scripts compile and are embedded without alteration",()=>{
  assert.equal(sources.length,2);
  for(const [i,file] of ["model.js","app.js"].entries()){
    new vm.Script(sources[i]);
    assert.equal(sources[i], read("replay_view/"+file));
  }
});
const primary = {P01:"greedy", P07:"greedy", P13:"buffered"};
const original = {P01:0,P07:18000,P13:12000};
const units = {P01:"contacts",P07:"switches",P13:"shortage_bundles"};
for (const p of Object.keys(primary)) {
  for (const ref of ["base","reference"]) {
    test(p+" "+ref+" · published scores plus the specified price changes",()=>{
      const compare=ref==="base"?"baseline":primary[p];
      const cases=snapshot.projects[p].cases;
      const scale=plans[p].max;
      assert.equal(plans[p].default,original[p]);
      for(const fee of [0,1,1000,original[p],scale-1,scale]){
        for (const terminal of [true,false]){
          const scores=[];
          const score=m=>m.published_k+(original[p]-fee)*m[units[p]]/1000
            + (p==="P13" && !terminal ? m.terminal_cost_k : 0);
          for(const [i,r] of cases.entries()){
            const result=replay([book[p][i]],p,ref,fee,terminal);
            assert.equal(book[p][i].seed,r.seed);
            const a=score(r.methods.solve),b=score(r.methods[compare]);
            close(result.a.total,a);
            close(result.b.total,b);
            close(result.difference,a-b);
            scores.push(a-b);
          }
          const mean=replay(book[p],p,ref,fee,terminal);
          close(mean.difference,scores.reduce((a,b)=>a+b)/scores.length);
          if(mean.equal>0 && mean.equal<scale){
            const fn = cost => replay(book[p],p,ref,cost,terminal).difference;
            assert.ok(fn(Math.floor(mean.equal))*fn(Math.ceil(mean.equal))<=1e-10);
          }
        }
      }
      const csv=exportRows(book[p],p,ref,42,true,snapshot.notice);
      assert.ok(csv.startsWith("\uFEFF"));
      const rows=csv.slice(1).trim().split("\r\n").map(s=>s.slice(1,-1).split('","'));
      assert.equal(rows.length,cases.length*2+1);
      for(const [i,row] of rows.slice(1).entries()){
        assert.equal(row.length,rows[0].length);
        assert.equal(row.at(-1),snapshot.notice);
        assert.equal(row[2], i%2?compare:"solve");
        const at=Math.floor(i/2);
        assert.equal(+row[1],cases[at].seed);
        close(row.slice(6,-4).reduce((a,b)=>a+Number(b),0),Number(row.at(-4)));
        close(+row.at(-2),+rows[2*at+1].at(-4)-Number(rows[2*at+2].at(-4)));
      }
    });
  }
}
test("P13 · 9001 separates the terminal penalty",()=>{
  const one=book.P13.filter(r=>r.seed===9001);
  const diff=toggle=>replay(one,"P13","reference",12000,toggle).difference;
  close(diff(true),-889);
  close(diff(false),-1);
});
test("P07 · fee alone changes the sign of the difference",()=>{
  const fn=fee=>replay(book.P07,"P07","reference",fee,true);
  assert.ok(fn(2280).difference<0 && fn(2281).difference>0);
  close(fn(18000).difference-fn(0).difference,2174.4);
  for(const fee of [-1, 1.5, Number.NaN, Infinity, "4", 36001]) assert.throws(()=>fn(fee));
});
