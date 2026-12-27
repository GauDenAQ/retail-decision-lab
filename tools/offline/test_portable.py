"""Portable-package tests. No network, installs or browser launches."""

from base64 import b64encode
from hashlib import sha256
import json
from pathlib import Path
import re
import shutil
import subprocess
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import pytest
from . import build as pack


@pytest.fixture(scope="module")
def files():
    return pack.payload()


@pytest.fixture
def area():
    with TemporaryDirectory(dir=Path(__file__).parent) as path:
        yield Path(path)


def test_full_roundtrip_and_manifest(files, area):
    first = area / "Studio.zip"
    second = area / "Kiểm thử" / "Chép lại.zip"
    result = pack.build(first)
    assert result == pack.build(second) == pack.build(second, check=True)
    assert first.read_bytes() == second.read_bytes()
    assert result["sha256"] == sha256(first.read_bytes()).hexdigest()
    with ZipFile(first) as z:
        assert z.namelist() == sorted(files) and len(z.namelist()) == 51
        assert z.testzip() is None
        assert all(
            m.date_time == (1980, 1, 1, 0, 0, 0) and m.external_attr >> 16 == 0o100644
            for m in z.infolist()
        )
        lines = z.read("SHA256SUMS.txt").decode().splitlines()
        assert len(lines) == len(files) - 1
        for ln in lines:
            checksum, name = ln.split("  ")
            assert sha256(z.read(name)).hexdigest() == checksum
        assert all(not n.startswith("/") and ".." not in n for n in z.namelist())
        assert all(not n.endswith((".js", ".py", ".cmd", ".exe")) for n in z.namelist())


def test_normalize_windows_and_macos_sources(files, area):
    docs = area / "Tư liệu"
    for k, v in pack.source_bundle().items():
        path = docs / k
        path.parent.mkdir(exist_ok=True, parents=True)
        path.write_bytes(v.replace("\n", "\r\n").encode())
    assert pack.payload(docs) == files
    with pytest.raises(ValueError, match="outside"):
        pack.build(docs / "should-not-exist.zip", docs=docs)
    (docs / "studio" / "extra.js").write_bytes(b"")
    with pytest.raises(ValueError, match="Unexpected"):
        pack.payload(docs)


@pytest.mark.parametrize(
    "name",
    [
        "studio/studio.js",
        "index.html",
        "studio/data.json",
        "evidence/P010.json",
        "studio/sandbox/solver.js",
        "style.css",
    ],
)
def test_reject_source_changes_without_overwriting(name, area, monkeypatch):
    bundle = pack.source_bundle()
    bundle[name] += " "
    monkeypatch.setattr(pack, "source_bundle", lambda _: bundle)
    output = area / "keep.zip"
    output.write_bytes(b"prior")
    with pytest.raises(ValueError, match="changed|Changed"):
        pack.build(output)
    assert output.read_bytes() == b"prior"


@pytest.mark.parametrize("mode", ["edited", "missing", "unexpected", "extra_bytes"])
def test_tamper_with_zip(files, mode):
    entries = files.copy()
    if mode == "edited":
        entries["studio/index.html"] += b" "
    if mode == "missing":
        del entries["evidence/P040.json"]
    if mode == "unexpected":
        entries["extra.html"] = b""
    data = pack.archive(entries) + (b"altered" if mode == "extra_bytes" else b"")
    with pytest.raises(ValueError):
        pack.check_zip(data, files)


@pytest.mark.parametrize(
    "link",
    [
        "https://example.invalid",
        "//example.invalid/a",
        "/abs.html",
        "../private.txt",
        "studio/",
        "studio/index.html#missing",
        "studio/unavailable.html",
        "#P80",
        "file:///C:/folder/file",
        "studio/sandbox/index.html#missing",
        "index.html?external=foo",
    ],
)
def test_reject_unknown_route(files, link):
    fresh = {k: v.decode() for k, v in files.items()}
    fresh["index.html"] = fresh["index.html"].replace('href="#flow"', f'href="{link}"', 1)
    with pytest.raises(ValueError):
        pack.verify_pages(fresh, pack.source_bundle())


@pytest.mark.parametrize(
    "before,after",
    [
        ("<script>", "<script> "),
        ("<head>", '<head><style>@import "outside.css";</style>'),
        ("<head>", "<head><style>.leak{background:url(missing.png)}</style>"),
        ("<body>", '<body><iframe src="index.html"></iframe>'),
        ("<main", '<main onclick="launch()"'),
        ("<main", '<main data-leak="C:/Users/demo/file"'),
        ("<main", '<main data-api="fetch"'),
        ("<main", '<main data-home="/Users/example/local"'),
        ("<main", '<main data-share="location.href"'),
    ],
)
def test_script_policy_and_privacy(files, before, after):
    fresh = {k: v.decode() for k, v in files.items()}
    fresh["studio/index.html"] = fresh["studio/index.html"].replace(before, after, 1)
    with pytest.raises(ValueError):
        pack.verify_pages(fresh, pack.source_bundle())


def test_embedded_data_and_script_digests(files):
    for path in pack.PAGES:
        text = files[path].decode()
        assert "<script src=" not in text and 'rel="stylesheet"' not in text
        assert "connect-src 'none'" in text and "form-action 'none'" in text
        assert "location.href" not in text and "python" not in text.lower()
        assert pack.NOTICE in text
        scripts = re.findall(r"<script>(.*?)</script>", text, re.S)
        for body in scripts:
            key = b64encode(sha256(body.encode()).digest()).decode()
            assert "'sha256-" + key + "'" in text
    catalog = json.loads(files["catalog.json"])
    assert sorted(catalog["comparison"]) == [f"P{i:02d}" for i in range(1, 17)]
    assert sum(len(p["snapshots"]) for p in catalog["projects"]) == 44
    assert len(re.findall(b'"id":', files["studio/data.json"])) >= 6
    fresh = {k: v.decode() for k, v in files.items()}
    fresh["catalog.json"] = "{}"
    with pytest.raises(ValueError, match="Embedded data mismatch"):
        pack.verify_pages(fresh, pack.source_bundle())


# Small DOM doubles execute emitted scripts. Visual browser checks remain separate.
DOM = r"""
const assert=require("node:assert/strict");
const dom=new Map();
let savedContent, copied;
class Element {
  constructor(){this.children=[]; this.dataset={}; this.attrs={}; this.classList={toggle(){}};
    this.style={}; this.value=""; this.textContent=""; this.clientWidth=770;
  }
  addEventListener(k,f){this['on'+k]=f}
  setAttribute(k,v){this.attrs[k]=String(v); if(k==='id')dom.set(v,this)}
  removeAttribute(k){delete this.attrs[k]}
  replaceChildren(...els){this.children=els}
  append(...els){this.children.push(...els)}
  remove(){} focus(){} scrollIntoView(){} click(){}
  querySelectorAll(k){
    if(k==="input")return [100,95,90,10,65,40,1,2].map(value=>({value}));
    return [];
  }
  querySelector(k){return lookup(k)}
}
function lookup(id){if(!dom.has(id))dom.set(id,new Element());return dom.get(id)}
const document={body:new Element(),getElementById:lookup,
 querySelector:k=>k.includes(':invalid')?null:lookup(k.slice(1)),
 querySelectorAll:()=>[],createElement:()=>new Element(),createElementNS:()=>new Element()};
const window={addEventListener(){},scrollTo(){},prompt:(_,t)=>{copied=t}};
const location={hash:"",protocol:"file:"};
const Option=class {constructor(name,value){this.value=value;this.name=name}};
const FormData=class{constructor(el){return Object.entries(el.fields)}};
const URL={createObjectURL(blob){savedContent=blob;return 'blob:test'},revokeObjectURL(){}};
const navigator={clipboard:{async writeText(v){copied=v}}};
const setTimeout=()=>0,clearTimeout=()=>{};
const event={preventDefault(){}};
lookup('rank').value=49;
"""
CHECKS = [
    r"""
(async()=>{
  assert(lookup('main').innerHTML.includes('khách hàng'));
  let count=0;
  for(const p of catalog.projects){
    location.hash='#'+p.pid; navigate();
    for(const item of p.snapshots){
      const form=lookup('controls');form.fields=item.params;
      await form.onsubmit(event);
      assert(lookup('results').innerHTML.includes('href="'+item.result.evidence+'"'));++count;
    }
  }
  assert.equal(count,44);
  for(const [k,v] of Object.entries(catalog.comparison)){
    for(const rival of Object.keys(v.paired)){
      results(k,rival);assert(lookup("main").innerHTML.includes(v.title));
    }
  }
  for(let i=0;i<catalog.scenarios.length;i++)flow(i);
  practice();lookup("lesson").onsubmit(event);
  assert(lookup("answer").innerHTML.includes("225"));
})().catch(e=>{console.error(e);process.exitCode=1});
""",
    r"""
(async()=>{
  assert.equal($("screen").hidden,false);
  let n=0;
  for(const key of Object.keys(info))for(const mode of ["base","shift"])for(const rival of ["baseline","reference"]){
    location.hash="#"+key+"/"+mode+"/"+rival; render();
    assert.equal($("seed").children.length,100);
    assert.equal($("delta").textContent,signed(studies[key].summary[mode].paired[rival].mean));
    for (const entry of sorted) {
      $("seed").value=entry.data[0];$("seed").onchange();
      assert.equal($("command").textContent,"SHA-256 · "+entry.data[8]);n++;
    }
    $("runForm").onsubmit(event);
    $("csv").onclick();
    const csv=(await savedContent.text()).trim().split(/\r?\n/);
    assert.equal(csv.length,101);assert(csv[1].includes('VietinBank'));
    await $("copy").onclick();assert(copied.includes('VietinBank')&&!copied.includes('file:'));
  }
  assert.equal(n,2400);
})().catch(e=>{console.error(e);process.exitCode=1});
""",
    r"""
(async()=>{
  assert.equal(lookup("optimal-score").textContent,"385 điểm");
  assert.equal(lookup("greedy-score").textContent,"337 điểm");
  lookup("money").oninput({target:{valueAsNumber:37}});
  assert.equal(lookup("optimal-score").textContent,"380 điểm");
  for(const [name,opt] of [["tight",110],["ample",465],["standard",385]]){
    lookup("preset").onchange({target:{value:name}});
    lookup("export").onclick();
    const report=JSON.parse(await savedContent.text());
    assert.equal(report.optimal.score,opt);
    assert.deepEqual(report.checks,{greedy:[],optimal:[]});
  }
})().catch(e=>{console.error(e);process.exitCode=1});
""",
]


@pytest.mark.parametrize("i", range(3))
def test_execute_generated_javascript(files, i):
    node = shutil.which("node")
    if not node:
        pytest.skip("Optional Node runtime not installed")
    text = files[pack.PAGES[i]].decode()
    code = re.findall(r"<script>(.*?)</script>", text, re.S)
    embedded = re.findall(
        r'<script id="offline-data" type="application/json">(.*?)</script>', text, re.S
    )
    set_data = (
        'lookup("offline-data").textContent=' + json.dumps(embedded[0] if embedded else "") + ";"
    )
    source = "\n".join([DOM, set_data, *code, CHECKS[i]])
    run = subprocess.run(
        [node, "--input-type=commonjs", "-"], input=source.encode(), capture_output=True, timeout=20
    )
    assert run.returncode == 0, run.stderr.decode()[-1000:]
