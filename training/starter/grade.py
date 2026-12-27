"""Independent exhaustive oracle. Run only your own trusted local submission."""

from copy import deepcopy
from itertools import product
from pathlib import Path
from random import Random
from runpy import run_path

# Embedded Python deliberately omits the working directory from sys.path.
# Bind this assignment's own student file even if another exercise is open.
assign = run_path(str(Path(__file__).resolve().with_name("student.py")))["assign"]


def score(choice, v):
    return sum(row[j] for row, j in zip(v, choice) if j != -1)


def valid(choice, v, c):
    return (
        type(choice) == list
        and len(choice) == len(v)
        and all(type(j) == int and j in (-1, 0, 1) for j in choice)
        and all(choice.count(k) <= c[k] for k in range(2))
    )


def cases():
    yield [[100, 95], [90, 10], [65, 40]], (1, 2)
    yield [], (0, 0)
    yield [[-3, -1], [-3, -3]], (1, 2)
    yield [[11, 11], [11, 11]], (1, 0)
    yield [[20, 18], [5, 25]], (0, 0)
    r = Random(901)
    for _ in range(25):
        n = r.randint(1, 7)
        yield (
            [[r.randint(-20, 90), r.randint(-20, 90)] for _ in range(n)],
            (r.randint(0, n), r.randint(0, n)),
        )


def main():
    wrong = 0
    for i, (v, c) in enumerate(cases(), 1):
        expected = max(
            score(x, v)
            for x in product((-1, 0, 1), repeat=len(v))
            if all(x.count(k) <= c[k] for k in range(2))
        )
        given = deepcopy(v)
        x = assign(given, c)
        if given != v or not valid(x, v, c) or score(x, v) != expected:
            wrong += 1
            if wrong <= 3:
                print(
                    f"Case {i} failed. Values {v}, capacities {c}, submitted {x}, optimum {expected}"
                )
    print(f"{i - wrong}/{i} passed")
    return int(wrong > 0)


if __name__ == "__main__":
    raise SystemExit(main())
