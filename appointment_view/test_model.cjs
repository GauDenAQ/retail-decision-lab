"use strict";
const {test}=require("node:test");
const assert=require("node:assert/strict");
const {readFileSync}=require("node:fs");
const {join}=require("node:path");
const base=join(__dirname,"..","docs","appointments");
for(const file of ["model.js","signals.js","outcomes.js"]) require(join(base,file));
const M=globalThis.AppointmentMath, data=globalThis.AppointmentSignals, truth=globalThis.AppointmentOutcomes;
const cost=name=>readFileSync(join(__dirname,"..","quality","appointment_cost",name),"utf8");
const cases=JSON.parse(cost("cases.json")).cases;
const summary=cost("summary.csv").trim().split(/\r?\n/);
const fields=summary.shift().split(",");
const records=summary.map(s=>Object.fromEntries(s.split(",").map((v,i)=>[fields[i],v])));
const near=(a,b)=>assert.ok(Math.abs(a-Number(b))<0.00000051,String(a)+" != "+b);
const copy=obj=>JSON.parse(JSON.stringify(obj));

test("90 tín hiệu không chứa nhãn thực hiện, ghép đúng 120 ca",()=>{
  assert.equal(M.load(data).length,30);
  assert.equal(cases.length,120);
  assert.doesNotMatch(JSON.stringify(data),/realized|cluster|outcome|methods_score/);
  for(const r of cases) {
    const scene=r.scenario==="cluster"?"slowdown":r.scenario;
    const publicRow=data.menus[r.seed][scene];
    assert.deepEqual(publicRow,{visible_hash:r.visible_hash,cohort:r.cohort,plans:r.plans,rules:r.rules});
    assert.deepEqual(truth.results[r.seed][r.scenario],r.realized);
  }
});

test("5400 lựa chọn, 4151 mốc, biên phí và toàn bộ đường bao",()=>{
  let calls=0, knots=0;
  for(const r of cases) {
    const m=data.menus[r.seed][r.scenario==="cluster"?"slowdown":r.scenario];
    for(const rule of data.rules) for(const [i,h] of data.delays.entries()) {
      const table=r.rules[rule];
      const entries=table.segments[i];
      knots+=entries.length;
      for(const [j,fee] of data.fees.entries()) {
        const p=M.forecast(m,h,fee,rule);
        assert.equal(p.selected,table.selected[i][j]);
        assert.ok(p.advantage>=0);
        if(rule==="R") assert.ok(M.laws.every(law=>p.choices[p.selected][law].gain>=0));
        calls++;
      }
      const prices=new Set([0,1,20000,M.MAX]);
      for(const {at} of entries) {
        const [a,b=1n]=at.split("/").map(v=>BigInt(v));
        const floor=Number(a/b);
        prices.add(floor);
        if(floor>0) prices.add(floor-1);
        prices.add(floor+1);
      }
      for(const fee of prices) {
        const p=M.forecast(m,h,fee,rule);
        const pieces=M.graph(m,p,M.MAX);
        assert.equal(pieces[0].from,0);
        assert.equal(pieces.at(-1).to,M.MAX);
        for(let k=1;k<pieces.length;k++) near(pieces[k-1].b,pieces[k].a);
        const point=pieces.find(b=>b.from<=fee && fee<=b.to);
        const linear=point.a+(point.b-point.a)*(fee-point.from)/(point.to-point.from);
        assert.ok(Math.abs(linear-p.advantage)<1e-5);
      }
    }
  }
  assert.equal(calls,5400);
  assert.equal(knots,4151);
});

test("420 dòng kỳ vọng, cận, chấm và các chính sách cố định",()=>{
  assert.equal(records.length,420);
  for(const r of records) {
    const mode=r.scenario==="cluster"?"C":"I", signal=r.scenario==="cluster"?"slowdown":r.scenario;
    const isRule=data.rules.includes(r.policy);
    const rule=isRule?r.policy:"R";
    let total=0, top=0, path=0, expected=0, bad=0, score=0, moves=0, regret=0, opportunity=0;
    for(const [seed,groups] of Object.entries(data.menus)) {
      const m=groups[signal];
      const p=M.forecast(m,+r.delay,+r.fee,rule);
      const answer=M.realized(p,m,truth.results[seed][r.scenario],mode);
      const k=isRule?p.selected:r.policy;
      const x=answer.all[k];
      total+=x.gain;
      top+=answer.top.utility;
      path+=answer.upper;
      expected+=x.forecast;
      bad+=x.extra;
      score+=x.cash;
      moves+=Number(x.cash>0&&x.extra>0);
      regret+=x.modelGap;
      opportunity+=x.gap;
      assert.ok(x.gap>=0 && x.modelGap>=0);
    }
    near(total/30,r.gain);near(top/30,r.model_upper);near(path/30,r.path_upper);
    near(expected/30,r.expected_gain);near(bad/30,r.bad_change);near(score/30,r.score_change);
    near(moves,r.money_wins_more_bad);near(regret/30,r.model_gap);near(opportunity/30,r.path_gap);
    if(isRule) {
      const panel=M.panel(data,truth,signal,r.scenario,+r.delay,+r.fee,rule);
      near(panel.totals.gain,total);
      for(const key of ["wins","ties","losses"]) near(panel.counts[key],r[key]);
      assert.equal(M.filter(panel.rows,"trade").length,moves);
    }
  }
});

test("Mức 4548 / 4549, đổi dấu sau phí và một phản ví dụ",()=>{
  const m=data.menus["19710"].absence;
  assert.equal(M.forecast(m,30,4548,"R").selected,"candidate");
  const p=M.forecast(m,30,4549,"R");
  assert.equal(p.selected,"reference");
  assert.equal(M.crossings(p.parts).at(-1).exact,"955886885/210147");
  const a=M.panel(data,truth,"absence","absence",30,14000,"R");
  assert.equal(a.totals.gain,240011);
  assert.equal(a.totals.count,774);
  assert.equal(a.totals.refBad,775);
  assert.equal(a.totals.cohort,1959);
  assert.equal(M.filter(a.rows,"loss").length,3);
  const worse=a.rows.find(x=>x.seed==="19719");
  assert.equal(worse.gain,-42000);
  assert.ok(M.filter(a.rows,"reverse").includes(worse));
  assert.equal(M.filter(a.rows,"tie").length,19);
  assert.equal(M.filter(a.rows,"all").length,30);
  assert.equal(M.filter(a.rows,"win").length,8);
  const check=M.realized(M.forecast(m,30,14000,"R"),m,truth.results["19710"].absence,"I");
  assert.equal(check.all.candidate.cash,31378);
  assert.equal(check.all.candidate.gain,-24622);
});

test("Từ chối sai miền, phí âm, lẫn tín hiệu và bản ghi thiếu",()=>{
  const m=data.menus["19710"].absence;
  for(const val of ["","-1","2.5","1e2","20000001"," 1","NaN","<script>"]) assert.equal(M.amount(val),null);
  assert.equal(M.amount("0"),0);
  for(const [h,c,r] of [[1,0,"R"],[30,1.2,"I"],[30,M.MAX+1,"R"],[0,0,"bogus"]])
    assert.throws(()=>M.forecast(m,h,c,r));
  assert.throws(()=>M.panel(data,truth,"base","cluster",30,14000,"R"));
  assert.throws(()=>M.filter([],"toString"));
  const bad=copy(data);
  bad.menus["19701"].absence.plans.reference.C.bad[0]="-1";
  assert.throws(()=>M.load(bad));
  const mismatch=copy(m);
  mismatch.rules.R.selected[2][2]="candidate";
  assert.throws(()=>M.forecast(mismatch,30,14000,"R"));
  const changed=copy(truth.results["19710"].absence);
  changed.candidate.bad[2]++;
  assert.throws(()=>M.realized(M.forecast(m,30,14000,"R"),m,changed,"I"));
});
