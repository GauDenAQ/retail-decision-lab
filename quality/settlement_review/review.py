"""Full local run verification and a deliberately narrower public reconstruction."""
from __future__ import annotations

import re
from hashlib import sha256
from pathlib import Path

from .inputs import (CORE, DISCLAIMER, ROOT, decode, keys, need, raw, rebuild, same,
                     settings, verify_core)
from .ledger import PLANS, compare, seconds

PUBLIC = ROOT / "reports/reviews/integrated"
UNIT = "nghìn đồng / chiến dịch 30 ngày"
REVIEW_SHA = "735390c80597459627079ac8a7dea4fcb36413e708c787d4572589da4621f8b6"
RECIPE_SHA = "fa1ccf9755c7ded8a71c6884171914284bad18a7ba4500a6c1b4f9e4dd4ed9c8"


def result(mode, profile, seed, params, d, totals):
    # Exclude unverifiable durations and solver claims from the returned figures.
    figures = {name: {k: v for k, v in totals[name].items() if k not in ("wall_s", "violations")}
               for name in PLANS}
    figures.update({k: totals[k] for k in ("preferred", "preferred_net", "delta")})
    if "independent" in totals:
        figures["independent"] = {k: v for k, v in totals["independent"].items()
                                  if k not in ("wall_s", "status")}
    return dict(disclaimer=DISCLAIMER, ok=True, mode=mode, unit=UNIT, profile=profile,
                seed=seed, params=params, n=d["n"], budget=d["budget"], figures=figures)


def verify_run(path, *, expect_seed=None):
    folder = Path(path)
    if folder.name != "integrated":
        folder /= "integrated"
    need(folder.is_dir() and not folder.is_symlink() and not folder.parent.is_symlink(),
         "integrated: missing/unsafe")
    verify_core()

    def read(name):
        return decode(raw(folder / name), name)

    meta = read("run_manifest.json")
    keys(meta, ("profile", "seed", "params", "run_id", "state", "exit_code", "wall_s",
                "code_hash", "disclaimer", "data_hash"), "manifest")
    run_id = folder.parent.name
    need(re.fullmatch(r"[0-9]{8}T[0-9]{6}Z_integrated_[0-9a-f]{8}", run_id), "folder.run_id")
    same(meta["run_id"], run_id, "manifest.run_id")
    same(meta["code_hash"], CORE, "manifest.code_hash")
    same(meta["disclaimer"], DISCLAIMER, "manifest.disclaimer")
    same(meta["exit_code"], 0, "manifest.exit_code")
    same(meta["state"], "VERIFIED", "manifest.state")
    seconds(meta["wall_s"], "manifest.wall_s")
    profile, seed, params = meta["profile"], meta["seed"], meta["params"]
    settings(profile, seed, params)
    if expect_seed is not None:
        same(seed, expect_seed, "manifest.seed")
    blob = raw(folder / "input.json")
    same(meta["data_hash"], sha256(blob).hexdigest(), "manifest.data_hash")
    saved = decode(blob, "input.json")
    decisions = read("decisions.json")
    metrics = read("metrics.json")
    same(read("validator.json"), {"repaired": [], "joint": []}, "validator")
    d, truth = rebuild(saved, profile, seed, params)
    totals = compare(d, truth, decisions)
    same(metrics, dict(totals, disclaimer=DISCLAIMER), "metrics")
    return dict(result("run", profile, seed, params, d, totals), run_id=run_id,
                saved_settlement_checked=True, saved_preferred_checked=True,
                independent_checked=True, data_hash=meta["data_hash"])


def public_file(path, expected):
    blob = raw(path).replace(b"\r\n", b"\n")
    same(sha256(blob).hexdigest(), expected, path.name + ".sha256_lf")
    return blob


def verify_public():
    verify_core()
    public_file(ROOT / "tests/independent/test_integrated.py", RECIPE_SHA)
    review = decode(public_file(PUBLIC / "review.json", REVIEW_SHA), "review.json")
    same(review["code_hash"], CORE, "review.code_hash")

    def linked(name):
        filename = "linked_" + name + ".json"
        return decode(public_file(PUBLIC / filename, review["artifacts_sha256"][filename]),
                      filename)

    # Only this fingerprinted fixture has this recipe. Never infer missing run options.
    profile, seed, params = "smoke", 98001, dict(budget_each=7, staff_pct=10)
    d, truth = rebuild(linked("input"), profile, seed, params)
    totals = compare(d, truth, {name: linked(name) for name in PLANS}, public=True)
    return dict(result("public_reconstruction", profile, seed, params, d, totals),
                saved_settlement_checked=False, saved_preferred_checked=False,
                independent_checked=False,
                limitation="Bản lưu chỉ có đầu vào và hai lịch. Quyết toán và preferred được "
                           "tính mới. Không có sổ trước gỡ trùng để kiểm.")
