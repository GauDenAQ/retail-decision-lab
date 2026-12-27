"""Identify any raw cohorts that differ from the frozen Windows simulation."""
from .inputs import read, NOTICE
from .panel import build
from .cohorts import check


def main():
    rows = read()[0]
    mismatches = []
    rejected = []
    print(NOTICE, flush=True)
    for i, record in enumerate(rows):
        for j, part in enumerate(("train", "validation", "target")):
            panel, _ = build(record["seed"], j)
            if panel.digest != record["inputs"][part]:
                mismatches.append((i, part))
                if len(mismatches) <= 8:
                    print(i, part, panel.n, panel.digest, flush=True)
            try:
                check(panel,record,j,verbose=True)
            except ValueError as error:
                rejected.append((i,part,str(error)))
                print("Rejected",rejected[-1],flush=True)
    print(len(rows)*3,"panels checked. Native differences",len(mismatches),"rejected",len(rejected))
    if rejected:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
