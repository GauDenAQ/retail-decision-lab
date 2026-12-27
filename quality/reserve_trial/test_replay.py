"""RDL-107 verifies only the published synthetic dry exercise."""

from copy import deepcopy
from fractions import Fraction

import pytest

from . import bounds, review
from .book import C, EL, R, REVIEWS, book, capital_pair, digest


@pytest.fixture(scope="module")
def exercise():
    if not (review.DRY / "records" / "0001.json.gz").is_file():
        pytest.skip("No public development record available")
    manifest = review.dry_manifest()
    row = review.load_row(1)
    assert row["body"]["seed"] == 4201
    return row, digest(manifest)


def recompute(obj):
    obj["plans_hash"] = digest(obj["plans"])
    obj["selected_hash"] = digest(obj["selected"])
    return dict(body=obj, sha256=digest(obj))


def test_exact_fraction_encloses_prices(exercise):
    b = book(4201)
    item = exercise[0]["body"]["plans"][29]
    prices = item["prices"]
    rounded = [Fraction(bounds.down(p), bounds.GRID) for p in prices]
    a, h = capital_pair(b, item["key"])
    # Explicit rational construction of the individual 15-row columns.
    rents = {}
    for j, i in enumerate(b.ident):
        region = b.zone[j]
        load = [h[j] if r == region else a[j] for r in range(4)]
        load += [h[j] if r == region else 0 for r in range(4)]
        load += [b.capital[j]] + [b.capital[j] if r == region else 0 for r in range(4)]
        load += [b.loss[j], int(b.delta[j] == 0)]
        cost = sum(Fraction(float(v))*rate for v, rate in zip(load, rounded))
        margin = Fraction(float(b.net[j])) + Fraction(float(b.capital[j]))/50 - cost
        rents[i] = max(margin, rents.get(i, Fraction()))
    limits = [C]*4 + [R]*4 + [C] + [R]*4 + [EL, REVIEWS]
    total = sum((Fraction(int(z))+Fraction(1, 10**7))*p for z, p in zip(limits, rounded))
    exact = total + sum(rents.values()) - Fraction(int(C), 50)
    result = Fraction(bounds.upper_ticks(b, item["key"], prices), bounds.TICK)
    assert exact <= result < exact + Fraction(1, 10**6)


@pytest.mark.parametrize("field", ["control", "last_candidate"])
def test_rehashed_substitution_requires_identity_evidence(exercise, field):
    original, previous = exercise
    b = deepcopy(original["body"])
    if field == "last_candidate":
        assert b["calibration"]["05"]["conditional"]["passed"] < 20
        b["plans"][-1].update(picks=[], plan_value_k=-3300.)
    else:
        b["selected"]["baseline"] = []
        b["methods"]["baseline"] = deepcopy(b["methods"]["keep"])
    packet = recompute(b)
    expected = "d=0.10" if field == "last_candidate" else "baseline"
    # The financial identities and the upper bound still hold.
    assert review.inspect(packet, 1, previous, identity=False)["mismatches"] == [expected]
    with pytest.raises(ValueError, match="binding"):
        review.inspect(packet, 1, previous)


@pytest.mark.parametrize("field", ["bad_count", "bad_upper", "bad_score", "bad_shift",
                                    "bad_event", "bad_el", "bad_region", "bad_method"])
def test_forgery_after_rehash(exercise, field):
    original, previous = exercise
    b = deepcopy(original["body"])
    target = b["methods"]["conditional"]
    if field == "bad_count":
        b["calibration"]["05"]["scalar"]["counts"][0] += 1
    elif field == "bad_upper":
        b["plans"][23]["upper_k"] += .001
    elif field == "bad_score":
        target["worlds"]["base"]["score"] -= .001
        target["worlds"]["base"]["net_k"] -= .001
    elif field == "bad_shift":
        target["wide"]["shift"] = target["wide"]["reversal"]
    elif field == "bad_event":
        target["event"] = bool(target["event"])
    elif field == "bad_el":
        target["diagnostic"]["el_over"] += 1
    elif field == "bad_region":
        target["worlds"]["shift"]["regions_k"].reverse()
    else:
        b["selected"]["keep"] = b["selected"]["saturation"]
    with pytest.raises(ValueError):
        review.inspect(recompute(b), 1, previous)


def test_duplicate_key_and_bad_position(exercise):
    with pytest.raises(ValueError):
        review.parse(b'{"x":0,"x":0}\n')
    with pytest.raises(ValueError):
        review.inspect(exercise[0], 2, exercise[1])
