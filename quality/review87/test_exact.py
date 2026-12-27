"""Independent small four-worker markets, checked by complete enumeration."""

from fractions import Fraction
from itertools import product
import random

import pytest

from .exact import exact_check


def toy(seed):
    rng = random.Random(seed)
    staff = [dict(region=i, skills=[0, 1] if i == 1 else [0, 1, 2], minutes=60) for i in range(4)]
    market = dict(
        staff=staff,
        capacities=[rng.randrange(2, 6) for _ in range(3)],
        budget=rng.randrange(4, 35),
        recent=[0] * 5,
        consent=[True] * 5,
        offers=[],
    )
    for customer in range(5):
        region = rng.randrange(4) if seed % 2 else 0
        for channel in range(3):
            gain = rng.randrange(15) + rng.choice([0.3, 0.7, 0.99])
            expense = rng.randrange(5) + 0.05
            k = rng.randrange(2 if channel else 3)
            market["offers"].append([customer, k, channel, region, gain, expense, 0, 10])
    return dict(
        scenario="shift",
        market=market,
        certificate={
            "prices": [rng.random() for _ in range(4)],
            "slots": [[0, 1, 0.7], [3, 2, 2.3]],
        },
        decisions={"candidate": []},
    )


def brute(market):
    # Choose at most one offer per customer, with direct worker/fee accounting.
    best, winner = 0, []
    for picks in product(range(4), repeat=5):
        money = Fraction(market["budget"]) + Fraction(1.001e-8)
        left = list(market["capacities"])
        clock = [60] * 4
        total, rows = Fraction(), []
        for i, k in enumerate(picks):
            if k == 3:
                continue
            pos = 3 * i + k
            _, skill, ch, region, gross, exp, _, _ = market["offers"][pos]
            if ch == 0:
                if skill not in market["staff"][region]["skills"]:
                    break
                clock[region] -= (12, 16, 20)[skill]
            left[ch] -= 1
            fee = (3.0, 0.7, 0.18)[ch]
            money -= Fraction(fee + exp / (1 if skill == 2 else 0.6))
            total += Fraction(gross - fee)
            rows.append((pos, region if not ch else None))
        else:
            if min(clock + left) >= 0 and money >= 0 and total > best:
                best, winner = total, rows
    return best, winner


@pytest.mark.parametrize("seed", range(20))
def test_exact_market(seed):
    record = toy(seed)
    value, choice = brute(record["market"])
    first = exact_check(record)
    assert Fraction(first["exact_difference"]) == value
    assert first["matches"] == (value == 0)
    record["decisions"]["candidate"] = choice
    assert exact_check(record)["matches"]


def test_reject_repeated_customer_and_negative_price():
    record = toy(1)
    record["decisions"]["candidate"] = [(1, None), (2, None)]
    with pytest.raises(ValueError, match="Repeated"):
        exact_check(record)
    record["certificate"]["prices"][0] = -1
    with pytest.raises(ValueError, match="price"):
        exact_check(record)
