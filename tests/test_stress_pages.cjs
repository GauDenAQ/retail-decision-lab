const fs = require("node:fs");
const vm = require("node:vm");
const path = require("node:path");
const assert = require("node:assert/strict");
const test = require("node:test");
const read = name => fs.readFileSync(path.join(__dirname,"../docs/stress",name),"utf8");
const ctx = vm.createContext({});
vm.runInContext(read("data.js")+"\n"+read("app.js")+"\nthis.db=RESEARCH;this.panels=menu;",ctx);
for(const [id, menu] of Object.entries(ctx.panels)){
  test(id+" renders all scenarios",()=>{
    const layouts = new Set();
    for(const key of Object.keys(menu[5])){
      const html=ctx.view(id,key);
      assert.match(html,/<svg /);
      assert.match(html,/<table>/);
      assert.ok(html.includes(ctx.db.notice));
      assert.ok(html.includes(ctx.db.studies[id].unit));
      assert.doesNotMatch(html,/NaN|undefined|Infinity|>null</);
      layouts.add(html);
    }
    assert.equal(layouts.size,Object.keys(menu[5]).length);
  });
}
test("adverse decisions",()=>{
  assert.match(ctx.view("P02","strict70_k"),/-322,09/);
  assert.match(ctx.view("P03","reversal"),/Cả hai lịch đều lỗ/);
  assert.match(ctx.view("P03","base"),/27\/30/);
  assert.match(ctx.view("P13","shift"),/<b>premium<\/b>/);
  for(const k of ["base","reversal"])assert.match(ctx.view("P13",k),/<b>Chưa chọn<\/b>/);
});

test("switch tabs, change assumptions, recover unknown hash",()=>{
  const tab = hash => ({hash,setAttribute(k,v){this[k]=v;},removeAttribute(k){delete this[k];}});
  const links=["#P02","#P03","#P13"].map(tab);
  const tag={};
  const items={scenario:{},phase:{},label:{},title:{},output:{querySelector:()=>({innerText:"answer"})},
    sources:{},changed:{},extra:{querySelector:()=>tag},more:{},bonus:{value:"full"},fee:{value:"250"},
    threshold:{value:"980",setAttribute(k,v){this[k]=v;}},reset:{}};
  Object.defineProperty(items.scenario,"innerHTML",{
    set(text){this.value=text.match(/value="([^"]+)"/)[1];}
  });
  const state={location:{hash:"#bogus"},window:{addEventListener(k,v){this[k]=v;}},
    document:{querySelectorAll:()=>links,getElementById:k=>items[k]}};
  vm.runInNewContext(read("data.js")+"\n"+read("app.js"),state);
  assert.ok(items.phase.textContent.startsWith("P03"));
  for(const [id,m] of Object.entries(ctx.panels)){
    state.location.hash="#"+id;
    state.window.hashchange();
    assert.equal(links.filter(a=>a["aria-current"]).length,1);
    assert.equal(links.find(a=>a["aria-current"]).hash,"#"+id);
    for(const key of Object.keys(m[5])){
      items.scenario.value=key;
      items.scenario.onchange();
      assert.equal(items.output.innerHTML,ctx.view(id,key));
      assert.match(items.changed.textContent,/answer/);
      if (id==="P03"){
        for(const plan of ["fixed","full"]){
          items.bonus.value=plan; items.bonus.onchange();
          for(const bp of ["0","25","100","250","500"]){
            items.fee.value=bp;
            items.fee.onchange();
            assert.equal(items.more.innerHTML,ctx.feeResult(plan,bp));
          }
        }
      }
      if (id==="P13"){
        assert.ok(tag.textContent.includes(m[5][key]));
        for(const target of [850,979,980,994,1000]){
          items.threshold.value=String(target); items.threshold.oninput();
          assert.equal(items.more.innerHTML,ctx.serviceResult(key,target));
          assert.equal(items.threshold["aria-valuetext"],(target/10).toLocaleString("vi-VN")+"%");
        }
        items.reset.onclick();
        assert.equal(items.more.innerHTML,ctx.serviceResult(key,980));
      }
    }
  }
});

test("fee sensitivity uses the ten recorded results and no interpolation",()=>{
  const study=ctx.db.studies.P03;
  const fmt=x=>x.toLocaleString("vi-VN",{maximumFractionDigits:2});
  for(const [mode,posthoc] of Object.entries(study.posthoc_base)){
    for(const [bp,e] of Object.entries(posthoc.effect_by_bp)){
      const content=ctx.feeResult(mode,bp);
      const expected=(e.mean_k>0?"+":"")+fmt(e.mean_k);
      assert.ok(content.includes("<b>"+expected+"</b>"));
      assert.ok(content.includes(fmt(e.ci95_k[0])+" đến "+fmt(e.ci95_k[1])));
      assert.ok(content.includes(study.unit));
      assert.ok(content.includes(ctx.db.notice));
      assert.doesNotMatch(content,/NaN|undefined|Infinity|>null</);
      assert.equal(content.includes("Chưa phân biệt"),e.ci95_k[0]<=0 && e.ci95_k[1]>=0);
    }
  }
  assert.match(ctx.feeResult("full","250"),/-147,43/);
  assert.match(ctx.feeResult("full","250"),/237,14/);
});

test("service cutoff includes equality, preserves 98% decisions and fails closed",()=>{
  const strict=ctx.serviceChoice;
  const example=[{through:"49/50",method:"x"},{through:"1",method:"y"}];
  assert.equal(strict(example,980),"x");
  assert.equal(strict(example,981),"y");
  for(const invalid of [1.1,"980",-1,Infinity,NaN,1001]) assert.throws(()=>strict(example,invalid));
  for(const fraction of ["9/0","9/8","2/x","1/999999999999999999999"]){
    assert.throws(()=>strict([{through:fraction,method:"x"}],980));
  }
  for(const [key,scene] of Object.entries(ctx.db.studies.P13.scenes)){
    assert.equal(strict(scene.posthoc_frontier,980),scene.cheapest_at_98);
    assert.equal(strict(scene.posthoc_frontier,1000),null);
    assert.match(ctx.view("P13",key),/146 kỳ/);
  }
});

test("P02 keeps the 70% counterexample distinct from the five preset rates",()=>{
  const panel=ctx.extraPanel("P02","regular70_k");
  assert.match(panel,/971,49/);
  assert.match(panel,/3,45/);
  assert.match(panel,/-33 đến 39,89/);
  assert.match(ctx.view("P02","thin70_k"),/Hậu kiểm hạt 4620/);
  assert.match(ctx.view("P02","thin70_k"),/25%, 50%, 62,5%, 75%, 100%/);
  assert.match(ctx.view("P02","strict70_k"),/từng nhóm giữ nguyên/);
});

test("each pointer to a source exists in the reviewed tree",()=>{
  const repo=path.resolve(__dirname,"..");
  for(const id of Object.keys(ctx.panels)){
    const targets=[...ctx.sources(id).matchAll(/href="([^"]+)"/g)];
    assert.equal(targets.length,4);
    for(const [,url] of targets){
      assert.match(url,/^https:\/\/github\.com\/GauDenAQ\/retail-decision-lab\/(blob|tree)\/main\//);
      const target=path.join(repo,url.split("/main/")[1]);
      assert.ok(fs.existsSync(target),target);
    }
  }
});
