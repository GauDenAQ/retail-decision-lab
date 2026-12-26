"""Development-only scenarios for P16, reusing identical world and outcome streams."""

import csv
from retail_lab.engine import DISCLAIMER, new_run
from extensions.runner import execute


def main():
    folder = new_run("initiative_study")
    records = []
    for seed in [42, 43, 44, 45, 46]:
        for variant, changes in [
            ("standard", {}),
            ("cut_half", {"cut_pct": 50}),
            ("cut_all", {"cut_pct": 100}),
            ("dev_half", {"dev_pct": 50}),
            ("no_time", {"seconds": 0}),
        ]:
            result = execute(
                "P16", "standard", seed, changes, folder / str(seed) / variant, "study"
            )
            for method, info in result["methods"].items():
                records.append(
                    dict(seed=seed, variant=variant, policy=method, **info, disclaimer=DISCLAIMER)
                )
    with (folder / "study.csv").open("w", encoding="utf8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=records[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(records)
    print(folder.name)


if __name__ == "__main__":
    main()
