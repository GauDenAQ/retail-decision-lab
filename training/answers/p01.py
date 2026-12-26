"""An exact teaching solution. State is (processed count, calls used, SMS used)."""

from functools import lru_cache


def assign(values: list[list[int]], capacities: tuple[int, int]) -> list[int]:
    @lru_cache(None)
    def best(i, calls, texts):
        if i == len(values):
            return 0, ()
        options = []
        for j, dc, dt in ((-1, 0, 0), (0, 1, 0), (1, 0, 1)):
            if calls + dc > capacities[0] or texts + dt > capacities[1]:
                continue
            value, suffix = best(i + 1, calls + dc, texts + dt)
            options.append((value + (0 if j < 0 else values[i][j]), (j,) + suffix))
        return max(options, key=lambda item: item[0])

    return list(best(0, 0, 0)[1])
