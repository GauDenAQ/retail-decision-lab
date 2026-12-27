"use strict";
const assert = require("node:assert/strict");
const {test} = require("node:test");
const {createHash} = require("node:crypto");
const {readFileSync, existsSync} = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");
const {execFileSync} = require("node:child_process");

const sample = JSON.parse(readFileSync(path.join(__dirname, "sample.json"), "utf8"));
const root = path.dirname(__dirname);
const digest = obj => createHash("sha256").update(JSON.stringify(obj)).digest("hex");

function exported() {
  const supplied = process.env.ATM_VIEW_DIR;
  if (supplied) return name => readFileSync(path.join(supplied, name), "utf8").replaceAll("\r\n","\n");
  const local = path.join(root, ".venv", process.platform === "win32" ? "Scripts/python.exe" : "bin/python");
  const exe = existsSync(local) ? local : process.platform === "win32" ? "python" : "python3";
  const generate = [
    "from atm_view.data import documents,encode,compact",
    "print(compact({name:value.decode('utf8') for name,value in encode(*documents()).items()}))",
  ].join("\n");
  const raw = execFileSync(exe, ["-B", "-X", "utf8", "-c", generate], {
    cwd:root, maxBuffer:64*1024*1024, encoding:"utf8", windowsHide:true,
  });
  const files = JSON.parse(raw);
  assert.equal(Object.keys(files).length,33);
  return name => files[name];
}

function runData(script, catalog) {
  // Accept only the prescribed assignment or callback with a JSON argument.
  const a = catalog ? "window.AtmCatalog = " : "window.AtmLoad(";
  const b = catalog ? ";\n" : ");\n";
  assert.ok(script.startsWith(a) && script.endsWith(b));
  const contents = script.slice(a.length, -b.length);
  assert.ok(contents.startsWith("{") && !contents.includes('"__proto__"'));
  const expected = JSON.parse(contents);
  const received = [];
  const window = {AtmLoad: value => received.push(value)};
  vm.runInNewContext(script, {window}, {timeout:2000});
  const actual = catalog ? window.AtmCatalog : received[0];
  assert.equal(received.length, catalog ? 0 : 1);
  assert.equal(JSON.stringify(actual), JSON.stringify(expected));
  return expected;
}

const get = exported();
const catalog = runData(get("catalog.js"), true);

function load(pos) {
  const filename = catalog.files[pos-1];
  assert.equal(filename, "p"+String(pos).padStart(2,"0")+".js");
  const raw = get(filename);
  assert.ok(Buffer.byteLength(raw) < 1_000_000);
  const item = runData(raw, false);
  assert.equal(item.hash, sample.hash);
  assert.equal(item.version, sample.version);
  assert.equal(item.position,pos);
  assert.equal(item.notice, sample.notice);
  return item;
}

function same(actual, expected, name) {
  if (typeof expected === "number" && !Number.isInteger(expected)) {
    assert.ok(typeof actual === "number" && Math.abs(actual-expected)<=1e-12,name);
  } else assert.equal(actual,expected,name);
}

function replay(period, scene, name, detail) {
  const panel = period.scenes[scene], card = panel.methods[name], visits = period.schedules[card.schedule];
  assert.ok(Number.isInteger(card.schedule) && card.schedule >= 0 && visits.length <= 604);
  assert.equal(digest(visits), card.decision_hash);
  const levels = Array.from({length:180},()=>new Int32Array(14));
  for (const [i,d,y] of visits) {
    assert.ok([i,d,y].every(Number.isInteger) && i>=0 && i<180 && d>=0 && d<14);
    assert.ok(y>0 && y<=period.capacity[i] && levels[i][d]===0);
    levels[i][d]=y;
  }
  let remaining = 604;
  for(let t=0; t<4; ++t) {
    const start = catalog.epochs[t], stop = catalog.epochs[t+1];
    const active = visits.filter(([,d])=>start<=d&&d<stop).length;
    const stage = card.trace[t];
    same(stage.day,start);
    same(stage.remaining,remaining);
    same(stage.used,active);
    if(stage.quota!==null) assert.ok(active<=stage.quota && stage.quota<=remaining);
    remaining -= active;
  }
  let missed=0, demand=0, empty=0, held=0, gap=0, weak=0, first4=0, first7=0, late=0;
  let maxMiss=0, repeat=0;
  const shares=[], lines=[];
  for(let m=0; m<180; ++m) {
    const days = [];
    let stock=period.initial[m], amount=0, short=0, outages=0;
    for(let t=0; t<14; ++t) {
      const request=panel.demand[m][t], target=levels[m][t];
      const loaded=Math.max(target-stock,0), available=stock+loaded;
      const served=Math.min(request,available), lost=request-served, end=available-served;
      if(detail) days.push([target,stock,loaded,available,request,served,lost,end]);
      stock=end;
      held+=end;
      amount+=request;
      short+=lost;
      if(lost>0) ++outages;
      if(target && !loaded) ++empty;
      if(t<4) first4+=lost;
      if(t<7) first7+=lost;
      else if(t<10) late+=lost;
    }
    if(detail) lines.push(days);
    missed+=short;
    demand+=amount;
    gap+=Math.max(0,period.terminal[m]-stock);
    if (amount) shares.push((amount-short)/amount);
    if (10*short>amount) ++weak;
    if (outages>=3) ++repeat;
    maxMiss=Math.max(maxMiss,short);
  }
  shares.sort((a,b)=>a-b);
  const tail=shares.slice(0,Math.ceil(shares.length/10));
  const charge=name==="reference"?0:300, direct=25*visits.length+held+charge, main=direct+12*missed;
  const check={
    trips:visits.length,trips4:visits.filter(x=>x[1]<4).length,trips7:visits.filter(x=>x[1]<7).length,
    empty_trips:empty,demand_bundles:demand,served_bundles:demand-missed,shortage_bundles:missed,
    lost4:first4,lost7:first7,lost7to9:late,below90:weak,worst_machine:shares[0],
    worst_decile:tail.reduce((a,b)=>a+b,0)/tail.length,fill_rate:(demand-missed)/demand,
    machines_short3:repeat,max_machine_lost:maxMiss,met:100*(demand-missed)>=98*demand,
    holding_k:held, transport_k:25*visits.length, shortage_cost_k:12*missed,
    terminal_cost_k:12*gap, revision_k:charge, direct_k:direct, operating_k:main, full_k:main+12*gap,
  };
  assert.deepEqual(Object.keys(card.score).sort(),Object.keys(check).sort());
  for (const [k,v] of Object.entries(check)) same(card.score[k],v,name+" "+k);
  if(card.bound!==null) {
    same(card.bound.required_loss_at_most,Math.floor(demand/50));
    same(card.bound.minimum_lost[4],missed);
    same(card.bound.first_unrecoverable_at===null,check.met);
    for (let j=1;j<5;++j) assert.ok(card.bound.minimum_lost[j]>=card.bound.minimum_lost[j-1]);
  }
  return {lines, check};
}


test("Đúng lô, phiên bản, ba cặp và giới hạn", () => {
  assert.equal(catalog.hash,sample.hash);
  assert.equal(catalog.version,sample.version);
  assert.equal(catalog.notice,sample.notice);
  assert.deepEqual([catalog.periods,catalog.machines,catalog.days,catalog.visits],[32,180,14,604]);
  assert.deepEqual(catalog.epochs,[0,4,7,10,14]);
  assert.deepEqual(catalog.scenes,["base","reversal","shift"]);
  assert.equal(new Set(catalog.methods).size,23);
  assert.equal(catalog.pairs.length,3);
  for(const pair of catalog.pairs) {
    assert.ok(catalog.methods.includes(pair.primary) && catalog.methods.includes(pair.comparison));
    assert.notEqual(pair.primary,pair.comparison);
  }
});

test("Kỳ 1 khớp 173.880 ngày-máy, máy 65 có hai ngày hụt", () => {
  const first=load(1), groups=[];
  for(const scene of catalog.scenes) for(const name of catalog.methods) {
    const {lines}=replay(first,scene,name,true);
    groups.push(lines);
    if(scene===sample.scene && sample.cases[name]) assert.deepEqual(lines[sample.machine],sample.cases[name].days);
  }
  assert.equal(groups.length*180*14,sample.machine_days);
  assert.equal(digest(groups),sample.day_ledger_sha256);
});

test("Phát lại 2.208 lịch và toàn bộ bảng tổng hợp cho 32 kỳ", () => {
  const sets=catalog.scenes.flatMap(scene=>catalog.methods.map(name=>({scene,name,rows:[]})));
  for(let position=1;position<=32;++position) {
    const period=load(position);
    for(const item of sets) item.rows.push(replay(period,item.scene,item.name,false).check);
    for(const method of catalog.methods) {
      const low=period.scenes.shift.methods[method], high=period.scenes.reversal.methods[method];
      assert.deepEqual(low.trace.slice(0,3),high.trace.slice(0,3));
      assert.deepEqual(period.schedules[low.schedule].filter(x=>x[1]<10),
                       period.schedules[high.schedule].filter(x=>x[1]<10));
    }
  }
  const totals=[];
  for(const {scene,name,rows} of sets) {
    const sum=key=>rows.reduce((val,x)=>val+Number(x[key]),0);
    totals.push(sample.totals_columns.map(sum));
    const table=catalog.summary[scene][name];
    same(table.attained,sum("met"));
    same(table.empty_trips,sum("empty_trips"));
    for(const field of ["fill_rate","operating_k","full_k","below90"]) same(table[field],sum(field)/32,field);
  }
  assert.equal(totals.length*32,sample.schedules);
  assert.equal(digest(totals),sample.panel_totals_sha256);
});

test("Lịch bị thay hoặc gán sai chính sách phải bị phát hiện", () => {
  const first=load(1);
  const card=first.scenes.reversal.methods[catalog.primary];
  card.schedule=first.scenes.reversal.methods[catalog.comparison].schedule;
  assert.throws(()=>replay(first,"reversal",catalog.primary,false));
  assert.throws(()=>runData("window.AtmLoad({});window.other=1;\n",false));
});
