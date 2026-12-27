"""Run the read-only independent audit from the repository root."""

import argparse
import json

from .claims import check_prose, check_tables
from .examples import inspect_examples
from .measure import NOTICE, aggregate, match_rows, timing
from .office import extract
from .residual import followup


def check(*, rebuild=False):
    paired = match_rows()
    residual = followup(paired, rebuild=rebuild)
    groups = aggregate(paired)
    times = timing(paired)
    examples = inspect_examples(paired)
    body, rows, slides, notes, grid = extract(groups, times)
    check_tables(rows, grid, groups, times, examples)
    check_prose(body, slides, notes, groups, times, examples)
    return dict(notice=NOTICE, campaign=groups["campaign"], constructed=groups["constructed"],
                residual=residual, rebuilt_six=rebuild,
                timing=times, examples={k: {name: v[name] for name in ("score", "upper", "code")}
                                       for k, v in examples.items()},
                independent_dp={k: examples[k]["proof"] for k in ("open", "combined")},
                office=dict(word_tables=len(rows), slides=len(slides), notes=len(notes), ppt_tables=len(grid),
                            charts=4, workbooks=4))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", required=True)
    parser.add_argument("--rebuild-six", action="store_true", help="Dựng lại đầu vào cho sáu lịch còn mở")
    args = parser.parse_args()
    print(json.dumps(check(rebuild=args.rebuild_six), ensure_ascii=False, default=str, indent=2))
