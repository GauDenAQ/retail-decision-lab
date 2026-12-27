"""Keep the static page byte-for-byte aligned with the audited summary."""
from collections import defaultdict
import csv
from fractions import Fraction
from http.client import HTTPConnection
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import re
import shutil
import subprocess
from threading import Thread
from urllib.parse import urljoin

import pytest

ROOT = Path(__file__).resolve().parents[1]
HOME = ROOT / "docs/stress"


def test_data():
    original = (ROOT / "quality/stress_release/summary.json").read_text(encoding="utf-8")
    payload = (HOME / "data.js").read_text(encoding="utf-8")
    assert payload == "const RESEARCH = " + original.strip() + ";\n"
    page = (HOME / "index.html").read_text(encoding="utf-8")
    assert json.loads(original)["notice"] in page
    for target in re.findall(r'(?:src|href)="([^"]+)"', page):
        if target.startswith(("https:", "#")):
            continue
        dest = (HOME / target).resolve()
        assert dest.is_relative_to(ROOT / "docs") and dest.exists()


@pytest.mark.skipif(not shutil.which("node"), reason="Node.js required")
def test_node_interactions():
    subprocess.run(["node", "--test", str(Path(__file__).with_suffix(".cjs"))], check=True, timeout=25)


@pytest.mark.skipif(not shutil.which("node"), reason="Node.js required")
def test_every_slider_position_against_original_ledger():
    """Recount each period exactly, with no pre-computed frontier or rounded rate."""
    script = """
    const fs=require('node:fs'), vm=require('node:vm');
    const ctx=vm.createContext({});
    vm.runInContext(fs.readFileSync('data.js','utf8')+'\\n'+fs.readFileSync('app.js','utf8')+
      '\\nthis.scenes=RESEARCH.studies.P13.scenes;',ctx);
    const result={};
    for(const [key,scene] of Object.entries(ctx.scenes)){
      result[key]=Array.from({length:151},(_,i)=>ctx.serviceChoice(scene.posthoc_frontier,i+850));
    }
    console.log(JSON.stringify(result));
    """
    actual = json.loads(subprocess.run(
        ["node", "-e", script], cwd=HOME, capture_output=True, check=True, timeout=15
    ).stdout)
    rows = defaultdict(list)
    with (ROOT / "research/service_level/evaluation.csv").open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            rows[row["scene"], row["method"]].append((
                Fraction(int(row["served_bundles"]), int(row["demand_bundles"])),
                int(row["operating_k"]),
            ))
    assert len(rows) == 27 and all(len(r) == 150 for r in rows.values())
    assert set(actual) == {"base", "shift", "reversal"}
    for scene, choices in actual.items():
        assert len(choices) == 151
        for i, selected in enumerate(choices):
            target = Fraction(i + 850, 1000)
            eligible = [
                (sum(cost for _, cost in records), method)
                for (key, method), records in rows.items()
                if key == scene and sum(fill < target for fill, _ in records) <= 4
            ]
            assert selected == (min(eligible)[1] if eligible else None), (scene, target)


def test_static_http_and_pages_prefix():
    root = ROOT / "docs"

    class PagesHandler(SimpleHTTPRequestHandler):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, directory=str(root), **kwargs)

        def translate_path(self, path):
            return super().translate_path(path.removeprefix("/retail-decision-lab"))

        def log_message(self, *args):
            pass

    with ThreadingHTTPServer(("127.0.0.1", 0), PagesHandler) as server:
        worker = Thread(target=server.serve_forever, args=(0.02,), daemon=True)
        worker.start()
        try:
            for base in ("/stress/", "/retail-decision-lab/stress/"):
                for asset in ("", "stress.css", "data.js", "app.js", "../mark.svg"):
                    conn = HTTPConnection(*server.server_address, timeout=5)
                    try:
                        conn.request("GET", urljoin(base, asset))
                        response = conn.getresponse()
                        assert response.status == 200
                        assert response.read() == (HOME / (asset or "index.html")).read_bytes()
                    finally:
                        conn.close()
        finally:
            server.shutdown()
            worker.join(timeout=2)
