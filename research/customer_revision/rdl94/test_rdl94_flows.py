"""Adversarial tests at the real audit entry point, including the RDL-87 examples."""
from copy import deepcopy
import math

import pytest

from .. import merchant as original
from . import merchant
from .__main__ import check_lock

FIELDS = (("gross", "credits"), ("sales", "sales"),
          ("internal", "internal"), ("returned", "returns"))


@pytest.fixture(scope="module")
def valid():
    check_lock()
    return merchant.run(5801)


@pytest.mark.parametrize("field,column", FIELDS)
def test_rdl94_zero_and_positive(valid, field, column):
    bad = deepcopy(valid)
    branch = bad["worlds"]["stable"]
    assert sum(branch["daily"]["none"][column]) == branch["methods"]["none"][field] == 0
    branch["methods"]["none"][field] = 5e-7
    assert original.audit(bad) == []  # Historical counterexample, retained unchanged.
    assert merchant.audit(bad) == [f"stable.none.{field}"]

    bad = deepcopy(valid)
    branch = bad["worlds"]["cycling"]
    totals = branch["methods"]["candidate"]
    assert totals[field] == sum(branch["daily"]["candidate"][column]) > 0
    totals[field] = math.nextafter(totals[field], math.inf)
    assert merchant.audit(bad) == [f"cycling.candidate.{field}"]


@pytest.mark.parametrize("field,column", FIELDS)
def test_rdl94_matching_forgery_and_independent_guards(valid, field, column):
    bad = deepcopy(valid)
    branch = bad["worlds"]["switch"]
    daily = branch["daily"]["perfect"]
    totals = branch["methods"]["perfect"]
    expected = totals.copy()
    daily[column][-1] += 50
    with pytest.raises(ValueError, match="differs from daily"):
        merchant._reconcile(totals, daily, expected, "probe")
    totals[field] += 50
    assert sum(daily[column]) == totals[field]
    with pytest.raises(ValueError, match="reconstructed"):
        merchant._check_totals(bad)
    assert merchant.audit(bad)


def test_rdl94_exact_domain_and_tolerance(valid):
    for value in [True, False, None, "0", -50, 1, 49.999999999, -5e-7,
                  math.nan, math.inf, -math.inf, math.nextafter(0., 1.)]:
        with pytest.raises(ValueError):
            merchant._amount(value, "invalid")
    for value in [0, 0., 50, 50., 200]:
        assert merchant._amount(value, "valid") == value
    copy = deepcopy(valid)
    stats = copy["worlds"]["stable"]["methods"]["none"]
    stats["gross"] = 0
    stats["funding_gain"] += 5e-7
    assert merchant.audit(copy) == []
    stats["funding_gain"] += 1e-6
    assert merchant.audit(copy)


def test_rdl94_unchanged_sum_and_malformed_inputs(valid):
    copy = deepcopy(valid)
    daily = copy["worlds"]["cycling"]["daily"]["candidate"]["credits"]
    daily.reverse()
    assert daily != valid["worlds"]["cycling"]["daily"]["candidate"]["credits"]
    assert merchant.audit(copy)
    for bad in [None, {}, [], False]:
        assert merchant.audit(bad)
    copy = deepcopy(valid)
    stats = copy["worlds"]["stable"]["methods"]["none"]
    del stats["sales"]
    assert merchant.audit(copy)
    for value in [False, math.inf, math.nan, "0", None, 10**350]:
        stats["sales"] = value
        assert merchant.audit(copy)
    assert merchant.audit(valid) == []
