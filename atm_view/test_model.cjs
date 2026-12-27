"use strict";
const assert=require("node:assert/strict");
const fs=require("node:fs");
const path=require("node:path");
const vm=require("node:vm");
const crypto=require("node:crypto");
const {test}=require("node:test");
const folder=path.resolve(__dirname,"../docs/refill");
const model=require(path.join(folder,"model.js"));
const sample=require("./sample.json");

function read(file) {
  const window={AtmLoad:item=>{ window.period=item; }};
  vm.runInNewContext(fs.readFileSync(path.join(folder,"data",file),"utf8"),{window},{timeout:3000});
  return JSON.parse(JSON.stringify(window.period||window.AtmCatalog));
}
const C=model.catalog(read("catalog.js"));
const first=()=>read(C.files[0]);
const digest=x=>crypto.createHash("sha256").update(JSON.stringify(x)).digest("hex");
const asArray=d=>[d.target,d.open,d.loaded,d.available,d.request,d.served,d.lost,d.end];

test("Ranh giới kiểm theo số nguyên, ghé không nạp và hết tiền vừa đủ",()=>{
  assert.equal(model.group(0,0),"none");
  assert.equal(model.group(100,89),"low");
  assert.equal(model.group(100,90),"mid");
  assert.equal(model.group(50,49),"high");
  assert.equal(model.group(100_001,98_000),"mid");
  assert.throws(()=>model.group(7,8));
  assert.deepEqual(asArray(model.step(10,5,10)),[5,10,0,10,10,10,0,0]);
  assert.deepEqual(asArray(model.step(4,6,22)),[6,4,2,6,22,6,16,0]);
});

test("Dữ liệu phát lại khớp 173.880 dòng ngày máy và 2.208 lịch nguồn",()=>{
  const totals=C.scenes.flatMap(()=>C.methods.map(()=>sample.totals_columns.map(()=>0)));
  for (let pos=1;pos<=32;pos++) {
    const raw=read(C.files[pos-1]);
    const {bank}=model.load(raw,pos);
    const groups=[];
    let index=0;
    for (const scene of C.scenes) for (const name of C.methods) {
      const {machines,card,score}=bank[scene][name];
      assert.equal(digest(raw.schedules[card.schedule]),card.decision_hash);
      if (pos===1) groups.push(machines.map(m=>m.days.map(asArray)));
      sample.totals_columns.forEach((key,col)=>{totals[index][col]+=Number(score[key]);});
      index++;
    }
    if (pos===1) {
      assert.equal(digest(groups),sample.day_ledger_sha256);
      const ranking=model.rank(bank.reversal[C.primary].machines);
      assert.equal(ranking[0].id,65);
      assert.equal(ranking[0].lost,20);
      assert.deepEqual(ranking[0].missing,[12,13]);
    }
  }
  assert.equal(digest(totals),sample.panel_totals_sha256);
});

test("Đổi kỳ, sai đường dẫn, phiên bản hay ghép lịch nhầm đều bị từ chối",()=>{
  for (const mutate of [
    d=>d.files[1]="../x.js", d=>d.methods.reverse(), d=>d.pairs[1].comparison=C.primary,
    d=>d.summary.base.reference.attained=33, d=>d.version="old", d=>d.hash="other"
  ]) {
    const c=structuredClone(C);
    mutate(c);
    assert.throws(()=>model.catalog(c));
  }
  const raw=first();
  assert.throws(()=>model.load(raw,32));
  for (const mutate of [
    p=>p.hash="", p=>p.initial[3]=1e8, (_,m)=>m.schedule=-1,
    (p,m)=>m.schedule=p.scenes.reversal.methods[C.comparison].schedule,
    (p,m)=>p.schedules[m.schedule][0][2]=0, (p,m)=>p.schedules[m.schedule][1]=p.schedules[m.schedule][0],
    (_,m)=>m.score.met=false, (_,m)=>m.score.full_k++,
    (_,m)=>m.bound.minimum_lost[4]++, (_,m)=>m.bound.first_unrecoverable_at=4,
    (_,m)=>m.trace[1].remaining++, (_,m)=>m.trace[0].quota=0,
    (_,m)=>m.trace[1].signals[0]+=1, p=>p.scenes.shift.demand[0][3]++
  ]) {
    const copy=structuredClone(raw);
    mutate(copy,copy.scenes.reversal.methods[C.primary]);
    assert.throws(()=>model.load(copy,1));
  }
});

test("CSV đối chiếu hai lịch dùng đúng đơn vị và kỳ, từ chối trộn hoặc trùng",()=>{
  const {bank}=model.load(first(),1);
  const a=bank.reversal[C.primary],b=bank.reversal[C.comparison];
  assert.throws(()=>model.csv(a,a));
  assert.throws(()=>model.csv(a,bank.base[C.comparison]));
  assert.throws(()=>model.csv(a,{...b,position:7}));
  assert.throws(()=>model.csv(a,b,180));
  const network=model.csv(a,b);
  assert.equal(network.charCodeAt(0),0xfeff);
  assert.equal(network.trim().split("\r\n").length,361);
  const rows=model.csv(a,b,65).trim().split("\r\n");
  assert.equal(rows.length,29);
  assert.ok(rows[13].endsWith('"65","12","2","0","0","2","15","2","13","0","bó","'+model.notice+'"'));
});
