"""Failure-path checks without referring to any survey labels."""

import pytest

from .. import fixtures, oracle
from ..certificate import SCALE
from .join import obstruction
from .proof import verify
from .search import preserve


def test_omitted_branch_failed_witness_and_forged_prices():
    p = fixtures.sms([(5, 4), (6, 5), (1, 1)], 6)
    old = oracle.result(p)
    proof = dict(rows=[[1, None]], score=5, tree=dict(prices=[SCALE]))
    assert verify(p, old, proof)["upper"] == 5
    for bad in (
        dict(proof, rows=[]),
        dict(proof, score=4),
        dict(proof, rows=[[0, None]], score=4),
        dict(proof, tree=dict(prices=[-1])),
        dict(proof, tree=dict(k=1, include=proof["tree"])),
        dict(proof, tree=dict(prices=[True])),
        dict(proof, tree=dict(prices=[])),
    ):
        with pytest.raises(ValueError):
            verify(p, old, bad)


def test_overflow_never_certifies():
    with pytest.raises(OverflowError):
        obstruction([[(0, (0,), 0), (0, (1,), 1)]], (1,), (1,), 0, 1, 2, max_size=1)


def test_restore_original_worker_only_if_still_feasible():
    p = fixtures.sms([(0, 5), (0, 7)], 0)
    p.update(
        capacity=[2, 0, 0],
        staff=[fixtures.worker(12), fixtures.worker(12)],
        offers=[fixtures.offer(0, 0, 5, 0), fixtures.offer(1, 0, 7, 0)],
    )
    x = oracle.result(p, [[0, 0]])
    assert preserve(p, x, [[0, 1]], 5) == x["rows"]
    assert preserve(p, x, [[0, 1], [1, 0]], 12) == [[0, 1], [1, 0]]
