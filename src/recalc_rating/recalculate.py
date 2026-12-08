"""Chronological contest replay."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime
from typing import Any

from .models import (
    Contest,
    Standing,
    contest_id_from_screen_name,
    history_before,
    parse_standings,
)
from .rating import UserState, cap_performance, inner_performance, round_half_up


@dataclass(frozen=True, slots=True)
class RatingChange:
    contest_id: str
    user: str
    rank: int
    official_old_rating: int
    official_new_rating: int | None
    recalculated_old_rating: int
    recalculated_new_rating: int
    official_inner_performance: int | None
    inner_performance: int
    official_performance: int | None
    performance: int

    def to_dict(self) -> dict[str, Any]:
        record = asdict(self)
        official = self.official_new_rating
        record["rating_difference"] = (
            None if official is None else self.recalculated_new_rating - official
        )
        return record


def default_inner_rating(contest: Contest, modern_center: bool) -> int:
    if modern_center:
        return 1200
    contest_id = contest.contest_id.lower()
    digits = "".join(character for character in contest_id if character.isdigit())
    number = int(digits) if digits else 0
    if contest_id.startswith("abc"):
        return 800
    if contest_id.startswith("arc"):
        return 1600 if 58 <= number <= 103 else 1000
    if contest_id.startswith("agc"):
        return 1600 if 1 <= number <= 33 else 1200
    # The historical formula did not publish a universal center for other series.
    return 800


def fractional_ranks(rows: list[Standing]) -> dict[str, float]:
    """Return fractional ranks after filtering to the fixed rated set."""

    rated = sorted((row for row in rows if row.is_rated), key=lambda row: row.rank)
    result: dict[str, float] = {}
    position = 1
    index = 0
    while index < len(rated):
        end = index + 1
        while end < len(rated) and rated[end].rank == rated[index].rank:
            end += 1
        size = end - index
        fractional = position + (size - 1) / 2.0
        for row in rated[index:end]:
            result[row.user] = fractional
        position += size
        index = end
    return result


def build_initial_states(
    histories: dict[str, list[dict[str, Any]]], cutoff: datetime
) -> dict[str, UserState]:
    return {
        user: UserState.from_history(history_before(payload, cutoff))
        for user, payload in histories.items()
    }


def _official_result(
    history: list[dict[str, Any]], contest_id: str
) -> tuple[int | None, int | None, int | None]:
    for item in history:
        screen_name = str(item.get("ContestScreenName", ""))
        if contest_id_from_screen_name(screen_name) != contest_id:
            continue
        if not item.get("IsRated", False):
            continue
        return (
            int(item["NewRating"]),
            int(item["InnerPerformance"]),
            int(item["Performance"]),
        )
    return None, None, None


def replay(
    contests: list[Contest],
    standings_payloads: dict[str, dict[str, Any]],
    histories: dict[str, list[dict[str, Any]]],
    modern_center: bool = True,
) -> list[RatingChange]:
    if not contests:
        return []
    contests = sorted(contests, key=lambda contest: contest.start_time)
    states = build_initial_states(histories, contests[0].start_time)
    changes: list[RatingChange] = []

    for contest in contests:
        rows = parse_standings(standings_payloads[contest.contest_id])
        rated_rows = [row for row in rows if row.is_rated]
        ranks = fractional_ranks(rated_rows)
        center = default_inner_rating(contest, modern_center)
        participant_ratings: list[float] = []
        for row in rated_rows:
            average = states.setdefault(row.user, UserState()).average_inner_rating
            participant_ratings.append(center if average is None else average)
        calculated: list[tuple[Standing, int, int]] = []
        for row in rated_rows:
            inner = inner_performance(participant_ratings, ranks[row.user])
            if contest.contest_id == "agc001":
                inner = round_half_up((inner - 1600) * 1.5 + 1600)
            performance = cap_performance(inner, contest.rated_upper)
            calculated.append((row, inner, performance))

        # Every performance is computed from the pre-contest state; only then update.
        for row, inner, performance in calculated:
            state = states[row.user]
            old_rating = state.rating
            new_rating = state.add(inner, performance)
            official_new, official_inner, official_performance = _official_result(
                histories[row.user], contest.contest_id
            )
            changes.append(
                RatingChange(
                    contest.contest_id,
                    row.user,
                    row.rank,
                    row.old_rating,
                    official_new,
                    old_rating,
                    new_rating,
                    official_inner,
                    inner,
                    official_performance,
                    performance,
                )
            )
    return changes

