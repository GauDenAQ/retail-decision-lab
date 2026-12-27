"use strict";
// Exercise the page's JS and actual files, with script tags scheduled explicitly.
const assert=require("node:assert/strict");
const {test}=require("node:test");
const path=require("node:path");
const fs=require("node:fs");
const vm=require("node:vm");
const root=path.resolve(__dirname,"../docs/refill");
const read=name=>fs.readFileSync(path.join(root,name),"utf8");
const html=read("index.html");

function boot(broken=false) {
  const nodes=new Map(), scripts=[], downloads=[], links=new Map();
  let focus=null;
  class Node {
    constructor(tag) {
      this.tagName=tag.toUpperCase();
      this.dataset={};
      this.attrs={};
      this.children=[];
      this._text="";
      this.value="";
      this.disabled=this.hidden=false;
      this.tabIndex=0;
      this.offsetTop=0;
    }
    get textContent() {return this._text+this.children.map(n=>n.textContent).join("");}
    set textContent(s) {this.children=[];this._text=String(s);}
    append(...children) {
      for (const child of children) {
        assert.ok(child instanceof Node);
        if (this.id==="grid") child.offsetTop=Math.floor(this.children.length/15);
        if (this.tagName==="HEAD" && child.tagName==="SCRIPT") scripts.push(child);
        this.children.push(child);
        child.parent=this;
      }
    }
    replaceChildren(...children) {this._text="";this.children=[];this.append(...children);}
    remove() {if(this.parent)this.parent.children=this.parent.children.filter(x=>x!==this);}
    setAttribute(k,value) {
      const s=String(value);
      if (["x","y","width","height","cx","cy","x1","x2","y1","y2","r"].includes(k))
        assert.ok(Number.isFinite(Number(value)),k+s);
      this.attrs[k]=s;
    }
    getAttribute(k) {return this.attrs[k]??null;}
    focus() {focus=this;}
    select(value) {
      assert.ok(!this.disabled);
      assert.ok(this.children.some(c=>c.value===String(value)),"option "+value);
      this.value=String(value);
      this.onchange();
    }
    click() {
      if (this.disabled) return;
      if (this.tagName==="A") {
        assert.ok(links.has(this.href));
        downloads.push({file:this.download,blob:links.get(this.href)});
        return;
      }
      assert.ok(this.onclick,"no click handler for "+this.id);
      this.onclick();
    }
    key(key) {
      let prevented=false;
      this.onkeydown({key,preventDefault:()=>{prevented=true;}});
      return prevented;
    }
  }
  for (const [,tag,attrs,id] of html.matchAll(/<(\w+)\b([^<>]*\bid="([^"]+)"[^<>]*)>/g)) {
    const node=new Node(tag);
    assert.ok(!nodes.has(id),"duplicate #"+id);
    node.id=id;
    node.hidden=/\bhidden\b/.test(attrs);
    node.disabled=/\bdisabled\b/.test(attrs);
    nodes.set(id,node);
  }
  const $=id=>{assert.ok(nodes.has(id),"missing #"+id);return nodes.get(id);};
  const document={
    getElementById:$, head:new Node("head"),body:new Node("body"),
    createElement:tag=>new Node(tag),
    createElementNS:(uri,tag)=>{assert.equal(uri,"http://www.w3.org/2000/svg");return new Node(tag);},
    currentScript:null
  };
  const env={document,Blob,Intl,console,setTimeout:fn=>fn(),
    URL:{createObjectURL(blob){const k="blob:download"+downloads.length;links.set(k,blob);return k;},
      revokeObjectURL(url){assert.ok(links.delete(url));}}};
  env.window=env;
  const context=vm.createContext(env);
  const run=file=>vm.runInContext(read(file),context,{filename:file,timeout:5000});
  for (const [,file] of html.matchAll(/<script defer src="([^"]+)"><\/script>/g)) {
    if (!(broken && file.includes("catalog"))) run(file);
  }
  function finish(index=scripts.length-1,how="success") {
    const tag=scripts[index];
    assert.ok(tag);
    assert.match(tag.src,/^\.\/data\/p(0[1-9]|[12]\d|3[0-2])\.js$/);
    if (how==="error") return tag.onerror();
    document.currentScript=tag;
    if (how!=="none") run(how==="wrong"?"data/p02.js":tag.src);
    if (how==="twice") run(tag.src);
    document.currentScript=null;
    tag.onload();
  }
  return {$,scripts,downloads,finish,focused:()=>focus,C:env.AtmCatalog};
}

test("Kỳ 1 máy 65, dòng tiền ngày 12 và phím chọn ngày",()=>{
  const { $,finish,scripts,focused }=boot();
  assert.equal(scripts[0].src,"./data/p01.js");
  assert.equal($("results").hidden,true);
  finish();
  assert.equal($("results").hidden,false);
  assert.equal($("period").children.length,32);
  assert.equal($("scene").children.length,3);
  assert.equal($("pair").children.length,4);
  assert.equal($("netRate").textContent,"98,031%");
  assert.equal($("atmRate").textContent,"74,026%");
  assert.equal($("netText").textContent,"11.453 / 11.683 bó · thiếu 230");
  assert.equal($("atmText").textContent,"57 / 77 bó · thiếu 20");
  assert.match($("risk").textContent,/5 máy dưới 90%/);
  assert.equal($("days").children.length,14);
  assert.equal($("dayPick").children.length,14);
  assert.equal($("dayPick").value,"12");
  assert.equal($("daily").children.length,14);
  assert.equal($("grid").children.length,180);
  assert.equal($("weak").children.length,5);
  assert.ok($("plot").children.some(x=>x.attrs.class==="refilled"));
  assert.equal($("plot").children.filter(x=>x.attrs.class==="unmet").length,2);
  assert.equal($("ledger").textContent,"Đầu2Nạp0Rút2Cuối0Thiếu13");
  assert.equal($("days").children[12].key("ArrowRight"),true);
  assert.equal(focused(),$("days").children[13]);
  assert.equal($("ledger").textContent,"Đầu0Nạp0Rút0Cuối0Thiếu7");
  $("nextLoss").click();
  assert.match($("dayLine").textContent,/Ngày 12/);
  $("days").children[9].click();
  assert.match($("dayLine").textContent,/Chốt ở ngày 7 · Ghé, mức đích 33/);
  assert.match($("ledger").textContent,/Đầu4Nạp29/);
  assert.ok($("days").children[9].key("Home"));
  assert.match($("dayLine").textContent,/Ngày 0/);
  assert.ok($("days").children[0].key("End"));
  assert.match($("dayLine").textContent,/Ngày 13/);
  assert.equal($("dayPick").value,"13");
  $("dayPick").select(12);
  assert.equal($("days").children[12].getAttribute("aria-pressed"),"true");
  assert.match($("decision").textContent,/170 chuyến.+6 chuyến.+284/);
  assert.match($("costs").textContent,/55\.92652\.967\+2\.959/);
  assert.match($("costs").textContent,/57\.70254\.779\+2\.923/);
  assert.match($("metrics").textContent,/Bó khách rút được11\.45311\.458/);
  assert.match($("tradeoff").textContent,/trả cho khách ít hơn 5 bó.+tốn thêm 2\.959/);
  assert.match($("stop").textContent,/0 \/ 23 lịch/);
  assert.match($("total").textContent,/Giảm rồi bật tăngA23 \/ 32/);
});

test("Lọc máy và điều hướng trên lưới theo hàng, nâng cao, đổi lịch rồi trở lại mẫu",()=>{
  const {$,finish,scripts,focused,C}=boot();
  finish();
  $("grid").children[65].key("ArrowDown");
  assert.equal(focused(),$("grid").children[80]);
  focused().click();
  assert.equal($("machine").value,"80");
  assert.equal(focused(),$("grid").children[80]);
  $("filter").select("low");
  assert.equal($("grid").children.length,5);
  assert.equal($("grid").children.filter(c=>c.tabIndex===0).length,1);
  $("weak").children[0].click();
  assert.equal($("machine").value,"65");
  $("filter").select("repeat");
  assert.equal($("grid").children.length,2);
  $("filter").select("today");
  $("days").children[1].click();
  assert.match($("count").textContent,/0 \/ 180 máy/);
  $("machine").select(179);
  assert.match($("dayLine").textContent,/Ngày 1 ·/);
  $("filter").select("all");
  $("machine").select(0);
  assert.equal($("atmName").textContent,"Máy 0");
  for (const i of [1,2,0]) {
    $("pair").select(i);
    $("b").click();
    assert.ok($("context").textContent.endsWith(C.pairs[i].comparison));
  }
  $("pair").select(3);
  assert.equal($("custom").hidden,false);
  assert.equal($("selectA").children.length,23);
  assert.equal($("selectB").children.length,23);
  for (const name of C.methods) {
    $("selectA").select(name);
    assert.ok($("context").textContent.endsWith(name));
    assert.notEqual($("selectB").value,name);
    assert.equal($("boundArea").hidden,!name.startsWith("p180-w75-"));
  }
  $("selectB").select("reference");
  assert.equal($("bound").textContent,"");
  assert.match($("decision").textContent,/cố định/);
  assert.match($("dayLine").textContent,/Chốt từ đầu kỳ/);
  $("swap").click();
  assert.equal($("selectA").value,"reference");
  $("scene").select("shift");
  $("reset").click();
  assert.equal($("custom").hidden,true);
  assert.equal($("atmRate").textContent,"74,026%");
  assert.equal($("period").value,"1");
  assert.equal($("filter").value,"all");
  assert.equal(scripts.length,1);
});


test("Lượt tải cũ, cả cùng mã kỳ, không ghi đè lượt mới. Lỗi tải xóa số liệu cũ",()=>{
  const {$,finish,scripts}=boot();
  finish();
  $("period").select(2);
  assert.equal($("results").hidden,true);
  assert.equal($("csvDay").disabled,true);
  for (const id of ["netRate","atmRate","plot","daily","bound","total","weak"]) assert.equal($(id).textContent,"");
  $("period").select(3);
  $("period").select(2);
  finish(1);
  assert.equal($("results").hidden,true);
  $("scene").select("base");
  finish(3);
  assert.match($("context").textContent,/Kỳ 2 · Cầu gốc/);
  finish(2,"error");
  assert.equal($("error").hidden,true);
  assert.equal($("results").hidden,false);
  $("period").select(4);
  $("period").select(5);
  finish();
  assert.match($("boundLine").textContent,/ngày 10 vẫn còn cách đạt|đạt mục tiêu|không thể đạt/);
  finish(4);
  assert.match($("context").textContent,/Kỳ 5 · Cầu gốc/);
  $("scene").select("reversal");
  assert.match($("boundLine").textContent,/234.+348.+ngày 10 vẫn còn cách đạt/i);
  $("period").select(23);
  for (const mode of ["error","none","twice","wrong"]) {
    finish(scripts.length-1,mode);
    assert.equal($("error").hidden,false);
    assert.equal($("results").hidden,true);
    assert.equal($("csvMap").disabled,true);
    assert.equal($("netRate").textContent,"");
    assert.match($("message").textContent,/p23\.js/);
    $("retry").click();
  }
  finish();
  assert.match($("context").textContent,/Kỳ 23/);
  assert.match($("boundLine").textContent,/268.+684.+đầu ngày 4/);
  assert.match($("bound").textContent,/617327Không/);
  $("period").select(32);
  $("reset").click();
  finish();
  assert.equal($("atmRate").textContent,"74,026%");
  finish(scripts.length-2);
  assert.equal($("atmRate").textContent,"74,026%");
});

test("Tải CSV qua Blob mã UTF-8, đúng 28 dòng ngày và 360 dòng máy",async()=>{
  const {$,finish,downloads}=boot();
  finish();
  $("csvDay").click();
  $("csvMap").click();
  assert.equal(downloads.length,2);
  const [day,all]=downloads;
  assert.match(day.file,/ky01_reversal_p180-w75-c1-s1_p180-w75-c0-s0_may65\.csv$/);
  const daily=await day.blob.text();
  assert.equal(daily.trim().split("\r\n").length,29);
  assert.ok(daily.includes('"1","reversal","A","p180-w75-c1-s1","65","12","2","0","0","2","15","2","13","0"'));
  const contents=await all.blob.text();
  assert.equal(contents.trim().split("\r\n").length,361);
  assert.match(contents,/Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận/);
  assert.deepEqual(Array.from(new Uint8Array(await all.blob.arrayBuffer()).slice(0,3)),[239,187,191]);
});

test("Thiếu catalog thì dừng trước tải, không bật các nút điều khiển",()=>{
  const {$,scripts}=boot(true);
  assert.equal($("error").hidden,false);
  assert.equal($("retry").hidden,true);
  assert.equal($("period").disabled,true);
  assert.equal(scripts.length,0);
});
