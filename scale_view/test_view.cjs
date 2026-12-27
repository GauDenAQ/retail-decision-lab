"use strict";

// Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận
const {test} = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const crypto = require("node:crypto");
const vm = require("node:vm");
const M = require("./model.js");
const read = file => fs.readFileSync(path.join(__dirname,file),"utf8");
const html = read("index.html");
const packaged = JSON.parse(read("cases.js").split("const SCALE_DATA = ")[1].trim().slice(0,-1));
const data = {...packaged,reviewed:null};
const copy = x => JSON.parse(JSON.stringify(x));

// Small DOM for keyboard-accessible native controls. Executes the same scripts as the page.
function page(t, alternate = data, folder=".") {
  const fileInPage = name=>read(path.join(folder,name));
  const html = fileInPage("index.html");
  const ids = {}, effects = [];
  let focus, scrolled;
  class Element {
    constructor(tag) {
      this.tag = tag;
      this.children = [];
      this.text = "";
      this.hidden = this.disabled = false;
      this.value = "";
      this.listeners = {};
      this.attributes = {};
    }
    set textContent(s) { this.text = String(s); this.children = []; }
    get textContent() { return this.text+this.children.map(c=>c.textContent).join(""); }
    set innerHTML(s) { throw new Error("untrusted markup"); }
    append(...items) { this.children.push(...items); }
    replaceChildren(...items) { this.children = items; }
    setAttribute(k,v) { this.attributes[k] = String(v); }
    addEventListener(k,cb) { this.listeners[k] = cb; }
    fire(k,value) {
      assert.ok(!this.disabled);
      if (value !== undefined) this.value = String(value);
      this.listeners[k]({target:this});
    }
    focus() { focus = this; }
    scrollIntoView() { scrolled = this; }
  }
  for (const [,tag,attr,id] of html.matchAll(/<(\w+)([^>]*?\bid="([^"]+)"[^>]*)>/g)) {
    assert.ok(!ids[id],id);
    const item = ids[id] = new Element(tag);
    item.hidden = attr.includes("hidden");
    item.value = attr.match(/value="([^"]*)"/)?.[1] || "";
  }
  ids.mode.value = html.match(/<select id="mode"><option value="([^"]+)"/)[1];
  const document = {
    createElement: tag=>new Element(tag),
    getElementById: id=>{ assert.ok(ids[id],"Missing #"+id); return ids[id]; }
  };
  const fail = () => { effects.push("network"); throw new Error("network"); };
  const ctx = vm.createContext({document, fetch:fail, XMLHttpRequest:fail, navigator:{sendBeacon:fail}});
  ctx.window = ctx;
  for (const [,file] of html.matchAll(/<script defer src="\.\/(\w+\.js)"><\/script>/g)) {
    const js = file === "cases.js" && alternate ? "const SCALE_DATA = "+JSON.stringify(alternate)+";" : fileInPage(file);
    vm.runInContext(js,ctx,{filename:file,timeout:2500});
  }
  t.after(()=>assert.deepEqual(effects,[]));
  return {ids,focus:()=>focus, scrolled:()=>scrolled};
}

test("Gói ngoại tuyến có đủ tệp, nhãn điều khiển, đích liên kết và cảnh báo", t => {
  M.validate(packaged);
  const {ids:e} = page(t,null);
  assert.equal(e.viewer.hidden,false);
  assert.equal(e.mode.disabled,packaged.reviewed === null);
  if (packaged.reviewed) {
    assert.equal(e.mode.value,"reviewed");
    assert.equal(e.sample.children.length,1);
    e.size.fire("change",0);
    assert.equal(e.sample.children.length,30);
    assert.equal(e.size.children.length,packaged.reviewed.groups.length);
  }
  assert.ok(html.includes(M.notice));
  assert.ok(html.includes("default-src 'none'"));
  assert.ok(!/<[^>]+\s(?:src|href)="https?:\/\//i.test(html));
  for (const [,file] of html.matchAll(/(?:href|src)="\.\/([^"]+)"/g)) assert.ok(read(file).length);
  for (const [,id] of html.matchAll(/<(?:input|select) id="([^"]+)"/g)) assert.ok(html.includes('for="'+id+'"'));
  for (const [,id] of html.matchAll(/href="#([^"]+)"/g)) assert.ok(html.includes('id="'+id+'"'));
  assert.ok(!/innerHTML|localStorage|sessionStorage|fetch\(/.test(read("app.js")));
  M.validate(data);
  assert.equal(data.reviewed,null);
  assert.equal(data.development.groups.flatMap(g=>g.rows).length,9);
});

test("G₀ bằng 0, dấu bằng 20%, dưới ngưỡng một đồng, L giảm và U kém chặt hơn", () => {
  function calc(left, right, u0=200) { return M.gap({v0:100,pooled:left},{v0:u0,nested:right}); }
  assert.equal(calc(100,100,100).hit,false);
  assert.equal(calc(100,100,100).change,null);
  assert.equal(calc(100,180).hit,true);
  assert.equal(calc(100,181).hit,false);
  assert.equal(calc(99,140).hit,false);
  const w = calc(125,205);
  assert.deepEqual([w.hit,w.gain,w.cut,w.change],[true,25,-5,20]);
  assert.throws(()=>calc(110,109));
  assert.throws(()=>calc(100.5,130));
});

test("Biến động trái chiều, chia cho 0 và trung bình theo ca, làm tròn ra ngoài khi số âm", ()=>{
  const group = {n:100,rows:[
    {lower:{v0:10,pooled:11},upper:{v0:20,nested:12}},
    {lower:{v0:100,pooled:99},upper:{v0:200,nested:219}}
  ]};
  const m = M.means(group);
  assert.equal(m.improvement,4.5); // (10% - 1%) / 2, not 0% from the pooled values
  assert.equal(m.change,35);
  assert.equal(m.hits,1);
  group.rows[1].lower.v0 = 0;
  assert.equal(M.means(group).improvement,null);
  const r = {lower:{v0:2,pooled:1}, ticks:["2000000","1000000"],
    slack:{v0:[5,15,22,0],pooled:[5,15,22,0]}};
  assert.deepEqual(M.precision(group,r),[-50.000025,-49.99995]);
  assert.throws(()=>M.walk({n:10,block:5},{g0:2,g1:1,steps:[0,2]}));
});

test("Xác suất minh họa tính trên cả 31 ngưỡng, tách khỏi bằng chứng", t => {
  const {ids:e} = page(t);
  assert.equal(e.viewer.hidden,false);
  assert.equal(e.mode.disabled,true);
  assert.match(e.state.textContent,/Chưa có/);
  assert.match(e.prob.textContent,/0,04936857/);
  const observed = e.result.textContent;
  let prev=1;
  for (let h=0; h<=30; h++) {
    const {p,pass} = M.gate(h);
    assert.equal(pass,h>=20);
    assert.ok(p>0 && p<=prev);
    assert.ok(h===0 || Math.abs(p+M.gate(31-h).p-1)<1e-14);
    e.hits.fire("input",h);
    assert.equal(e.result.textContent,observed);
    assert.equal(e["gate-status"].textContent,h>=20 ? "Đủ ngưỡng" : "Chưa đủ");
    assert.doesNotMatch(e.prob.textContent,/NaN|Infinity/);
    if (h===19) assert.match(e.prob.textContent,/0,10024421/);
    prev=p;
  }
  for (const h of [31,-1,0.5,NaN,true]) assert.throws(()=>M.gate(h));
});

test("Các nút và thanh trượt đi qua 9 ca, 33 lượt khối, cảnh báo mã dừng và chi phí", t => {
  const p = page(t), e = p.ids;
  assert.equal(e.all.children.length,9);
  let blocks=0, stops=0, exceeded=0;
  data.development.groups.forEach((g,i) => {
    e.size.fire("change",i);
    for (const [j,r] of g.rows.entries()) {
      e.sample.fire("change",j);
      assert.equal(e.sample.children[j].textContent, "Hạt "+r.seed);
      assert.equal(e.gap0.textContent,r.g0.toLocaleString("vi-VN")+" đ");
      assert.equal(e.gap1.textContent,r.g1.toLocaleString("vi-VN")+" đ");
      assert.equal(e.outcome.textContent,"Đạt");
      assert.equal(e.bar0.attributes.width,"100");
      assert.equal(+e.bar1.attributes.width,100*r.g1/r.g0);
      assert.equal(e.limit.attributes.x1,"80");
      assert.equal(e.limit.attributes.x2,"80");
      assert.equal(e.policies.children.length,2);
      assert.equal(e.slack.children.length,3);
      assert.equal(e.policies.children[0].children[1].textContent,r.prefix.winner);
      assert.equal(e.policies.children[1].children[1].textContent,r.final.winner);
      assert.equal(e.timing.children.length,5);
      assert.equal(e.resources.children.length,6);
      const sum = r.parts.reduce((a,_,k)=>a+Number(e["slice"+k].attributes.width),0);
      assert.ok(Math.abs(sum-100)<1e-8);
      if (e.over.className.includes("warning")) exceeded++;
      const blockCount = g.n/g.block;
      assert.equal(+e.block.max, blockCount);
      assert.equal(e.block.value,"1");
      for (let k=1;k<=blockCount;k++) {
        blocks++;
        const end = g.block*k;
        e.block.fire("input",k);
        const coords = [e.call,e.sms,e.app,e.cash].map(x=>x.textContent);
        assert.deepEqual(coords, [Math.floor(6*end/100), Math.floor(15*end/100),
                         Math.floor(22*end/100),2500*end].map(x=>x.toLocaleString("vi-VN")));
        const events = r.stopped.filter(stop=>stop[0]===k);
        for (const [,name,code,n] of events) {
          assert.ok(e.stops.textContent.includes(name+" (mã "+code+", "+n+" vòng)"));
          stops++;
        }
        if (!events.length) assert.ok(e.stops.textContent.includes("không ghi nhận"));
      }
      assert.throws(()=>M.block(g,r,0));
      assert.throws(()=>M.block(g,r,blockCount+1));
    }
  });
  assert.deepEqual([blocks,stops,exceeded],[33,7,6]);
  e.all.children[1].children[1].children[0].fire("click");
  assert.equal(p.focus(),e["value-title"]);
  assert.equal(p.scrolled(),e.bounds);
  assert.equal(e.gap0.textContent,"12.634 đ");
  assert.equal(e.sample.value,"1");
  assert.equal(e.size.value,"0");
});

test("Sai mốc, đơn vị, hạt, cận, kiểm định hoặc tài nguyên đều đóng màn hình", t => {
  const mutations = [
    ["units.bounds","kVND"], ["units.time","ms"], ["units.memory","MB"],
    ["units.capacity.1","app"], ["units.disk","KiB"], ["reviewed",{}],
    ["development.groups.0.n",100000], ["development.groups.2.n",10000000],
    ["development.groups.1.block",1000], ["development.primary",{confirmed:true}],
    ...[["seed",42],["g0",4050000],["hit",false],["upper.nested",0],["final.upper_vnd",1697484],
       ["prefix.winner","free"],["loss.0",0],["free_blocks",0],["free_max.3",1],
       ["slack.v0.3",0.25],["parts.1",100],["peak",513],["temp",2**24],["attempts",0]]
       .map(([key,value])=>["development.groups.0.rows.0."+key,value])
  ];
  for (const [key,value] of mutations) {
    const x = copy(data);
    const path = key.split("."), field = path.pop();
    path.reduce((o,k)=>o[k],x)[field] = value;
    assert.throws(()=>M.validate(x),key);
    const {ids:e} = page(t,x);
    assert.ok(e.viewer.hidden && !e.fault.hidden,key);
    assert.match(e.fault.textContent,/Không thể kiểm tra/);
  }
});

// Empty in-memory schema fixture, never written into cases.js. Test failed confirmation
// and nested navigation without using any observed or simulated confirmation seeds.
function mock() {
  const fixture = copy(data);
  const groups = M.stages.map(({n,count})=>{
    const r = {lower:{v0:0,pooled:0,free:0},upper:{v0:0,shared:0,nested:0},hit:false,g0:0,g1:0,
      free_blocks:0,free_max:[0,0,0,0],loss:[0,0],edges:0,search_codes:{},slack:{},stopped:[],
      elapsed:5,parts:[1,1,1,1,1],cpu:null,peak:10,bytes:25,temp:25,complete:false,attempts:2};
    r.prefix = r.final = {winner:"v0",lower_vnd:0,upper_vnd:0,gap_vnd:0};
    for (const k of ["v0","pooled","free"]) {
      r.slack[k] = M.cap(n);
      r.search_codes[k] = [0,0,0,n/10000];
    }
    return {n,block:10000,rows:Array.from({length:count},()=>copy(r))};
  });
  const digest = "ab".repeat(32);
  fixture.reviewed = {groups,digest,head:digest,registration:digest,
    primary:{hits:0,zero:30,p_value:1,confirmed:false}};
  return fixture;
}

test("Bản kiểm thử rỗng theo vị trí không thể làm giả kết luận hoặc nhân số ca", t => {
  const x = mock();
  M.validate(x);
  const {ids:e} = page(t,x);
  assert.ok(!e.viewer.hidden && !e.mode.disabled);
  assert.match(e.state.textContent,/Chưa đạt/);
  e.mode.fire("change","reviewed");
  assert.equal(e["gap-rate"].textContent,"Không xác định");
  assert.equal(e["value-rate"].textContent,"Không xác định");
  e.size.fire("change",0);
  assert.equal(e.sample.children.length,30);
  assert.equal(e.all.children.length,34);
  assert.equal(e.outcome.textContent,"Không đạt");
  assert.equal(e.change.textContent,"G₀ bằng 0");
  e.sample.fire("change",29);
  e.size.fire("change",1);
  assert.equal(e.sample.children.length,3);
  assert.equal(e.sample.value,"2");
  e.size.fire("change",2);
  assert.equal(e.sample.children.length,1);
  assert.equal(e.sample.value,"0");
  assert.equal(e.block.max,"1000");
  e.hits.fire("input",30);
  assert.match(e.state.textContent,/Chưa đạt/);
  e.mode.fire("change","development");
  assert.equal(e.all.children.length,9);
  x.reviewed.primary.confirmed=true;
  assert.throws(()=>M.validate(x));
  x.reviewed.primary.confirmed=false;
  x.reviewed.groups[0].rows.pop();
  assert.throws(()=>M.validate(x));
});

test("Bản Pages mở ca 10 triệu, đúng hai mẫu số, vị trí lồng và nguồn đã duyệt", t=>{
  const folder = "../docs/scale";
  const {ids:e} = page(t,null,folder);
  assert.equal(e.fault.hidden,true);
  assert.equal(e.viewer.hidden,false);
  assert.equal(e.mode.value,"reviewed");
  assert.equal(e.size.value,"2");
  assert.equal(e.sample.value,"0");
  assert.equal(e.all.children.length,34);
  assert.equal(e["sample-status"].textContent,"1/1 ca đạt ở cỡ này");
  assert.match(e["sample-info"].textContent,/Mẫu lồng/);
  assert.match(e.reading.textContent,/30\/30 ca ở 100\.000/);
  assert.equal(e["value-rate"].textContent,"+0,0052732%");
  assert.match(e["value-basis"].textContent,/\+905\.026 đ .*17\.162\.716\.787 đ/);
  assert.equal(e["gap-rate"].textContent,"94,0803%");
  assert.match(e["gap-basis"].textContent,/989\.519 đ .*58\.577 đ/);
  assert.match(e.delta.textContent,/\+930\.942 đ.*\+905\.026 đ.*\+25\.916 đ/);
  assert.match(e.rounding.textContent,/0,005273195% .*0,005273228%/);
  assert.match(e.over.textContent,/392\/1\.000/);
  assert.match(e.maxima.textContent,/6\.624\.350 đ/);
  assert.match(e.elapsed.textContent,/2\.992,330 s/);
  assert.match(e.contribution.textContent,/378\/1\.000/);
  assert.match(e.result.textContent,/30\/30 ca đạt/);
  assert.equal(e.state.textContent,"Đạt kiểm định");
  assert.equal(e["approved-note"].hidden,false);
  assert.equal(e.fleet.children.length,3);
  assert.deepEqual(e.fleet.children.map(line=>line.children.slice(1).map(x=>x.textContent)),[
    ["30/30","+0,0036371%","93,5088%","Kiểm định"],
    ["3/3","+0,0049978%","95,1126%","Đo tải lồng"],
    ["1/1","+0,0052732%","94,0803%","Đo tải lồng"]
  ]);
  const published = read(folder+"/index.html");
  assert.ok(published.includes('href="../"'));
  assert.ok(published.includes(M.notice));
  assert.doesNotMatch(published,/doanh thu|https?:\/\/|<base|<form\b|<iframe/iu);
  for (const file of ["app.js","model.js","app.css","cases.js"]) {
    assert.equal(read(folder+"/"+file).replaceAll("\r\n","\n"),read(file).replaceAll("\r\n","\n"));
  }
  const {receipts,digest} = packaged.reviewed;
  for (const [file,hash] of Object.entries({...receipts, "10m-status.json":digest})) {
    const dir = file.includes("extended") ? "../quality/scale_claims/" : "../reports/scale_study/";
    assert.equal(crypto.createHash("sha256").update(read(dir+file).replaceAll("\r\n","\n")).digest("hex"),hash);
    assert.ok(e.source.textContent.includes(hash));
  }
  for (const [button,k] of [["low-step",990],["high-step",757],["last-step",1000]]) {
    e[button].fire("click");
    assert.equal(e.block.value,String(k));
    assert.equal(e.cursor.attributes.x1,String(600*k/1000));
    assert.equal(e.cursor.attributes.x2,e.point.attributes.cx);
  }
  assert.match(e.step.textContent,/Lũy kế \+930\.942 đ/);
  e.mode.fire("change","development");
  assert.equal(e.size.value,"0");
  assert.equal(e.trajectory.hidden,true);
  assert.equal(e.shortcuts.hidden,true);
  assert.equal(e.rounding.hidden,true);
  assert.match(e.reading.textContent,/Diễn tập/);
  e.mode.fire("change","reviewed");
  assert.equal(e.size.value,"2");
  assert.equal(e.block.value,"1");
  assert.equal(e.trajectory.hidden,false);
  assert.match(e.step.textContent,/-274\.438 đ/);
});

test("Đối chiếu độc lập hai tỷ lệ, độ chính xác đến tick và mọi bước của 34 ca", t=>{
  const {ids:e} = page(t, null);
  const book = JSON.parse(read("../reports/scale_study/scale-10m.json"));
  const summary = JSON.parse(read("../quality/scale_claims/extended_claims.json"));
  const csv = read("../quality/scale_claims/extended_cases.csv").trim().split(/\r?\n/);
  const headers = csv.shift().split(",");
  let seen = 0, steps = 0, negative = 0;
  for (const [i,group] of packaged.reviewed.groups.entries()) {
    e.size.fire("change",i);
    const stats = summary.stages[["100k","1m","10m"][i]];
    const means = M.means(group);
    assert.ok(Math.abs(means.improvement-stats.distribution.lower_gain_pct.mean)<1e-15);
    assert.ok(Math.abs(means.change-stats.distribution.gap_reduction_pct.mean)<1e-12);
    for (const [j,r] of group.rows.entries()) {
      const original = book.cases[seen], columns = csv[seen].split(",");
      const check = name=>columns[headers.indexOf(name)];
      assert.equal(columns.length,headers.length);
      assert.equal(+check("position"),1+j);
      assert.equal(+check("n"),group.n);
      e.sample.fire("change",j);
      const c = M.gap(r.lower,r.upper);
      assert.equal(c.gain,+check("lower_gain_vnd"));
      assert.equal(c.cut,+check("upper_drop_vnd"));
      assert.equal(c.gain+c.cut,original.gap_saved_vnd);
      assert.equal(c.improvement,+check("lower_gain_pct"));
      assert.equal(c.change,+check("gap_reduction_pct"));
      assert.deepEqual(r.ticks,[check("v0_ticks"),check("pooled_ticks")]);
      assert.deepEqual(M.precision(group,r),[+check("model_delta_low_pct"),+check("model_delta_high_pct")]);
      assert.equal(r.steps.length,+check("blocks"));
      const w = M.walk(group,r);
      assert.equal(w.negative,+check("weak_blocks"));
      negative += w.negative;
      assert.equal(e.line.attributes.d.split("L").length,r.steps.length+1);
      for (const k of ["low-step","high-step","last-step"]) {
        e[k].fire("click");
        const j = Number(e.block.value);
        if (k==="last-step") assert.equal(j,r.steps.length);
        else assert.equal(r.steps[j-1],k==="low-step" ? Math.min(...r.steps) : Math.max(...r.steps));
      }
      let acc = 0;
      for (const [k,v] of original.gap_saved_vnd_steps.entries()) {
        steps++;
        acc += v;
        e.block.fire("input",k+1);
        assert.equal(w.path[k+1],acc);
        assert.ok(e.step.textContent.endsWith(acc.toLocaleString("vi-VN")+" đ."));
        assert.equal(+e.point.attributes.cx,600*(k+1)/r.steps.length);
        assert.ok(+e.point.attributes.cy>=8-1e-8 && +e.point.attributes.cy<=104+1e-8);
      }
      assert.equal(acc,r.g0-r.g1);
      assert.equal("seed" in r,false);
      seen++;
    }
  }
  assert.equal(seen,34);
  assert.equal(steps,1600);
  assert.equal(negative,Object.values(summary.stages).reduce((a,g)=>a+g.total.weak_blocks,0));
});

test("Phản ví dụ cận trên tăng và kết quả sau dự phòng không thay thế tỷ lệ thô", t=>{
  const {ids:e} = page(t,null);
  e.fleet.children[0].children[0].children[0].fire("click");
  assert.equal(e.size.value,"0");
  assert.equal(e.sample.value,"0");
  assert.equal(e.shortcuts.hidden,false);
  assert.equal(e["looser-price"].textContent,"Ca 18 · Cận trên tăng");
  e["looser-price"].fire("click");
  assert.equal(e.sample.value,"17");
  assert.match(e.delta.textContent,/\+9\.671 đ.*\+10\.418 đ.*-747 đ/);
  assert.equal(e["value-rate"].textContent,"+0,0060772%");
  assert.equal(e["gap-rate"].textContent,"89,7874%");
  assert.equal(e.gap1.textContent,"1.100 đ");
  assert.equal(e.policies.children[0].children[4].textContent,"353");
  assert.equal(e.outcome.textContent,"Đạt");
  assert.match(e.delta.textContent,/353 đ.*1\.100 đ/);
  e["smallest-gain"].fire("click");
  assert.equal(e.sample.value,"23");
  assert.equal(e["value-rate"].textContent,"+0,0012188%");
  assert.equal(e["gap-rate"].textContent,"90,4927%");
  const p = e.result.textContent;
  e.hits.fire("input",0);
  assert.equal(e.result.textContent,p);
  assert.equal(e["gate-status"].textContent,"Chưa đủ");
});

test("Lỗi số nguyên lớn, thay đổi bước, thiếu dấu nguồn hoặc lẫn hạt đều chặn hiển thị", t=>{
  const r = packaged.reviewed.groups[2].rows[0];
  assert.ok(BigInt(r.ticks[0]) > BigInt(Number.MAX_SAFE_INTEGER));
  const changes = [
    s=>delete s.receipts,
    s=>s.receipts["extended_claims.json"]="bad",
    s=>s.groups.pop(), s=>s.groups[0].rows[0].seed=42, s=>s.primary.hits=29,
    ...[q=>q.ticks.pop(), q=>q.ticks[0]=Number(q.ticks[0]), q=>q.ticks[0]="0"+q.ticks[0],
      q=>q.ticks[1]="17163621814727386", q=>q.steps[0]++, q=>q.steps.pop(),
      q=>q.steps[2]=1.01, q=>q.steps[0]=Number.MAX_SAFE_INTEGER, q=>q.lower.pooled++,
      q=>q.g0++, q=>q.hit=false, q=>q.edges=0].map(fn=>s=>fn(s.groups[2].rows[0]))
  ];
  for (const change of changes) {
    const d = copy(packaged);
    change(d.reviewed);
    assert.throws(()=>M.validate(d));
    const {ids:e} = page(t,d);
    assert.ok(e.viewer.hidden && !e.fault.hidden);
  }
});
