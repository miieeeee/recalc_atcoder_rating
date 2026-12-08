"""Pure implementation of the AtCoder algorithm rating formula."""

from __future__ import annotations

from dataclasses import dataclass
import math
from collections.abc import Iterable, Sequence


DECAY = 0.9


def round_half_up(value: float) -> int:
    """Round like AtCoder: floor(x + 0.5), including negative values."""

    return math.floor(value + 0.5)


def participation_penalty(count: int) -> float:
    if count <= 0:
        raise ValueError("count must be positive")
    numerator = math.sqrt(1.0 - 0.81**count)
    denominator = 1.0 - 0.9**count
    return ((numerator / denominator - 1.0) / (math.sqrt(19.0) - 1.0)) * 1200.0


def low_rating_adjustment(value: float) -> float:
    if value <= 400.0:
        return 400.0 / math.exp((400.0 - value) / 400.0)
    return value


def displayed_rating(performances: Sequence[int | float]) -> int:
    """Calculate the public rating from capped performances, oldest first."""

    if not performances:
        return 0
    weighted = 0.0
    weights = 0.0
    for performance in performances:
        weighted = 2.0 ** (float(performance) / 800.0) + DECAY * weighted
        weights = 1.0 + DECAY * weights
    raw = 800.0 * math.log2(weighted / weights)
    raw -= participation_penalty(len(performances))
    return round_half_up(low_rating_adjustment(raw))


def _expected_rank(inner_rating: float, participant_ratings: Sequence[float]) -> float:
    total = 0.0
    log_six = math.log(6.0)
    for rating in participant_ratings:
        exponent = (inner_rating - rating) * log_six / 400.0
        if exponent >= 50.0:
            term = math.exp(-exponent)
        elif exponent <= -50.0:
            term = 1.0
        else:
            term = 1.0 / (1.0 + math.exp(exponent))
        total += term
    return total


def inner_performance(
    participant_ratings: Sequence[float], fractional_rank: float
) -> int:
    """Solve AtCoder's performance equation by monotone binary search."""

    if not participant_ratings:
        raise ValueError("participant_ratings must not be empty")
    if not 1.0 <= fractional_rank <= len(participant_ratings):
        raise ValueError("fractional_rank is outside the participant range")

    target = fractional_rank - 0.5
    low = min(participant_ratings) - 10000.0
    high = max(participant_ratings) + 10000.0
    for _ in range(100):
        middle = (low + high) / 2.0
        if _expected_rank(middle, participant_ratings) > target:
            low = middle
        else:
            high = middle
    return round_half_up((low + high) / 2.0)


def cap_performance(performance: int, rated_upper: int | None) -> int:
    """Apply the contest performance cap (rated upper bound + 401)."""

    if rated_upper is None:
        return performance
    return min(performance, rated_upper + 401)


@dataclass(slots=True)
class UserState:
    """Incremental rating state; all inputs are in chronological order."""

    count: int = 0
    inner_sum: float = 0.0
    inner_weight: float = 0.0
    rating_sum: float = 0.0
    rating_weight: float = 0.0

    @classmethod
    def from_history(
        cls,
        history: Iterable[tuple[int | float, int | float]],
    ) -> "UserState":
        state = cls()
        for inner, performance in history:
            state.add(round_half_up(float(inner)), round_half_up(float(performance)))
        return state

    def add(self, inner: int, performance: int) -> int:
        self.inner_sum = float(inner) + DECAY * self.inner_sum
        self.inner_weight = 1.0 + DECAY * self.inner_weight
        self.rating_sum = 2.0 ** (float(performance) / 800.0) + DECAY * self.rating_sum
        self.rating_weight = 1.0 + DECAY * self.rating_weight
        self.count += 1
        return self.rating

    @property
    def average_inner_rating(self) -> float | None:
        if self.count == 0:
            return None
        return self.inner_sum / self.inner_weight

    @property
    def rating(self) -> int:
        if self.count == 0:
            return 0
        raw = 800.0 * math.log2(self.rating_sum / self.rating_weight)
        raw -= participation_penalty(self.count)
        return round_half_up(low_rating_adjustment(raw))

