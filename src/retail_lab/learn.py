"""Expose the fitted treatment model, temporal split and calibration diagnostics."""

from .engine import DISCLAIMER, ROOT, execute, new_run, read, write


def run(profile, seed, params):
    folder = new_run("learn")
    result = execute("P10", profile, seed, folder, params, mode="learn")
    fit = read(folder / "P10/input.json")["fitted"]
    card = result["methods"]["solve"]
    report = dict(
        notice=DISCLAIMER,
        fit=fit,
        metrics={
            k: card[k]
            for k in (
                "logit",
                "constant",
                "holdout_by_arm",
                "uplift_rmse",
                "treated",
                "kpi",
                "harmful",
            )
        },
        timing_s=result["meta"]["timing_s"],
        seed=seed,
        profile=profile,
    )
    write(folder / "P10/calibration.json", report)
    for j, group in enumerate(fit["diagnostics"]):
        if (
            not group["last_training_label"]
            < group["first_valid_event"]
            <= group["last_valid_label"]
            <= 0
        ):
            raise ValueError("Time leakage")
        print(j, group)
    for key in ("logit", "constant"):
        print(key, card[key]["n"], "Brier", card[key]["brier"], "ECE", card[key]["ece"])
    print((folder / "P10/calibration.json").relative_to(ROOT))
    return 0
