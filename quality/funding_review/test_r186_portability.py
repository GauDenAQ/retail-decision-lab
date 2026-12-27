"""Require exact identity or the one observed, reversible one-element variant."""
from copy import deepcopy

import numpy as np
import pytest
from threadpoolctl import threadpool_limits

from .equivalence import (ID, LINUX, LINUX_A, LINUX_P, ORIGIN, POS, SEED, WINDOWS_A,
                          WINDOWS_P, actions, application, authenticate, files, path_digest,
                          reject_foreign)
from .inputs import Profile, SEEDS, make_world
from .replay import forecasts, validate


def inputs(activity):
    world, truth = make_world(8000, SEED)
    world["activity"][ID] = activity
    return world, Profile(world), truth


@pytest.mark.parametrize("activity,key,expected", [(WINDOWS_A,ORIGIN,WINDOWS_P),(LINUX_A,LINUX,LINUX_P)])
def test_two_exact_profiles_have_identical_certified_actions(activity, key, expected):
    w, p, truth = inputs(activity)
    actual, delta = authenticate(SEED, ORIGIN, w, p, "Linux")
    assert actual == key == p.signature() and p.p[POS] == expected
    assert (delta is None) == (key == ORIGIN)
    assert np.nextafter(WINDOWS_P, 0.) == LINUX_P and np.nextafter(WINDOWS_A, 0.) == LINUX_A
    with threadpool_limits(limits=1):
        table, menu, _, _, bridge = files()
        i = SEED-min(SEEDS)
        local = Profile(make_world(8000, SEED)[0]).signature()
        assert local in (ORIGIN, LINUX)
        _, _, choices = validate(SEED, dict(table[i], input_sha256=local),
                                  dict(menu[i], input_sha256=local), bridge["rows"][i])
        assert path_digest(p, choices, truth) == actions()[str(SEED)]
        assert forecasts(p, choices, table[i], menu[i]) > 0
        altered = deepcopy(choices)
        altered["datedFull"] = []
        assert path_digest(p, altered, inputs(activity)[2]) != actions()[str(SEED)]


@pytest.mark.parametrize("field", ["seed","system","archive","activity","p0","other","group","amount"])
def test_prohibit_any_other_drift(field):
    w, p, _ = inputs(LINUX_A)
    if field == "activity":
        w["activity"][ID] = np.nextafter(LINUX_A, 0.)
    if field == "p0":
        p.p[POS] = np.nextafter(LINUX_P, 0.)
    if field == "other":
        p.e[0] = np.nextafter(p.e[0], 0.)
    if field == "group":
        p.g[POS] += 1
    if field == "amount":
        p.A[POS] += 1
    with pytest.raises(ValueError):
        authenticate(SEED+int(field == "seed"), "0"*64 if field == "archive" else ORIGIN,
                     w, p, "Windows" if field == "system" else "Linux")


def test_unexpected_rejection_or_acceptance_fails():
    reject_foreign(lambda: _raise("Different profile"))
    with pytest.raises(ValueError, match="unexplained"):
        reject_foreign(lambda: _raise("different plan"))
    with pytest.raises(ValueError, match="accepted"):
        reject_foreign(lambda: True)


def _raise(message):
    raise ValueError(message)


def test_second_reconstruction_rejects_forged_score():
    i = SEED-min(SEEDS)
    table, menu, _, _, bridge = files()
    key = Profile(make_world(8000, SEED)[0]).signature()
    row = bridge["rows"][i]
    with threadpool_limits(limits=1):
        fresh = application(table[i], menu[i], row, key)
        assert fresh["methods"]["dated"]["score_k"] == row["methods"]["dated"]["score_k"]
        row["methods"]["dated"]["score_k"] += 1
        with pytest.raises(ValueError, match="ledger.dated.score_k"):
            application(table[i], menu[i], row, key)
