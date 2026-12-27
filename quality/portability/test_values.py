import numpy as np
import pytest

from .values import DEN, check_noise, noise, reference, stable


def test_grid():
    assert stable(1.0) != stable(1)
    assert stable(1.0) == stable(1.0 + 1e-15)
    assert stable(1.0) != stable(1.0 + 1 / DEN)
    assert stable([("a", 1)]) != stable([("a", 2)])


def test_changed_draws():
    x = noise(5201)
    h = reference()["noise"]["5201"]["raw"]
    check_noise(5201, x, h)
    x.ravel()[57] += 1e-7
    with pytest.raises(ValueError):
        check_noise(5201, x, h)
    with pytest.raises(ValueError):
        check_noise(5201, noise(5201), "wrong")
    with pytest.raises(ValueError):
        check_noise(5201, np.zeros((359999,)), h)


def test_boundary():
    seed, sample = next((int(k), v) for k, v in reference()["noise"].items() if v["edges"])
    x = noise(seed)
    i, v = sample["edges"][0]
    x.ravel()[i] = v + 1e-12
    with pytest.raises(ValueError, match="near boundary"):
        check_noise(seed, x, sample["raw"])
