/* Execute the emitted scripts with deterministic DOM doubles. No browser or server. */
"use strict";
const assert = require("node:assert/strict");
const { readFileSync } = require("node:fs");
const { join } = require("node:path");
const vm = require("node:vm");

const html = readFileSync(0, "utf8");
const scripts = Array.from(html.matchAll(/<script>([\s\S]*?)<\/script>/g), m => m[1]);
assert.equal(scripts.length, 2);
const markup = html.split("<script>")[0];
const notice = "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận";
const ids = new Map();
const get = (id) => {
  assert(ids.has(id), "Unknown UI id " + id);
  return ids.get(id);
};
let saved, parsed = [], traffic = 0;
const denied = () => { ++traffic; throw new Error("Network access denied"); };
class Element {
  constructor(tag) {
    this.tag = tag;
    this.attrs = {};
    this.classList = { add() {}, remove() {} };
    this.dataset = {};
    this.children = [];
    this.value = "";
    this.hidden = this.open = this.disabled = false;
    this.textContent = "";
  }
  get options() { return this.children; }
  setAttribute(k, v) { this.attrs[k] = String(v); }
  removeAttribute(k) { delete this.attrs[k]; }
  addEventListener(k, fn) { this["on" + k] = fn; }
  append(...nodes) { this.children.push(...nodes); }
  prepend(...nodes) { this.children.unshift(...nodes); }
  replaceChildren(...nodes) { this.children = nodes; }
  add(tag) { const el = new Element(tag); this.append(el); return el; }
  createTHead() { return this.add("thead"); }
  createTBody() { return this.add("tbody"); }
  insertRow() { return this.add("tr"); }
  insertCell() { return this.add("td"); }
  showModal() { this.open = true; }
  close() { this.open = false; }
  focus() {}
  scrollIntoView() {}
  remove() {}
  querySelectorAll(k) {
    assert.equal(k, "button:enabled,input:enabled,select:enabled");
    if (!this.open) return [];
    if (this.id === "confirm") return [get("reason"), get("go")];
    if (this.id === "settings") return [get("create"), get("seed"), get("case")];
    return [];
  }
  click() {
    if (this.disabled) return;
    if (this.tag === "a") {
      assert.equal(this.href, "blob:test");
      saved.filename = this.download;
    } else return this.onclick();
  }
}
for (const match of markup.matchAll(/<(\w+)\b([^<>]*?)\bid="([^"]+)"([^<>]*)>/g)) {
  const [, tag, before, id, after] = match;
  const el = new Element(tag);
  el.id = id;
  el.hidden = /\bhidden\b/.test(before + after);
  el.disabled = /\bdisabled\b/.test(before + after);
  assert(!ids.has(id));
  ids.set(id, el);
}
const dialogs = Array.from(ids.values()).filter(el => el.tag === "dialog");
const document = {
  body: new Element("body"),
  getElementById: get,
  createElement: tag => new Element(tag),
  createElementNS: (_,tag) => new Element(tag),
  querySelectorAll: key => key === "dialog" ? dialogs : [],
  querySelector: key => {
    assert.equal(key, "dialog[open]");
    return dialogs.find(el => el.open);
  }
};
const host = {
  document, Blob, scrollTo() {},
  fetch: denied, XMLHttpRequest: denied, WebSocket: denied, EventSource: denied,
  navigator: { sendBeacon: denied },
  URL: { createObjectURL(blob) { saved = {blob}; return "blob:test"; }, revokeObjectURL() {} },
  setTimeout: fn => { fn(); return 1; },
  JSON: {
    stringify: JSON.stringify,
    parse(s) {
      const data = JSON.parse(s);
      parsed.push(data);
      return data;
    }
  }
};
host.window = host;
const context = vm.createContext(host, { codeGeneration: {strings:false, wasm:false} });
for (const [i,s] of scripts.entries())
  vm.runInContext(s, context, {filename:"offline-"+i+".js",timeout:5000});

function allText(el) {
  if (typeof el === "string") return el;
  return el.textContent+" "+el.children.map(allText).join(" ");
}
const tick = () => new Promise(resolve => setImmediate(resolve));
const click = async (id) => { await get(id).click(); await tick(); };
function expected(seed, scenario, post="") {
  const path = join(__dirname, "../../docs/desk/examples", seed+"-"+scenario+post+".json");
  return JSON.parse(readFileSync(path,"utf8"));
}
async function download(id, extension) {
  saved = null;
  await click(id);
  assert(saved && saved.filename.endsWith("."+extension));
  const text = await saved.blob.text();
  assert(text.includes(notice));
  return text;
}
const exportJSON = async () => JSON.parse(await download("export", "json"));
const methods = ["protect","value","incremental","density","rebuild","candidate"];
const holds = ["hold_consent","hold_load","hold_cost","hold_model"];
const price = v => new Intl.NumberFormat("vi-VN").format(v).replace("-", "−")+" đ";
const choose = method => get("methods").children.find(el => el.dataset.method === method).click();

async function open(seed, scenario) {
  parsed = [];
  await click(get("repeat").hidden ? "setup" : "repeat");
  assert(get("settings").open);
  get("seed").value = String(seed);
  get("case").value = scenario;
  get("cfg").onsubmit({preventDefault() {}});
  await tick();
  assert.equal(get("cfgError").textContent, "");
  assert.equal(get("msg").textContent, "");
  assert(!get("settings").open && !get("stage").hidden);
  assert.deepEqual(parsed, [expected(seed,scenario)]);
  assert(get("settlement").hidden && !get("settlement").children.length);
  assert(!get("decide").hidden && !get("hold").hidden && get("repeat").hidden);
  assert.equal(get("methods").children.length, 6);
  assert.equal(get("quick").children.length, 4);
  assert.equal(get("people").children.length, 8);
  assert.equal(get("reason").value, "");
}


async function run() {
  await tick();
  assert.deepEqual(parsed, [expected(3701,"combined")]);
  assert.equal(get("seed").children.length, 3);
  assert.equal(get("setup").disabled, false);
  assert.equal(get("reason").children.length, 5);
  assert(!ids.has("history") && !ids.has("custom") && !ids.has("records"));
  assert.equal(get("mode").textContent, "NGOẠI TUYẾN · 30 NGÀY");
  // An event on a closed dialog must not expose labels.
  await click("go");
  assert.equal(parsed.length, 1);
  get("quick").children[1].click();
  await tick();
  assert.deepEqual(parsed[1], expected(3701,"absence"));
  let choices = 0, pauses = 0;
  for (const seed of [3701,3702,3703]) {
    for (const scene of ["absence","withdrawals","contraction","combined"]) {
      const x = expected(seed,scene), y = expected(seed,scene,"-outcomes");
      for (const selected of [...methods,...holds]) {
        await open(seed,scene);
        const pause = holds.includes(selected);
        const visible = pause ? x.recommendation : selected;
        choose(visible);
        assert(allText(get("score")).includes(price(x.plans[visible].score)));
        const before = await exportJSON();
        assert.deepEqual(before, {viewed:visible,exercise:x,version:1,choice:null});
        if (selected === "candidate") {
          get("event").value = "all";
          get("event").oninput();
          const list = host.DeskAudit.compare(x,visible);
          const csv = await download("csv", "csv");
          const lines = csv.trim().split("\r\n");
          assert.equal(lines.length,list.length+1);
          assert(lines.slice(1).every(row => row.includes(notice)));
          assert(!csv.includes("realized") && !csv.includes("Kết quả cuối kỳ"));
          const digits = String(list[0].client+1).padStart(4,"0");
          get("client").value = digits;
          get("client").oninput();
          const csvRow = await download("csv","csv");
          assert.equal(csvRow.trim().split("\r\n").length,2);
          assert(csvRow.includes("KH"+digits));
          get("client").value = "0000";
          get("client").oninput();
          assert(get("csv").disabled);
          await click("clear");
          assert(!get("csv").disabled);
        }
        await click(pause?"hold":"decide");
        assert(get("confirm").open);
        assert(get("settlement").hidden);
        assert.equal(get("why").hidden,!pause);
        if (pause) {
          await click("go");
          assert(get("confirm").open && get("decisionError").textContent.includes("lý do"));
          assert(get("settlement").hidden);
          get("reason").value = selected;
        } else {
          // Cancel once to check that no result has been accessed.
          get("confirm").close();
          await click("decide");
        }
        assert.deepEqual(parsed,[x]);
        const accept = get("go").click();
        get("go").click();
        await accept;
        await tick();
        assert.equal(get("decisionError").textContent,"");
        assert(!get("confirm").open && !get("settlement").hidden);
        assert(get("decide").hidden && get("hold").hidden && !get("repeat").hidden);
        assert.deepEqual(parsed, [x,y]);
        const summary = allText(get("settlement"));
        for (const m of methods) assert(summary.includes(price(y[m].realized)));
        if (pause) {
          assert(summary.includes("Đã tạm dừng") && summary.includes("không chấm điểm"));
          assert(!summary.includes("Bạn đã chọn"));
          ++pauses;
        } else {
          assert(summary.includes("Bạn đã chọn") && summary.includes("Sau thực chi"));
          ++choices;
        }
        const viewed = visible === "protect" ? "value" : "protect";
        choose(viewed);
        await click("go");
        assert.deepEqual(parsed,[x,y]);
        const after = await exportJSON();
        assert.deepEqual(after, {viewed,exercise:x,version:2,choice:selected,outcomes:y});
      }
    }
  }
  assert.equal(traffic,0);
  assert.equal(choices,72);
  assert.equal(pauses,48);
  console.log(JSON.stringify({notice,choices,pauses,traffic}));
}
run().catch(err => { console.error(err); process.exitCode = 1; });
