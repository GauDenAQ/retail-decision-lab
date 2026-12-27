"""Identify any raw cohorts that differ from the frozen Windows simulation."""
from .inputs import read, NOTICE
from .panel import build


def main():
    rows = read()[0]
    mismatches = []
    for i, record in enumerate(rows):
        for j, part in enumerate(("train", "validation", "target")):
            panel, _ = build(record["seed"], j)
            if panel.digest != record["inputs"][part]:
                mismatches.append((i, part))
                if len(mismatches) <= 8:
                    print(i, part, panel.n, panel.digest)
    print(NOTICE, len(rows)*3, "panels checked. Input mismatches", len(mismatches))
    if mismatches:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
