'use strict';
const {test}=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const {execFileSync}=require('node:child_process');
const folder=path.resolve(__dirname,'../docs/shift');
const M=require('../docs/shift/model.js');
const samples=JSON.parse(fs.readFileSync(path.join(folder,'cases.js'),'utf8').slice('window.ShiftCases='.length,-2));
const cases=Object.fromEntries(Object.entries(samples).map(([k,v])=>[k,JSON.parse(v)]));
const scenarios=Object.keys(cases);
const keys=Object.keys(M.methods);

test('Audit all stored choices and all ordered policy comparisons',()=>{
  assert.equal(scenarios.length,12);
  let count=0;
  for(const record of Object.values(cases)) {
    M.audit(record);
    count+=record.n;
    for(const a of keys)for(const b of keys){
      const c=M.compare(record,a,b);
      assert.equal(c.up+c.down,c.diff);
      assert.equal(c.diff,c.rows.reduce((v,item)=>v+item.diff,0));
      assert.equal(c.diff+M.compare(record,b,a).diff,0);
    }
  }
  assert.equal(count,919);
});

test('CSV matches the author exporter for all rows of the stored cases',()=>{
  const py='from schedule_web.shift import readback, PATH\n'+
    'from research.shift_assignment.api import export_csv\nimport json,sys\n'+
    'sys.stdout.buffer.write(json.dumps({k:export_csv(d) for k,d in readback(PATH.read_bytes()).items()}).encode())';
  const answer=JSON.parse(execFileSync(process.env.PYTHON||'python',['-B','-X','utf8','-c',py],
    {cwd:path.resolve(__dirname,'..'),maxBuffer:5*1024*1024}));
  for(const key of scenarios){
    assert.equal(M.csv(cases[key]),answer[key]);
    assert.equal(answer[key].trim().split('\n').length,cases[key].n*4+1);
  }
});

test('Original JSON types survive a browser export, including both shocks',()=>{
  const records=scenarios.map(key=>M.snapshot(samples,key));
  const py='from schedule_web.shift import verify_result, unique\n'+
    'import json, sys\n'+
    'rows=json.loads(sys.stdin.buffer.read())\n'+
    'print(sum(len(verify_result(json.loads(s,object_pairs_hook=unique))) for s in rows))';
  const output=execFileSync(process.env.PYTHON||'python',['-B','-X','utf8','-c',py],
    {cwd:path.resolve(__dirname,'..'),input:JSON.stringify(records)});
  assert.equal(output.toString().trim(),'16');
  const counter=cases['small-absence-19727'];
  assert.equal(M.compare(counter,'candidate','reference').diff,-71727);
});

test('A missing or mismatched sibling invalidates the entire download',()=>{
  const recipe=cases['small-slowdown'];
  for(const edit of [r=>delete r.records.cluster,r=>r.records.cluster.decisions_hash='different',
                     r=>r.records.cluster.seed++,r=>r.records.cluster.proof=null,
                     r=>r.requested='cluster']){
    const packet=JSON.parse(M.snapshot(samples,'small-slowdown'));
    edit(packet);
    assert.throws(()=>M.unpack(JSON.stringify(packet),recipe));
  }
});

test('Hidden common noise cannot change observable decisions',()=>{
  for (const size of ['small','smoke']){
    const a=cases[size+'-slowdown'], b=cases[size+'-cluster'];
    assert.deepEqual(a.decisions,b.decisions);
    assert.deepEqual(a.problem,b.problem);
    assert.notDeepEqual(a.methods,b.methods);
  }
});

test('Rejections cover record, customer and ledger totals',()=>{
  for(const edit of [r=>r.methods.baseline.items[0].id=1,
                      r=>r.methods.candidate.items[0].net++,
                      r=>r.methods.p07.items[0].due--,
                      r=>r.methods.reference.loads[0]++,
                      r=>r.methods.candidate.score--,
                      r=>r.methods.candidate.queued++,
                      r=>r.methods.candidate.wait_p95++,
                      r=>r.methods.candidate.overtime=5,
                      r=>r.methods.candidate.items.pop(),
                      r=>r.decisions.candidate.ceiling--,
                      r=>r.decisions.candidate.routes.reverse(),
                      r=>r.problem.locked[0][2]++,
                      r=>r.problem.staff.forEach(s=>s.skills=[]),
                      r=>r.methods.reference.items[0].reason='wrong']){
    const record=structuredClone(cases['small-base']);
    edit(record);
    assert.throws(()=>M.audit(record));
    assert.throws(()=>M.csv(record));
  }
});

test('Time threshold is strict and excludes started work and new jobs',()=>{
  const x={phase:'pending',booked:0,appointment:20,worker:1,start:50};
  assert.equal(M.promiseKept(x),true);
  x.start++;
  assert.equal(M.promiseKept(x),false);
  assert.equal(M.promiseKept({...x,worker:null}),false);
  assert.equal(M.promiseKept({...x,booked:null}),true);
  assert.equal(M.promiseKept({...x,phase:'active'}),true);
});

test('Fee changes the comparison on fixed schedules, leaving the original score unchanged',()=>{
  const d=cases['small-base'];
  const costs=price=>['candidate','reference'].map(k=>M.consequence(d,k,30,price));
  const [x,y]=costs(0);
  assert.deepEqual([x.eligible,x.harmed,y.eligible,y.harmed],[70,16,70,12]);
  assert.equal(x.adjusted-y.adjusted,133277);
  const [m,n]=costs(33500);
  assert.equal(m.adjusted-n.adjusted,-723);
  assert.deepEqual(costs(0),[x,y]);
  assert.throws(()=>costs(-1));
  for(const d of Object.values(cases))for(const k of keys){
    let last=d.n;
    for(const mins of [0,15,30,45,60]){
      const r=M.consequence(d,k,mins,20000);
      assert.ok(r.harmed<=last && r.harmed<=r.eligible);
      assert.equal(r.adjusted+20000*r.harmed,d.methods[k].score);
      last=r.harmed;
    }
  }
});
