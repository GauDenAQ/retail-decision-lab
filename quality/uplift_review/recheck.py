"""RDL-99. Compare only the published development cohort and two source versions."""

import csv
from io import StringIO
import json
import sys

from .versions import HERE, TARGET, OLD, NEW, canonical, current_sources, digest, fingerprint, lf
from .oracle import DEV, NOTICE, CASES, METHODS, check
from .review import api, analysis


def check_release():
    before = current_sources()
    check(fingerprint(before) == NEW, "RDL-96 source differs")
    archive = TARGET / "before_rdl96"
    source = json.loads(lf(archive / "source.json"))["source"]
    check(fingerprint(source) == OLD, "RDL-91 source differs")
    subset = json.loads(lf(HERE / "evidence.json"))["source_sha256_lf"]
    check(all(source[k] == v for k, v in subset.items()), "wrong RDL-91 archive")
    check(source["research/uplift/PROTOCOL.md"] == before["research/uplift/PROTOCOL.md"],
          "protocol changed")
    old_doc = archive / "development.json"
    check(digest(old_doc) == "f0d964a5ff96e6a096bbc58cca515c83eb4c390924e043406a633b624bb31e33",
          "different original summary")
    old = json.loads(lf(old_doc))
    paths = {ext: TARGET / ("development" + ext) for ext in (".json", ".jsonl", ".csv")}
    summary = json.loads(lf(paths[".json"]))
    check(old["source_sha256"] == OLD and summary["source_sha256"] == NEW, "wrong releases")
    check(canonical(dict(old, source_sha256=NEW)) == canonical(summary),
          "more changes than version label")
    check(summary["phase"] == "development" and summary["n"] == len(DEV), "cohort")
    outputs = {k: digest(p) for k, p in paths.items()}
    check(summary["outputs"] == {k: outputs[k] for k in (".jsonl", ".csv")}, "file digests")
    logs = [api.run(seed) for seed in DEV]
    check(b"".join(canonical(r) + b"\n" for r in logs) == lf(paths[".jsonl"]),
          "fresh record differs")
    check(analysis.tabular(logs).encode() == lf(paths[".csv"]), "fresh CSV differs")
    fresh = analysis.summarize(logs, "development", DEV)
    fresh.update(source_sha256=NEW, plan_sha256=None, outputs=summary["outputs"])
    check((json.dumps(fresh, ensure_ascii=False, allow_nan=False, indent=2, sort_keys=True)
           + "\n").encode() == lf(paths[".json"]), "fresh summary differs")
    expected = {(s, c, k) for s in DEV for c in CASES for k in METHODS}
    rows = list(csv.DictReader(StringIO(lf(paths[".csv"]).decode())))
    by_seed = {r["seed"]: r for r in logs}
    for row in rows:
        seed, case, method = int(row["seed"]), row["environment"], row["method"]
        expected.remove((seed, case, method))
        entry = by_seed[seed]["environments"][case]["methods"][method]
        check(row["notice"] == NOTICE and float(row["score_k"]) == entry["score_k"]
              and int(row["cost_k"]) == entry["cost_k"], "key metrics")
    check(not expected and current_sources() == before, "rows missing or source changed")
    return dict(disclaimer=NOTICE, phase="development", n=len(DEV), csv_rows=len(rows),
                source_sha256=NEW, previous_sha256=OLD, development_sha256_lf=outputs,
                changed_source_paths=sorted(k for k in set(before) | set(source)
                                            if before.get(k) != source.get(k)),
                source_sha256_lf=before)


def main():
    actual = check_release()
    check(canonical(actual) == canonical(json.loads(lf(HERE / "release_rdl96.json"))),
          "different release evidence")
    print(json.dumps({k: v for k, v in actual.items() if k != "source_sha256_lf"},
                     ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
