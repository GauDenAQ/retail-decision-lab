"use strict";
// Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận
// Never evaluate an arbitrary archive. Python checks all bytes before passing HTML to the VM.
const assert = require("node:assert/strict");
const {test} = require("node:test");
const {execFileSync} = require("node:child_process");
const {createHash} = require("node:crypto");
const {resolve} = require("node:path");
const vm = require("node:vm");
const root = resolve(__dirname, "../..");
const scale = process.env.RDL_STUDIES_SCALE === "1";
const zip = process.env.RDL_STUDIES_ZIP;
const notice = "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận";
const reader = [
  "from tools.portable_studies.build import files_for_test",
  "import json, sys",
  "files=files_for_test(sys.argv[1],sys.argv[2]=='1')",
  "sys.stdout.buffer.write(json.dumps({k:v.decode() for k,v in files.items()},ensure_ascii=False).encode())"
].join("\n");
const files = JSON.parse(execFileSync(process.env.PYTHON || "python", [
  "-B", "-S", "-X", "utf8", "-c", reader, zip ? resolve(zip) : "", scale ? "1" : "0"
], {cwd:root, encoding:"utf8", maxBuffer:50*1024*1024}));
const page = topic => files[topic+"/index.html"];
const blocks = html => Array.from(html.matchAll(/<script>([\s\S]*?)<\/script>/g),m=>m[1]);
const bare = html => html.replace(/<(style|script)\b[^>]*>[\s\S]*?<\/\1>/g,"");
const hash = (s,mode="hex") => createHash("sha256").update(s).digest(mode);
const hasTrial = page("appointments").includes('<details id="trial">');

test("Tất cả bảng dấu, CSP, đường dẫn tệp, số trang và chỉ mục đều khớp",()=>{
  for (const [prefix,total] of [["",scale?92:90],["course/",82],["course/catalog/",75]]) {
    const rows=files[prefix+"SHA256SUMS.txt"].trimEnd().split("\n");
    assert.equal(rows.length,total);
    for(const row of rows) {
      const [sha,name]=row.split("  ");
      assert.equal(hash(files[prefix+name]),sha,name);
    }
  }
  const folder=new URL("file:///D:/Học%20nghiệp%20vụ/");
  let count=0, scripts=0;
  for(const [key,html] of Object.entries(files)) {
    if(!key.endsWith(".html"))continue;
    count++;
    const safe=html.replaceAll('.createElementNS("http://www.w3.org/2000/svg",',"");
    assert.doesNotMatch(safe,/(?:https?|ftp|wss?|file):\/\/|localhost|github|\b(?:fetch|XMLHttpRequest|WebSocket|sendBeacon|serviceWorker)\b|\/api\//i,key);
    assert.ok(html.includes(notice),key);
    const csp=html.match(/http-equiv="Content-Security-Policy"\s+content="([^"]+)"/)[1];
    assert.ok(csp.includes("default-src 'none'"));
    for(const js of blocks(html)) {
      scripts++;
      new vm.Script(js,{filename:key});
      assert.ok(csp.includes("connect-src 'none'"),key);
      assert.ok(csp.includes("'sha256-"+hash(js,"base64")+"'"),key);
    }
    for(const [,href] of bare(html).matchAll(/(?:href|src)="([^"]+)"/g)) {
      if(href.startsWith("data:image/svg+xml;base64,"))continue;
      const url=new URL(href,new URL(key,folder));
      assert.equal(url.protocol,"file:");
      assert.ok(url.pathname.startsWith(folder.pathname));
      assert.ok(Object.hasOwn(files,url.pathname.slice(folder.pathname.length)),key+" -> "+href);
    }
  }
  assert.deepEqual([count,scripts],scale?[19,37]:[18,34]);
  assert.equal(page("course").includes('href="../index.html">← Mục lục chuyên đề'),true);
  for(const name of ["refill","shift","appointments","roster","reserve","scale"]) {
    const included=name!=="scale"||scale;
    assert.equal(files["index.html"].includes('href="'+name+'/index.html"'),included);
    if(included) assert.ok(bare(page(name)).includes('href="../index.html"'));
  }
  assert.equal(files["index.html"].includes("tóm tắt thử nghiệm 1.024 ca"),hasTrial);
});

function open(topic) {
  const html=page(topic), body=bare(html), nodes={}, saved=[], urls=new Map();
  let outcomeReads=0, storedOutcome=null;
  class Element {
    constructor(tag) {
      Object.assign(this, {tagName:tag.toUpperCase(), attributes:{}, dataset:{}, children:[],
        value:"", listeners:{}, disabled:false, hidden:false, offsetTop:0, clientWidth:540,
        parentElement:{scrollTop:0}, classList:{toggle(){}}});
    }
    get options(){return this.children;}
    set textContent(s){this.replaceChildren(String(s));}
    get textContent(){return this.children.map(c=>typeof c==="string"?c:c.textContent).join("");}
    set innerHTML(s){this.textContent=s;}
    get innerHTML(){return this.textContent;}
    add(node){this.append(node);}
    append(...children){
      for(const item of children) {
        if(this.id==="grid")item.offsetTop=Math.floor(this.children.length/15);
        if(this.tagName==="SELECT" && !this.children.length)this.value=item.value;
        this.children.push(item);
      }
    }
    replaceChildren(...children){this.children=[];this.append(...children);}
    addEventListener(event,fn){this.listeners[event]=fn;}
    setAttribute(k,v){this.attributes[k]=String(v);}
    getAttribute(k){return this.attributes[k]??null;}
    querySelectorAll(sel){assert.equal(sel,"[data-job]");return [];}
    focus(){this.focused=true;}
    scrollIntoView(){this.seen=true;}
    remove(){}
    fire(k,value) {
      assert.ok(!this.disabled,"disabled "+this.id);
      if(value!==undefined)this.value=String(value);
      const fn=this.listeners[k] || this["on"+k];
      assert.ok(fn,"missing "+k+" handler for "+this.id);
      fn({target:this});
    }
    click(){
      if(this.tagName==="A"){
        assert.ok(urls.has(this.href));
        saved.push({name:this.download,data:urls.get(this.href)});
      } else this.fire("click");
    }
  }
  class Option extends Element {
    constructor(label,value){super("option");this.value=String(value);this.textContent=label;}
  }
  for(const [,tag,attrs,id] of body.matchAll(/<(\w+)\b([^<>]*\bid="([^"]+)"[^<>]*)>/g)){
    assert.equal(nodes[id],undefined,id);
    const item=nodes[id]=new Element(tag);
    item.id=id;
    item.hidden=/\bhidden\b/.test(attrs);
    item.disabled=/\bdisabled\b/.test(attrs);
    item.value=attrs.match(/value="([^"]*)"/)?.[1]||"";
    item.href=attrs.match(/href="([^"]*)"/)?.[1]||"";
  }
  for(const [,id,opts] of body.matchAll(/<select\b[^>]*\bid="([^"]+)"[^>]*>([\s\S]*?)<\/select>/g)) {
    for(const [,attrs,text] of opts.matchAll(/<option\b([^>]*)>([^<]+)<\/option>/g)) {
      const item=new Option(text,attrs.match(/\bvalue="([^"]*)"/)?.[1]??text);
      nodes[id].append(item);
      if(/\bselected\b/.test(attrs))nodes[id].value=item.value;
    }
  }
  for(const [,id,value] of html.matchAll(/<script type="application\/json" id="(period-\d+)">([^<]*)<\/script>/g)) {
    nodes[id]=new Element("script");
    nodes[id].textContent=value;
  }
  const document={
    getElementById(id){assert.ok(nodes[id],"missing #"+id);return nodes[id];},
    querySelectorAll(selector){
      assert.equal(selector,"[data-mode]");
      return Array.from(body.matchAll(/data-mode="([^"]+)"/g),m=>{
        const node=new Element("button");node.dataset.mode=m[1];return node;
      });
    },
    createElement(tag){assert.notEqual(tag,"script");return new Element(tag);},
    createElementNS(ns,tag){assert.equal(ns,"http://www.w3.org/2000/svg");return new Element(tag);},
    body:new Element("body")
  };
  const location=new URL("file:///D:/Học%20nghiệp%20vụ/"+topic+"/index.html");
  const box=vm.createContext({document, Option, Blob, Intl, location,
    fetch:()=>assert.fail("network"),setTimeout:fn=>fn(),
    URL:{createObjectURL(blob){const url="blob:t"+saved.length;urls.set(url,blob);return url;},
      revokeObjectURL(url){assert.ok(urls.delete(url));}}});
  box.window=box;
  if(topic==="appointments")Object.defineProperty(box,"AppointmentOutcomes",{
    get(){outcomeReads++;return storedOutcome;},set(value){storedOutcome=value;}, configurable:true
  });
  for(const js of blocks(html))vm.runInContext(js,box,{filename:topic,timeout:8000});
  return {ui:nodes,box,saved,reads:()=>outcomeReads};
}


test("P13 nạp từng kỳ, đối chiếu 32 × 3 × 23 lịch và xuất CSV từ máy 65",async()=>{
  const {ui:u,saved}=open("refill");
  assert.equal(u.error.hidden,true);
  assert.equal(u.results.hidden,false);
  assert.equal(u.netRate.textContent,"98,031%");
  assert.equal(u.atmRate.textContent,"74,026%");
  assert.equal(u.atmText.textContent,"57 / 77 bó · thiếu 20");
  assert.equal(u.netText.textContent,"11.453 / 11.683 bó · thiếu 230");
  assert.equal(u.machine.value,"65");
  assert.equal(u.dayPick.value,"12");
  assert.equal(u.daily.children.length,14);
  assert.equal(u.grid.children.length,180);
  u.filter.fire("change","low");
  assert.equal(u.grid.children.length,5);
  u.csvDay.click();
  u.csvMap.click();
  assert.match(saved[0].name,/ky01_reversal.*may65\.csv$/);
  assert.equal((await saved[0].data.text()).trim().split("\n").length,29);
  assert.equal((await saved[1].data.text()).trim().split("\n").length,361);
  let checked=0;
  for(let i=1;i<=32;i++){
    u.period.fire("change",i);
    assert.ok(u.error.hidden && !u.results.hidden,"period "+i);
    assert.equal(u.period.value,String(i));
    const raw=JSON.parse(u["period-"+i].textContent);
    for(const scenario of ["base","reversal","shift"]) {
      u.scene.fire("change",scenario);
      const options=raw.scenes[scenario].methods;
      checked+=Object.keys(options).length;
      const score=options["p180-w75-c1-s1"].score;
      const display=(100*score.served_bundles/score.demand_bundles).toLocaleString(
        "vi-VN",{minimumFractionDigits:3,maximumFractionDigits:3})+"%";
      assert.equal(u.netRate.textContent,display,"period "+i+" / "+scenario);
    }
  }
  assert.equal(checked,2208);
  u.pair.fire("change",3);
  u.selectA.fire("change","reference");
  assert.equal(u.selectA.value,"reference");
  u.reset.click();
  assert.equal(u.atmRate.textContent,"74,026%");
  u["period-2"].textContent=u["period-1"].textContent;
  u.period.fire("change",2);
  assert.ok(!u.error.hidden && u.results.hidden && u.csvDay.disabled);
  assert.equal(u.atmRate.textContent,"");
});

test("P04 giữ cả hai nhóm danh mục và hai phép kiểm",()=>{
  const {ui:u}=open("reserve");
  assert.ok(!u.ready.hidden && u.invalid.hidden && !u.approved.hidden);
  assert.equal(u.source.options.length,12);
  assert.equal(u.source.options[0].value,"approved");
  assert.equal(u.scoreDelta.textContent,"+106,14");
  assert.equal(u.tailDelta.textContent,"+355,08");
  u.thirty.click();
  assert.match(u.adjusted.textContent,/-0,39/);
  assert.match(u.approved.textContent,/33 lần vượt/);
  assert.match(u.approved.textContent,/28 lần vượt/);
  u.source.fire("change","dry");
  assert.equal(u.scoreDelta.textContent,"+103,51");
});

test("P09 có điểm hòa, đổi lịch đứng đầu và cân đối 750 hồ sơ qua từng ngày",()=>{
  const {ui:u}=open("roster");
  assert.equal(u.lead.textContent,"Cân bằng dẫn đầu");
  u.weight.fire("input",0);
  assert.equal(u.lead.textContent,"Dự báo dẫn đầu");
  u.weight.fire("input",1000);
  assert.equal(u.lead.textContent,"Cố định dẫn đầu");
  for(const button of [u.lo,u.hi]) {
    button.click();
    assert.match(u.lead.textContent,/hòa$/);
  }
  for(let i=0;i<5;i++) {
    u.time.fire("change",i);
    for(let j=0;j<20;j++){
      u.day.fire("change",j);
      assert.equal(u.ledger.children.length,3);
      for(const row of u.ledger.children){
        const counts=row.children.slice(1,4).map(e=>Number(e.textContent));
        assert.equal(counts.reduce((x,y)=>x+y,0),750);
      }
    }
  }
});

test("P07 so 12 ca đã chấm, tải cặp biến động cùng lịch, không thể gọi máy chủ",async()=>{
  const {ui:u,saved,box}=open("shift");
  assert.equal(u.result.hidden,false);
  assert.equal(u.sample.options.length,12);
  assert.equal(u.methodA.options.length,4);
  assert.equal(u.run,undefined);
  assert.doesNotMatch(page("shift"),/solve\(e\)|setupLocal|live-|\/api\/|Vừa tính trên máy/);
  for(const option of u.sample.options){
    u.sample.fire("change",option.value);
    assert.match(u.status.textContent,/Mẫu đã chấm/);
    assert.match(u.headline.innerHTML,/nghìn đồng/);
    assert.doesNotMatch(u.timeline.innerHTML,/NaN|Infinity/);
  }
  u.sample.fire("change","small-slowdown");
  const before=u.origin.textContent;
  u.paired.click();
  assert.equal(u.sample.value,"small-cluster");
  assert.equal(u.origin.textContent,before);
  u.evidence.click();
  const bundle=JSON.parse(await saved[0].data.text());
  for(const key of ["slowdown","cluster"]){
    assert.deepEqual(bundle.records[key],JSON.parse(box.ShiftCases["small-"+key]));
  }
  u.download.click();
  assert.match(saved[1].name,/\.csv$/);
});

test("P07 chỉ đọc kết quả sau khi chốt, tách 30 hạt khỏi ghi chú kiểm định",()=>{
  const {ui:u,reads}=open("appointments");
  assert.ok(u.error.hidden && !u.screen.hidden && u.after.hidden);
  assert.equal(u.seed.children.length,30);
  assert.equal(u.seed.value,"19710");
  assert.equal(u.shift.href,"../shift/index.html");
  assert.equal(u.home.href,"../index.html");
  assert.equal(!!u.trial,hasTrial);
  if(hasTrial)assert.match(bare(page("appointments")),/Trong 313 ca tăng điểm, 54 ca/);
  u.manual.fire("change","candidate");
  assert.equal(reads(),0);
  u.reveal.click();
  assert.ok(reads()>0 && !u.after.hidden);
  assert.match(u.receipt.innerHTML,/−24\.622/);
  assert.match(u.totals.innerHTML,/8 thắng · 19 hòa · 3 thua/);
  u.filter.fire("change","loss");
  assert.match(u.rowCount.textContent,/3 \/ 30/);
  u.hide.click();
  assert.ok(u.after.hidden);
});

if(scale)test("P01 tách mẫu chính 30 ca khỏi thử tải, đối chiếu cận của ca 18",()=>{
  const {ui:u,box}=open("scale");
  const source=JSON.parse(files["scale/cases.json"]);
  assert.deepEqual(source,JSON.parse(vm.runInContext("JSON.stringify(SCALE_DATA)",box)));
  assert.deepEqual(source.reviewed.groups.map(g=>[g.n,g.rows.length]),[[100000,30],[1000000,3],[10000000,1]]);
  assert.ok(!u.viewer.hidden&&u.fault.hidden);
  assert.equal(u.mode.value,"reviewed");
  assert.equal(u.sample.children.length,1);
  u.size.fire("change",0);
  assert.equal(u.sample.children.length,30);
  u["looser-price"].click();
  assert.equal(u.sample.value,"17");
  assert.match(u.delta.textContent,/\+9\.671 đ.*\+10\.418 đ.*-747 đ/);
  assert.equal(u["value-rate"].textContent,"+0,0060772%");
  assert.equal(u["gap-rate"].textContent,"89,7874%");
});
