"use strict";

// Execute the checked-in HTML controls, solver and application in a fresh JS realm.
// Only the small browser surface used by this app is modeled. No network or disk writes.
const { test } = require("node:test");
const assert = require("node:assert/strict");
const { readFileSync } = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");
const ROOT = path.resolve(__dirname, "../../docs/impact");
const load = file => readFileSync(path.join(ROOT, file), "utf8");
const markup = load("index.html");
const scripts = ["solver.js", "app.js"].map(name => new vm.Script(load(name), {filename:name}));
const golden = JSON.parse(load("../../impact/golden.json"));
const example = (seed, reveal=false) =>
  JSON.parse(load("examples/" + seed + (reveal ? "-outcomes" : "") + ".json"));
const plan = (seed,method="T",budget=3072000) =>
  golden.find(r=>r.seed===seed && r.method===method && r.budget===budget);
const turn = () => new Promise(resolve => setImmediate(resolve));
const amount = n => Math.round(n).toLocaleString("vi-VN")+" đ";
const net = n => (Math.round(n)>0 ? "+" : "")+amount(n);

function boot(mode="local", html=markup, sources=scripts) {
  const markup = html;
  const controls = new Map(), requests = [], downloads = [], timers = [], reads = [], urls = new Map();
  let focused, rescale;
  const $ = id => {
    assert.ok(controls.has(id), "Missing #"+id+" in index.html");
    return controls.get(id);
  };
  class Node {
    constructor(tag, text="") {
      this.tagName=tag.toUpperCase();
      this.dataset={};
      this.attrs={};
      this.disabled=this.hidden=false;
      this.children=[];
      this._text=text;
      this.value="";
      this._checked=false;
    }
    set textContent(value) { this.children=[]; this._text=String(value); }
    get textContent() { return this._text+this.children.map(c=>c.textContent).join(""); }
    get firstChild() { return this.children[0]; }
    set checked(value) {
      if (value && this.type==="radio") {
        for (const label of $("choices").children) {
          if (label.firstChild.name===this.name) label.firstChild._checked=false;
        }
      }
      this._checked=!!value;
    }
    get checked() { return this._checked; }
    append(...items) {
      for (const item of items) {
        const node=typeof item==="string" ? new Node("text",item) : item;
        if (this.tagName==="SELECT" && !this.children.length) this.value=node.value;
        this.children.push(node);
      }
    }
    replaceChildren(...items) { this._text=""; this.children=[]; this.append(...items); }
    setAttribute(name,value) { this.attrs[name]=String(value); }
    getAttribute(name) { return this.attrs[name]??null; }
    removeAttribute(name) { delete this.attrs[name]; }
    focus() { focused=this; }
    click(event={}) {
      if (this.disabled) return;
      if (this.tagName==="A") {
        assert.ok(urls.has(this.href));
        downloads.push({name:this.download, blob:urls.get(this.href)});
        return;
      }
      return this.onclick?.(event);
    }
  }
  for (const match of markup.matchAll(/<(\w+)\b([^<>]*\bid="([^"]+)"[^<>]*)>/g)) {
    const [,tag,attrs,id]=match;
    assert.ok(!controls.has(id),"Duplicate #"+id);
    const node=new Node(tag);
    node.hidden=/\bhidden\b/.test(attrs);
    node.disabled=/\bdisabled\b/.test(attrs);
    node.value=attrs.match(/\bvalue="([^"]*)"/)?.[1]??"";
    controls.set(id,node);
  }
  function Option(text,value) {
    const node=new Node("option",text);
    node.value=value;
    return node;
  }
  for (const [,value,label] of markup.matchAll(/<option value="([^"]+)">([^<]+)<\/option>/g)) {
    $("filter").append(new Option(label,value));
  }
  for (const [,mode,label] of markup.matchAll(/<button [^>]*data-mode="([^"]+)"[^>]*>([^<]+)<\/button>/g)) {
    const b=new Node("button",label);
    b.dataset.mode=mode;
    $("world").append(b);
  }
  const prompt=markup.match(/<button [^>]*id="lock"[^>]*>([^<]+)</);
  $("lock").append(new Node("text",prompt[1]),new Node("span","→"));
  const noop=()=>{};
  const painter = {
    scale:noop,fillRect:noop,fillText:noop,moveTo:noop,lineTo:noop,
    beginPath:noop,stroke:noop,fill:noop,arcs:[],
    arc(x,y,r) {
      assert.ok([x,y,r].every(Number.isFinite),"Non-finite plot point");
      this.arcs.push([x,y,r]);
    }
  };
  const plot=$("plot");
  plot.clientWidth=460;
  plot.clientHeight=300;
  plot.getContext=kind=>{ assert.equal(kind,"2d"); painter.arcs=[]; return painter; };
  const env={
    document:{
      getElementById:$,createElement:tag=>new Node(tag),
      documentElement:{dataset:{catalog:mode==="static" ? "site" : "local"}}
    },
    devicePixelRatio:2, Blob, Option,
    ResizeObserver:class { constructor(cb){rescale=cb;} observe(node){assert.equal(node,plot);} },
    AbortSignal:{timeout(ms){assert.equal(ms,30000);return {ms};}},
    fetch(url,opts){
      assert.notEqual(mode,"offline","Offline app must use embedded examples");
      assert.equal(opts.cache,"no-store");
      assert.equal(opts.credentials,"omit");
      return new Promise((resolve,reject)=>{
        requests.push({url,reject,respond:(body,ok=true)=>resolve({ok,json:async()=>body})});
      });
    },
    URL:{
      createObjectURL(blob){const url="blob:fake/"+downloads.length; urls.set(url,blob);return url;},
      revokeObjectURL(url){assert.ok(urls.delete(url));}
    },
    setTimeout(cb,ms){timers.push({cb,ms});}
  };
  if (mode==="offline") {
    env.ImpactExamples=new Proxy({}, {get(_obj,k){reads.push(k);return example(k);}});
  }
  env.window=env;
  vm.createContext(env);
  sources.forEach(script=>script.runInContext(env));
  return {
    $,requests,reads,downloads,urls,painter,
    resize:()=>rescale(),focused:()=>focused,
    choose(method) {
      const label=$("choices").children.find(node=>node.firstChild.value===method);
      assert.ok(label);
      const radio=label.firstChild;
      if (!radio.disabled) { radio.checked=true; radio.onchange(); }
    },
    change(id,value){
      const node=$(id);
      if (!node.disabled) {
        node.value=String(value);
        return id==="budget" ? node.oninput() : node.onchange();
      }
    },
    scene(name) { return $("world").children.find(node=>node.dataset.mode===name).click(); },
    cleanup(){for(const {cb,ms} of timers.splice(0)) {assert.ok(ms>0);cb();}assert.equal(urls.size,0);}
  };
}

function cleanOutputs(ui) {
  const {$}=ui;
  assert.equal($("reveal").hidden,true);
  const stale=["why","cost","chosen","worldText","ranking","summary"].filter(id=>$(id).textContent!=="");
  assert.deepEqual(stale,[],"Hidden output still present: "+stale.join(", "));
  assert.ok($("world").children.every(n=>n.getAttribute("aria-pressed")!=="true"));
  assert.doesNotMatch($("detail").textContent,/Ròng kỳ vọng|Duy trì nếu bỏ qua/);
  assert.doesNotMatch($("columns").textContent,/Kỳ vọng/);
}
async function answer(ui,i,body,ok=true) {
  assert.ok(ui.requests[i],"Missing request "+i);
  ui.requests[i].respond(body,ok);
  await turn();
}
async function first() {
  const ui=boot();
  assert.equal(ui.requests.length,1);
  assert.equal(ui.requests[0].url,"/api/impact/case/8801");
  assert.equal(ui.$("sample").children.length,32);
  assert.equal(ui.$("sample").children.at(-1).value,"8832");
  await answer(ui,0,example(8801));
  assert.ok(!ui.$("panel").hidden&&ui.$("error").hidden);
  return ui;
}
async function locked() {
  const ui=await first();
  const pending=ui.$("lock").click();
  assert.equal(ui.requests[1].url,"/api/impact/outcomes/8801");
  await answer(ui,1,example(8801,true));
  await pending;
  assert.equal(ui.$("reveal").hidden,false);
  return ui;
}

test("Sau chốt 8801, đặt lại phải dọn cả nội dung kết quả đã ẩn",async()=>{
  const ui=await locked();
  const {$}=ui;
  ui.scene("shock");
  assert.match($("why").textContent,/giảm/);
  assert.equal($("summary").children.length,6);
  $("reset").click();
  assert.equal($("detail").children.length,3);
  assert.equal($("columns").firstChild.children.length,7);
  assert.equal($("budget").disabled,false);
  cleanOutputs(ui);
});

test("Đổi hạt sau chốt rồi tải lỗi không giữ bảng và kết quả cũ",async()=>{
  const ui=await locked();
  const {$}=ui;
  ui.change("sample",8802);
  assert.ok($("panel").hidden && $("reveal").hidden);
  await answer(ui,2,null,false);
  assert.ok(!$("error").hidden&&$("panel").hidden);
  cleanOutputs(ui);
  assert.equal($("clients").children.length,0);
});

test("Yêu cầu 8801 và 8802 đến muộn không thay danh mục 8803",async()=>{
  const ui=boot(), {$}=ui;
  ui.change("sample",8802);
  ui.change("sample",8803);
  assert.deepEqual(ui.requests.map(r=>r.url),[
    "/api/impact/case/8801","/api/impact/case/8802","/api/impact/case/8803"
  ]);
  ui.requests[1].reject(new Error("old request"));
  await turn();
  assert.ok($("error").hidden&&$("panel").hidden&&!$("loading").hidden);
  await answer(ui,2,example(8803));
  const marker=$("clients").textContent;
  assert.match($("population").textContent,/1\.343 \/ 4\.096/);
  await answer(ui,0,example(8801));
  assert.equal($("sample").value,"8803");
  assert.equal($("clients").textContent,marker);
  assert.ok($("error").hidden&&!$("panel").hidden&&$("loading").hidden);
});

for (const late of ["thành công","báo lỗi"]) {
  test("Kết quả "+late+" của 8801 không ghi đè 8802 đang chốt",async()=>{
    const ui=await first(), {$}=ui;
    ui.choose("R");
    $("lock").click();
    $("lock").click();
    assert.equal(ui.requests.length,2);
    assert.ok($("lock").disabled && $("budget").disabled && $("initial").disabled);
    assert.ok($("choices").children.every(n=>n.firstChild.disabled));
    ui.change("sample",8802);
    await answer(ui,2,example(8802));
    assert.equal(Number($("budget").value),3072000);
    ui.choose("T");
    $("lock").click();
    assert.equal(ui.requests[3].url,"/api/impact/outcomes/8802");
    if (late==="thành công") await answer(ui,1,example(8801,true));
    else {ui.requests[1].reject(new Error("expired")); await turn();}
    assert.ok($("lock").disabled && $("error").hidden && $("reveal").hidden);
    await answer(ui,3,example(8802,true));
    assert.ok(!$("reveal").hidden && $("error").hidden);
    const item=$("ranking").children.find(n=>n.className.includes("winner"));
    assert.equal(item.children[1].textContent,net(plan(8802).scores.future));
  });
}

test("Lỗi và ghép sai đầu vào, sau đó chọn lại một lô hợp lệ",async()=>{
  const ui=boot(), {$}=ui;
  await answer(ui,0,null,false);
  assert.ok(!$("error").hidden&&$("loading").hidden&&$("panel").hidden);
  ui.change("sample",8802);
  await answer(ui,1,example(8801));
  assert.ok(!$("error").hidden && $("panel").hidden);
  const before=example(8803);
  before.rows[0].future=[1,1,1];
  ui.change("sample",8803);
  await answer(ui,2,before);
  assert.ok(!$("error").hidden && $("panel").hidden);
  ui.change("sample",8801);
  await answer(ui,3,example(8801));
  assert.ok($("error").hidden && !$("panel").hidden);
  assert.equal($("budget").disabled,false);
});

test("Lỗi kết quả, sai hạt, sai mã và thử lại vẫn giữ lựa chọn",async()=>{
  const ui=await first(), {$}=ui;
  ui.choose("R");
  const wrong=example(8801,true);
  wrong.rows[0].id++;
  for (const [i,body] of [null,example(8802,true),wrong].entries()) {
    $("lock").click();
    await answer(ui,i+1,body,body!==null);
    assert.ok(!$("error").hidden && !$("lock").disabled && $("reveal").hidden);
    assert.equal($("columns").firstChild.children.length,7);
    assert.equal($("detail").children.length,3);
  }
  $("lock").click();
  await answer(ui,4,example(8801,true));
  assert.ok(!$("reveal").hidden && $("error").hidden);
  assert.match($("chosen").textContent,/^R · /);
});

test("Bác kết quả khai là giảm 0,8 log-odds nhưng giữ nguyên hiệu quả",async()=>{
  const ui=await first(), {$}=ui;
  const bad=example(8801,true);
  for (const row of bad.rows) row.shock=row.future.slice();
  $("lock").click();
  await answer(ui,1,bad);
  assert.ok($("reveal").hidden&&!$("error").hidden,"Unchanged shock was accepted");
});

async function exportCSV(ui) {
  const before=ui.downloads.length;
  ui.$("csv").click();
  assert.equal(ui.downloads.length,before+1);
  const {name,blob}=ui.downloads.at(-1);
  assert.equal(blob.type,"text/csv;charset=utf-8");
  const buf=Buffer.from(await blob.arrayBuffer());
  assert.deepEqual(Array.from(buf.subarray(0,3)),[239,187,191]);
  const raw=buf.subarray(3).toString("utf8");
  assert.ok(raw.endsWith("\r\n"));
  const [fields,...rows]=raw.slice(0,-2).split("\r\n").map(line=>{
    assert.match(line,/^".*"$/);
    return line.slice(1,-1).split('","').map(v=>v.replaceAll('""','"'));
  });
  assert.ok(rows.every(row=>row.length===fields.length));
  ui.cleanup();
  return {name,fields,rows};
}

test("Ngoại tuyến ưu tiên bộ nhúng, chốt 8801 và tính đúng ba kịch bản",async()=>{
  const ui=boot("offline"), {$}=ui;
  await turn();
  assert.equal(ui.requests.length,0);
  assert.deepEqual(ui.reads,["8801"]);
  assert.equal($("sample").children.length,3);
  assert.equal($("amount").textContent,amount(3072000));
  const selected=plan(8801);
  assert.equal($("choices").firstChild.children[2].textContent,net(selected.projection));
  await $("lock").click();
  assert.equal(ui.focused(),$("resultTitle"));
  assert.equal($("reveal").hidden,false);
  assert.equal($("detail").children.length,6);
  assert.equal($("columns").firstChild.children.length,8);
  assert.ok($("lock").disabled&&$("budget").disabled);
  const before=example(8801), after=example(8801,true);
  for (const scene of ["future","shock","null"]) {
    ui.scene(scene);
    const active=$("world").children.filter(b=>b.getAttribute("aria-pressed")==="true");
    assert.deepEqual(active.map(b=>b.dataset.mode),[scene]);
    const correct=golden.filter(r=>r.seed===8801 && r.budget===3072000)
      .map(r=>r.scores[scene]).sort((a,b)=>b-a).map(net);
    assert.deepEqual($("ranking").children.map(r=>r.children[1].textContent),correct);
    assert.equal($("ranking").children.find(r=>r.className.includes("winner")).children[1].textContent,
                 net(selected.scores[scene]));
    let realized=0;
    for (const [i,a] of Array.from(selected.actions,Number).entries()) {
      const row=after.rows[i],p=row[scene];
      realized+=before.rows[i].margin*(Number(row.u<p[a])-Number(row.u<p[0]))-[0,4000,12000][a];
    }
    const vals=$("summary").children.map(r=>r.children[1].textContent);
    assert.deepEqual(vals.slice(0,3),[
      net(selected.projection),net(Math.round(selected.scores[scene])-selected.projection),net(realized)
    ]);
  }
  assert.deepEqual(ui.reads,["8801","8801-outcomes"]);
  await ui.change("sample",8803);
  cleanOutputs(ui);
  assert.deepEqual(ui.reads,["8801","8801-outcomes","8803"]);
});

test("Từng bộ lọc có đủ các trang CSV với cùng mã, quyết định và phí",async()=>{
  const ui=await first(), {$}=ui;
  ui.choose("R");
  const rows=example(8801).rows;
  const T=plan(8801).actions, R=plan(8801,"R").actions, risk=plan(8801,"risk").actions;
  for (const [kind,keep] of Object.entries({
    change:i=>T[i]!==R[i],risk:i=>risk[i]!=="0"&&T[i]==="0",
    yes:i=>R[i]!=="0",no:i=>R[i]==="0",all:()=>true
  })) {
    ui.change("filter",kind);
    const ids=rows.map((_,i)=>i).filter(keep);
    assert.ok(ids.length>8);
    assert.equal($("clients").children.length,8);
    assert.ok($("back").disabled && !$("more").disabled);
    $("more").click();
    assert.equal($("clients").firstChild.firstChild.textContent,"#"+rows[ids[8]].id);
    const csv=await exportCSV(ui);
    assert.equal(csv.name,"P10-8801-R-3072000-"+kind+"-plan.csv");
    assert.equal(csv.rows.length,ids.length);
    assert.equal(csv.fields.length,17);
    assert.ok(!csv.fields.some(f=>/^(sim_|world|outcomes|future|shock)/.test(f)));
    for (const [j,i] of ids.entries()) {
      const r=rows[i], a=Number(R[i]);
      assert.deepEqual(csv.rows[j],[
        exampleNotice,8801,"R",3072000,r.id,"R",1-r.R[0],r.margin,...r.r,T[i],R[i],a,[0,4000,12000][a],...r.R
      ].map(String));
    }
    $("back").click();
    const view=$("clients").firstChild.firstChild.firstChild;
    view.click();
    assert.ok($("person").textContent.startsWith("#"+rows[ids[0]].id+" "));
    assert.equal(ui.focused(),$("next"));
  }
  assert.equal(ui.requests.length,1);
});
const exampleNotice=example(8801).notice;

test("CSV đã chốt khớp dữ liệu mô phỏng, đặt lại loại hết cột hậu nghiệm",async()=>{
  const ui=await locked(), {$}=ui;
  const rows=example(8801).rows, after=example(8801,true), actions=plan(8801).actions;
  ui.change("filter","all");
  for (const mode of ["shock","null","future"]) {
    ui.scene(mode);
    const {rows:table,name,fields}=await exportCSV(ui);
    assert.equal(name,"P10-8801-T-3072000-all-"+mode+".csv");
    assert.deepEqual(fields.slice(17),["world","sim_p0","sim_chosen","sim_expected_net_vnd"]);
    assert.equal(table.length,rows.length);
    for (let i=0;i<rows.length;i++) {
      const a=Number(actions[i]), p=after.rows[i][mode];
      const gain=rows[i].margin*(p[a]-p[0])-[0,4000,12000][a];
      assert.deepEqual(table[i].slice(17),[mode,p[0],p[a],gain].map(String));
    }
  }
  $("reset").click();
  cleanOutputs(ui);
  const csv=await exportCSV(ui);
  assert.equal(csv.fields.length,17);
  assert.ok(csv.rows.every(row=>row.length===17));
  assert.ok(csv.name.endsWith("-plan.csv"));
});

test("Trang tĩnh lấy đúng JSON, vô hiệu CSV khi lọc rỗng và giữ quỹ khi chốt",async()=>{
  const ui=boot("static"), {$}=ui;
  assert.equal(ui.requests[0].url,"examples/8801.json");
  assert.equal($("sample").children.length,3);
  await answer(ui,0,example(8801));
  ui.change("budget",0);
  assert.equal($("budget").getAttribute("aria-valuetext"),"0 đ");
  assert.equal($("clients").children.length,0);
  assert.ok($("csv").disabled && $("back").disabled && $("more").disabled);
  $("csv").click();
  assert.equal(ui.downloads.length,0);
  ui.change("filter","yes");
  ui.change("budget",6144000);
  assert.equal($("choices").firstChild.children[2].textContent,net(plan(8801,"T",6144000).projection));
  $("initial").click();
  assert.equal($("amount").textContent,amount(3072000));
  ui.change("budget",52000);
  ui.choose("ratio");
  $("lock").click();
  assert.equal(ui.requests[1].url,"examples/8801-outcomes.json");
  await answer(ui,1,example(8801,true));
  ui.choose("none");
  ui.change("budget",0);
  $("initial").click();
  assert.match($("chosen").textContent,/^Lợi ích trên phí.*52\.000 đ/);
  const file=await exportCSV(ui);
  assert.equal(file.name,"P10-8801-ratio-52000-yes-future.csv");
  assert.equal(file.rows.reduce((n,r)=>n+Number(r[13]),0),plan(8801,"ratio",52000).spend);
  $("reset").click();
  assert.equal(ui.focused(),$("choices").children[2].firstChild);
});

test("Chọn điểm và hồ sơ kế tiếp, đổi cỡ không cần tải thêm",async()=>{
  const ui=await first(), {$,painter}=ui;
  const rows=example(8801).rows;
  assert.equal(painter.arcs.length,rows.length+2);
  const [x,y]=painter.arcs[0];
  const original=plan(8801).actions.indexOf("0");
  $("plot").click({offsetX:x,offsetY:y});
  assert.ok($("person").textContent.startsWith("#"+rows[original].id+" "));
  $("next").click();
  assert.ok($("person").textContent.startsWith("#"+rows[original+1].id+" "));
  $("plot").clientWidth=340;
  ui.resize();
  assert.equal($("plot").width,680);
  assert.equal(painter.arcs.length,rows.length+2);
  assert.equal(ui.requests.length,1);
});
async function comparePin(ui) {
  const {$}=ui;
  assert.ok($("diff").disabled);
  $("pin").click();
  assert.ok($("inspect").disabled && !$("compare").hidden);
  $("extra").click();
  assert.equal($("amount").textContent,amount(3076000));
  assert.match($("move").textContent,/thêm 1, bỏ 0, đổi kênh 0.*\+4\.000/);
  assert.match($("estimate").textContent,/T là \+1\.621 đ/);
  assert.ok(!$("inspect").disabled && $("observed").hidden);
  $("inspect").click();
  assert.equal($("filter").value,"diff");
  assert.equal($("clients").children.length,1);
  assert.match($("person").textContent,/^#41030 /);
  assert.equal($("columns").firstChild.children.length,8);
  const csv=await exportCSV(ui);
  assert.equal(csv.rows.length,1);
  assert.deepEqual(csv.fields.slice(17),["pin_policy","pin_budget_vnd","pin_action"]);
  assert.deepEqual(csv.rows[0].slice(17),["T","3072000","0"]);
  assert.equal(ui.requests.length,0);
  await $("lock").click();
  assert.ok(!$("observed").hidden && $("pin").disabled && $("clearPin").disabled);
  assert.ok($("extra").disabled && $("less").disabled);
  assert.match($("observed").textContent,/kỳ vọng -11\.417 đ.*-4\.000 đ/);
  const post=await exportCSV(ui);
  assert.equal(post.fields[20],"pin_expected_net_vnd");
  assert.equal(post.rows[0][20],"0");
  assert.ok(Math.abs(+post.rows[0].at(-1)+11417.18)<.01);
  ui.scene("null");
  assert.match($("observed").textContent,/kỳ vọng -4\.000 đ.*-4\.000 đ/);
  $("reset").click();
  assert.equal($("observed").textContent,"");
  assert.ok($("observed").hidden && !$("compare").hidden);
  assert.deepEqual(await exportCSV(ui),csv);
  $("less").click();
  assert.ok($("inspect").disabled && $("csv").disabled);
  $("clearPin").click();
  assert.ok($("compare").hidden && $("diff").disabled);
  assert.equal($("filter").value,"change");
}
test("Ghim lịch 8801 rồi tăng quỹ 4.000 đồng, một thay đổi làm giảm kỳ vọng",async()=>{
  const ui=boot("offline");
  await turn();
  await comparePin(ui);
  assert.deepEqual(ui.reads,["8801","8801-outcomes"]);
});

test("Đổi mô hình, cả hai lịch cùng dự báo theo R, không dùng kết quả trước khi chốt",async()=>{
  const ui=await first(),{$}=ui, rows=example(8801).rows;
  $("pin").click();
  ui.choose("R");
  const baseline=Array.from(plan(8801).actions,Number)
    .reduce((s,a,i)=>s+(a?rows[i].r[a-1]:0),0);
  const gap=plan(8801,"R").projection-baseline;
  assert.ok($("estimate").textContent.endsWith("R là "+net(gap)+"."));
  assert.equal(ui.requests.length,1);
  $("inspect").click();
  const files=await exportCSV(ui);
  assert.ok(files.rows.length>8 && files.rows.every(r=>r[12]!==r[19]));
  $("lock").click();
  ui.change("sample",8802);
  assert.equal($("pinned").textContent,"");
  await answer(ui,1,example(8801,true));
  await answer(ui,2,example(8802));
  assert.ok($("compare").hidden && $("observed").hidden && $("diff").disabled);
  assert.equal($("filter").value,"change");
  ui.change("budget",0);
  $("less").click();
  assert.ok($("less").disabled && !$("extra").disabled);
  ui.change("budget",6144000);
  $("extra").click();
  assert.ok(!$("less").disabled && $("extra").disabled);
});

if (process.argv.includes("--verified-bundle")) {
  const html=readFileSync(0,"utf8");
  const embedded=Array.from(html.matchAll(/<script>([\s\S]*?)<\/script>/g), m=>new vm.Script(m[1]));
  assert.equal(embedded.length,3);
  test("Ghim và đối chiếu CSV từ bản đóng gói",async()=>{
    const ui=boot("bundle",html,embedded);
    await turn();
    await comparePin(ui);
  });
  test("Bản phát hành v2.3 chạy tại chỗ cho cả 3 danh mục và 5 phương pháp",async()=>{
    const ui=boot("bundle",html,embedded), {$}=ui;
    await turn();
    assert.equal($("sample").children.length,3);
    for (const seed of [8801,8802,8803]) {
      await ui.change("sample",seed);
      for (const k of ["T","R","risk","ratio","none"]) {
        ui.choose(k);
        const expected=plan(seed,k);
        await $("lock").click();
        assert.equal($("reveal").hidden,false);
        for (const scene of ["future","shock","null"]) {
          ui.scene(scene);
          const selected=$("ranking").children.find(r=>r.className.includes("winner"));
          assert.equal(selected.children[1].textContent,net(expected.scores[scene]));
        }
        $("reset").click();
        cleanOutputs(ui);
      }
    }
    assert.equal(ui.requests.length,0);
  });
}
