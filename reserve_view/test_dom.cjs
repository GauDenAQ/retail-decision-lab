"use strict";
// Minimal DOM simulation for event wiring only. Real layout needs a browser review.
const {test} = require("node:test");
const assert = require("node:assert/strict");
const {readFileSync} = require("node:fs");
const {join} = require("node:path");
const vm = require("node:vm");
const source = name => readFileSync(join(__dirname,name),"utf8");
const html=source("index.html");

class Node {
  constructor(name) {
    this.tagName=name;
    this.attrs={};
    this.children=[];
    this.listeners={};
    this.value="";
  }
  set textContent(value) { this.children=[String(value)]; }
  get textContent() { return this.children.map(v=>typeof v==="string"?v:v.textContent).join(""); }
  setAttribute(k,v) { this.attrs[k]=v; }
  append(...nodes) { this.children.push(...nodes); }
  replaceChildren(...nodes) { this.children=nodes; }
  get options() { return this.children; }
  addEventListener(k,cb) { this.listeners[k]=cb; }
  focus() { this.focused=true; }
  click() { this.listeners.click(); }
  change(value, event="change") { this.value=value; this.listeners[event](); }
  key(key) {
    let prevented=false;
    this.listeners.keydown({key, preventDefault(){prevented=true;}});
    return prevented;
  }
}

function setup(invalid=false, published=false) {
  const ids={};
  for (const match of html.matchAll(/<(\w+)\b([^>]*\bid="([^"]+)"[^>]*)>/g)) {
    const [,tag,attr,id]=match;
    assert.equal(ids[id],undefined,"duplicate id: "+id);
    const el=ids[id]=new Node(tag);
    el.hidden=attr.includes("hidden");
    el.value=attr.match(/value="([^"]*)"/)?.[1] || "";
  }
  for (const match of html.matchAll(/(?:for|aria-labelledby)="([^"]+)"/g))
    assert.ok(ids[match[1]],match[1]);
  for (const match of html.matchAll(/href="#([^"]+)"/g)) assert.ok(ids[match[1]],match[1]);
  const document = {
    getElementById(id) { assert.ok(ids[id],"Missing "+id); return ids[id]; },
    createElement(tag) { return new Node(tag); },
    createElementNS(ns,tag) { return new Node(tag); }
  };
  const box=vm.createContext({document});
  const run=script=>vm.runInContext(script,box,{timeout:3000});
  run(source("data.js"));
  run(source("model.js"));
  // Exercise the published dry view separately even if a future summary is attached.
  if (!published) run("RESERVE_DATA.approved=null;");
  if (invalid) run("RESERVE_DATA.dry.primary.mean=999999;");
  run(source("app.js"));
  return ids;
}

test("Nạp đủ năm tệp tĩnh không phụ thuộc mạng và không đưa dữ liệu vào HTML thô", () => {
  assert.deepEqual(Array.from(html.matchAll(/<script defer src="([^"]+)"/g),m=>m[1]),
                   ["./data.js","./model.js","./app.js"]);
  assert.ok(html.includes('href="./app.css"'));
  assert.ok(html.includes("default-src 'none'"));
  assert.doesNotMatch(html,/\son\w+=|https?:|<style\b|<iframe\b/i);
  assert.doesNotMatch(source("app.js")+source("model.js"),
                      /innerHTML|fetch\(|XMLHttpRequest|sessionStorage|localStorage|\.eval\(|\.style\./);
  assert.ok(source("app.css").includes(":focus-visible"));
  assert.ok(source("app.css").includes("@media(max-width:385px)"));
  const ui=setup();
  assert.equal(ui.invalid.hidden,true);
  assert.equal(ui.ready.hidden,false);
  assert.equal(ui.approved.hidden,true);
  assert.match(ui.evidence.textContent,/Chưa nạp/);
  assert.match(ui.mode.textContent,/Không kiểm định/);
  assert.equal(ui.a.options.length,15);
  assert.equal(ui.b.options.length,15);
  assert.equal(ui.all.children[1].children.length,15);
  assert.equal(ui.source.options.length,11);
});

test("Bản đã duyệt hiển thị đủ số chốt, đổi mẫu và giữ hai cổng khi thử số giả định",()=>{
  const ui=setup(false,true);
  assert.equal(ui.invalid.hidden,true);
  assert.equal(ui.approved.hidden,false);
  assert.equal(ui.source.options.length,12);
  assert.equal(ui.source.options[0].value,"approved");
  assert.equal(ui.scoreDelta.textContent,"+106,14");
  assert.equal(ui.tailDelta.textContent,"+355,08");
  const note=ui.approved.textContent;
  ui.thirty.click();
  assert.match(ui.adjusted.textContent,/-0,39/);
  assert.match(ui.switchPoint.textContent,/0,29891/);
  assert.equal(ui.scoreDelta.textContent,"+106,14");
  ui.free.click();
  assert.match(ui.adjusted.textContent,/\+106,14/);
  for(const label of ["Cổng rủi ro đã qua","33 lần vượt","28 lần vượt","679 danh mục","321","88,58","Vượt cả hai cổng"]) {
    assert.ok(note.includes(label),label+" in "+note);
  }
  ui.swap.click();
  assert.equal(ui.tailDelta.textContent,"-355,08");
  ui.primary.click();
  ui.source.change("dry");
  assert.equal(ui.scoreDelta.textContent,"+103,51");
  ui.source.change("approved");
  assert.equal(ui.scoreDelta.textContent,"+106,14");
  ui.miss.click();
  assert.equal(ui.approved.textContent,note);
});

test("Cặp chính, đổi vai, đổi thế giới, ca riêng và so với lịch rỗng",()=>{
  const ui=setup();
  assert.equal(ui.scoreDelta.textContent,"+103,51");
  assert.equal(ui.tailDelta.textContent,"+349,84");
  assert.ok(ui.a.options.find(v=>v.value==="scalar").disabled);
  ui.swap.click();
  assert.equal(ui.scoreDelta.textContent,"-103,51");
  ui.cost.click();
  assert.ok(ui.scoreDelta.textContent.startsWith("-"));
  assert.ok(ui.tailDelta.textContent.startsWith("-"));
  const risks=ui.stressBars.textContent;
  ui.scene.change("shift");
  assert.equal(ui.stressBars.textContent, risks);
  ui.b.change("keep");
  assert.match(ui.definitions.textContent,/Không hành động/);
  ui.source.change("7");
  assert.equal(ui.portfolio.value,"7");
  assert.match(ui.mode.textContent,/Danh mục 07/);
  ui.source.change("dry");
  ui.primary.click();
  assert.equal(ui.scene.value,"score");
  assert.equal(ui.scoreDelta.textContent,"+103,51");
  assert.ok(!/NaN|Infinity|undefined/.test(ui.plot.textContent));
});

test("Đi bằng bàn phím trên 21 mức và phương án lùi",()=>{
  const ui=setup();
  const steps=ui.steps.children;
  assert.equal(steps.length,22);
  assert.equal(steps.filter(x=>x.tabIndex===0).length,1);
  assert.equal(steps[0].tabIndex,0);
  assert.match(ui.stepDetails.textContent,/32 \/ 1.024/);
  assert.equal(steps[0].key("ArrowRight"),true);
  assert.equal(steps[1].focused,true);
  assert.match(ui.stepDetails.textContent,/52 \/ 1.024/);
  assert.ok(steps[1].className.includes("stop"));
  steps[1].key("End");
  assert.equal(steps[21].tabIndex,0);
  steps[21].key("Home");
  assert.equal(steps[0].tabIndex,0);
  steps[3].click();
  assert.match(ui.stepDetails.textContent,/Đã dừng/);
  ui.level.change("02");
  assert.equal(ui.steps.children[21].tabIndex,0);
  assert.match(ui.calSummary.textContent,/Chọn phương án lùi/);
  ui.family.change("scalar");
  assert.equal(ui.steps.children[0].tabIndex,0);
});

test("Ví dụ giả định không thay số diễn tập và che kết luận khi nhập sai",()=>{
  const ui=setup();
  assert.match(ui.second.textContent,/Qua cổng điểm/);
  const before=ui.scoreDelta.textContent;
  ui.miss.click();
  assert.match(ui.first.textContent,/Dừng/);
  assert.match(ui.second.textContent,/Không mở/);
  ui.weak.click();
  assert.match(ui.first.textContent,/Qua/);
  assert.match(ui.second.textContent,/Dừng/);
  ui.mean.change("","input");
  assert.equal(ui.first.textContent,"");
  assert.equal(ui.second.textContent,"");
  assert.match(ui.conclusion.textContent,/Cần nhập đủ/);
  ui.edge.click();
  ui.sd.change("0","input");
  assert.match(ui.second.textContent,/bằng 0/);
  ui.evA.change("-1","input");
  assert.match(ui.conclusion.textContent,/Số lần vượt/);
  assert.equal(ui.scoreDelta.textContent,before);
});

test("Từ chối khởi động khi nội dung file tóm tắt không khớp sổ",()=>{
  const ui=setup(true);
  assert.equal(ui.ready.hidden,true);
  assert.equal(ui.invalid.hidden,false);
  assert.match(ui.invalid.textContent,/Không thể đối chiếu/);
});
