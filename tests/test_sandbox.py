"""Offline P01/P07 teaching page. Node runs the same classic scripts used by the page."""

from html.parser import HTMLParser
from pathlib import Path
import json
import re
import shutil
import subprocess

import pytest

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "docs/studio/sandbox"
NOTICE = "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"


def node(source):
    executable = shutil.which("node")
    if not executable:
        pytest.fail("Node.js is required to verify the offline JavaScript solver")
    script = (
        'const assert=require("node:assert/strict");\nconst L=require("./solver.js");\n' + source
    )
    result = subprocess.run(
        [executable, "-"],
        input=script,
        text=True,
        encoding="utf8",
        cwd=SITE,
        capture_output=True,
        timeout=40,
    )
    assert result.returncode == 0, result.stderr
    return result.stdout


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tags = []
        self.ids = {}

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        self.tags.append((tag, attrs))
        if "id" in attrs:
            assert attrs["id"] not in self.ids
            self.ids[attrs["id"]] = [tag, attrs]


def page():
    parser = Page()
    parser.feed((SITE / "index.html").read_text(encoding="utf8"))
    return parser


def test_local_assets_and_policy():
    p = page()
    policy = next(
        a["content"]
        for t, a in p.tags
        if t == "meta" and a.get("http-equiv") == "Content-Security-Policy"
    )
    for rule in (
        "default-src 'self'",
        "script-src 'self'",
        "style-src 'self'",
        "connect-src 'none'",
        "object-src 'none'",
    ):
        assert rule in policy
    assert "unsafe-" not in policy
    assert [a["src"] for t, a in p.tags if t == "script" and "defer" in a] == ["solver.js", "ui.js"]
    assert any(a.get("href") == "../index.html" for t, a in p.tags if t == "a")
    for tag, attrs in p.tags:
        assert not any(k.startswith("on") or k == "style" for k in attrs)
        if tag in ("img", "link", "script"):
            asset = (SITE / (attrs.get("src") or attrs["href"])).resolve()
            assert asset.is_relative_to(ROOT / "docs") and asset.is_file()
        if tag == "label" and "for" in attrs:
            assert attrs["for"] in p.ids
        if tag == "a" and attrs.get("href", "").startswith("#"):
            assert attrs["href"][1:] in p.ids
    assert NOTICE in (SITE / "index.html").read_text(encoding="utf8")
    for name in ("solver.js", "ui.js", "sandbox.css"):
        script = (SITE / name).read_text(encoding="utf8")
        assert not re.search(
            r"https?://|@import|innerHTML|document\.write|fetch\(|XMLHttpRequest|WebSocket|\beval\(",
            script,
        )


def test_presets_and_exercises():
    node(r"""
      const expected = {
        standard: [337,385,48], tight: [100,110,10], ample: [465,465,0]
      };
      for (const [name, values] of Object.entries(expected)) {
        const d = L.preset(name);
        const before = JSON.stringify(d);
        const r = L.analyze(d);
        assert.deepEqual([r.greedy.score,r.optimal.score,r.gain],values);
        assert.deepEqual(r,L.analyze(d));
        assert.equal(JSON.stringify(d),before);
        assert.deepEqual(r.checks,{greedy:[],optimal:[]});
        const saved = JSON.parse(JSON.stringify(r));
        for (const key of ["greedy","optimal"]) assert.deepEqual(L.audit(saved.input,saved[key]),[]);
        d.clients[0].consent = false;
        assert.equal(r.input.clients[0].consent,true);
      }
      const d = L.preset();
      d.budget=37;
      const r=L.analyze(d);
      assert.equal(r.greedy.score,337);
      assert.equal(r.optimal.score,380);
      assert.equal(r.optimal.rows.find(t => t.id === "A").offer,1);
      assert.equal(r.optimal.spend,37);
      d.budget=0;
      assert.equal(L.analyze(d).optimal.score,0);
      d.clients[0].offers[1].cost=0;
      assert.equal(L.analyze(d).optimal.score,95);
      d.clients[0].consent=false;
      assert.equal(L.analyze(d).optimal.score,0);
      d.budget=120;
      d.staff.forEach(x => x.capacity=0);
      assert.equal(L.analyze(d).optimal.waiting.length,6);
      d.staff.forEach(x => {x.capacity=120;x.skills.fill(false);});
      assert.equal(L.analyze(d).optimal.score,0);
    """)


def test_against_independent_exhaustive_search():
    # Enumerate complete assignments without dynamic programming or pruning by objective.
    out = node(r"""
      let state = 273019;
      const uint = max => {
        state = (Math.imul(1664525,state)+1013904223) >>> 0;
        return Math.floor(state / 2**32 * max);
      };
      function enumerate(d) {
        let best = [0,0,0,0];
        const cmp=(a,b) => {
          for(let k=0;k<4;k++) if(a[k]!==b[k]) return a[k]-b[k];
          return 0;
        };
        function visit(i,credit,minutes,points,n) {
          if(i===d.clients.length) {
            const item=[points, -credit, n, -minutes[0]-minutes[1]];
            if(cmp(item,best)>0) best=item;
            return;
          }
          const c=d.clients[i];
          visit(i+1,credit,minutes,points,n);
          if(!c.consent) return;
          for(const offer of c.offers) {
            if(offer.points<=0 || credit+offer.cost>d.budget) continue;
            for(let w=0;w<2;w++) {
              const staff=d.staff[w];
              if(!staff.skills[offer.skill] || minutes[w]+offer.minutes>staff.capacity) continue;
              const after=minutes.slice();
              after[w]+=offer.minutes;
              visit(i+1,credit+offer.cost,after,points+offer.points,n+1);
            }
          }
        }
        visit(0,0,[0,0],0,0);
        return best.map(x => x || 0);
      }
      let wins=0;
      for(let trial=0;trial<240;trial++) {
        const full=trial===239;
        const d={
          budget:full?120:uint(121),
          staff:Array.from({length:2},()=>({
            capacity:full?120:uint(13)*10,
            skills:[full||uint(4)>0,full||uint(4)>0]
          })),
          clients:Array.from({length:full?8:5+uint(4)},(_,i)=>({
            id:"ABCDEFGH"[i],consent:full||uint(8)>0,
            offers:Array.from({length:full?2:1+uint(2)},(_,j)=>({
              skill:j,points:full?300:uint(351)-50,cost:full?0:uint(31),
              minutes:full?10:(1+uint(12))*10
            }))
          }))
        };
        const r=L.analyze(d), p=r.optimal;
        const got=[p.score,-p.spend,p.rows.length,-p.used[0]-p.used[1]].map(x=>x||0);
        assert.deepEqual(got,enumerate(d),"Trial "+trial+" "+JSON.stringify(d));
        assert.ok(p.score>=r.greedy.score);
        assert.ok(r.states<=8*121*13*13);
        if(p.score>r.greedy.score) wins++;
      }
      assert.ok(wins>0);
      console.log(JSON.stringify({trials:240,wins}));
    """)
    assert json.loads(out)["trials"] == 240


def test_bounds_and_tampered_agendas():
    node(r"""
      for (const bad of [NaN, Infinity, true, -1, 0.5, 121, "10", null]) {
        const d = L.preset(); d.budget=bad; assert.throws(()=>L.analyze(d));
      }
      for (const mutate of [
        d=>d.staff.push(d.staff[0]), d=>d.staff[0].skills[1]=1,
        d=>d.staff[1].capacity=25, d=>d.clients[0].offers[0].minutes=0,
        d=>d.clients[0].offers[0].points=301, d=>d.clients[1].offers[0].cost=-5,
        d=>d.clients[0].offers.push(d.clients[0].offers[0]), d=>d.clients[0].id="B",
        d=>d.clients[0].consent="yes",d=>d.clients[0].offers[1].skill=3,
        d=>d.clients[0].offers[1].skill=0, d=>d.clients.length=4,d=>d.clients.length=9
      ]) {const d=L.preset();mutate(d);assert.throws(()=>L.analyze(d));}
      const d=L.preset();
      for (const mutate of [
        p=>p.rows.push({...p.rows[0]}), p=>p.used[0]--, p=>p.waiting=[],
        p=>p.waiting.push("A"),p=>p.rows[0].offer=4,p=>p.rows[0].staff=-1,
        p=>p.rows[1].staff=1, p=>p.rows[1].start=10,p=>p.rows[1].end=10000,
        p=>p.rows[0].id="X",p=>p.spend++,p=>p.score++,p=>p.rows.pop(),
        p=>{p.rows[2].start=0;p.rows[2].end=30;}
      ]) {const p=L.analyze(d).optimal;mutate(p);assert.ok(L.audit(d,p).length);}
      const p=L.analyze(d).optimal;
      d.budget=39;
      assert.ok(L.audit(d,p).includes("Vượt ngân sách."));
      d.budget=40;
      d.clients[0].consent=false;
      assert.ok(L.audit(d,p).includes("Khách chưa đồng ý."));
      d.staff[0].skills[1]=false;
      assert.ok(L.audit(d,p).includes("Sai kỹ năng."));
    """)


def test_event_handlers_and_download_without_browser():
    # This small DOM test double checks the event wiring, not visual layout or browser CSP.
    ids = json.dumps(page().ids, ensure_ascii=False)
    node(
        "const ids = "
        + ids
        + ";\n"
        + r"""
      let blob=null, download=null;
      class Element {
        constructor(tag,attrs={}) {
          this.tag=tag;this.attrs=attrs;this.children=[];this.events={};
          this.classList={toggle(){}};
          Object.assign(this,attrs);
        }
        get valueAsNumber(){return this.value===""?NaN:Number(this.value);}
        replaceChildren(){this.children=[];}
        append(...nodes){this.children.push(...nodes);}
        addEventListener(name,f){this.events[name]=f;}
        getAttribute(name){return this.attrs[name]??null;}
        setAttribute(name,value){this.attrs[name]=value;}
        emit(name){this.events[name]({target:this});}
        click(){if(this.tag==="a")download=this.download;else this.emit("click");}
        remove(){}
        querySelectorAll(tag) {
          return this.children.flatMap(n=>[...(n.tag===tag?[n]:[]),...n.querySelectorAll(tag)]);
        }
      }
      const nodes=Object.fromEntries(Object.entries(ids).map(([id,args])=>[id,new Element(...args)]));
      const document={
        createElement:tag=>new Element(tag),body:new Element("body"),
        getElementById:id=>nodes[id],
        querySelector:()=>[nodes.money,...nodes.jobs.querySelectorAll("input"),
                           ...nodes.staff.querySelectorAll("input")].find(n=>{
          const v=n.valueAsNumber;
          return n.type==="number"&&(!Number.isInteger(v)||v<n.min||v>n.max||v%n.step);
        })
      };
      const ctx=require("node:vm").createContext({document,
        Blob:class{constructor(parts){blob=JSON.parse(parts.join(""));}},
        URL:{createObjectURL:()=>"blob:local",revokeObjectURL(){}},setTimeout:f=>f()});
      for(const file of ["solver.js","ui.js"]){
        require("node:vm").runInContext(require("node:fs").readFileSync(file,"utf8"),ctx);
      }
      const score = x => {
        assert.equal(nodes.output.hidden,false);
        assert.equal(nodes["optimal-score"].textContent,x+" điểm");
        assert.equal(nodes.export.disabled,false);
      };
      score(385);
      assert.equal(nodes.jobs.children.length,7);
      const ticks=nodes.chart.querySelectorAll("button");
      assert.equal(ticks.length,9);
      ticks[0].click();
      assert.match(nodes.job.textContent,/100 điểm/);
      nodes.range.value=37;nodes.range.emit("input");score(380);
      assert.equal(Number(nodes.money.value),37);
      nodes.money.value="";nodes.money.emit("input");
      assert.equal(nodes.export.disabled,true);
      assert.equal(nodes.output.hidden,true);
      nodes.money.value="10";nodes.money.emit("input");score(110);
      assert.equal(Number(nodes.range.value),10);
      nodes.preset.value="ample";nodes.preset.emit("change");score(465);
      nodes.reset.click();score(385);
      const consent=nodes.jobs.querySelectorAll("input").find(e=>e.type==="checkbox");
      consent.checked=false; consent.emit("change");
      nodes.export.click();
      assert.equal(download,"P01-P07-ca-tu-van.json");
      assert.equal(blob.disclaimer,L.disclaimer);
      assert.equal(blob.input.clients[0].consent,false);
      assert.deepEqual(blob,L.analyze(blob.input));
      assert.ok(blob.optimal.waiting.includes("A"));
      const people=nodes.staff.querySelectorAll("input");
      for(const cap of people.filter(n=>n.type==="number")){
        cap.value=0;cap.emit("input");
      }
      score(0);
      nodes.reset.click();score(385);
      const offer=nodes.jobs.querySelectorAll("input").find(e=>e.type==="number");
      offer.value=300;offer.emit("input");score(585);
      offer.value=301;offer.emit("input");
      assert.equal(nodes.verified.hidden,true);
      assert.equal(nodes.message.hidden,false);
      nodes.reset.click();score(385);
    """
    )
