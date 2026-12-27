"use strict";
/* A small in-memory DOM to exercise event wiring without a browser dependency.
   This checks content and transitions, not layout or accessibility in a real browser. */
const fs = require("node:fs");
const vm = require("node:vm");
const path = require("node:path");
const assert = require("node:assert/strict");
const test = require("node:test");
const source = name => fs.readFileSync(path.join(__dirname, name), "utf8");
const html = source("index.html");
require("./cases.js");
const cases = globalThis.ScheduleCases;

function fixture(address, send, data = cases) {
  const ids = new Map();
  let focused = "";
  class Element {
    constructor(tag) {
      this.tag = tag;
      this.children = [];
      this.attributes = {};
      this.callbacks = new Map();
      this.id = "";
      this.text = "";
      this.value = "";
      this.hidden = this.disabled = false;
    }
    set id(s) {
      this.key = s;
      if (s) ids.set(s, this);
    }
    get id() { return this.key; }
    get textContent() { return this.text + this.children.map(c => c.textContent).join(""); }
    set textContent(x) { this.text = String(x); this.children = []; }
    get valueAsNumber() { return this.value === "" ? NaN : Number(this.value); }
    get selectedOptions() { return this.children.filter(c => c.value === this.value); }
    append(...nodes) {
      if (this.tag === "select" && !this.children.length && nodes.length) this.value = nodes[0].value;
      this.children.push(...nodes);
    }
    replaceChildren(...nodes) { this.textContent = ""; this.append(...nodes); }
    setAttribute(k, v) { this.attributes[k] = String(v); }
    addEventListener(k, cb) { this.callbacks.set(k, cb); }
    click() { if (!this.disabled) return this.fire("click"); }
    fire(k) {
      assert.ok(this.callbacks.has(k), "missing listener for " + this.id + "/" + k);
      return this.callbacks.get(k)();
    }
    focus() { focused = this.id; }
  }
  for (const [, tag, attrs, id] of html.matchAll(/<(\w+)([^<>]*?\bid="([^"]+)"[^<>]*)>/gu)) {
    assert.ok(!ids.has(id), "duplicate " + id);
    const el = new Element(tag);
    el.id = id;
    el.hidden = attrs.includes("hidden");
  }
  for (const [, id, options] of html.matchAll(/<select id="([^"]+)"[^>]*>([\s\S]*?)<\/select>/gu)) {
    for (const [, attr, value, label] of options.matchAll(/<option([^>]*?)value="([^"]+)"[^>]*>([^<]+)<\/option>/gu)) {
      const ref = attr.match(/id="([^"]+)"/);
      const o = ref ? ids.get(ref[1]) : new Element("option");
      o.value = value;
      o.textContent = label;
      ids.get(id).append(o);
    }
  }
  const $ = id => {
    assert.ok(ids.has(id), "missing element " + id);
    return ids.get(id);
  };
  const document = {createElement: tag => new Element(tag), getElementById: $};
  const window = {location: new URL(address), matchMedia: () => ({matches: true}),
    fetch: send || (() => assert.fail("unexpected connection")), setTimeout, clearTimeout};
  const crypto = {subtle: {digest: async (algorithm, bytes) => {
    assert.equal(algorithm, "SHA-256");
    return require("node:crypto").createHash("sha256").update(bytes).digest();
  }}};
  const env = vm.createContext({document, window, URLSearchParams, AbortController,
    ScheduleCases: data, TextEncoder, crypto});
  for (const name of ["model.js", "app.js"]) vm.runInContext(source(name), env, {filename: name});
  const set = (id, value, ev = "change") => {
    $(id).value = String(value);
    $(id).fire(ev);
  };
  return {$, set, focus: () => focused};
}

test("offline: three samples, current method, navigation, filters, no POST", () => {
  const {$, set, focus} = fixture("file:///folder/index.html");
  assert.equal($("result").hidden, false, $("invalid").textContent);
  assert.equal($("invalid").hidden, true);
  assert.equal($("run").hidden, true);
  assert.equal($("score").textContent, "10.075.000");
  assert.equal($("count").textContent, "3 khách phù hợp");
  assert.match($("trial").textContent, /Thiếu 52\.000\.000/);
  $("rows").children[2].click();
  assert.equal(focus(), "clientHeading");
  assert.equal($("clientHeading").textContent, "Khách 998");
  assert.match($("trial").textContent, /-4\.975\.000/);
  $("choose-v0").click();
  assert.equal($("choose-v0").attributes["aria-pressed"], "true");
  assert.equal($("score").textContent, "10.075.000");
  $("clear").click();
  assert.equal($("page").textContent, "1 / 167");
  $("next").click();
  assert.equal($("clientHeading").textContent, "Khách 6");
  $("prev").click();
  set("lookup", "0998", "input");
  assert.match($("trial").textContent, /Thiếu 1\.000\.000/);
  set("lookup", -1, "input");
  assert.equal($("alternatives").hidden, true);
  $("combined").click();
  assert.equal($("score").textContent, "133.179");
  assert.equal($("reference").value, "prior");
  assert.equal($("count").textContent, "9 khách phù hợp");
  set("filter", "blocked");
  assert.equal($("count").textContent, "4 khách phù hợp");
  assert.match($("oldcontext").textContent, /4 mã bị chặn trong toàn bộ mẫu/);
  assert.match($("events").textContent, /loại do bị chặn 3/);
  assert.match($("client").textContent, /Mã bị chặn/);
  $("open").click();
  assert.equal($("score").textContent, "1.400.954");
  assert.equal($("status").textContent, "Cận còn mở");
  assert.equal($("gap").textContent, "141");
  assert.match($("interrupt").textContent, /0 giây/);
  $("exchange").click();
  assert.equal($("interrupt").hidden, true);
  assert.equal($("clientHeading").textContent, "Khách 0");
});

test("static links and draft limits never replace a solved score", () => {
  const {$, set} = fixture("https://example.test/path/?local=1&sample=open");
  assert.equal($("run").hidden, true);
  assert.equal($("score").textContent, "1.400.954");
  set("funds", 0, "input");
  set("slots", 0, "input");
  assert.match($("preview").textContent, /thiếu 1\.320\.000/);
  assert.match($("preview").textContent, /SMS thiếu 150/);
  assert.equal($("gap").textContent, "141");
  assert.match($("command").textContent, /--budget-pct 0 --capacity-pct 0/);
  set("seed", "", "input");
  assert.equal($("command").textContent, "");
  assert.equal($("copy").disabled, true);
  set("seed", 13666, "input");
  assert.match($("preview").textContent, /Đã đổi đề/);
  $("reset").click();
  assert.equal($("funds").value, "80");
  assert.equal($("slots").value, "100");
  assert.equal($("seed").value, "13603");
});

test("a damaged sample is not silently replaced", () => {
  const {$} = fixture("file:///folder/index.html", undefined, {...cases, exchange: null});
  assert.equal($("result").hidden, true);
  assert.equal($("invalid").hidden, false);
  $("open").click();
  assert.equal($("invalid").hidden, true);
  assert.equal($("result").hidden, false);
});

test("local execution: no automatic requests, only validated full response replaces a case", async () => {
  let called = 0, reject = true, captured;
  const {$, set, focus} = fixture("http://127.0.0.1:8787/index.html?local=1", async (url, options) => {
    called++;
    captured = {url, options};
    return {ok: true, headers: new Headers({"Content-Type": "application/json; charset=utf-8"}),
      text: async () => JSON.stringify(reject ? cases.exchange : cases.combined)};
  });
  assert.equal($("run").hidden, false);
  set("profile", "smoke");
  set("scenario", "combined");
  assert.equal(called, 0);
  const first = $("run").click();
  assert.equal($("inputs").disabled, true);
  await $("run").click();
  await first;
  assert.equal(called, 1);
  assert.equal(captured.url, "/api/scheduling/run");
  assert.equal(captured.options.headers["X-RDL-Request"], "schedule");
  assert.equal(captured.options.headers["Content-Type"], "application/json");
  assert.equal(captured.options.redirect, "error");
  assert.equal(captured.options.mode, "same-origin");
  assert.deepEqual(JSON.parse(captured.options.body), cases.combined.summary.recipe);
  assert.match($("runStatus").textContent, /Không nhận/);
  assert.equal($("score").textContent, "10.075.000");
  reject = false;
  await $("run").click();
  assert.equal(called, 2);
  assert.equal(focus(), "overview");
  assert.equal($("score").textContent, "133.179");
  assert.equal($("reference").value, "prior");
  assert.match($("source").textContent, /trên máy/);
  assert.match($("preview").textContent, /khớp lần chạy trên máy/);
  assert.doesNotMatch($("preview").textContent, /Chưa tính lại/);
  set("funds", 79, "input");
  assert.match($("preview").textContent, /Chưa tính lại/);
  set("funds", 80, "input");
  assert.doesNotMatch($("preview").textContent, /Chưa tính lại/);
  $("choose-screen").click();
  assert.match($("testTitle").textContent, /Kiểm giá · lần chạy trên máy/);
});

test("historical open sample, matching recipe, draft, reset and a 5-second response", async () => {
  // Mock the verified API response shape, not a claim of a deterministic time limit.
  const closed = structuredClone(cases.open), s = closed.summary;
  s.recipe.seconds = 5;
  s.exit_code = 0;
  s.signals.screen = "searched";
  Object.assign(s.decision, {upper: s.decision.score, bound_sources: ["screen"], gap: 0});
  for (const item of Object.values(s.methods)) item.gap_to_shared_upper = 0;
  Object.assign(s.methods.screen, {gap: 0, upper: s.decision.score});
  let n = 0;
  const {$, set, focus} = fixture("http://localhost/?sample=open&local=1", async () => {
    n++;
    return {ok: true, headers: new Headers({"Content-Type": "application/json"}),
      text: async () => JSON.stringify(closed)};
  });
  await new Promise(setImmediate);
  assert.equal($("exercise").hidden, false);
  assert.equal($("independent").hidden, false);
  assert.match($("lesson").textContent, /mã 3.*141 đồng.*khép cận.*Máy khác/);
  assert.match($("preview").textContent, /khớp hồ sơ mẫu/);
  assert.doesNotMatch($("preview").textContent, /Chưa tính lại/);
  set("funds", 40, "input");
  $("preset").click();
  assert.equal(focus(), "seconds");
  assert.equal($("funds").value, "80");
  assert.equal($("seconds").value, "5");
  assert.match($("command").textContent, /--seconds 5/);
  assert.match($("preview").textContent, /từ 0 sang 5 giây.*Chưa chạy/);
  assert.equal($("gap").textContent, "141");
  $("reset").click();
  assert.equal($("seconds").value, "0");
  assert.match($("preview").textContent, /khớp hồ sơ mẫu/);
  $("preset").click();
  assert.equal(n, 0);
  await $("run").click();
  assert.equal(n, 1);
  assert.equal($("score").textContent, "1.400.954");
  assert.equal($("gap").textContent, "0");
  assert.equal($("exercise").hidden, true);
  assert.equal($("independent").hidden, true);
  assert.match($("preview").textContent, /khớp lần chạy trên máy.*cách cận chung 0 đồng/);
  assert.doesNotMatch($("preview").textContent, /Chưa tính lại|Chưa chạy/);
  set("seconds", 0, "input");
  assert.match($("preview").textContent, /từ 5 sang 0 giây/);
});

test("a stale DP explanation is hidden on a different view or switch mid-check", async () => {
  const altered = structuredClone(cases);
  const used = new Set([altered.open.problem.prior, ...Object.values(altered.open.plans)]
    .flat().map(pair => pair[0]));
  altered.open.problem.offers.find((_, j) => !used.has(j)).gain++;
  const first = fixture("file:///index.html?sample=open", undefined, altered);
  const second = fixture("file:///index.html?sample=open");
  second.$("combined").click();
  await new Promise(setImmediate);
  assert.equal(first.$("invalid").hidden, true);
  assert.equal(first.$("independent").hidden, true);
  assert.doesNotMatch(first.$("lesson").textContent, /khép cận/);
  assert.equal(second.$("independent").hidden, true);
  assert.equal(second.$("exercise").hidden, true);
});
