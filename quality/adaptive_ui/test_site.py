"""Static assets, numeric checks and a disconnected run against the publication."""

from html.parser import HTMLParser
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

import numpy as np
import pytest
from scipy.stats import t

from .fixture import NOTICE, build
from .preview import BASE, DOCS, TAG, page

SITE = DOCS / "adaptive"
HERE = Path(__file__).resolve().parent


class Markup(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tags = []
        self.ids = set()

    def handle_starttag(self, tag, attrs):
        props = dict(attrs)
        self.tags.append((tag, props))
        if "id" in props:
            assert props["id"] not in self.ids
            self.ids.add(props["id"])


def node(*args, input_data=None):
    exe = shutil.which("node")
    if not exe:
        pytest.fail("Node.js required to check the local web code")
    result = subprocess.run(
        [exe, *args],
        cwd=HERE,
        input=input_data,
        capture_output=True,
        encoding="utf8",
        env={**os.environ, "RDL_PYTHON": sys.executable},
        timeout=40,
    )
    assert result.returncode == 0, result.stderr + result.stdout
    return result.stdout


def test_shell_is_local_and_csp_has_no_inline_exceptions():
    parser = Markup()
    text = (SITE / "index.html").read_text(encoding="utf8")
    parser.feed(text)
    assert NOTICE in text
    assert [a["src"] for tag, a in parser.tags if tag == "script" and "defer" in a] == [
        "model.js",
        "app.js",
    ]
    csp = next(
        a["content"]
        for tag, a in parser.tags
        if tag == "meta" and a.get("http-equiv") == "Content-Security-Policy"
    )
    assert "unsafe-" not in csp
    for kind in ("default-src", "script-src", "style-src", "connect-src", "img-src"):
        assert f"{kind} 'self'" in csp
    assert "object-src 'none'" in csp and "form-action 'none'" in csp
    labels = {a["for"] for tag, a in parser.tags if tag == "label" and "for" in a}
    assert labels <= parser.ids
    assert any(a.get("href") == "../studio/index.html" for tag, a in parser.tags)
    for tag, a in parser.tags:
        assert not any(k == "style" or k.startswith("on") for k in a)
        if tag in ("img", "script", "link"):
            asset = (SITE / (a.get("src") or a["href"])).resolve()
            assert asset.is_relative_to(DOCS) and asset.is_file()
        if tag in ("input", "select"):
            assert a["id"] in labels or a.get("aria-label")
        if tag == "a" and a.get("href", "").startswith("#"):
            assert a["href"][1:] in parser.ids
        for attr in ("aria-describedby", "aria-labelledby"):
            assert set(a.get(attr, "").split()) <= parser.ids
    app = (SITE / "app.js").read_text(encoding="utf8")
    model = (SITE / "model.js").read_text(encoding="utf8")
    css = (SITE / "adaptive.css").read_text(encoding="utf8")
    assert re.findall(r'fetch\("([^"]+)"', app) == [
        "./observations.csv",
        "./summary.json",
    ]
    assert "workbench.revision run" in model
    assert "workbench.pilots run" not in model
    assert not re.search(
        r"innerHTML|document\.write|XMLHttpRequest|WebSocket|\beval\(|\bimport\(",
        app + model,
    )
    assert "@import" not in css and "url(" not in css
    assert "prefers-reduced-motion" in css and "max-width: 610px" in css
    assert TAG not in text
    assert "70000000" not in app + model + text
    assert "pilot-plan" not in app + model + text


def test_preview_only_serves_generated_inputs_and_a_marked_shell():
    fixture = build()
    assert fixture["summary"]["fixture"] is True
    assert TAG in page(BASE, fixture)[1].decode()
    assert page(BASE + "observations.csv", fixture)[1] == fixture["csv"].encode()
    assert json.loads(page(BASE + "summary.json", fixture)[1]) == fixture["summary"]
    assert page("/adaptive/../../unrelated", fixture) is None
    assert page("/studio/index.html", fixture) is None


def test_node_contract_stats_and_script_interactions():
    node("--test", "test_model.cjs")


def test_t_tail_against_scipy_at_900_points():
    values = np.r_[np.linspace(0, 10, 500), np.geomspace(0.01, 2.0e4, 400)]
    source = 'const m=require("../../docs/adaptive/model.js");const ts=' + json.dumps(
        values.tolist()
    )
    source += ";console.log(JSON.stringify(ts.map(value=>m.tail99(value,10))));"
    got = np.array(json.loads(node("-", input_data=source)))
    target = t.sf(values, 99) * 2
    assert np.isfinite(got).all()
    assert np.all(np.abs(got - target) <= np.maximum(1e-10 * target, 1e-306))
