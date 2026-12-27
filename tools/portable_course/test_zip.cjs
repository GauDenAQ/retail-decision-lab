"use strict";

// Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận
// All page code and workbook data come from a validated ZIP. No package installation.
const assert = require("node:assert/strict");
const {test} = require("node:test");
const {execFileSync} = require("node:child_process");
const {createHash} = require("node:crypto");
const {readFileSync} = require("node:fs");
const {resolve} = require("node:path");
const vm = require("node:vm");
const root = resolve(__dirname, "../..");
const reader = `
import json,sys
from tools.portable_course.build import files_for_test
members = files_for_test(sys.argv[1])
sys.stdout.buffer.write(json.dumps({k:v.decode("utf8") for k,v in members.items()},
                                   ensure_ascii=False).encode("utf8"))
`;
const zip = process.env.RDL_COURSE_ZIP || "";
const files = JSON.parse(execFileSync(process.env.PYTHON || "python", [
  "-B","-S","-c",reader,zip ? resolve(zip) : ""
],{cwd:root,encoding:"utf8",maxBuffer:32*1024*1024}));
const hash = (data,mode="hex")=>createHash("sha256").update(data).digest(mode);
const scripts = key=>[...files[key].matchAll(/<script>([\s\S]*?)<\/script>/g)].map(m=>m[1]);
const markup = key=>files[key].replace(/<(style|script)\b[^>]*>[\s\S]*?<\/\1>/g,"");
const notice = "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận";
const paths = ["catalog","scheduling","stress","practice"].map(v=>v+"/index.html");
const [catalog,schedule,stress,practice] = paths;
const disconnected = ()=>assert.fail("Unexpected request");

// Only DOM helpers come from the shared test harnesses. Inject the ZIP page and scripts.
function fragment(file, from, until) {
  const code = readFileSync(resolve(root,file),"utf8");
  const i=code.indexOf(from), j=code.indexOf(until,i+1);
  assert.ok(i>=0 && j>i, "Review DOM harness boundaries in "+file);
  return code.slice(i,j);
}

test("Đủ 83 tệp, 12 trang, hai bảng dấu và CSP khớp từng khối JavaScript",()=>{
  assert.equal(Object.keys(files).length,83);
  assert.equal(hash(files["SHA256SUMS.txt"]),"13b9f321bce52481a8e1a1f3dfdae091d6c5fca69dfa273825ac36e394e20915");
  assert.equal(hash(files["catalog/SHA256SUMS.txt"]),"37e28f20988a67656ace933303a1e32c2afcfa575447047db4b0621d28b4fb59");
  assert.equal(hash(files["catalog/classic.html"]),"0e7a219f0d6e951139044a27600c485db15481185a15e6eb636d48848d7dd831");
  for (const [prefix,count] of [["",82],["catalog/",75]]) {
    const sums = files[prefix+"SHA256SUMS.txt"].trimEnd().split("\n");
    assert.equal(sums.length,count);
    for (const line of sums) {
      const [digest,key]=line.split("  ");
      assert.equal(hash(files[prefix+key]),digest,key);
    }
  }
  let pages=0, codeCount=0;
  for (const [key,content] of Object.entries(files)) {
    assert.doesNotMatch(content,/(?:https?|file|ftp|wss?):\/\/|\/api\/|github|localhost|www\.|\b(?:fetch|XMLHttpRequest|sendBeacon|WebSocket|EventSource|serviceWorker)\b/i,key);
    if (!key.endsWith(".html")) continue;
    pages++;
    assert.ok(content.includes(notice));
    const policy=content.match(/http-equiv="Content-Security-Policy"\s+content="([^"]+)"/)[1];
    assert.ok(policy.includes("default-src 'none'"));
    if (key === catalog) {
      assert.equal(scripts(key).length,1);
      assert.equal((content.match(/http-equiv="Content-Security-Policy"/gi)||[]).length,1);
      assert.equal(policy,"default-src 'none'; script-src 'sha256-"+hash(scripts(key)[0],"base64")+
        "'; style-src 'unsafe-inline'; img-src data:; connect-src 'none'; object-src 'none'; base-uri 'none'; form-action 'none'; frame-src 'none'");
    }
    for (const code of scripts(key)) {
      codeCount++;
      new vm.Script(code,{filename:key});
      assert.ok(policy.includes("connect-src 'none'"));
      assert.ok(policy.includes("'sha256-"+hash(code,"base64")+"'"));
    }
    for (const [,href] of markup(key).matchAll(/(?:href|src)="([^"]+)"/g)) {
      if (href.startsWith("data:image/svg+xml;base64,")) continue;
      const url=new URL(href,"file:///Kh%C3%B3a%20h%E1%BB%8Dc/"+key);
      assert.equal(url.protocol,"file:");
      assert.ok(url.pathname.startsWith("/Kh%C3%B3a%20h%E1%BB%8Dc/"));
      assert.ok(Object.hasOwn(files,url.pathname.slice("/Kh%C3%B3a%20h%E1%BB%8Dc/".length)),key+" -> "+href);
    }
  }
  assert.deepEqual([pages,codeCount],[12,20]);
  for (const k of paths) {
    assert.ok(markup("index.html").includes('href="'+k+'"'));
    assert.match(markup(k),/<a class="brand" href="\.\.\/index\.html"/);
  }
  assert.ok(!files["index.html"].includes("{{"));
});

function catalogFixture(start="") {
  const html = files[catalog].replace(/<style>[\s\S]*?<\/style>/g,"").replace(/<script>[\s\S]*?<\/script>/g,"");
  const helper = fragment("publication/portal/test_directory.cjs","const decode =","function boot(");
  const text = node=>node.textContent.replace(/\s+/g," ").trim();
  let change;
  const url = new URL("file:///Course/catalog/index.html"+start);
  const location = {
    get href() {return url.href;}, get hash() {return url.hash;},
    set hash(v) {const old=url.hash; url.hash=v; if (url.hash!==old) change();}
  };
  const document = vm.runInNewContext(helper+"\nmakeDocument(location)",
    {html,location,URL,assert,text,href:n=>n.getAttribute("href")});
  const window = {addEventListener(k,cb){assert.equal(k,"hashchange");change=cb;},scrollTo(){},scrollBy(){}};
  class FormData {
    constructor(form) {this.form=form;}
    *[Symbol.iterator]() {
      for (const el of this.form.querySelectorAll("select[name]")) {
        if (!el.disabled) yield [el.getAttribute("name"),el.value];
      }
    }
  }
  vm.runInNewContext(scripts(catalog)[0],{window,document,location,FormData,fetch:disconnected});
  const all = s=>Array.from(document.querySelectorAll(s));
  const one = s=>{assert.equal(all(s).length,1,s);return all(s)[0];};
  async function submit(params) {
    const form=one("#controls");
    assert.equal(all("#controls select").length,Object.keys(params).length);
    for (const [k,v] of Object.entries(params)) one("#controls select[name="+k+"]").value=String(v);
    let prevented=false;
    await form.onsubmit({preventDefault(){prevented=true;}});
    assert.ok(prevented);
    assert.match(text(one("#alert")),/^Đã đọc lượt chạy /);
  }
  return {text,one,all,location,submit};
}

test("Danh mục giữ đủ 16 bài và thay đổi đối chứng ở P09",()=>{
  const {all,one,text}=catalogFixture();
  assert.equal(all("#pd-list a").length,16);
  assert.equal(one(".brand").getAttribute("href"),"../index.html");
  one("#pd-find").value="hang doi";
  one("#pd-find").oninput();
  one("#pd-list a").activate();
  assert.equal(one("#pd-select").value,"P09");
  assert.match(text(one(".pd-diff")),/^(−|-)15,4 hồ sơ/);
  one("#pd-method").change("baseline");
  assert.match(text(one(".pd-diff")),/^\+164,2 hồ sơ/);
  assert.equal(text(one(".pd-label")),"Kém hơn");
});

// Compute both differences directly from the archived evidence, never from displayed delta.
function differences(evidence) {
  const {solve,baseline,...others}=evidence.methods;
  const best=Math.max(baseline.kpi,...Object.values(others).map(m=>m.kpi));
  return [baseline.kpi,best].map(x=>{
    const gap=solve.kpi-x;
    return (gap>0?"+":"")+gap.toLocaleString("vi-VN",{maximumFractionDigits:2});
  });
}

test("Thử nghiệm hiển thị hai hiệu trên 12 dòng và đủ 44 cấu hình đã lưu",async ()=>{
  const {location,all,one,text,submit}=catalogFixture("#lab");
  const db=JSON.parse(files["catalog/catalog.json"]);
  assert.match(text(one("title")),/v2\.7\.0$/);
  assert.ok(markup("index.html").includes('href="catalog/index.html#lab"'));
  assert.deepEqual(all("#main thead th").map(text),["Quyết định","Quy mô","Quy tắc gốc","Đề xuất",
    "So với gốc","So với cách khác tốt nhất","Tổng thời gian","Vi phạm khi chốt"]);
  const rows=all("#main tbody tr");
  assert.equal(rows.length,12);
  assert.match(text(one("#main")),/sau khi chấm từng lượt, gồm cả quy tắc gốc/);
  const load = snapshot => JSON.parse(files["catalog/"+snapshot.result.evidence]);
  let seen=0;
  for (const [i,p] of db.projects.entries()) {
    const row=rows[i], chosen=p.snapshots.find(s=>s.default);
    assert.equal(row.querySelector("a").getAttribute("href"),"#"+p.pid);
    assert.deepEqual(Array.from(row.querySelectorAll("td b"),text),differences(load(chosen)));
    assert.equal(text(row.children[7]),String(load(chosen).violations));
    location.hash="#"+p.pid;
    for (const s of p.snapshots) {
      if (Object.keys(s.params).length) await submit(s.params);
      const ev=load(s);
      assert.equal(ev.project,p.pid);
      assert.equal(one("#results a[target=_blank]").getAttribute("href"),s.result.evidence);
      assert.deepEqual(all("#results .kpis b").slice(0,2).map(text),differences(ev),s.result.evidence);
      const labels=all("#results .kpis small").map(text);
      assert.match(labels[0],/^So với gốc · .+/);
      assert.match(labels[1],/^So với cách khác tốt nhất · .+/);
      assert.ok(text(one("#results")).includes("Vi phạm khi chốt · "+ev.violations+"."));
      assert.equal(text(one("#results")).includes("Sau biến động mô phỏng"),p.pid==="P04");
      if (p.pid==="P04") {
        const values=["loss","capital"].map(k=>Math.max(0,ev.methods.solve["realized_"+k]-ev.n*ev.params[k+"_each"])
          .toLocaleString("vi-VN",{maximumFractionDigits:2}));
        assert.ok(text(one("#results")).includes("vượt trần tổn thất "+values[0]+" và vượt trần vốn "+values[1]+" nghìn đồng."));
      }
      seen++;
    }
  }
  assert.equal(seen,44);
});

test("P04 tách 0 vi phạm khi chốt khỏi 12.272,41 nghìn đồng vượt trần tổn thất sau sốc",async ()=>{
  assert.ok(markup("index.html").includes('href="catalog/index.html#P04"'));
  const {one,all,text,submit}=catalogFixture("#P04");
  const result=()=>text(one("#results"));
  const kpis=()=>all("#results .kpis b").slice(0,2).map(text);
  const initial=result();
  assert.match(initial,/vượt trần tổn thất 0 và vượt trần vốn 0 nghìn đồng/);
  assert.deepEqual(kpis(),["+3.172,64","-2,28"]);
  await submit({capital_each:125,pd_shock:4});
  assert.deepEqual(all("#results .kpis small").slice(0,2).map(text),
    ["So với gốc · Theo bảng bậc","So với cách khác tốt nhất · Lợi ích trên vốn"]);
  assert.deepEqual(kpis(),["+4.166,4","+45,58"]);
  assert.match(result(),/Vi phạm khi chốt · 0\./);
  assert.match(result(),/Sau biến động mô phỏng · Đề xuất vượt trần tổn thất 12\.272,41 và vượt trần vốn 0 nghìn đồng\./);
  assert.match(result(),/Việc đáp ứng giới hạn dự báo không bảo đảm đáp ứng dưới cú sốc/);
  assert.equal(one("#results a[target=_blank]").getAttribute("href"),"evidence/P048.json");
  one("#controls").onreset();
  assert.equal(result(),initial);
  assert.equal(text(one("#alert")),"");
});

test("P01 khớp bìa, ba mẫu hoạt động cả khi có tham số local và không có lệnh gửi",()=>{
  const [saved,model,app]=scripts(schedule);
  assert.doesNotMatch(files[schedule],/Chạy trên máy|id="run"|M\.submit/);
  const cases = vm.runInNewContext(saved+"\nglobalThis.ScheduleCases;");
  const helper = fragment("scheduling_app/web/test_dom.cjs","function fixture(", 'test("offline:');
  const fixture = vm.runInNewContext(helper+"\nfixture",{
    assert,vm,URL,URLSearchParams,AbortController,TextEncoder,setTimeout,clearTimeout,require,
    html:markup(schedule),cases,source:n=>({"model.js":model,"app.js":app})[n]
  });
  const cover = markup("index.html");
  assert.ok(cover.includes('href="scheduling/index.html#open"'));
  const {$,set}=fixture("file:///Course/scheduling/index.html?local=1#open",disconnected);
  assert.equal($("invalid").hidden,true,$("invalid").textContent);
  for (const [id,value] of [["score","1.400.954"],["upper","1.401.095"],["gap","141"]]) {
    assert.equal($(id).textContent,value);
    assert.ok(cover.includes(value+" đ"));
  }
  set("funds",0,"input");
  set("slots",0,"input");
  assert.match($("preview").textContent,/thiếu 1\.320\.000/);
  assert.equal($("gap").textContent,"141");
  $("exchange").click();
  assert.equal($("score").textContent,"10.075.000");
  $("combined").click();
  set("filter","blocked");
  assert.equal($("score").textContent,"133.179");
  assert.equal($("count").textContent,"4 khách phù hợp");
});

test("Độ nhạy giữ nguyên dữ liệu, cả 11 kịch bản, 10 phụ phí và 453 lựa chọn mức phục vụ",()=>{
  const [data,app]=scripts(stress), html=markup(stress);
  const db=JSON.parse(files["stress/summary.json"]);
  assert.equal(data,"const RESEARCH = "+files["stress/summary.json"].trim()+";\n");
  assert.ok(html.includes('href="../catalog/studio/index.html"'));
  assert.ok(html.includes('href="summary.json"'));
  const links=["P02","P03","P13"].map(id=>({hash:"#"+id,setAttribute(k,v){this[k]=v;},
    removeAttribute(k){delete this[k];}}));
  const fields={scenario:{},phase:{},label:{},title:{},output:{querySelector:()=>({innerText:"answer"})},
    sources:{},changed:{},extra:{querySelector:()=>({})},more:{},bonus:{value:"full"},fee:{value:"250"},
    threshold:{value:"980",setAttribute(k,v){this[k]=v;}},reset:{}};
  Object.defineProperty(fields.scenario,"innerHTML",{
    set(value){this.value=value.match(/value="([^"]+)"/)[1];}
  });
  const ctx=vm.createContext({
    location:{hash:""},window:{addEventListener(k,cb){this[k]=cb;}},fetch:disconnected,
    document:{querySelectorAll:()=>links,getElementById:k=>fields[k]}
  });
  vm.runInContext(data,ctx);
  vm.runInContext(app,ctx);
  assert.match(fields.phase.textContent,/P03/);
  const choices=vm.runInContext("menu",ctx);
  let layouts=0, rates=0;
  for (const [id,entry] of Object.entries(choices)) {
    ctx.location.hash="#"+id;
    ctx.window.hashchange();
    assert.doesNotMatch(fields.sources.innerHTML,/href=/);
    assert.equal((fields.sources.innerHTML.match(/<code>/g)||[]).length,4);
    for (const key of Object.keys(entry[5])) {
      fields.scenario.value=key;
      fields.scenario.onchange();
      const out=fields.output.innerHTML;
      assert.match(out,/<svg /);
      assert.ok(out.includes(db.studies[id].unit));
      assert.doesNotMatch(out,/NaN|undefined|Infinity|>null</);
      layouts++;
      if (id==="P02" && key==="strict70_k") assert.match(out,/-322,09/);
      if (id==="P03" && key==="reversal") assert.match(out,/Cả hai lịch đều lỗ/);
      if (id==="P13") {
        for(let k=850;k<=1000;k++) {
          fields.threshold.value=String(k);
          fields.threshold.oninput();
          assert.equal(fields.more.innerHTML,ctx.serviceResult(key,k));
          rates++;
        }
        fields.reset.onclick();
        assert.equal(fields.threshold.value,"980");
      }
    }
    if (id==="P03") {
      for (const [mode,result] of Object.entries(db.studies.P03.posthoc_base)) {
        fields.bonus.value=mode;
        fields.bonus.onchange();
        for (const [bp,score] of Object.entries(result.effect_by_bp)) {
          fields.fee.value=bp;
          fields.fee.onchange();
          assert.ok(fields.more.innerHTML.includes(score.mean_k.toLocaleString("vi-VN",{maximumFractionDigits:2})));
        }
      }
    }
  }
  assert.deepEqual([layouts,rates],[11,453]);
});

test("P05–P16 nộp 62 ô, bốn lần khóa, 25 trích dẫn dạng chữ và lưu tệp tiếng Việt",async t=>{
  const html=markup(practice);
  const icon=html.match(/<img src="([^"]+)"/)[1];
  assert.ok(icon.startsWith("data:image/"));
  const helper=fragment("tests/test_practice_dom.cjs","function fixture(","function progress(")
    .replace("https://example.invalid/retail-decision-lab/practice/","file:///Course/practice/")
    .replace('"../mark.svg"',JSON.stringify(icon));
  const source=scripts(practice).map((js,i)=>new vm.Script(js,{filename:"practice-"+i}));
  const fixture=vm.runInNewContext(helper+"\nfixture",{vm,assert,URL,Blob,html,source});
  const f=fixture(t);
  let total=0, locks=0;
  const exercises=Object.entries(f.book.problems);
  assert.equal(exercises.length,12);
  assert.equal(f.book.notice,notice);
  const paths=JSON.stringify(f.book).match(/<code>(?:projects|training)\/[^<]+<\/code>/g);
  assert.equal(paths.length,25);
  for (const [id,p] of exercises) {
    assert.doesNotMatch(p.ask+p.answer+p.reveal,/href=/);
    assert.equal(f.get("topic").value,id);
    assert.equal(f.get("reveal"),null);
    assert.ok(f.get("export").hidden);
    f.type("note","Phương án của tôi · "+id);
    const start = p.reveal ? p.lock : p.fields.length;
    assert.equal(f.get("numbers").children.length,start);
    for(let i=0;i<start;i++) f.type("q"+i,p.fields[i].answer);
    if(p.reveal) {
      f.submit();
      locks++;
      assert.ok(f.get("note").readOnly);
      assert.ok(f.get("reveal"));
      assert.ok(f.get("export").hidden);
      for(let i=start;i<p.fields.length;i++) f.type("q"+i,p.fields[i].answer);
    }
    f.submit();
    const n = p.fields.length;
    assert.ok(f.get("feedback").textContent.startsWith("Đúng "+n+" / "+n+" "));
    total+=n;
    f.type("learning","Thử đảo giả định.");
    f.get("export").click();
    const {link,blob}=f.downloads.at(-1);
    const text=Buffer.from(await blob.arrayBuffer()).toString("utf8");
    assert.equal(link.download,"Retail-Lab-"+id+".txt");
    assert.ok(text.startsWith("\uFEFF"+notice));
    assert.ok(text.includes("Phương án của tôi · "+id));
    assert.ok(text.includes("Thử đảo giả định."));
    assert.match(text,/training\/defense/);
    assert.doesNotMatch(text,/https?:|github/i);
    f.timers.shift()();
    f.get("next").click();
  }
  assert.deepEqual([total,locks],[62,4]);
  assert.match(f.get("progress").textContent,/12 \/ 12/);
});
