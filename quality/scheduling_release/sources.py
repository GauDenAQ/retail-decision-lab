"""Pinned input checks. This path uses only Python and the two lightweight reviewer modules."""
from collections import Counter
from hashlib import sha256
import json

from quality.components_review import panel
from quality.components_review.certificate import stamp

from . import EXPECTED, HERE, MAIN, NOTICE, ROOT, UNIT, must

PIN = "4f44552ee7f31b8838b43f3b32a52858731787c63e578da69d934c545c6402f9"
MANIFEST = HERE/"inputs.json"
REPORTS = {
    "first":"research/scheduling/development.json",
    "first_review":"quality/scheduling_review/independent.json",
    "second":"research/portfolio_solver/development_isolated.json",
    "second_review":"quality/portfolio_review/benchmark.json",
    "main":"research/portfolio_components/development.json",
    "review":"quality/components_review/evidence.json",
    "market":"quality/components_review/market.json",
    "starting":"quality/components_review/residual/incumbents.json",
    "final":"quality/components_review/residual/certificates.json",
}


def pinned(path, expected):
    """Use a single read for both digest verification and JSON decoding."""
    raw = path.read_bytes().replace(b"\r\n", b"\n")
    must(sha256(raw).hexdigest() == expected, "Changed "+path.name)
    return json.loads(raw)


def checked_inputs():
    required = pinned(MANIFEST, PIN)
    must(set(REPORTS.values())<=required.keys(),"Missing evidence locator")
    books = {}
    for path, expected in required.items():
        raw = (ROOT/path).read_bytes().replace(b"\r\n",b"\n")
        must(sha256(raw).hexdigest()==expected, "Changed input "+path)
        if path in REPORTS.values():
            # Use the very bytes that were fingerprinted.
            books[path] = json.loads(raw)
    data = {label:books[path] for label,path in REPORTS.items()}
    for k,r in data.items():
        must(r["disclaimer"]==NOTICE and (k=="starting" or r["unit"]==UNIT), "Scope "+k)
    must(required[REPORTS["main"]]==EXPECTED and MAIN==ROOT/REPORTS["main"], "v3 source")
    src = data["review"]["sources"]
    must(src==panel.fingerprint(data["main"]) and stamp(src)==data["market"]["sources"],
         "Divergent evidence")
    must(stamp(panel.check_panel(data["main"]))==data["review"]["summary_digest"], "v3 totals")
    for k,label in (("first","development_sha256"), ("second","source_sha256")):
        must(required[REPORTS[k]]==data[k+"_review"][label],"Different earlier author file")
    return data


def identity(row):
    return row["profile"], row["seed"], row["case"]


def historical(data):
    """A repeated profile or case label is not an input identity. The full digest is."""
    by_hash = {}
    repeats = []
    for tag,n,start in (("first",30,7101), ("second",51,7201), ("main",63,7501)):
        rows = data[tag]["rows"]
        expected = [(p,s,c) for p in ("smoke","small","standard") for s in range(start,start+5)
                    for c in ("initial","combined")]
        must(len(rows)==n and [identity(x) for x in rows[:30]]==expected,"Development grid")
        prior = data[tag+"_review"]["rows"] if tag!="main" else None
        if prior is not None:
            must(len(prior)==n,"Review count")
        seen = set()
        for i,r in enumerate(rows):
            key = r["input_sha256" if prior is not None else "problem_sha256"]
            cohort = "campaign" if i<30 else "constructed"
            must(key not in seen,"Duplicate in study")
            seen.add(key)
            if prior is not None:
                old = prior[i]
                must(identity(old)==identity(r) and key==old["input_sha256"],"Unpaired review")
                if tag=="first":
                    must(all(old[k]==r[k]["hash"] for k in ("v0","v1"))
                         and old["difference"]==r["v1"]["score"]-r["v0"]["score"], "v1 review")
                else:
                    must(all(old["score"][k]==r[k]["score"] for k in ("v0","v1","guard","compare"))
                         and old["proof"]["guard"]["record_sha256"]==r["guard"]["record_sha256"],
                         "v2 review")
            if key in by_hash:
                family,other = by_hash[key]
                must(family==cohort=="constructed" and tag=="main"
                     and other["case"]==r["case"] and other["known_optimum"]==r["known_optimum"],
                     "Unexpected overlap")
                for a,b in (("v0","v0"),("guard","v2")):
                    must(other[a]["digest"]==r[b]["plan_sha256"] and other[a]["score"]==r[b]["score"],
                         "Inconsistent shared case")
                repeats.append(dict(case=r["case"],problem_sha256=key))
            else:
                by_hash[key] = (cohort,r)
    freq = Counter(v[0] for v in by_hash.values())
    raw = {k:len(data[k]["rows"]) for k in ("first","second","main")}
    must(sum(raw.values())==len(by_hash)+len(repeats),"Repeated input accounting")
    return dict(author_rows=raw, raw=sum(raw.values()), unique=len(by_hash), by_panel=dict(freq),
                repeated=repeats, reviewer_rows_added=0)

