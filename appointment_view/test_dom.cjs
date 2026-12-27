"use strict";
const {test}=require("node:test");
const assert=require("node:assert/strict");
const {readFileSync}=require("node:fs");
const {join}=require("node:path");
const vm=require("node:vm");
const source=file=>readFileSync(join(__dirname,"..","docs","appointments",file),"utf8");
const html=source("index.html");

class Element {
  constructor(tag) {
    Object.assign(this,{tag,value:"",listeners:{},attrs:{},children:[],hidden:false,
      dataset:{},clientWidth:540,parentElement:{scrollTop:0}});
  }
  append(...items){this.children.push(...items);}
  add(x){this.append(x);}
  set innerHTML(x){this.children=[String(x)];}
  get innerHTML(){return this.children.join("");}
  set textContent(x){this.children=[String(x)];}
  get textContent(){return this.children.map(c=>typeof c==="string"?c:c.textContent).join("");}
  setAttribute(key,value){this.attrs[key]=value;}
  replaceChildren(...children){this.children=children;}
  addEventListener(event,fn){this.listeners[event]=fn;}
  focus(){this.focused=true;}
  scrollIntoView(){this.seen=true;}
  click(target=this){this.listeners.click({target});}
  edit(value,action="change"){this.value=String(value);this.listeners[action]({target:this});}
}
class Option extends Element {
  constructor(label,value){super("option");this.value=value;this.textContent=label;}
}
function setup(protocol="file:",corrupt=false) {
  const nodes={};
  for(const [,tag,attrs,id] of html.matchAll(/<(\w+)\b([^>]*\bid="([^"]+)"[^>]*)>/g)) {
    assert.equal(nodes[id],undefined,"repeated "+id);
    const el=nodes[id]=new Element(tag);
    el.hidden=attrs.includes("hidden");
    el.value=attrs.match(/\bvalue="([^"]*)"/)?.[1]||"";
    el.href=attrs.match(/\bhref="([^"]*)"/)?.[1]||"";
  }
  const context={location:{protocol},document:{
    getElementById(id){assert.ok(nodes[id],"missing "+id);return nodes[id];},
    createElement(tag){return new Element(tag);}
  },Option};
  let reads=0, loaded=null;
  Object.defineProperty(context,"AppointmentOutcomes",{
    get(){reads++;return loaded;},
    set(val){loaded=val;},
    configurable:true
  });
  const box=vm.createContext(context);
  for(const file of ["signals.js","model.js","outcomes.js","app.js"]) {
    if(file==="app.js"&&corrupt) delete box.AppointmentSignals.menus["19701"];
    vm.runInContext(source(file),box,{filename:file,timeout:3000});
  }
  return {u:nodes,reads:()=>reads};
}

test("Mở tệp ngoại tuyến không đọc kết quả ẩn trước khi chốt",()=>{
  const {u,reads}=setup();
  assert.equal(u.error.hidden,true);
  assert.equal(u.screen.hidden,false);
  assert.equal(u.seed.children.length,30);
  assert.equal(u.seed.value,"19710");
  assert.equal(u.signal.children.length,3);
  assert.equal(u.shift.href,"../shift/index.html");
  assert.equal(u.home.href,"../index.html");
  assert.equal(u.after.hidden,true);
  assert.equal(u.actual.innerHTML,"");
  assert.equal(u.advice.textContent,"Theo hạn hẹn");
  assert.equal(u.manual.value,"reference");
  assert.ok(u.chart.innerHTML.includes('role="img"'));
  assert.doesNotMatch(u.chart.innerHTML,/NaN|Infinity/);
  u.viewC.click();
  u.six.click();
  u.fee.edit(4548,"input");
  assert.equal(u.advice.textContent,"Theo thời lượng");
  assert.equal(u.slider.value,"4548");
  u.slider.edit(4549,"input");
  assert.equal(u.advice.textContent,"Theo hạn hẹn");
  assert.equal(u.fee.value,"4549");
  u.turns.children[0].children[1].children[0].click();
  assert.equal(u.fee.value,"4548");
  assert.equal(u.fee.focused,true);
  assert.equal(reads(),0);
  assert.equal(u.error.hidden,true);
});

test("Chọn lịch khác, kiểm sau phí và bảo toàn 30 lựa chọn tự động",()=>{
  const {u,reads}=setup("https:");
  assert.equal(u.shift.href,"../shift/");
  assert.equal(u.home.href,"../");
  u.manual.edit("candidate");
  assert.equal(reads(),0);
  u.reveal.click();
  assert.ok(reads()>0);
  assert.equal(u.after.hidden,false);
  assert.match(u.receipt.innerHTML,/−24\.622/);
  assert.match(u.totals.innerHTML,/775 → 774/);
  assert.match(u.totals.innerHTML,/8 thắng · 19 hòa · 3 thua/);
  assert.equal(u.variants.hidden,true);
  u.filter.edit("loss");
  assert.match(u.rowCount.textContent,/3 \/ 30/);
  assert.match(u.list.innerHTML,/19719/);
  const receipt=u.receipt.innerHTML;
  u.viewC.click();
  assert.equal(u.receipt.innerHTML,receipt);
  u.list.click({dataset:{seed:"19719"}});
  assert.equal(u.seed.value,"19719");
  assert.equal(u.actual.innerHTML,"");
  assert.equal(u.after.hidden,true);
  assert.equal(u.totals.innerHTML,"");
  assert.equal(u.filter.value,"all");
  u.reveal.click();
  assert.match(u.receipt.innerHTML,/−42\.000/);
  u.hide.click();
  assert.equal(u.after.hidden,true);
  assert.equal(u.manual.focused,true);
  assert.equal(u.error.hidden,true);
});

test("Cùng thông tin chậm, cùng lịch, hai kết quả sau chấm",()=>{
  const {u,reads}=setup();
  u.signal.edit("slowdown");
  const projected=u.projected.innerHTML;
  const plan=u.manual.value;
  assert.equal(reads(),0);
  u.reveal.click();
  assert.equal(u.variants.hidden,false);
  assert.match(u.totals.innerHTML,/38\.315,7/);
  assert.match(u.totals.innerHTML,/11 thắng · 15 hòa · 4 thua/);
  u.actualC.click();
  assert.match(u.totals.innerHTML,/12\.486,2/);
  assert.match(u.totals.innerHTML,/8 thắng · 14 hòa · 8 thua/);
  assert.equal(u.projected.innerHTML,projected);
  assert.equal(u.manual.value,plan);
  assert.equal(u.actualC.attrs["aria-pressed"],"true");
  u.delay.edit("60");
  assert.equal(u.after.hidden,true);
  assert.equal(u.actualHelp.textContent,"");
  assert.equal(u.list.innerHTML,"");
  assert.equal(u.error.hidden,true);
});

test("Chặn phí sai, đổi ca và kích thước khung đồ thị",()=>{
  const {u}=setup();
  u.reveal.click();
  u.fee.edit("2.5","input");
  assert.equal(u.validation.hidden,false);
  assert.equal(u.reveal.disabled,true);
  assert.equal(u.after.hidden,true);
  assert.equal(u.screen.className,"invalid");
  u.reset.click();
  assert.equal(u.reveal.disabled,false);
  u.zoom.click();
  assert.equal(u.slider.max,"20000000");
  u.fee.edit("20000000","input");
  assert.equal(u.zoom.disabled,true);
  u.zero.click();
  u.zoom.click();
  assert.equal(u.slider.max,"20000");
  u.chart.clientWidth=250;
  u.try19725.click();
  assert.equal(u.advice.textContent,"Phân lại P07");
  assert.match(u.chart.innerHTML,/viewBox="0 0 250 186"/);
  u.reveal.click();
  assert.match(u.receipt.innerHTML,/\+11\.905/);
  u.rule.edit("I");
  assert.equal(u.after.hidden,true);
  u.rule.edit("C");
  assert.equal(u.viewC.attrs["aria-pressed"],"true");
  u.signal.edit("base");
  u.reveal.click();
  u.manual.edit("baseline");
  assert.equal(u.after.hidden,true);
  assert.equal(u.error.hidden,true);
});

test("Thiếu dữ liệu phải dừng trước khi hiển thị dự báo",()=>{
  const {u,reads}=setup("file:",true);
  assert.equal(u.error.hidden,false);
  assert.equal(u.screen.hidden,true);
  assert.equal(reads(),0);
});
