"use strict";

// Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận
// The tested JS and data come from the ZIP, never from the development pages.
const { test } = require("node:test");
const assert = require("node:assert/strict");
const { readFileSync } = require("node:fs");
const { execFileSync } = require("node:child_process");
const { createHash, webcrypto } = require("node:crypto");
const vm = require("node:vm");

const reader = String.raw`
import io, json, sys, zipfile
from tools.offline.build import archive
from tools.portable_catalog.build import payload
expected = payload()
source = sys.argv[1] or io.BytesIO(archive(expected))
with zipfile.ZipFile(source) as z:
    if z.namelist() != sorted(expected) or len(expected) != 76:
        raise ValueError("Unexpected test ZIP membership")
    data = {}
    for entry in z.infolist():
        key = entry.filename
        if entry.file_size != len(expected[key]):
            raise ValueError("Wrong size: "+key)
        raw = z.read(entry)
        if raw != expected[key]:
            raise ValueError("Unexpected contents: "+key)
        data[key] = raw.decode("utf-8")
sys.stdout.buffer.write(json.dumps(data,ensure_ascii=False).encode("utf-8"))
`;
const files = JSON.parse(execFileSync(process.env.PYTHON || "python", [
  "-B", "-c", reader, process.env.RDL_CATALOG_ZIP || ""
], {encoding:"utf8",maxBuffer:24*1024*1024}));
const read = name => readFileSync(name, "utf8");
const index = JSON.parse(read("publication/evidence/index.json"));
const scripts = name => [...files[name].matchAll(/<script>([\s\S]*?)<\/script>/g)].map(m=>m[1]);
const hash = code => createHash("sha256").update(code).digest("base64");
const fmt = n => n===0 ? "0" : n.toLocaleString("vi-VN",{maximumFractionDigits: Math.abs(n)<.1?5:2});
const sign = n => (n>0?"+":"")+fmt(n);
const text = n => n.textContent.replace(/\s+/g," ").trim();

// Reuse the portal's simulated controls. Do not execute its test suite or web loader.
const harness = read("publication/portal/test_directory.cjs");
const start = harness.indexOf("const decode ="), end = harness.indexOf("function boot(");
assert.ok(0<start && start<end, "Check shared DOM harness boundaries");
const dom = new vm.Script(harness.slice(start,end)+"\nmakeDocument(location)", {filename:"portal-dom.cjs"});

function open(page,hash="") {
  const url = new URL("file:///Offline%20copy/"+page+hash);
  let change;
  const location = {
    get href() { return url.href; },
    get hash() { return url.hash; },
    set hash(h) {
      const prev=url.hash;
      url.hash=h;
      if (url.hash!==prev) change();
    }
  };
  const source=files[page];
  const html=source.replace(/<style>[\s\S]*?<\/style>/g,"").replace(/<script>[\s\S]*?<\/script>/g,"");
  const document=dom.runInNewContext({html, location, URL, assert, text, href:n=>n.getAttribute("href")});
  const all = selector => Array.from(document.querySelectorAll(selector));
  const one = selector => {
    const found=all(selector);
    assert.equal(found.length,1,selector+" at "+location.hash);
    return found[0];
  };
  const window={
    addEventListener(event,cb) { assert.equal(event,"hashchange"); change=cb; },
    scrollTo(){}, scrollBy(){}
  };
  class FormData {
    constructor(form) { this.form = form; }
    *[Symbol.iterator]() {
      for (const n of this.form.querySelectorAll("[name]")) yield [n.getAttribute("name"),n.value];
    }
  }
  const calls=[];
  new vm.Script(scripts(page)[0],{filename:page}).runInNewContext({
    window,document,location,FormData,fetch(name){calls.push(name);throw Error("No network");}
  });
  function checkLinks() {
    assert.equal(calls.length,0);
    for (const a of all("a")) {
      const href=a.getAttribute("href");
      assert.ok(href?.length && !/^(?:[a-z]+:|\/)/i.test(href),String(href));
      const target=new URL(href,location.href);
      assert.equal(target.protocol,"file:");
      assert.ok(target.pathname.startsWith("/Offline%20copy/"));
      assert.ok(Object.hasOwn(files,target.pathname.slice("/Offline%20copy/".length)),href);
      if (!target.hash || !/\/(?:index|classic)\.html$/.test(target.pathname)) continue;
      if (target.pathname.endsWith("/studio/index.html")) {
        assert.equal(target.hash,"#coordination/shift/reference");
      } else if (target.hash.startsWith("#evidence/")) {
        const [,id,seed,ref,...rest]=target.hash.split("/");
        const profile=index.projects.find(p=>p.project===id);
        assert.ok(profile && !rest.length,href);
        if (seed!==undefined) assert.ok(profile.seeds.includes(Number(seed)),href);
        if (ref!==undefined) assert.ok(Object.hasOwn(profile.paired,ref),href);
      } else assert.match(target.hash,/^#(home|projects|reports|practice|flow|lab|results|P0[1-9]|P1[0-2])$/);
    }
  }
  return {all,one,location,document,checkLinks,go(h){location.hash=h;}};
}

test("Eight HTML files have executable JS only where expected, valid CSPs and no remote references",()=>{
  let pages=0, scriptCount=0;
  for (const [name,data] of Object.entries(files)) {
    assert.ok(!/(?:ftp|https?|wss?|file):\/\/|www\.|github|localhost|\/api\/|\b(?:fetch|XMLHttpRequest|WebSocket|sendBeacon)\b/i.test(data),name);
    if (!name.endsWith(".html")) continue;
    pages++;
    assert.ok(data.includes(index.notice));
    const js = scripts(name);
    const csp = data.match(/http-equiv="Content-Security-Policy"\s+content="([^"]+)"/)[1];
    assert.ok(csp.includes("default-src 'none'"));
    assert.ok(!js.length||csp.includes("connect-src 'none'"));
    for (const code of js) {
      new vm.Script(code,{filename:name});
      assert.ok(csp.includes("'sha256-"+hash(code)+"'"));
      scriptCount++;
    }
    if(["desk/index.html","studio/index.html","adaptive/index.html"].includes(name)) {
      assert.match(data,/<svg id="svg-ns"[^>]+><\/svg>/);
      assert.ok(data.includes('document.createElementNS(document.getElementById("svg-ns").namespaceURI,'));
    }
  }
  assert.equal(pages,8);
  assert.equal(scriptCount,12);
});

test("The offline homepage searches, filters, links all chapters and opens the original view",()=>{
  const {one,all,go,checkLinks}=open("index.html");
  assert.match(text(one("#mode")),/Ngoại tuyến/);
  assert.equal(one(".repo").getAttribute("href"),"classic.html");
  assert.equal(all("#pd-list a").length,16);
  assert.deepEqual(all(".pd-shelves a").map(a=>a.getAttribute("href")),
    ["impact/index.html","desk/index.html","studio/index.html","adaptive/index.html"]);
  assert.equal(one(".pd-actions a[href=\"impact/index.html\"]").getAttribute("href"),"impact/index.html");
  checkLinks();
  one("[data-filter=WORSE]").activate();
  assert.deepEqual(all("#pd-list .pd-code").map(text),["P09","P13"]);
  const input=one("#pd-find");
  input.value="hang doi";
  input.oninput();
  assert.equal(all("#pd-list a").length,1);
  one("#pd-list a").activate();
  assert.equal(one("#pd-select").value,"P09");
  one("#pd-method").change("baseline");
  assert.match(text(one(".pd-diff")),/^\+164,2 hồ sơ/);
  assert.equal(text(one(".pd-label")),"Kém hơn");
  checkLinks();
  go("#reports");
  assert.equal(all(".pd-papers a").length,6);
  checkLinks();
  go("#evidence/P17/100");
  assert.match(text(one("[role=alert]")),/Đường dẫn/);
  checkLinks();
});

test("All 235 seed and comparator routes, units, point differences and archived digests",()=>{
  const {one,all,go,checkLinks}=open("index.html","#projects");
  let count=0;
  for (const p of index.projects) {
    const json=JSON.parse(files["portfolio/"+p.project+".json"]);
    assert.equal(json.notice,index.notice);
    assert.deepEqual(json.paired,p.paired);
    assert.deepEqual(json.means,p.means);
    for (const key of Object.keys(p.paired)) {
      for (const row of p.runs) {
        const pair="#evidence/"+p.project+"/"+row.seed+"/"+key;
        go(pair);
        checkLinks();
        assert.equal(one(".pd-run[aria-current]").getAttribute("href"),pair);
        assert.equal(text(one(".pd-profile h1")),p.title);
        assert.equal(one("#pd-method").value,key);
        assert.equal(text(one(".pd-diff")),sign(p.paired[key].mean)+" "+p.unit);
        assert.equal(text(one(".pd-runfile h3")),"Hạt "+row.seed);
        assert.equal(text(one(".pd-runfile strong")),
          fmt(row.scores.solve)+" − ("+fmt(row.scores[key])+") ≈ "+sign(row.scores.solve-row.scores[key]));
        assert.deepEqual(all(".pd-runfile details code").map(text),
          [row.input_hash,row.decision_hashes.solve,row.decision_hashes[key]]);
        assert.ok(all(".pd-profile a").some(a=>a.getAttribute("href")==="portfolio/"+p.project+".json"));
        assert.equal(all("#pd-list, #controls, #results").length,0);
        count++;
      }
    }
  }
  assert.equal(count,235);
});

test("Classic and directory pages share working local small exercises and comparison screens", async()=>{
  for(const page of ["index.html","classic.html"]) {
    const {one,all,go,checkLinks}=open(page,page==="index.html"?"#lab":"#home");
    assert.equal(all("tbody tr").length,12);
    if (page==="classic.html") assert.equal(one(".repo").getAttribute("href"),"index.html");
    checkLinks();
    let count=0;
    for(const p of JSON.parse(files["catalog.json"]).projects) {
      go("#"+p.pid);
      for (const s of p.snapshots) {
        for (const [name,v] of Object.entries(s.params)) one("select[name="+name+"]").value=v;
        await one("#controls").onsubmit({preventDefault(){}});
        assert.equal(all("#results a")[0].getAttribute("href"),s.result.evidence);
        count++;
        checkLinks();
      }
    }
    assert.equal(count,44);
    go("#flow");
    one("#scenarios").change("1");
    checkLinks();
    go("#results");
    one("[data-pid=P16]").activate();
    checkLinks();
    go("#practice");
    one("#lesson").onsubmit({preventDefault(){}});
    assert.deepEqual(all("#answer .big").map(text),["225","150"]);
    checkLinks();
  }
});

test("The local-only adaptive page verifies all 8,700 observations and shares plain settings",async()=>{
  const [model,app]=scripts("adaptive/index.html");
  const context=vm.createContext({crypto:webcrypto,TextEncoder});
  vm.runInContext(model,context);
  const M=context.RetailPilot;
  const raw=files["adaptive/observations.csv"];
  const report=JSON.parse(files["adaptive/summary.json"]);
  assert.equal(raw.trim().split(/\r?\n/).length,8701);
  const data=await M.read(raw,report);
  assert.ok(data.hashChecked);
  for(const name of M.STUDIES) assert.ok(files["adaptive/protocols.html"].includes('id="'+name+'"'));
  assert.ok(app.includes('el("protocolLink").href = "protocols.html#" + name'));
  const state={name:"shifts",track:"mean",method:"reference",w:[1,2,3],seed:11,scenario:"base"};
  const code=app.slice(app.indexOf("  function share() {"),app.indexOf("  async function load() {"));
  let copied;
  vm.runInNewContext(code+"\nshare()",{state,copy:v=>copied=v});
  assert.deepEqual(JSON.parse(copied),{
    study:"shifts",track:"mean",vs:"reference",weights:[1,2,3],seed:11,scenario:"base"
  });
});

test("The original solver and all 12 desk exercises still validate from packaged scripts",()=>{
  const context=vm.createContext({});
  vm.runInContext(scripts("studio/sandbox/index.html")[0],context);
  const result=vm.runInContext("ServiceLab.analyze(ServiceLab.preset())",context);
  assert.ok(result.gain>=0);
  assert.equal(result.checks.optimal.length+result.checks.greedy.length,0);
  const [audit,js]=scripts("desk/index.html");
  vm.runInContext(audit,context);
  const pairs=new Map();
  for(const [,id,encoded] of js.matchAll(/case "([0-9]+-[a-z]+)": return JSON\.parse\((.*?)\);/g)) {
    if(!pairs.has(id)) pairs.set(id,[]);
    pairs.get(id).push(JSON.parse(JSON.parse(encoded)));
  }
  assert.equal(pairs.size,12);
  for(const pair of pairs.values()) {
    assert.equal(pair.length,2);
    assert.equal(context.DeskAudit.check(...pair),true);
  }
});

test("All three retention cases solve and score five policies from the bundled examples",()=>{
  const context=vm.createContext({window:{}});
  const [model,examples]=scripts("impact/index.html");
  vm.runInContext(model,context);
  vm.runInContext(examples,context);
  const data=context.window.ImpactExamples;
  for (const seed of [8801,8802,8803]) {
    const sample=JSON.parse(data[seed]), labels=JSON.parse(data[seed+"-outcomes"]);
    const plans=context.Impact.solveAll(sample,3072000);
    assert.equal(Object.keys(plans).length,5);
    for(const p of Object.values(plans)){
      assert.ok(p.spend<=3072000);
      const scores=context.Impact.score(sample,labels,p);
      assert.equal(Object.keys(scores).length,3);
      assert.ok(Object.values(scores).every(s=>Number.isFinite(s.score)));
    }
  }
});
