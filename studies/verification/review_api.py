"""Validate the public API on separate reviewer-only examples and report real failures."""

from __future__ import annotations

import argparse
from copy import deepcopy
from hashlib import sha256
from importlib import import_module
import json
import math
import os
from pathlib import Path
import re
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
if __name__ == "__main__":
    for key in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
        os.environ[key] = "1"
    sys.path.insert(0, str(ROOT))
    import lab  # noqa: F401

NOTICE = "Mô phỏng độc lập • dữ liệu giả lập • chưa được VietinBank xác nhận"
NAMES = ("capital", "portfolio", "queueing", "retention", "inventory", "coordination")
PRIMARY = ("baseline", "reference", "candidate")
SEED = dict(zip(NAMES, range(3604, 3610), strict=True))


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def canonical(obj):
    return json.dumps(
        obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False
    )


def fingerprint(obj):
    return sha256(canonical(obj).encode("utf-8")).hexdigest()


def source_hash(name):
    h = sha256()
    for pattern in (
        f"studies/{name}/**/*.py",
        "studies/verification/*.py",
        "projects/P*/*.py",
        "src/retail_lab/*.py",
        "extensions/*.py",
        "configs/*.json",
        "research/p04_audit/audit.py",
        "requirements.lock",
        "lab.py",
        "extended.py",
    ):
        for path in sorted(ROOT.glob(pattern)):
            h.update(path.relative_to(ROOT).as_posix().encode() + b"\0")
            h.update(path.read_bytes().replace(b"\r\n", b"\n"))
    return h.hexdigest()


def contract(record, seed, scenario):
    require(type(record) is dict, "JSON object expected")
    require(type(record["seed"]) is int and record["seed"] == seed, "seed mismatch")
    require(record["scenario"] == scenario, "scenario mismatch")
    require(type(record["n"]) is int and record["n"] > 0, "sample size")
    require(re.fullmatch("[0-9a-f]{64}", record["input_hash"]), "invalid input hash")
    for key in ("unit", "explanation"):
        require(type(record[key]) is str and record[key].strip(), f"missing {key}")
    require(NOTICE in canonical(record), "missing notice")
    methods, decisions = record["methods"], record["decisions"]
    require(
        type(methods) is dict
        and type(decisions) is dict
        and set(PRIMARY) <= set(methods) == set(decisions),
        "method coverage",
    )
    for name, values in methods.items():
        require(
            type(values["score"]) in (int, float) and math.isfinite(values["score"]),
            f"{name} score",
        )
        require(
            type(values["violations"]) is int and values["violations"] == 0, f"{name} violations"
        )
        require(isinstance(decisions[name], (dict, list)), f"{name} decision type")
    return json.loads(canonical(record))


def tamper_cases():
    return {
        "replace_hash": lambda x: x.update(input_hash="0" * 64),
        "change_seed": lambda x: x.update(seed=x["seed"] + 1),
        "change_scenario": lambda x: x.update(scenario="shift"),
        "change_size": lambda x: x.update(n=x["n"] + 1),
        "wrong_unit": lambda x: x.update(unit="wrong"),
        "delete_explanation": lambda x: x.pop("explanation"),
        "delete_reference": lambda x: x["methods"].pop("reference"),
        "candidate_score": lambda x: x["methods"]["candidate"].update(
            score=x["methods"]["candidate"]["score"] + 1
        ),
        "reference_score": lambda x: x["methods"]["reference"].update(
            score=x["methods"]["reference"]["score"] - 3
        ),
        "baseline_violations": lambda x: x["methods"]["baseline"].update(violations=1),
        "wrong_type": lambda x: x["methods"]["candidate"].update(violations=False),
        "delete_plan": lambda x: x["decisions"].pop("candidate"),
        "wrong_plan": lambda x: x["decisions"].update(candidate=None),
    }


def damage(name, obj):
    trial = obj["decisions"]["candidate"]
    if name == "portfolio":
        trial["weights"][0] += 0.05
        obj["decisions_hash"] = fingerprint(obj["decisions"])
    elif name == "inventory":
        trial[0]["target"] = -1
        obj["methods"]["candidate"]["decision_hash"] = fingerprint(trial)
    elif name == "queueing":
        trial["actions"][0][0] = -1
    elif name == "capital":
        trial[0] = trial[1]
    elif name == "retention":
        trial[0]["day"] = 99
    else:
        trial[0][0] = -1


def corrupt_proof(name, obj):
    if name == "capital":
        obj["certificate"]["plan_bound_k"] -= 10000
    if name == "portfolio":
        obj["decisions"]["candidate"]["proof"]["upper"] -= 1000
        obj["decisions_hash"] = fingerprint(obj["decisions"])
    if name == "queueing":
        obj["decisions"]["candidate"]["rework"] = []
    if name == "retention":
        obj["proof"]["projection"][0][0] += 0.1
    if name == "inventory":
        obj["methods"]["candidate"]["terminal_shortfall_bundles"] += 1
    if name == "coordination":
        obj["certificate"]["prices"][0] = -50.0


def probe(name, api, record):
    """A detection counts only when audit returns a nonempty list of strings."""
    failed = {}
    cases = tamper_cases()
    cases["edit_decision"] = lambda x: damage(name, x)
    cases["edit_certificate_or_ledger"] = lambda x: corrupt_proof(name, x)
    if "disclaimer" in record:
        cases["delete_disclaimer"] = lambda x: x.pop("disclaimer")
    if "checksum" in record:
        raw = {k: v for k, v in record.items() if k != "checksum"}
        if record["checksum"] == fingerprint(raw):
            cases["bad_checksum"] = lambda x: x.update(checksum="9" * 64)
    with patch.object(api, "run", side_effect=RuntimeError("audit called run")):
        for key, edit in cases.items():
            changed = deepcopy(record)
            edit(changed)
            if "bad_checksum" in cases and key != "bad_checksum":
                del changed["checksum"]
                changed["checksum"] = fingerprint(changed)
            try:
                report = api.audit(changed)
                if (
                    not isinstance(report, list)
                    or not report
                    or not all(type(s) is str and s for s in report)
                ):
                    failed[key] = "undetected or invalid error list"
            except Exception as exc:
                failed[key] = type(exc).__name__
    return {"cases": list(cases), "failed": failed}


def verify(name):
    from studies.verification import cross_scores, legacy

    api = import_module(f"studies.{name}.api")
    seed, second = SEED[name], SEED[name] + 11
    code = source_hash(name)
    rows = {}
    for scenario in ("base", "shift"):
        record = contract(api.run(seed, scenario), seed, scenario)
        before = fingerprint(record)
        with patch.object(api, "run", side_effect=RuntimeError("audit called run")):
            errors = api.audit(record)
            require(errors == [], f"{name} {scenario} rejects sorted JSON: {errors}")
        require(before == fingerprint(record), f"{name} audit changed record")
        rows[scenario] = record
    same = rows["base"]["decisions"] == rows["shift"]["decisions"]
    if name in {"capital", "inventory", "retention", "portfolio"}:
        require(same, f"{name} changed a precommitted choice under scoring shift")
    rerun = contract(api.run(seed, "base"), seed, "base")
    for key in ("decisions", "methods", "input_hash"):
        require(rerun[key] == rows["base"][key], f"{name} nondeterministic {key}")
    mutation = probe(name, api, rows["base"])
    result = dict(
        source_hash=source_hash(name),
        seed=seed,
        unit=rerun["unit"],
        n=rerun["n"],
        mutations=mutation,
        same_decisions=same,
        same_input_hash=rows["base"]["input_hash"] == rows["shift"]["input_hash"],
        scenarios={
            s: {
                "record_hash": fingerprint(row),
                "scores": {m: row["methods"][m]["score"] for m in PRIMARY},
            }
            for s, row in rows.items()
        },
    )
    result["independent"] = getattr(cross_scores, name)(rows)
    result["legacy_decisions_compared"] = legacy.verify(name, rows)
    extra = {s: contract(api.run(second, s), second, s) for s in ("base", "shift")}
    for item in extra.values():
        require(api.audit(item) == [], f"{name} extra review")
    if name in {"capital", "inventory", "retention", "portfolio"}:
        require(extra["base"]["decisions"] == extra["shift"]["decisions"], "changed plan")
    result["replication"] = dict(
        seed=second,
        record_hashes={s: fingerprint(v) for s, v in extra.items()},
        independent=getattr(cross_scores, name)(extra),
        legacy_decisions_compared=legacy.verify(name, extra),
    )
    require(result["source_hash"] == source_hash(name) == code, "sources changed during review")
    return result


def verify_latest():
    """A lightweight consistency check. This does not rerun the studies."""
    payload = json.loads((HERE / "api_checks.json").read_bytes())
    digest = payload.pop("content_hash")
    require(digest == fingerprint(payload), "changed report")
    require(payload["disclaimer"] == NOTICE and payload["matched"] is True, "report state")
    require(set(payload["studies"]) == set(NAMES), "missing study")
    for name, item in payload["studies"].items():
        require(item["source_hash"] == source_hash(name), f"stale code: {name}")
        require(item["seed"] == SEED[name] and not item["mutations"]["failed"], name)
    return digest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("studies", nargs="*", help="study names, default all six")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--write", action="store_true", help="save review under studies/verification")
    mode.add_argument("--check-latest", action="store_true", help="compare current fingerprints")
    args = parser.parse_args()
    if args.check_latest:
        print(json.dumps(dict(disclaimer=NOTICE, verified_content=verify_latest())))
        return 0
    selected = args.studies or list(NAMES)
    if not set(selected) <= set(NAMES):
        parser.error(f"expected a subset of {NAMES}")
    if args.write and selected != list(NAMES):
        parser.error("--write requires all six studies")
    checks = {}
    for name in selected:
        try:
            checks[name] = verify(name)
        except Exception as exc:
            checks[name] = {"error": f"{type(exc).__name__}: {exc}"}
    for name, entry in checks.items():
        if "source_hash" in entry and source_hash(name) != entry["source_hash"]:
            entry["error"] = "source changed before review finished"
    passed = all(
        "error" not in item and not item["mutations"]["failed"] for item in checks.values()
    )
    payload = dict(disclaimer=NOTICE, matched=passed, studies=checks)
    payload["content_hash"] = fingerprint(payload)
    text = json.dumps(payload, ensure_ascii=False, allow_nan=False, indent=2)
    if args.write and passed:
        (HERE / "api_checks.json").write_text(text + "\n", encoding="utf8")
    print(text)
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
