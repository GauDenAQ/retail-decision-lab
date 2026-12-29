"use strict";

// Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận
// Execute the checked-in page and its handlers. No dependencies, network or generated HTML.
const { test } = require("node:test");
const assert = require("node:assert/strict");
const { readFileSync, existsSync } = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");

const root = path.resolve(__dirname, "../..");
const file = name => readFileSync(path.join(root, name), "utf8").replace(/^\uFEFF/, "");
const html = file("docs/index.html");
const app = new vm.Script(file("docs/app.js"), { filename: "docs/app.js" });
const catalog = JSON.parse(file("docs/catalog.json"));
const index = JSON.parse(file("publication/evidence/index.json"));
const projects = index.projects;
const byId = Object.fromEntries(projects.map(p => [p.project, p]));
const gh = "https://github.com/GauDenAQ/retail-decision-lab";
const pages = "https://gaudenaq.github.io/retail-decision-lab/";
const wait = () => new Promise(resolve => setImmediate(resolve));
const json = (data, ok = true) => ({ ok, json: async () => data });
const text = node => node.textContent.replace(/\s+/g, " ").trim();
const href = node => node.getAttribute("href");
const decode = source => source.replace(/&(nbsp|amp|lt|gt|quot|#39);/g, (_, k) =>
  ({ nbsp: "\u00a0", amp: "&", lt: "<", gt: ">", quot: '"', "#39": "'" })[k]);

// A narrow DOM for this page. It models focus and connectedness after replaceChildren/innerHTML,
// and deliberately supports only the selectors and form controls needed by the page.
function makeDocument(location) {
  const voidTags = new Set("area base br col embed hr img input link meta param source track wbr".split(" "));
  const selectors = new Map();
  function simple(source) {
    const m = /^([\w-]*)?(?:([.#])([\w-]+))?(?:\[([\w-]+)(?:=["']?([^"'\]]+)["']?)?\])?$/.exec(source);
    assert.ok(m, "Unimplemented selector " + source);
    const [, tag, mark, name, attr, value] = m;
    return n => (!tag || n.tag === tag) && (!mark ||
      (mark === "#" ? n.id === name : n.classList.contains(name))) &&
      (!attr || (value == null ? n.hasAttribute(attr) : n.getAttribute(attr) === value));
  }
  function matches(source) {
    if (!selectors.has(source)) {
      const options = source.split(",").map(s => {
        const parts = s.trim().split(/\s+/).reverse().map(simple);
        return node => {
          if (!parts[0](node)) return false;
          for (const fn of parts.slice(1)) {
            node = node.parentNode;
            while (node && !fn(node)) node = node.parentNode;
            if (!node) return false;
          }
          return true;
        };
      });
      selectors.set(source, node => options.some(fn => fn(node)));
    }
    return selectors.get(source);
  }
  class Element {
    constructor(tag) {
      this.tag = tag;
      this.parts = [];
      this.parentNode = null;
      this.attrs = new Map();
      this.dataset = {};
      this.disabled = false;
    }
    get children() { return this.parts.filter(n => n instanceof Element); }
    get id() { return this.getAttribute("id") || ""; }
    get className() { return this.getAttribute("class") || ""; }
    set className(s) { this.setAttribute("class", s); }
    get classList() {
      const tokens = new Set(this.className.split(/\s+/).filter(Boolean));
      const toggle = (c, on = !tokens.has(c)) => {
        if (on) tokens.add(c);
        else tokens.delete(c);
        this.className = [...tokens].join(" ");
      };
      return { contains: c => tokens.has(c), toggle, add: c => toggle(c, true) };
    }
    get href() { return new URL(this.getAttribute("href"), location.href).href; }
    set href(s) { this.setAttribute("href", s); }
    get hash() { return new URL(this.href).hash; }
    get value() {
      if (this._value !== undefined) return this._value;
      if (this.tag !== "select") return this.getAttribute("value") ?? this.textContent;
      return (this.children.find(x => x.hasAttribute("selected")) || this.children[0])?.value ?? "";
    }
    set value(s) {
      if (this.tag === "select") assert.ok(this.children.some(x => x.value === String(s)));
      this._value = String(s);
    }
    get isConnected() { return this === document || !!this.parentNode?.isConnected; }
    get textContent() { return this.parts.map(p => typeof p === "string" ? p : p.textContent).join(""); }
    set textContent(text) { this.replaceChildren(String(text)); }
    set innerHTML(source) {
      this.replaceChildren();
      const stack = [this];
      for (const found of source.matchAll(/<!--[\s\S]*?-->|<(\/?)([\w-]+)([^>]*)>|[^<]+/g)) {
        if (found[0].startsWith("<!--")) continue;
        const [, closing, tag, attrs] = found;
        if (!tag) { stack.at(-1).parts.push(decode(found[0])); continue; }
        if (closing) {
          assert.equal(stack.pop().tag, tag, "Closing tag " + tag);
          continue;
        }
        const e = new Element(tag);
        for (const m of attrs.matchAll(/([:\w-]+)(?:\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s>]+)))?/g)) {
          e.setAttribute(m[1], decode(m[2] ?? m[3] ?? m[4] ?? ""));
        }
        stack.at(-1).parts.push(e);
        e.parentNode = stack.at(-1);
        if (!voidTags.has(tag) && !attrs.endsWith("/")) stack.push(e);
      }
      assert.equal(stack.length, 1, "Unclosed tag " + stack.at(-1).tag);
    }
    hasAttribute(k) { return this.attrs.has(k); }
    getAttribute(k) { return this.attrs.get(k) ?? null; }
    setAttribute(k, v) {
      this.attrs.set(k, String(v));
      if (k.startsWith("data-")) {
        this.dataset[k.slice(5).replace(/-(\w)/g, (_, c) => c.toUpperCase())] = String(v);
      }
    }
    replaceChildren(...nodes) {
      for (const n of this.children) n.parentNode = null;
      if (!document.activeElement?.isConnected) document.activeElement = null;
      this.parts = nodes;
      for (const n of this.children) n.parentNode = this;
    }
    querySelectorAll(source) {
      const results = [], test = matches(source);
      function visit(parent) {
        for (const n of parent.parts) {
          if (typeof n === "string") continue;
          if (test(n)) results.push(n);
          visit(n);
        }
      }
      visit(this);
      return results;
    }
    querySelector(source) { return this.querySelectorAll(source)[0] || null; }
    focus() {
      assert.ok(this.isConnected && !this.disabled, "Cannot focus disconnected/disabled control");
      document.activeElement = this;
    }
    getBoundingClientRect() { return { top: 17 }; }
    scrollIntoView() { document.scrolled = this.id; }
    activate() {
      assert.ok(["a", "button"].includes(this.tag) && this.getAttribute("tabindex") !== "-1");
      this.focus();
      if (this.tag === "a") {
        assert.ok(href(this).startsWith("#"));
        location.hash = this.hash;
      } else this.onclick({ target: this });
    }
    change(value) {
      this.focus();
      this.value = value;
      this.onchange({ target: this });
    }
  }
  const document = new Element("document");
  document.getElementById = id => document.querySelector("#" + id);
  document.createElement = tag => new Element(tag);
  document.innerHTML = html;
  document.title = text(document.querySelector("title"));
  return document;
}

function boot(hash = "", { base = pages, respond, mutate } = {}) {
  const url = new URL(hash || base, base), requests = [], listeners = [];
  const location = {
    get href() { return url.href; },
    get hostname() { return url.hostname; },
    get hash() { return url.hash; },
    set hash(s) {
      const old = url.hash;
      url.hash = s;
      if (old !== url.hash) listeners.forEach(fn => fn());
    }
  };
  const document = makeDocument(location);
  const all = (s, n = document) => n.querySelectorAll(s);
  const one = (s, n = document) => {
    const nodes = all(s, n);
    assert.equal(nodes.length, 1, "Expected one " + s + " at " + location.hash);
    return nodes[0];
  };
  if (mutate) mutate(document);
  const window = {
    scrollTo() {}, scrollBy() {},
    addEventListener(k, fn) {
      assert.equal(k, "hashchange");
      listeners.push(fn);
    }
  };
  async function fetch(name, options = {}) {
    requests.push({ name, options });
    const answer = respond?.(name, options);
    if (answer !== undefined) return answer;
    if (name === "catalog.json") return json(structuredClone(catalog));
    throw Error("Unexpected fetch " + name);
  }
  class FormData {
    constructor(f) { this.form = f; }
    *[Symbol.iterator]() {
      for (const n of all("input, select", this.form)) {
        if (!n.disabled && n.hasAttribute("name")) yield [n.getAttribute("name"), n.value];
      }
    }
  }
  app.runInNewContext({ document, window, location, FormData, fetch });
  return { all, one, document, requests, location, go(s) { location.hash = s; } };
}

const outcomes = { BETTER: "Tốt hơn", NO_GAIN: "Hòa", MIXED: "Hỗn hợp", WORSE: "Kém hơn" };
const baseLabels = [
  "Theo phản hồi", "Biểu phí cố định", "Đồng loạt", "Theo bảng bậc",
  "Đến trước", "Hoàn phẳng", "Chia đều", "Tỷ trọng cố định",
  "Đến trước", "Theo nguy cơ", "Đại trà", "Chia đều",
  "Lịch định kỳ", "Mật độ", "Ngưỡng cố định", "Xếp theo ROI"
];
const extraLabels = {
  greedy: "Tham lam", separate: "Từng gói riêng", coordinate: "Tìm kiếm tọa độ",
  large_balance: "Số dư lớn", marginal: "Lợi ích biên", density: "Lợi ích trên vốn",
  per_minute: "Hiệu quả mỗi phút", best_flat: "Tỷ lệ phẳng tốt nhất", mean_only: "Theo trung bình",
  edf: "Gần hạn nhất", roster_edf: "Tối ưu ca, gần hạn trước",
  response: "Xác suất phản hồi", safe_risk: "Nguy cơ có lọc", neyman: "Theo phương sai",
  interim: "Đánh giá giữa kỳ", buffered: "Nạp có dự phòng", unique: "Phủ khách duy nhất",
  planned: "Theo dòng tiền đã biết", value_first: "Lợi ích ròng trước"
};
const nameOf = (p, k) => k === "baseline" ? baseLabels[Number(p.project.slice(1)) - 1] : extraLabels[k];
const formats = [1, 2, 3, 5].reduce((memo, d) => ({
  ...memo, [d]: new Intl.NumberFormat("vi-VN", { maximumFractionDigits: d })
}), {});
const fmt = (v, d = Math.abs(v) < .1 ? 5 : 2) => formats[d].format(v === 0 ? 0 : v);
const delta = v => (v > 0 ? "+" : "") + fmt(v);
const avg = xs => xs.reduce((a,b) => a + b, 0) / xs.length;
const close = (x,y) => assert.ok(Math.abs(x-y) < 1e-8, String(x) + " != " + y);
const profile = p => "#evidence/" + p.project;
const zipURL = gh + "/releases/download/v2.4.0/" + index.archive.name;

test("Evidence, catalog and embedded table encode the same 100 pairs and 335 decisions", () => {
  const doc = makeDocument(new URL(pages));
  assert.equal(doc.querySelector('script[src="app.js"]').hasAttribute("defer"), true);
  const embedded = JSON.parse(doc.getElementById("portfolio-data").textContent);
  assert.equal(embedded.notice, "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận");
  assert.equal(embedded.notice, index.notice);
  assert.equal(embedded.notice, catalog.disclaimer);
  assert.deepEqual(embedded.summary, index.summary);
  assert.deepEqual(embedded.archive, index.archive);
  assert.equal(embedded.projects.length, 16);
  const ids = Array.from({length: 16}, (_,i) => "P" + String(i+1).padStart(2,"0"));
  assert.deepEqual(projects.map(p => p.project), ids);
  assert.deepEqual(Object.keys(catalog.comparison).sort(), ids);
  const counts = {positive:0, zero:0, negative:0, pairs:0, decisions:0, violations:0};
  const groups = {};
  for (const [i,p] of projects.entries()) {
    const view = embedded.projects[i], card = catalog.comparison[p.project];
    for (const [k,v] of Object.entries(view)) {
      if (k !== "runs") assert.deepEqual(v, p[k], p.project+"."+k);
    }
    for (const k of ["title","n","unit","kpi","paired","seeds"]) assert.deepEqual(p[k], card[k]);
    assert.equal(p.project, card.pid);
    assert.deepEqual(p.means, card.mean);
    assert.equal(view.runs.length, i<4 ? 10 : 5);
    assert.deepEqual(view.runs.map(r => r.seed), p.seeds);
    assert.equal(new Set(p.seeds).size,p.runs.length);
    counts.pairs += p.runs.length;
    const refs = Object.keys(p.paired);
    for (const [j,r] of p.runs.entries()) {
      for (const [k,v] of Object.entries(view.runs[j])) assert.deepEqual(v, r[k], p.project+"."+k);
      assert.deepEqual(r.scores,card.scores[j]);
      const keys = [...refs,"solve"].sort();
      assert.deepEqual(Object.keys(r.scores).sort(),keys);
      assert.deepEqual(Object.keys(r.decision_hashes).sort(),keys);
      for (const h of [r.input_hash,...Object.values(r.decision_hashes)]) assert.match(h,/^[a-f0-9]{64}$/);
      counts.decisions += keys.length;
      counts.violations += r.violations;
    }
    const n=p.runs.length;
    const mean={};
    for (const k of [...refs,"solve"]) {
      mean[k] = avg(p.runs.map(r => r.scores[k]));
      close(p.means[k],mean[k]);
    }
    const strongest = Math.max(...refs.map(k => mean[k]));
    close(mean[p.comparator], strongest);
    for (const k of refs) {
      const v=p.runs.map(r => r.scores.solve-r.scores[k]);
      const d=p.paired[k], m=avg(v);
      close(m,d.mean);
      assert.equal(d.n,n);
      assert.equal(d.wins,v.filter(x => x>1e-8).length);
      assert.equal(d.losses,v.filter(x => x< -1e-8).length);
      assert.equal(d.ties,n-d.wins-d.losses);
      close(Math.min(...v),d.worst);
      close(Math.max(...v),d.best);
      const sd=Math.sqrt(v.reduce((a,x)=>a+(x-m)**2,0)/(n-1));
      close(sd,d.sd);
      const radius = (n===5 ? 2.7764451051977987 : 2.2621571628540993)*sd/Math.sqrt(n);
      close(m-radius,d.ci95[0]);
      close(m+radius,d.ci95[1]);
    }
    const allWin = p.runs.every(r => refs.every(k => r.scores.solve-r.scores[k] > 1e-8));
    const diffs = p.runs.map(r => r.scores.solve-r.scores[p.comparator]);
    const result = allWin ? "BETTER" : diffs.every(x => x< -1e-8) ? "WORSE" :
      diffs.every(x => Math.abs(x)<=1e-8) ? "NO_GAIN" : "MIXED";
    assert.equal(result,p.outcome);
    groups[result] = (groups[result] || 0) + 1;
    counts[avg(diffs)>1e-8 ? "positive" : avg(diffs)< -1e-8 ? "negative" : "zero"]++;
  }
  assert.equal(counts.pairs,100);
  assert.equal(counts.decisions,335);
  assert.equal(new Set(projects.flatMap(p=>p.seeds)).size,10);
  assert.deepEqual(groups,index.summary.outcomes);
  for (const [k,v] of Object.entries(counts)) assert.equal(v,index.summary[k]);
});

function checkGraph(plot, p, key) {
  const labels = p.runs.map(r=>[r.seed,delta(r.scores.solve-r.scores[key])]);
  const values = p.runs.map(r=>r.scores.solve-r.scores[key]);
  const extremes = [Math.min(0,...values),Math.max(0,...values)].filter(x=>x!==0);
  assert.deepEqual(plot.querySelectorAll("text[font-weight=600]").map(text).sort(),extremes.map(delta).sort());
  assert.equal(text(plot.querySelector("text")),"0");
  assert.equal(plot.getAttribute("role"), "img");
  assert.ok(plot.getAttribute("aria-label").includes(labels.map(([s,d])=>s+" đạt "+d).join(". ")));
  assert.deepEqual(plot.querySelectorAll("title").map(text),labels.map(([s,d])=>"Hạt "+s+" · "+d));
  for (const node of plot.querySelectorAll("rect")) {
    for (const k of ["x","y","width","height"]) assert.ok(Number.isFinite(Number(node.getAttribute(k))));
    assert.ok(+node.getAttribute("height")>=1);
  }
  assert.equal(plot.querySelectorAll("rect").length,p.runs.length);
}

test("Landing page, 16 cards, four spotlights, reports and local source links", async () => {
  const {one, all, document, requests} = boot();
  await wait();
  assert.deepEqual(requests.map(r=>r.name),["catalog.json"]);
  assert.equal(text(one(".pd-disclaimer")),index.notice);
  assert.equal(text(one("footer").querySelector("span")),index.notice);
  assert.match(text(one("#mode")),/Bản công khai/);
  assert.equal(href(one("nav a[aria-current]")),"#home");
  assert.deepEqual(all(".pd-numbers strong").map(text),["16","100","335","6"]);
  assert.match(text(one(".pd-summary")),/11 đề tài.+2 hòa.+3 thấp hơn/);
  assert.match(text(one(".pd-summary")),/P04.+6 trong 10/);
  assert.match(text(one(".pd-summary")),/từng hạt/);
  assert.equal(one("#pd-live").getAttribute("aria-live"),"polite");
  assert.equal(one("#pd-count").getAttribute("role"),"status");
  assert.equal(one("#pd-find").getAttribute("aria-label"),"Tìm đề tài");
  assert.equal(one('.pd-picks [aria-pressed=true]').dataset.focusCase,"P13");
  assert.deepEqual(all("[data-focus-case]").map(el=>el.dataset.focusCase),["P01","P07","P09","P13"]);
  for (const b of all("[data-focus-case]")) {
    b.activate();
    assert.ok(document.activeElement===b);
    assert.equal(b.getAttribute("aria-pressed"),"true");
    assert.equal(all("[data-focus-case]").filter(el=>el.getAttribute("aria-pressed")==="true").length,1);
    const p=byId[b.dataset.focusCase], d=p.paired[p.comparator];
    assert.equal(href(one("#pd-live a")),profile(p));
    assert.equal(text(one("#pd-live .pd-diff")),delta(d.mean)+" "+p.unit);
    assert.ok(text(one("#pd-live p")).includes(nameOf(p,p.comparator)));
    assert.ok(text(one(".pd-bound")).includes(d.wins+" thắng · "+d.ties+" hòa · "+d.losses+" thua"));
    checkGraph(one("#pd-live .pd-plot"),p,p.comparator);
  }
  assert.equal(all("#pd-list a").length,16);
  for (const [i,el] of all("#pd-list a").entries()) {
    const p=projects[i], d=p.paired[p.comparator];
    assert.equal(href(el),profile(p));
    assert.equal(text(one(".pd-code",el)),p.project);
    assert.equal(text(one(".pd-title b",el)),p.title);
    assert.equal(text(one(".pd-title small",el)),p.method);
    assert.equal(text(one(".pd-cmp",el)),nameOf(p,p.comparator)+d.n+" hạt · "+d.wins+" thắng");
    assert.equal(text(one(".pd-value b",el)),delta(d.mean));
    assert.equal(text(one(".pd-value small",el)),p.unit);
    assert.equal(text(one(".pd-"+p.outcome,el)),outcomes[p.outcome]);
  }
  assert.deepEqual(all(".pd-shelves a").map(a=>a.href),["impact","desk","studio","adaptive","scheduling","stress","practice","reserve","refill","shift","roster","scale","replay","settlement"].map(s=>pages+s+"/"));
  for (const a of all(".pd-shelves a")) {
    assert.ok(existsSync(path.join(root,"docs",a.href.slice(pages.length),"index.html")));
  }
  const papers=all(".pd-papers a");
  assert.equal(new Set(papers.map(href)).size,28);
  for (const a of papers) {
    assert.match(a.getAttribute("aria-label"),/\S+ · .+/);
    assert.ok(href(a).endsWith(text(a).startsWith("Word")?".docx":".pptx"));
  }
  for (const a of all("#main a")) {
    const prefix=gh+"/blob/main/";
    if (href(a).startsWith(prefix)) assert.ok(existsSync(path.join(root,href(a).slice(prefix.length))),href(a));
  }
  assert.equal(href(all(".pd-trail a")[0]),zipURL);
  assert.ok(text(one(".pd-trail small")).includes(index.archive.sha256));
  assert.equal(text(one(".pd-trail code")),
    "python -m publication.evidence --check --archive "+index.archive.name);
});

test("Unaccented search, empty sets, filter intersection and return to projects", async () => {
  const {one,all,document,location} = boot("#projects");
  await wait();
  const search = one("#pd-find");
  const type = value => {
    search.focus();
    search.value=value;
    search.oninput({target:search});
    assert.ok(document.activeElement===search);
  };
  const ids = () => all("#pd-list .pd-code").map(text);
  const filter = value => {
    const b=one("[data-filter="+value+"]");
    b.activate();
    assert.equal(b.getAttribute("aria-pressed"),"true");
    assert.ok(document.activeElement===b);
    assert.equal(all(".pd-toggles [aria-pressed=true]").length,1);
  };
  assert.equal(document.scrolled,"pd-projects");
  for (const key of Object.keys(outcomes)) {
    filter(key);
    const matches=projects.filter(p=>p.outcome===key).map(p=>p.project);
    assert.deepEqual(ids(),matches);
    assert.equal(text(one("#pd-count")),matches.length+" / 16 đề tài");
  }
  filter("ALL");
  for (const [q,k] of [["  PHAN BO SAN PHAM ","P01"],["doi ngau","P01"],
         ["HaNg DoI","P09"],["Hoàn tiền","P06"],["lai sau chi phi thu","P12"],["p13","P13"]]) {
    type(q);
    assert.deepEqual(ids(),[k]);
  }
  filter("BETTER");
  assert.deepEqual(ids(),[]);
  assert.equal(text(one("#pd-count")),"0 / 16 đề tài");
  assert.match(text(one(".pd-empty")),/Không có đề tài/);
  filter("WORSE");
  one("#pd-list a").activate();
  assert.equal(location.hash,"#evidence/P13");
  assert.equal(search.isConnected,false);
  assert.equal(all("#pd-find").length,0);
  one(".pd-crumb a").activate();
  assert.equal(location.hash,"#projects");
  assert.equal(one("#pd-find").value,"p13");
  assert.deepEqual(ids(),["P13"]);
  assert.equal(one(".pd-toggles [aria-pressed=true]").dataset.filter,"WORSE");
  one("nav a[href=#reports]").activate();
  assert.equal(document.scrolled,"pd-reports");
  assert.equal(href(one("nav a[aria-current]")),"#reports");
});

function checkSelection(ui,p,key,row) {
  const {one,all,document}=ui, id=p.project;
  const root = one(".pd-runfile"), r=row.scores;
  assert.equal(one("#pd-method").value,key);
  assert.equal(one("#pd-select").value,id);
  const anchor=one(".pd-run[aria-current]");
  assert.equal(anchor.getAttribute("aria-current"),"true");
  assert.equal(href(anchor),profile(p)+"/"+row.seed+"/"+key);
  assert.equal(text(one(".pd-plot text[font-weight=700]")),String(row.seed));
  assert.equal(text(one("h3",root)),"Hạt "+row.seed);
  assert.equal(text(one(".pd-align small",root)),fmt(row.wall_s,3)+" giây");
  assert.equal(text(one("strong",root)),fmt(r.solve)+" − ("+fmt(r[key])+") ≈ "+delta(r.solve-r[key]));
  const labels={OPTIMAL:"Tối ưu theo mô hình",FEASIBLE:"Khả thi"};
  assert.equal(text(all("p",root)[0]),labels[row.status]+" · "+row.violations+" vi phạm khi chốt");
  assert.deepEqual(all("details p",root).map(text),["input.json","solve.json",key+".json"]);
  const cmd="python "+(Number(id.slice(1))<=12?"lab":"extended")+".py run "+id+" --profile standard --seed ";
  assert.equal(p.command,cmd+p.seeds[0]);
  assert.deepEqual(all("code",root).map(text),[
    cmd+row.seed,"runs/"+p.run+"/"+row.seed+"/"+id+"/",
    row.input_hash,row.decision_hashes.solve,row.decision_hashes[key]
  ]);
  assert.equal(all("#pd-rows a").length,p.runs.length);
  assert.equal(all(".pd-profile").length,1);
  assert.equal(all("#pd-list, #results, #pd-live, #controls").length,0);
  assert.ok(document.title.includes(id+" · "+p.title));
}

function checkReference(ui,p,key) {
  const {one,all}=ui, d=p.paired[key];
  const runs = p.runs;
  assert.equal(text(one(".pd-diff")),delta(d.mean)+" "+p.unit);
  assert.deepEqual(all(".pd-tally b").map(text),[d.wins+" thắng",d.ties+" hòa",d.losses+" thua"]);
  assert.equal(text(one(".pd-label")),outcomes[p.outcome]);
  assert.equal(text(one(".pd-caption")).includes("đã đổi đối chứng"),key!==p.comparator);
  checkGraph(one(".pd-plot"),p,key);
  const diffs = runs.map(r=>r.scores.solve-r.scores[key]);
  const leaveOut = runs.map((_,i)=>avg(diffs.filter((_,j)=>i!==j)));
  assert.deepEqual(all(".pd-metrics dd").map(text),[
    fmt(p.means.solve), fmt(p.means[key]), d.sd===0 ? "Mẫu không biến thiên" : d.ci95.map(delta).join(" đến "),
    delta(Math.min(...diffs)), delta(Math.max(...diffs)),
    delta(Math.min(...leaveOut))+" đến "+delta(Math.max(...leaveOut))
  ]);
  assert.ok(text(one(".pd-pair .pd-small")).includes(p.unit));
  assert.match(text(one(".pd-pair .pd-small")),/sau quan sát/);
  const rows=all("#pd-rows a");
  assert.deepEqual(rows.map(href),runs.map(r=>profile(p)+"/"+r.seed+"/"+key));
  for (const [i,el] of rows.entries()) {
    assert.deepEqual(el.children.map(text),[String(runs[i].seed),
      fmt(runs[i].scores[key]),fmt(runs[i].scores.solve),delta(diffs[i])]);
  }
}

test("Traverse 16 profiles, 37 reference menus and all 235 seed-reference pairs", async () => {
  const ui=boot("#evidence/P01");
  await wait();
  const {one,all,document,location}=ui;
  let pairs=0, menus=0;
  for (const [i,p] of projects.entries()) {
    assert.equal(location.hash,profile(p));
    assert.equal(href(one("nav a[aria-current]")),"#projects");
    assert.equal(text(one(".pd-profile h1")),p.title);
    assert.equal(text(all(".pd-profile p")[0]),p.method+" · "+fmt(p.n)+" "+p.n_unit+" mỗi hạt");
    assert.ok(text(one(".pd-profile aside p")).includes(p.warning));
    assert.equal(text(all(".pd-card h2")[0]),p.kpi);
    assert.equal(text(one(".pd-disclaimer")),index.notice);
    assert.equal(href(one(".pd-ledger .pd-align a")),zipURL);
    const sources = [p.readme,p.code,p.evidence,p.review,p.warning_path];
    assert.deepEqual(all(".pd-profile a").map(href),sources.map(s=>gh+"/blob/main/"+s));
    for (const target of sources) assert.ok(existsSync(path.join(root,target)),target);
    assert.deepEqual(all("#pd-select option").map(text),projects.map(q=>q.project+" · "+q.title));
    assert.equal(one("#pd-select").getAttribute("aria-label"),"Chuyển đề tài");
    assert.equal(one("#pd-method").parentNode.tag,"label");
    assert.equal(one("#pd-method").value,p.comparator);
    const keys=Object.keys(p.paired);
    assert.deepEqual(all("#pd-method option").map(o=>o.value),keys);
    assert.deepEqual(all("#pd-method option").map(text),keys.map(k=>nameOf(p,k)+(k===p.comparator?" · mạnh nhất":"")));
    assert.equal(all(".pd-ledger .pd-foot a").some(a=>href(a)==="#"+p.project),i<12);
    checkSelection(ui,p,p.comparator,p.runs[0]);
    for (const key of [p.comparator,...keys.filter(k=>k!==p.comparator)]) {
      if (one("#pd-method").value!==key) {
        const current=href(one(".pd-run[aria-current]")).split("/")[2];
        one("#pd-method").change(key);
        assert.equal(location.hash,profile(p)+"/"+current+"/"+key);
        assert.equal(document.activeElement?.id,"pd-method");
      }
      checkReference(ui,p,key);
      menus++;
      for (const [j,r] of p.runs.entries()) {
        const link=all("#pd-rows a")[j];
        const change=one(".pd-run[aria-current]")!==link;
        link.activate();
        assert.equal(location.hash,profile(p)+"/"+r.seed+"/"+key);
        if (change) assert.ok(document.activeElement===one(".pd-run[aria-current]"));
        checkSelection(ui,p,key,r);
        pairs++;
      }
    }
    all(".pd-ledger .pd-foot a").at(-1).activate();
  }
  assert.equal(location.hash,"#evidence/P01");
  assert.equal(menus,37);
  assert.equal(pairs,235);
});

test("Short URLs, keyboard control replacement, malformed routes and recovery", async () => {
  const ui=boot("#evidence/P13");
  const {one,all,document,location,go}=ui;
  await wait();
  one("#pd-method").change("baseline");
  assert.equal(document.activeElement?.id,"pd-method");
  assert.equal(location.hash,"#evidence/P13/3127/baseline");
  const switcher=one("#pd-select");
  switcher.change("P09");
  assert.equal(location.hash,"#evidence/P09");
  assert.equal(switcher.isConnected,false);
  assert.equal(document.activeElement?.id,"pd-select");
  assert.equal(one("#pd-method").value,"roster_edf");
  go("#evidence/P09/62");
  assert.equal(text(one(".pd-runfile h3")),"Hạt 62");
  assert.equal(one("#pd-method").value,"roster_edf");
  for (const bad of ["","/","/P00","/P17","/P13/","/P09/7401","/P01/062",
          "/P13/999/baseline","/P13/3127/invalid","/P13/3127/edf",
          "/P13/3127/toString","/P13/3127/baseline/more"]) {
    go("#evidence"+bad);
    assert.match(text(one("#main [role=alert]")),/Đường dẫn/);
    assert.equal(all("#pd-method, .pd-runfile, #results, #pd-list").length,0);
    const back = one("#main a");
    assert.equal(href(back),"#projects");
    back.activate();
    assert.equal(all("#pd-list a").length,16);
  }
});

function deferred() {
  let resolve;
  const promise=new Promise(r=>{ resolve=r; });
  return {promise,resolve};
}

test("Two hash changes while catalog loads must resolve only the final URL", async () => {
  const gate=deferred();
  const ui=boot("#evidence/P13",{respond:()=>gate.promise});
  const {one,all,go,requests}=ui;
  go("#reports");
  await wait();
  assert.match(text(one("#main [role=status]")),/Đang đọc/);
  go("#evidence/P10/954/safe_risk");
  gate.resolve(json(catalog));
  await wait();
  checkSelection(ui,byId.P10,"safe_risk",byId.P10.runs[4]);
  assert.equal(all("#pd-reports, #pd-list, #controls").length,0);
  assert.deepEqual(requests.map(r=>r.name),["catalog.json"]);
});

test("Fail closed on failed fetch, malformed catalog and stale comparisons", async () => {
  const ensureError = async ui => {
    await wait();
    assert.match(text(ui.one("#main")),/Không tải được/);
    ui.go("#projects");
    assert.equal(ui.all("#pd-list, .pd-runfile, #controls").length,0);
    assert.match(text(ui.one("#main")),/Không tải được/);
  };
  for (const respond of [
    ()=>Promise.reject(Error("Offline")),
    ()=>({ok:true,json:async()=>{ throw SyntaxError("Broken JSON"); }}),
    ()=>json(catalog,false)
  ]) await ensureError(boot("#evidence/P09",{respond}));
  for (const change of [
    t=>t.seeds.reverse(),
    t=>t.scores.reverse(),
    t=>t.mean.solve++,
    t=>t.paired.edf.wins++,
    t=>delete t.paired.baseline,
    t=>delete t.scores[0].edf,
    t=>t.scores[0].edf=String(t.scores[0].edf),
    t=>t.scores[0].extra=0
  ]) {
    const altered=structuredClone(catalog);
    change(altered.comparison.P09);
    await ensureError(boot("#evidence/P09",{respond:()=>json(altered)}));
  }
});

test("Inconsistent units, titles, counts, missing or extra project cannot mix two releases", async () => {
  for (const change of [
    c=>c.comparison.P09.unit="nghìn đồng",
    c=>c.comparison.P04.n++,
    c=>c.comparison.P09.title="Một đề tài khác",
    c=>c.comparison.P04.kpi="Sai chỉ tiêu",
    c=>c.comparison.P04.pid="P09",
    c=>c.comparison.P17=c.comparison.P01,
    c=>delete c.comparison.P04,
    c=>c.disclaimer=""
  ]) {
    const stale=structuredClone(catalog);
    change(stale);
    const ui=boot("#evidence/P09",{respond:()=>json(stale)});
    await wait();
    assert.equal(ui.all(".pd-runfile").length,0,String(change));
    assert.match(text(ui.one("#main")),/Không tải được/);
  }
});

test("Missing, invalid or duplicate embedded index produces a load error", async () => {
  for (const mutate of [
    doc=>doc.getElementById("portfolio-data").setAttribute("id","missing"),
    doc=>doc.getElementById("portfolio-data").textContent="{",
    doc=>{
      const node=doc.getElementById("portfolio-data");
      const v=JSON.parse(node.textContent);
      v.projects[1]=v.projects[0];
      node.textContent=JSON.stringify(v);
    }
  ]) {
    const ui=boot("#home",{mutate});
    await wait();
    assert.equal(ui.all(".pd-result").length,0);
    assert.match(text(ui.one("#main")),/Không tải được/);
  }
});

const submit = form => form.onsubmit({preventDefault(){}});

test("Legacy lab links and all 44 small snapshots are separate from the 100 standard pairs", async () => {
  const {one,all,go,requests}=boot("#lab");
  await wait();
  assert.equal(all("tbody tr").length,12);
  assert.match(text(one("#main")),/Cỡ small, seed 42/);
  assert.equal(href(one("nav a[aria-current]")),"#lab");
  assert.equal(all(".pd-hero").length,0);
  const links=all("tbody tr a").map(href);
  assert.deepEqual(links,catalog.projects.map(p=>"#"+p.pid));
  const evidence=new Set();
  for (const p of catalog.projects) {
    go("#"+p.pid);
    assert.equal(text(one("h1")),p.title);
    assert.equal(text(one(".notice")),index.notice);
    const f=one("#controls");
    assert.equal(all("#controls input").length,0);
    assert.equal(text(one("#controls code")), "python studio.py serve --start home --port 0");
    assert.equal(all("select",f).length,Object.keys(p.grid).length);
    for (const s of p.snapshots) {
      for (const [key,v] of Object.entries(s.params)) one("select[name="+key+"]",f).value=v;
      if (Object.keys(p.grid).length) {
        await submit(f);
        assert.match(text(one("#alert")),/Đã đọc/);
      }
      const r=s.result;
      const link=href(all("#results a")[0]);
      assert.equal(link,r.evidence);
      evidence.add(link);
      const raw=JSON.parse(file("docs/"+link));
      for (const [key,v] of Object.entries(r)) {
        if (key!=="evidence") assert.deepEqual(v,raw[key],p.pid+"."+key);
      }
      assert.equal(r.profile,"small");
      assert.equal(r.seed,42);
      assert.equal(text(one("#results h2")),r.kpi);
      assert.equal(text(one("#results .line p")),r.unit);
      assert.equal(text(all("#results .big")[0]),(r.delta>0?"+":"")+fmt(r.delta,2));
      const best=Math.max(...Object.keys(r.methods).filter(k=>k!=="solve").map(k=>raw.methods[k].kpi));
      const gap=raw.methods.solve.kpi-best;
      assert.equal(text(all("#results .big")[1]),(gap>0?"+":"")+fmt(gap,2));
      assert.match(text(one("#results")),/So với gốc · .+/);
      assert.match(text(one("#results")),/Vi phạm khi chốt · /);
      if(p.pid==="P04"){
        const extra=raw.methods.solve;
        assert.ok(text(one("#results")).includes("vượt trần tổn thất "+fmt(extra.excess_loss,2)+
          " và vượt trần vốn "+fmt(extra.excess_capital,2)));
        if(link==="evidence/P048.json"){
          assert.equal(r.violations,0);
          assert.equal(fmt(extra.excess_loss,2),"12.272,41");
        }
      }
      const cmd=one("#results code").textContent;
      // Compare the copied string before trimming or normalizing whitespace.
      assert.equal(cmd, raw.manifest.command.join(" "),link);
      assert.deepEqual(cmd.split(" "),raw.manifest.command,link);
      assert.match(cmd,/^python lab\.py run P(?:0[1-9]|1[0-2]) --profile small --seed 42(?: --set [a-z][a-z0-9_]*=-?\d+(?:\.\d+)?)*$/);
      assert.ok(cmd.startsWith("python lab.py run "+p.pid+" --profile small --seed 42"));
      for (const [key,v] of Object.entries(s.params)) assert.ok(cmd.includes("--set "+key+"="+v));
    }
    f.onreset();
    assert.equal(text(one("#alert")),"");
    assert.equal(href(all("#results a")[0]),p.snapshots.find(s=>s.default).result.evidence);
  }
  assert.equal(evidence.size,44);
  assert.deepEqual(requests.map(r=>r.name),["catalog.json"]);
});

test("Saved replay preserves decimal notation without rendering untrusted parameters", async () => {
  const good=boot("#P04");
  await wait();
  assert.equal(text(good.one("#results code")),
    "python lab.py run P04 --profile small --seed 42 --set capital_each=55 --set pd_shock=1.0");
  for (const change of [
    s=>s.result.project="P04 extra",
    s=>s.result.seed="42 & echo",
    s=>s.result.profile="small extra",
    s=>s.result.run="other-run",
    s=>s.result.evidence="evidence/P044.json",
    s=>s.result.params.pd_shock="1.0",
    s=>s.result.params.loss_each=17,
    s=>s.params.capital_each=s.result.params.capital_each=100,
    s=>s.params.extra=42,
    s=>delete s.params.pd_shock
  ]) {
    const other=structuredClone(catalog);
    change(other.projects[3].snapshots.find(s=>s.default));
    const ui=boot("#P04",{respond:name=>name==="catalog.json"?json(other):undefined});
    await wait();
    assert.equal(ui.all("#results code").length,0);
    assert.match(text(ui.one("#results [role=alert]")),/Không thể đối chiếu/);
  }
});

test("Live replay uses the submitted controls and seed, ignoring shell text in the reply",async()=>{
  const seed=57;
  let invalid=false;
  const ui=boot("#P01",{base:"http://127.0.0.1:8100/",respond(name,options){
    if(name==="api/status")return json({local:true});
    if(name==="api/studio/status")return json({studio:true});
    if(name==="api/run"){
      const request=JSON.parse(options.body);
      const result=structuredClone(catalog.projects[0].snapshots.find(s=>s.default).result);
      delete result.evidence;
      result.run="20261227T100000Z_demo_12345678";
      result.seed=request.seed;
      Object.assign(result.params,request.params);
      result.command=["unverified"];
      result.params.other="unused";
      if(invalid)result.params.cash_per_client=invalid;
      return json(result);
    }
  }});
  await wait();
  const form=ui.one("#controls");
  ui.one("input[name=seed]").value=seed;
  ui.one("input[name=cash_per_client]").value=1.75;
  await submit(form);
  assert.equal(ui.one("#results code").textContent,
    "python lab.py run P01 --profile small --seed 57 --set cash_per_client=1.75 --set call_pct=6 --set contact_limit=2 --set top_k=0");
  for (invalid of [2, "1.75 && echo"]){
    await submit(form);
    assert.equal(ui.all("#results code").length,0);
    assert.match(text(ui.one("#alert")),/Không cập nhật/);
  }
  form.onreset();
  assert.equal(ui.one("#results code").textContent,
    "python lab.py run P01 --profile small --seed 42 --set cash_per_client=2.5 --set call_pct=6");
});

test("Legacy scenarios, lesson and best reference selector keep the correct project and units", async () => {
  const {one,all,go,document}=boot("#flow");
  await wait();
  assert.equal(href(one("nav a[aria-current]")),"#flow");
  for (const [i,s] of catalog.scenarios.entries()) {
    one("#scenarios").change(i);
    assert.equal(one("#scenarios").value,String(i));
    assert.equal(text(all("tbody tr")[4].children[2]),fmt(s.joint.simulated_net,2));
    assert.ok(text(one("#main")).includes(s.label));
    assert.ok(text(one("#main")).includes("Nghìn đồng trong 30 ngày"));
  }
  go("#practice");
  const lesson=one("#lesson");
  await submit(lesson);
  assert.deepEqual(all("#answer .big").map(text),["225","150"]);
  for (const input of all("input",lesson).slice(-2)) input.value=0;
  await submit(lesson);
  assert.deepEqual(all("#answer .big").map(text),["0","0"]);
  lesson.onreset();
  assert.equal(all("#answer .big").length,0);
  go("#results");
  assert.equal(lesson.isConnected,false);
  assert.equal(all("[data-pid]").length,16);
  for (const p of projects) {
    one("[data-pid="+p.project+"]").activate();
    assert.equal(document.activeElement?.dataset.pid,p.project);
    assert.equal(one("#reference").value,p.comparator);
    assert.ok(text(one("#main")).includes(p.kpi+" · "+p.unit));
    const keys=Object.keys(p.paired);
    assert.deepEqual(all("#reference option").map(text),
      keys.map(k=>nameOf(p,k)+(k===p.comparator?" • cao nhất":"")));
    for (const key of keys) {
      one("#reference").change(key);
      const d=p.paired[key];
      assert.equal(document.activeElement?.id,"reference");
      assert.equal(one("#reference").value,key);
      assert.equal(one("[aria-pressed=true]").dataset.pid,p.project);
      assert.equal(text(all(".big")[2]),(d.mean>0?"+":"")+fmt(d.mean,2));
      assert.equal(text(all(".big")[3]),[d.wins,d.ties,d.losses].join(" / "));
    }
  }
  go("#home");
  assert.equal(all("#reference, [data-pid]").length,0);
  assert.equal(all("#pd-list a").length,16);
});

test("The local legacy runner cannot replace a newer screen when its request resolves late", async () => {
  const gate = deferred();
  const ui=boot("#P01", {base:"http://127.0.0.1:8020/", respond:name=>{
    if(name==="api/status") return json({local:true});
    if(name==="api/studio/status") return json({},false);
    if(name==="api/run") return gate.promise;
  }});
  const {one,all,go,requests}=ui;
  await wait();
  assert.match(text(one("#mode")),/Máy cục bộ/);
  assert.equal(one("#studio").href,pages+"studio/");
  const form=one("#controls"), oldResult=one("#results");
  one("input[name=seed]").value=77;
  one("input[name=call_pct]").value=0;
  const pending=submit(form);
  assert.ok(all("input, button",form).every(e=>e.disabled));
  const {method,body}=requests.at(-1).options;
  assert.equal(method,"POST");
  const expected=Object.fromEntries(Object.entries(catalog.projects[0].controls).map(([k,v])=>[k,v[1]]));
  assert.deepEqual(JSON.parse(body),{project:"P01",params:{...expected,call_pct:0},seed:77});
  go("#evidence/P09/62/edf");
  assert.equal(form.isConnected,false);
  assert.equal(oldResult.isConnected,false);
  assert.equal(all("#results").length,0);
  checkSelection(ui,byId.P09,"edf",byId.P09.runs[2]);
  go("#P02");
  const newer=one("#results"), before=text(newer);
  const r=structuredClone(catalog.projects[0].snapshots[0].result);
  delete r.evidence;
  r.seed=77;
  gate.resolve(json(r));
  await pending;
  assert.ok(newer===one("#results"));
  assert.equal(text(newer),before);
  assert.equal(text(one("#alert")),"");
  go("#home");
  assert.deepEqual(all(".pd-shelves a").map(a=>a.href),["impact","desk","studio","adaptive","scheduling","stress","practice","reserve","refill","shift","roster","scale","replay","settlement"].map(s=>pages+s+"/"));
  assert.deepEqual(requests.map(r=>r.name),["catalog.json","api/status","api/studio/status","api/run"]);
});

test("Dispatch server keeps supported tools local and directs Impact to the public lab", async () => {
  const base="http://127.0.0.1:8765/";
  const ui=boot("#home",{base,respond:name=>{
    if(name==="api/status") return json({local:true});
    if(name==="api/studio/status") return json({studio:true,workspaces:["studio","adaptive","desk"]});
  }});
  await wait();
  assert.deepEqual(ui.all(".pd-shelves a").map(a=>a.href),[pages+"impact/",base+"desk/",base+"studio/",base+"adaptive/",pages+"scheduling/",pages+"stress/",pages+"practice/",pages+"reserve/",pages+"refill/",pages+"shift/",pages+"roster/",pages+"scale/",pages+"replay/",pages+"settlement/"]);
  assert.equal(ui.all(".pd-actions a")[0].href,pages+"impact/");
});

test("Local full launcher, API error and successful retry are distinct from saved snapshots", async () => {
  const base="http://localhost:7890/";
  let fail=true;
  const ui=boot("#home",{base,respond:name=>{
    if(name==="api/status") return json({local:true});
    if(name==="api/studio/status") return json({studio:true,workspaces:["studio","adaptive","desk","impact"]});
    if(name==="api/run") {
      if (fail) return json({error:"Input rejected"},false);
      const r=structuredClone(catalog.projects[0].snapshots.find(row=>row.default).result);
      delete r.evidence;
      return json(r);
    }
  }});
  const {one,all,go}=ui;
  await wait();
  assert.deepEqual(all(".pd-shelves a").map(a=>a.href),["impact","desk","studio","adaptive"].map(s=>base+s+"/").concat([pages+"scheduling/",pages+"stress/",pages+"practice/",pages+"reserve/",pages+"refill/",pages+"shift/",pages+"roster/",pages+"scale/",pages+"replay/",pages+"settlement/"]));
  go("#P01");
  const f=one("#controls");
  const before=text(one("#results"));
  await submit(f);
  assert.match(text(one("#alert")),/Input rejected/);
  assert.equal(text(one("#results")),before);
  assert.ok(all("input, button",f).every(e=>!e.disabled));
  fail=false;
  await submit(f);
  assert.match(text(one("#results")),/Vừa chạy bộ giải/);
  assert.match(href(all("#results a")[0]),/^runs\/[^/]+\/P01\/metrics\.json$/);
  assert.ok(all("input, button",f).every(e=>!e.disabled));
  assert.match(text(one("#alert")),/Đã lưu/);
  f.onreset();
  assert.equal(text(one("#results")),before);
});

test("An easier comparator can reverse the sign without changing the published classification", async () => {
  const {one,all,go}=boot("#evidence/P09");
  await wait();
  const cases = [
    ["P09","roster_edf",-15.4,164.2,"hồ sơ / ngày"],
    ["P13","buffered",-1822.8,4383.4,"nghìn đồng / kỳ"]
  ];
  for (const [id,key,initial,easier,unit] of cases) {
    go("#evidence/"+id);
    assert.equal(one("#pd-method").value,key);
    assert.equal(text(one(".pd-diff")),delta(initial)+" "+unit);
    assert.equal(text(one(".pd-label")),"Kém hơn");
    assert.deepEqual(all(".pd-tally b").map(text),["0 thắng","0 hòa","5 thua"]);
    one("#pd-method").change("baseline");
    assert.equal(text(one(".pd-diff")),delta(easier)+" "+unit);
    assert.equal(text(one(".pd-label")),"Kém hơn");
    assert.deepEqual(all(".pd-tally b").map(text),["5 thắng","0 hòa","0 thua"]);
    assert.match(text(one(".pd-caption")),/đã đổi đối chứng/);
    assert.match(text(one(".pd-profile aside")),/Xếp loại gốc/);
  }
});

test("New launcher keeps both replanning and sensitivity checks on this computer", async () => {
  const base="http://127.0.0.1:8022/";
  const ui=boot("#home",{base,respond:name=>{
    if(name==="api/status") return json({local:true});
    if(name==="api/studio/status") return json({studio:true,workspaces:["studio","adaptive","desk","impact","scheduling","stress","practice","reserve","refill","shift","roster","scale","replay","settlement"]});
  }});
  await wait();
  assert.deepEqual(ui.all(".pd-shelves a").map(a=>a.href),
      ["impact/","desk/","studio/","adaptive/","scheduling/?local=1","stress/","practice/","reserve/","refill/","shift/","roster/","scale/","replay/","settlement/"].map(s=>base+s));
});
