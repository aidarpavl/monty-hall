import numpy as np
import pytest

from monty_hall import confidence_interval, running_rates, simulate, theoretical_rates


def test_classic_three_doors():
    r = simulate(200_000, 3, seed=1)
    assert abs(r.stay_rate - 1 / 3) < 0.01
    assert abs(r.switch_rate - 2 / 3) < 0.01


def test_exactly_one_strategy_wins_when_host_knows():
    r = simulate(10_000, 5, seed=2)
    assert np.all(r.stay_wins ^ r.switch_wins)


@pytest.mark.parametrize("n", [4, 10, 100])
def test_many_doors(n):
    r = simulate(100_000, n, seed=n)
    assert abs(r.switch_rate - (n - 1) / n) < 0.01


def test_ignorant_host_gives_fifty_fifty():
    r = simulate(300_000, 3, host_knows=False, seed=3)
    assert abs(r.stay_rate - 0.5) < 0.01
    assert abs(r.switch_rate - 0.5) < 0.01
    assert r.discarded > 0


def test_seed_is_reproducible():
    a, b = simulate(1000, seed=42), simulate(1000, seed=42)
    assert np.array_equal(a.stay_wins, b.stay_wins)


def test_theory_and_helpers():
    assert theoretical_rates(3) == pytest.approx((1 / 3, 2 / 3))
    assert theoretical_rates(3, host_knows=False) == (0.5, 0.5)
    lo, hi = confidence_interval(0.5, 10_000)
    assert lo < 0.5 < hi
    assert len(running_rates(simulate(50, seed=0))) == 50


def test_invalid_input():
    with pytest.raises(ValueError):
        simulate(10, 2)
