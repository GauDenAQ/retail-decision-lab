"use strict";

// node --test tests/test_practice_dom.cjs
// Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận
// Run the page's classic scripts together. This DOM subset checks the live tree and
// handler effects, not rendering, native browser controls or secrecy of JS source.
const assert = require("node:assert/strict");
const {readFileSync} = require("node:fs");
const {join} = require("node:path");
const {test} = require("node:test");
const vm = require("node:vm");

const read = file => readFileSync(join(__dirname, "../docs/practice", file), "utf8");
const html = read("index.html");
const scripts = [...html.matchAll(/<script src="([^"]+)" defer><\/script>/g)].map(m => m[1]);
assert.deepEqual(scripts, ["exercises.js", "model.js", "app.js"]);
const source = scripts.map(file => new vm.Script(read(file), {filename: file}));
const codes = Array.from({length:12}, (_, i) => "P" + String(i + 5).padStart(2, "0"));
const cuts = {P08:4, P09:0, P10:2, P13:4};
const counts = [5, 5, 5, 6, 5, 7, 4, 5, 8, 4, 3, 5];
const notice = "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận";
const note = 'Thử phương án Đỏ & Xanh.\n</textarea><i>Ghi chú “ẩn”</i>';
const learning = 'Đổi giả định ở đợt sau. <b>Chưa đủ căn cứ</b> & 1 < 2';

function fixture(t, initial = "") {
  const events = {}, markup = [], downloads = [], urls = new Map(), timers = [], sideEffects = [];
  const denied = name => function() { sideEffects.push(name); throw new Error(name); };
  const location = new URL("https://example.invalid/retail-decision-lab/practice/" + initial);
  const origin = location.href.split("#")[0];

  class Element {
    constructor(tag) {
      this.tag = tag;
      this.children = [];
      this.content = [];
      this.attributes = new Map();
      this.value = this.className = this.text = "";
      this.hidden = this.readOnly = false;
    }
    append(...nodes) {
      for (const n of nodes) { n.parent = this; this.children.push(n); this.content.push(n); }
    }
    add(option) { this.append(option); }
    remove() {
      this.parent.children.splice(this.parent.children.indexOf(this), 1);
      this.parent.content.splice(this.parent.content.indexOf(this), 1);
      this.parent = null;
    }
    replaceChildren(...nodes) {
      for (const n of this.children) n.parent = null;
      this.children = [];
      this.text = "";
      this.content = [];
      this.append(...nodes);
    }
    setAttribute(k,v) { this.attributes.set(k, String(v)); }
    getAttribute(k) { return this.attributes.get(k) ?? null; }
    removeAttribute(k) { this.attributes.delete(k); }
    get hash() { return new URL(this.href, location).hash; }
    get textContent() { return this.text + this.content.map(n => typeof n === "string" ? n : n.textContent).join(""); }
    set textContent(x) { this.replaceChildren(); this.text = String(x); }
    set innerHTML(s) {
      markup.push(s);
      this.replaceChildren();
      const stack = [this];
      // Only the balanced tags and double-quoted attributes emitted by this workbook.
      for (const [token, end, tag, attrs] of s.matchAll(/<(\/?)(\w+)\b([^>]*)>|[^<]+/g)) {
        if (!tag) { stack.at(-1).content.push(token); continue; }
        if (end) { assert.equal(stack.pop().tag, tag); continue; }
        const n = new Element(tag);
        stack.at(-1).append(n);
        for (const [, k, v = ""] of attrs.matchAll(/([\w:-]+)(?:="([^"]*)")?/g)) {
          n.setAttribute(k,v);
          if (["id","href","type"].includes(k)) n[k] = v;
          if (k === "class") n.className = v;
          if (k === "hidden") n.hidden = true;
          if (k === "readonly") n.readOnly = true;
        }
        if (!["img","br","hr","input"].includes(tag)) stack.push(n);
      }
      assert.equal(stack.length, 1);
    }
    matches(selectors) {
      return selectors.split(",").some(selector => {
        const [tag, cls] = selector.trim().split(".");
        return (!tag || tag === this.tag) && (!cls || this.className.split(/\s+/).includes(cls));
      });
    }
    closest(s) { return this.matches(s) ? this : this.parent?.closest(s); }
    *descendants() { for (const n of this.children) { yield n; yield* n.descendants(); } }
    querySelectorAll(s) { return [...this.descendants()].filter(n => n.matches(s)); }
    querySelector(s) { return this.querySelectorAll(s)[0] ?? null; }
    focus() { document.activeElement = this; }
    scrollIntoView() { document.scrolled = this; }
    click() {
      if (this.onclick) this.onclick();
      if (this.tag !== "a") return;
      if (dispatch(events.click, this)) return;
      if (this.download) {
        assert.equal(this.parent, document.body);
        assert.ok(urls.has(this.href));
        downloads.push({link:this, blob:urls.get(this.href)});
      } else {
        assert.match(this.href, /^#P\d\d$/);
        navigate(this.href);
      }
    }
  }
  function dispatch(handler, target) {
    let prevented = false;
    handler({target, preventDefault() { prevented = true; }});
    return prevented;
  }
  const document = {
    body:new Element("body"), createElement:tag => new Element(tag),
    addEventListener(k,fn) { events[k] = fn; },
    getElementById(id) {
      const matches = [...this.body.descendants()].filter(n => n.id === id);
      assert.ok(matches.length <= 1, "duplicate #" + id);
      return matches[0] ?? null;
    }
  };
  Object.defineProperty(document, "cookie", {get:denied("cookie read"), set:denied("cookie write")});
  document.body.innerHTML = html.match(/<body>([\s\S]+)<\/body>/)[1];
  const sandbox = {
    document, location, Blob,
    Option:class extends Element {
      constructor(text,value) { super("option"); this.textContent = text; this.value = value; }
    },
    history:{replaceState(_state,_title,hash) { location.hash = hash; }},
    addEventListener(k,fn) { events[k] = fn; },
    confirm:denied("unexpected confirmation"),
    URL:{
      createObjectURL(blob) {
        const id = "blob:test-" + urls.size;
        urls.set(id, blob);
        return id;
      },
      revokeObjectURL(id) { assert.ok(urls.delete(id)); }
    },
    setTimeout(fn, delay) { assert.ok(delay > 0); timers.push(fn); },
    postMessage:denied("postMessage"), fetch:denied("fetch"), XMLHttpRequest:denied("XHR"), WebSocket:denied("WebSocket"),
    navigator:{sendBeacon:denied("sendBeacon")}, open:denied("window.open")
  };
  for (const key of ["localStorage","sessionStorage","indexedDB"]) {
    Object.defineProperty(sandbox,key,{get:denied(key)});
  }
  sandbox.window = sandbox;
  const context = vm.createContext(sandbox);
  for (const script of source) script.runInContext(context, {timeout:2000});
  const book = vm.runInContext("WORKBOOK",context);
  const get = id => document.getElementById(id);
  function navigate(hash) { location.hash = hash; events.hashchange(); }
  function select(code) {
    get("topic").value = code;
    get("topic").onchange();
    assert.equal(location.hash, "#" + code);
    events.hashchange();
  }
  function type(id, value) {
    const field = get(id);
    assert.equal(field.readOnly, false, id);
    field.value = value;
    field.oninput({target:field});
  }
  function submit(form = get("submission")) {
    assert.ok(dispatch(form.onsubmit, form), "must prevent native form transmission");
  }
  t.after(() => {
    assert.deepEqual(sideEffects, []);
    assert.equal(location.href.split("#")[0], origin);
    assert.match(location.hash, /^#P\d\d$/);
    assert.equal(urls.size, 0, "unreleased blob");
    for (const el of document.body.descendants()) {
      assert.equal(el.getAttribute("action"), null, "unexpected form target");
      assert.equal(el.getAttribute("formaction"), null, "unexpected form target");
      if (el.getAttribute("src")) assert.equal(el.getAttribute("src"), "../mark.svg");
    }
    for (const s of markup) {
      assert.ok(!s.includes("Thử phương án Đỏ") && !s.includes("Đổi giả định ở đợt sau"),
                "user text entered innerHTML");
    }
  });
  return {get, document, location, sandbox, book, markup, downloads, timers, select, navigate, type, submit};
}

function progress(f, code, n) {
  const {get, document, location} = f;
  assert.equal(location.hash, "#" + code);
  assert.equal(get("topic").value, code);
  assert.ok(document.title.startsWith(code + " · "));
  assert.equal(get("progress").textContent, n + " / 12 bài đã đối chiếu");
  const track = get("track");
  assert.equal(track.children.length, 12);
  assert.equal(track.querySelectorAll(".filled").length, n);
  assert.deepEqual(track.querySelectorAll(".now").map(el => track.children.indexOf(el)),
                   [codes.indexOf(code)]);
}

function pending(f, code, opened = false) {
  const {get, document, book, downloads} = f;
  const p = book.problems[code];
  const stop = opened ? p.fields.length : cuts[code] ?? p.fields.length;
  const form = get("submission");
  assert.equal(form.querySelectorAll("input").length, stop);
  assert.equal(get("note").readOnly, opened);
  assert.equal(Boolean(get("reveal")), opened);
  assert.equal(Boolean(get("problem").querySelector(".pending")), code in cuts && !opened);
  assert.equal(get("again").hidden, !opened);
  assert.equal(get("export").hidden, true);
  const before = downloads.length;
  get("export").click();
  assert.equal(downloads.length, before);
  assert.equal(get("feedback").textContent, "");
  assert.equal(get("explain").hidden, true);
  assert.equal(get("explain").textContent, "");
  assert.equal(get("learning"), null);
  assert.equal(form.querySelectorAll(".correct, .wrong, .jump").length, 0);
  assert.doesNotMatch(form.textContent, /Đáp án/);
  if (code in cuts) {
    const firstFact = p.reveal.replace(/<[^>]+>/g, "").slice(0, 40);
    assert.equal(document.body.textContent.includes(firstFact), opened);
  }
  for (const [i, field] of p.fields.entries()) {
    const input = get("q" + i);
    if (i >= stop) {
      assert.equal(input, null);
      assert.ok(!form.textContent.includes(field.label), field.label);
    } else {
      assert.equal(input.readOnly, opened && i < cuts[code]);
      assert.ok(input.parent.textContent.includes(field.label));
      assert.ok(input.parent.textContent.includes(field.unit));
    }
  }
}

function invalid(f, id) {
  f.submit();
  const field = f.get(id);
  assert.equal(f.document.activeElement, field);
  assert.equal(field.getAttribute("aria-invalid"), "true");
  assert.equal(field.getAttribute("aria-describedby"), "error");
  assert.ok(f.get("error").textContent.trim());
  assert.equal(f.get("export").hidden, true);
}

function marked(f, correct) {
  const {get, document} = f;
  assert.equal(document.activeElement, get("feedback"));
  assert.equal(document.scrolled, get("feedback"));
  assert.equal(get("feedback").textContent,
               "Đúng " + correct.filter(Boolean).length + " / " + correct.length + " phép tính theo phương án chuẩn.");
  assert.equal(get("note").readOnly, true);
  assert.equal(get("export").hidden, false);
  assert.equal(get("again").hidden, false);
  assert.equal(get("explain").hidden, false);
  assert.ok(get("learning"));
  assert.equal(get("submission").querySelector("button"), null);
  const rows = get("numbers").children;
  assert.equal(rows.length, correct.length);
  for (const [i, ok] of correct.entries()) {
    assert.equal(get("q" + i).readOnly, true);
    assert.equal(rows[i].className, "field " + (ok ? "correct" : "wrong"));
    assert.ok(rows[i].querySelector("span").textContent.startsWith((ok ? "Đúng" : "Lệch") + " · Đáp án "));
  }
}

test("Chuyển 12 bài bằng liên kết, 62 ô, 4 lần khóa, tiến độ và đường quay về", t => {
  const f = fixture(t);
  const {get, book, markup, type, submit, location, document} = f;
  assert.equal(book.notice, notice);
  assert.deepEqual(get("topic").children.map(option => option.value), codes);
  for (const [i, code] of codes.entries()) {
    const p = book.problems[code];
    // The separate model and readback suites check the key itself. This loop checks
    // that it is attached to exactly the right controls throughout the transitions.
    assert.equal(p.fields.length, counts[i]);
    progress(f, code, i);
    pending(f, code);
    assert.ok(!markup.some(s => s.includes(p.answer)), "answer written too early");
    assert.ok(markup.some(s => s.includes(p.ask)));
    assert.equal(get("note").value, "");
    const lock = cuts[code] ?? p.fields.length;
    type("note", note + code);
    for (let j = 0; j < lock; j++) type("q" + j, p.fields[j].answer);
    if (code in cuts) {
      assert.ok(!markup.some(s => s.includes(p.reveal)), "reveal written too early");
      submit();
      assert.equal(document.activeElement, get("reveal"));
      assert.equal(document.scrolled, get("reveal"));
      assert.ok(markup.some(s => s.includes(p.reveal)));
      assert.ok(!markup.some(s => s.includes(p.answer)));
      progress(f,code,i);
      pending(f,code,true);
      invalid(f,"q" + lock);
      for (let j = lock; j < p.fields.length; j++) type("q" + j, p.fields[j].answer);
    }
    submit();
    marked(f, Array(counts[i]).fill(true));
    assert.ok(markup.at(-1).includes(p.answer));
    assert.equal(get("note").value, note + code);
    progress(f,code,i + 1);
    get("submission").querySelector("a.jump").click();
    assert.equal(document.activeElement, get("explain"));
    assert.equal(document.scrolled, get("explain"));
    assert.equal(location.hash, "#" + code);
    assert.equal(get("next").href, "#" + codes[(i + 1) % codes.length]);
    get("next").click();
    assert.equal(document.activeElement, get("problem"));
  }
  progress(f,"P05",12);
  assert.equal(get("note").value, note + "P05");
  assert.equal(get("export").hidden, false);
});

test("Liên kết trực tiếp, bỏ qua điều hướng, mã lạ và bản nháp độc lập trong tab", t => {
  const f = fixture(t,"#P13");
  const {get, select, navigate, document, type, submit} = f;
  progress(f,"P13",0);
  document.body.querySelector("a.skip").click();
  assert.equal(document.activeElement, get("problem"));
  assert.equal(f.location.hash, "#P13");
  type("note", note);
  type("q0", "1");
  const stale = get("submission");
  select("P09");
  pending(f,"P09");
  assert.equal(get("note").value, "");
  type("note","Việc cũ trước");
  submit(stale);
  pending(f,"P09");
  submit();
  pending(f,"P09",true);
  type("q0","353");
  navigate("#P13");
  pending(f,"P13");
  assert.equal(get("note").value, note);
  assert.equal(get("q0").value,"1");
  assert.equal(get("q1").value,"");
  select("P09");
  pending(f,"P09",true);
  assert.equal(get("q0").value,"353");
  assert.equal(get("note").value,"Việc cũ trước");
  for (const hash of ["#constructor", "#__proto__", "#P99", "#explain", ""]) {
    navigate(hash);
    progress(f,"P05",0);
    pending(f,"P05");
  }
  const reopened = fixture(t,"#P09");
  pending(reopened,"P09");
  assert.equal(reopened.get("note").value, "");
});

test("Lỗi chỉ tới đúng ô, chưa mở P08 nếu thiếu dữ kiện, hỗ trợ điền cả mẫu khi nộp", t => {
  const f = fixture(t,"#P08");
  const {get, type, submit} = f;
  type("note"," \n\t ");
  invalid(f,"note");
  type("note",note);
  for (const raw of ["", "1/0", "0,5.1", "3e2", "−", "1 / -1", "3 nghìn"]) {
    type("q0", raw);
    invalid(f,"q0");
    assert.equal(get("note").getAttribute("aria-invalid"), null);
    assert.equal(get("note").getAttribute("aria-describedby"), null);
    pending(f,"P08");
  }
  type("q0","2");
  invalid(f,"q1");
  assert.equal(get("q0").getAttribute("aria-invalid"), null);
  assert.equal(get("q0").getAttribute("aria-describedby"), null);
  for (const [i, value] of ["5","4","3"].entries()) get("q" + (i+1)).value = value;
  submit();
  pending(f,"P08",true);
  assert.equal(get("error").textContent,"");
  type("q4","8");
  invalid(f,"q5");
  get("q5").value = "1";
  submit();
  marked(f,[true,true,true,true,true,true]);
});

test("P10 chấm theo chuẩn đã công bố, phân biệt sai số rất nhỏ và giữ nguyên lựa chọn", t => {
  const f = fixture(t,"#P10");
  const {get, type, select, submit} = f;
  type("note",note);
  type("q0","0");
  type("q1","4");
  const previous = get("q0");
  const previousNote = get("note");
  submit();
  pending(f,"P10",true);
  // Replaying detached controls or changing read-only DOM values must not change the attempt.
  previous.value = "2";
  previous.oninput();
  previousNote.value = "Đổi quyết định";
  previousNote.oninput();
  get("q0").value = "2";
  get("note").value = "Đổi lần nữa";
  const near = "0,0100000000000000001";
  assert.equal(Number(near.replace(",",".")), 0.01);
  for (const [i, value] of ["2 / 3750", near, "−2", "4", "0"].entries()) type("q" + (i+2), value);
  submit();
  marked(f,[false,true,true,false,true,true,false]);
  assert.equal(get("q0").value,"0");
  assert.equal(get("note").value,note);
  assert.ok(get("q2").parent.textContent.includes("Đáp án 1/1875"));
  assert.ok(get("q3").parent.textContent.includes("Đáp án 0,01"));
  select("P11");
  select("P10");
  assert.equal(get("q3").value, near);
  progress(f,"P10",1);
  assert.match(get("feedback").textContent, /Đúng 4 \/ 7/);
});

test("P13 xuất UTF-8 cục bộ sau chấm, tách ghi chú, đáp án chuẩn và phương án riêng", async t => {
  const f = fixture(t,"#P13");
  const {get, type, select, submit, downloads, timers, document} = f;
  type("note",note);
  const choices = ["1","2","16","0","2","3","32","35"];
  choices.slice(0,4).forEach((v,i) => type("q" + i,v));
  submit();
  pending(f,"P13",true);
  choices.slice(4).forEach((v,i) => type("q" + (i+4),v));
  submit();
  marked(f,[true,false,false,true,false,true,false,true]);
  type("learning",learning);
  select("P15");
  type("note","Bài khác ở P15");
  select("P13");
  assert.equal(get("learning").value, learning);
  assert.equal(get("note").value, note);
  assert.equal(document.body.querySelector("i"),null);
  assert.equal(document.body.querySelector("b"),null);
  get("export").click();
  assert.equal(downloads.length,1);
  const {link,blob} = downloads[0];
  assert.equal(link.download, "Retail-Lab-P13.txt");
  assert.equal(link.parent, null);
  assert.equal(blob.type,"text/plain;charset=utf-8");
  assert.equal(timers.length,1);
  timers.shift()();
  const txt = Buffer.from(await blob.arrayBuffer()).toString("utf8");
  assert.ok(txt.startsWith("\uFEFF" + notice + "\nRetail Decision Lab | Tự học P13\n"));
  assert.ok(txt.includes("\n" + note + "\n"));
  assert.ok(txt.includes("\n" + learning + "\n"));
  assert.ok(!txt.includes("Bài khác ở P15"));
  assert.match(txt, /Đúng 4\/8 phép tính/);
  assert.match(txt, /Lập luận chưa có người chấm/);
  const rows = txt.split("\n").filter(line => /^(Đúng|Lệch) · /.test(line));
  const key = ["1","3","13","0","1","3","27","35"];
  assert.equal(rows.length,8);
  rows.forEach((line,i) => {
    const {label,unit} = f.book.problems.P13.fields[i];
    const mark = choices[i] === key[i] ? "Đúng" : "Lệch";
    assert.equal(line,mark + " · " + label + " (" + unit + ") · đã nhập " +
                 choices[i] + " · đáp án " + key[i]);
  });
});

test("Hủy rồi xác nhận thử lại từng bài, đóng phiếu và giữ kết quả ở bài khác", t => {
  const f = fixture(t,"#P15");
  const {get, type, select, submit, sandbox} = f;
  type("note",note);
  ["1","−3","−11/5"].forEach((value,i) => type("q" + i, value));
  submit();
  marked(f,[true,true,true]);
  type("learning",learning);
  select("P09");
  type("note","Xếp theo giờ đến");
  submit();
  const oldForm = get("submission");
  type("q0","353");
  sandbox.confirm = prompt => { assert.match(prompt,/P09/); return false; };
  get("again").click();
  pending(f,"P09",true);
  assert.equal(get("q0").value,"353");
  sandbox.confirm = prompt => { assert.match(prompt,/P09/); return true; };
  get("again").click();
  assert.equal(f.document.activeElement, get("problem"));
  submit(oldForm);
  pending(f,"P09");
  progress(f,"P09",1);
  assert.equal(get("note").value,"");
  select("P15");
  assert.equal(get("learning").value,learning);
  sandbox.confirm = prompt => { assert.match(prompt,/P15/); return false; };
  get("again").click();
  assert.equal(get("learning").value,learning);
  progress(f,"P15",1);
  sandbox.confirm = prompt => { assert.match(prompt,/P15/); return true; };
  get("again").click();
  progress(f,"P15",0);
  pending(f,"P15");
  assert.equal(get("note").value,"");
  assert.ok(get("numbers").querySelectorAll("input").every(n => n.value === ""));
});
