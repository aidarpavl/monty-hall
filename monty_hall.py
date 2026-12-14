"""Симуляция парадокса Монти Холла методом Монте-Карло.

Правила (обобщённые на n дверей):
1. За одной из n дверей — автомобиль, за остальными — козы.
2. Игрок выбирает дверь.
3. Ведущий открывает n-2 из оставшихся дверей, за которыми козы,
   так что закрытыми остаются только дверь игрока и ещё одна.
4. Игрок решает: остаться при своём выборе или сменить дверь.

Для n = 3 это классическая задача: ведущий открывает одну дверь.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd


@dataclass
class SimulationResult:
    """Результаты серии игр."""

    stay_wins: np.ndarray    # bool-массив: выиграл бы игрок, оставшись
    switch_wins: np.ndarray  # bool-массив: выиграл бы игрок, сменив дверь
    discarded: int = 0       # игры, где «незнающий» ведущий случайно открыл машину

    @property
    def games(self) -> int:
        return len(self.stay_wins)

    @property
    def stay_rate(self) -> float:
        return float(self.stay_wins.mean()) if self.games else float("nan")

    @property
    def switch_rate(self) -> float:
        return float(self.switch_wins.mean()) if self.games else float("nan")


def _random_other_door(pick: np.ndarray, n_doors: int, rng: np.random.Generator) -> np.ndarray:
    """Случайная дверь, отличная от выбранной игроком (равновероятно среди n-1)."""
    offset = rng.integers(1, n_doors, size=pick.shape)
    return (pick + offset) % n_doors


def simulate(
    n_games: int,
    n_doors: int = 3,
    host_knows: bool = True,
    seed: int | None = None,
) -> SimulationResult:
    """Сыграть n_games игр и вернуть, кто бы выиграл в каждой.

    host_knows=True  — классический ведущий: знает, где машина, и никогда её не открывает.
    host_knows=False — ведущий открывает двери наугад; игры, где он случайно
                       открыл машину, отбрасываются (вариант «Monty Fall»).
    """
    if n_doors < 3:
        raise ValueError("Нужно минимум 3 двери")
    if n_games < 1:
        raise ValueError("Нужна хотя бы одна игра")

    rng = np.random.default_rng(seed)
    car = rng.integers(0, n_doors, size=n_games)   # где стоит машина
    pick = rng.integers(0, n_doors, size=n_games)  # первый выбор игрока

    if host_knows:
        # Ведущий оставляет закрытой дверь с машиной, если игрок её не выбрал;
        # иначе — случайную дверь с козой.
        other = np.where(car != pick, car, _random_other_door(pick, n_doors, rng))
        discarded = 0
    else:
        # Ведущий оставляет закрытой случайную дверь и открывает все остальные.
        other = _random_other_door(pick, n_doors, rng)
        valid = (car == pick) | (car == other)  # машину не открыли
        discarded = int((~valid).sum())
        car, pick, other = car[valid], pick[valid], other[valid]

    return SimulationResult(
        stay_wins=(pick == car),
        switch_wins=(other == car),
        discarded=discarded,
    )


def theoretical_rates(n_doors: int = 3, host_knows: bool = True) -> tuple[float, float]:
    """Теоретические вероятности выигрыша (остаться, сменить)."""
    if host_knows:
        return 1 / n_doors, (n_doors - 1) / n_doors
    # Если ведущий не знает, то при условии, что машина не открыта,
    # обе закрытые двери равновероятны.
    return 0.5, 0.5


def running_rates(result: SimulationResult) -> pd.DataFrame:
    """Накопленная доля побед после каждой игры — для графика сходимости."""
    games = np.arange(1, result.games + 1)
    return pd.DataFrame(
        {
            "Игра": games,
            "Остаться": np.cumsum(result.stay_wins) / games,
            "Сменить": np.cumsum(result.switch_wins) / games,
        }
    )


def confidence_interval(p: float, n: int, z: float = 1.96) -> tuple[float, float]:
    """95% доверительный интервал для доли (нормальное приближение)."""
    if n == 0:
        return float("nan"), float("nan")
    half = z * np.sqrt(p * (1 - p) / n)
    return max(0.0, p - half), min(1.0, p + half)
