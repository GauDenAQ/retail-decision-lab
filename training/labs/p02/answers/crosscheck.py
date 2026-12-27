"""Recheck 101 teaching cases without reading or writing any answer files."""
from __future__ import annotations

from collections import Counter
import json
import sys

from ..domain import DISCLAIMER, make_case, submission
from ..grading import grade, grid
from .solution import book, policies


def require(condition, seed, item):
    if not condition:
        raise ArithmeticError(f"Kiểm tra thất bại ở đề {seed}, mục {item}.")


def verify():
    counts = Counter()
    for seed in range(101):
        c = make_case(seed)
        t = grid(c)
        ref = dict(policies(c))
        require(t.keys() == ref.keys(), seed, "menu set")
        counts["cases"] += 1
        counts["menus"] += len(t)
        old_book = {w: book(c, (), w)[0] for w in ("base", "stress")}
        scores = {}
        for code, tariffs in ref.items():
            good = True
            net = {}
            for world in ("base", "stress"):
                revenue, fund, selected = book(c, tariffs, world)
                old = old_book[world]
                seen = t[code][world]
                require(revenue == seen["with_menu_d"] == old + seen["value_d"], seed, code)
                require(selected == seen["choices"] and fund == seen["budget_use_d"], seed, code)
                net[world] = revenue - old
                good = good and fund <= c["budget_d"]
                counts["world_ledgers"] += 1
            require(good == t[code]["safe"], seed, code)
            if good:
                scores[code] = (net["base"], min(net.values()))
                counts["feasible_menus"] += 1
        primary = max(scores, key=lambda x: scores[x][0])
        floor = max(scores, key=lambda x: scores[x][1])
        if scores[primary][1] < scores[floor][1]:
            counts["strict_floor_gain"] += 1
        result = grade(c, submission(c, primary, floor))
        require(result["score"] == 100 and result["passed"], seed, "grade")
    return dict(disclaimer=DISCLAIMER, scope="Đề tự học từ 0 đến 100, không phải tập xác nhận.", **counts)


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    print(json.dumps(verify(), ensure_ascii=False))
