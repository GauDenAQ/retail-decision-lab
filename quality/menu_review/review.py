"""Read sealed development evidence. No imports from the subject of this review."""
import csv
import hashlib
import json
from pathlib import Path

import numpy as np

from . import TRAIN, DEV, STATES, LEVELS, NAMES, NOTICE, require
from . import book, frontier, envelope, replay, continuum, boundary
from .examples import examples

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SRC = ROOT/"research/menu_stress"
OLD = ROOT/"research/menu_option"
PRIMARY = (
    "PROTOCOL.md","__init__.py","policy.py","experiment.py","audit.py","sources.py",
)
OTHER = (
    "research/menu_option/decision.py","research/menu_option/market.py",
    "research/menu_option/tables.json","research/menu_option/scores.csv",
    "pilots/pricing/design.py","pilots/pricing/policy.py","projects/P02/market.py",
    "src/retail_lab/world.py","quality/menu/oracle.py",
)
AUX = ("EXTENSION.md","adversary.py","witness.py","sources.json","decisions.json")
DATA = ("scores.csv","summary.json","witnesses.json","counterexample.py","README.md","METHODS.md")
EVIDENCE = "6a9dba390ee0ce06c39589e1a803fd5eae2d25f57729410384b4596656e36d40"
EXAMPLES = "ddfb23441886b995cb05410f55de96da0ab45d5b05efa10de858a27c61ddb30c"


def read(path):
    def strict(pairs):
        obj = dict(pairs)
        require(len(obj)==len(pairs),"duplicate JSON key")
        return obj
    def reject(value):
        raise ValueError(value)
    return json.loads(path.read_bytes(),object_pairs_hook=strict,parse_constant=reject)


def sha(path):
    return hashlib.sha256(path.read_bytes().replace(b"\r\n",b"\n")).hexdigest()


def pins():
    src = {f"research/menu_stress/{k}":sha(SRC/k) for k in PRIMARY}
    src.update({k:sha(ROOT/k) for k in OTHER})
    require(read(SRC/"sources.json")==dict(notice=NOTICE,sha256_lf=src),"source manifest")
    src.update({f"research/menu_stress/{k}":sha(SRC/k) for k in AUX+DATA})
    return src


def legacy(records, rows):
    names = ("none","nominal","immediate","option")
    tables = [a for a in read(OLD/"tables.json")["records"] if a["fold"]=="split"]
    for new,old in zip(records,tables,strict=True):
        require(new["seed"]==old["seed"],"legacy split")
        for k in names:
            expected = [[a,b,code+1] for a,b,code in old["menu_by_k"][k]]
            require(new["plans"][k][0]["rows"]==[expected],"legacy rule")
    expected = {(i,s,k) for i in DEV for s in STATES for k in names}
    errors = []
    with (OLD/"scores.csv").open(encoding="utf8",newline="") as handle:
        for r in csv.DictReader(handle):
            if r["fold"]!="split" or r["method"] not in names:
                continue
            i,s,k = int(r["seed"]),r["scene"],r["method"]
            require((i,s,k) in expected,"legacy key")
            expected.remove((i,s,k))
            err = float(abs(rows[i,s,"1.0",k]["score"]-float(r["score"])))
            require(err<1e-6,"legacy score")
            errors.append(err)
    require(not expected,"missing legacy")
    return dict(rows=len(errors),max_error=max(errors))


def alternate(rows):
    def risk(method):
        gaps = np.array([[[rows[i,s,q,method]["gap"] for q in LEVELS] for s in STATES] for i in DEV])
        return np.array([gaps.mean(axis=1).max(axis=1).mean(),gaps.max(axis=2).mean(),
                         gaps.mean(axis=(0,1)).max()])
    return dict(zip(("protocol","scene_specific","shared_q"),map(float,risk("option")-risk("robust"))))


def run(*, edges=None):
    files = pins()
    if edges is not None:
        refs = boundary.reference(HERE/"edge_reference.json",sha,read)
    protocol = files["research/menu_stress/PROTOCOL.md"]
    d = read(SRC/"decisions.json")
    w = read(SRC/"witnesses.json")
    require(set(d)=={"train","records","notice","protocol"} and d["train"]==list(TRAIN)
            and d["notice"]==NOTICE and d["protocol"]==protocol,"split/notice")
    require(set(w)=={"notice","lock","records"} and w["notice"]==NOTICE
            and w["lock"]=={k:sha(SRC/k) for k in AUX},"extension lock")
    hist = book.history()
    details,rows = [],{}
    for i,rec,cert in zip(DEV,d["records"],w["records"],strict=True):
        require(type(rec["seed"]) is int and rec["seed"]==i,"seed")
        data = book.features(i)
        def diagnose(*args):
            edges.append(boundary.inspect(refs[i],*args))
        policies,meta = frontier.inspect(rec,book.Market(data),hist,
                                         diagnose=diagnose if edges is not None else None)
        shocks = book.future(i)
        markets = [book.Market(data,s,shocks) for s in STATES]
        sheets = [m.values() for m in markets]
        rows.update(replay.ledger(i,markets,policies,sheets))
        lp = envelope.inspect(i,markets,policies,cert,rows)
        peaks = continuum.inspect(i,markets,policies,sheets,rows)
        details.append(dict(seed=i,plan=meta,lp=lp,continuum=peaks))
    with (SRC/"scores.csv").open(encoding="utf8",newline="") as handle:
        errors = replay.audit_csv(handle,rows)
    summary = replay.summary(rows,protocol)
    err = replay.compare(summary,read(SRC/"summary.json"))
    old = legacy(d["records"],rows)
    require(len(rows)==3456 and len(details)==12 and files==pins(),"incomplete or changed")
    return dict(notice=NOTICE,sha256_lf=files,rows=len(rows),errors=errors,summary_error=err,
                legacy=old,comparisons={k:summary[k] for k in ("primary","mid","pure","price","probe")},
                order_sensitivity=alternate(rows),details=details)


def check_examples():
    require(sha(HERE/"examples.json")==EXAMPLES,"example file changed")
    return examples(read(SRC/"decisions.json")["records"],read(HERE/"examples.json"))


def check(*, diagnostics=None):
    require(sha(HERE/"evidence.json")==EVIDENCE,"review evidence changed")
    expected = read(HERE/"evidence.json")
    require(expected["sha256_lf"]==pins(),"input changed since review")
    edges = []
    result = run(edges=edges)
    cases = check_examples()
    lp = {r["seed"]:r["lp"] for r in result["details"]}
    require(abs(cases["sign"]["option"]-lp[4620]["strict70"])<1e-6
            and all(abs(cases[s]["difference"]-lp[4629]["delta_"+s])<1e-6 for s in ("low","high")),
            "example scores vs LP")
    boundary.compare(result,expected,edges)
    if diagnostics is not None:
        diagnostics.update(boundary.summary(edges))
    return result
