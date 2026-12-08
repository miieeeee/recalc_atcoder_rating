"""Data structures and tolerant parsers for AtCoder JSON."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any


@dataclass(frozen=True, slots=True)
class Contest:
    contest_id: str
    title: str
    start_time: datetime
    rated_lower: int | None
    rated_upper: int | None


@dataclass(frozen=True, slots=True)
class Standing:
    user: str
    rank: int
    old_rating: int
    is_rated: bool


def parse_datetime(value: str) -> datetime:
    return datetime.fromisoformat(value)


def contest_id_from_screen_name(value: str) -> str:
    return value.split(".", 1)[0]


def parse_standings(payload: dict[str, Any]) -> list[Standing]:
    result: list[Standing] = []
    for row in payload.get("StandingsData", []):
        user = row.get("UserScreenName")
        if not user:
            continue
        result.append(
            Standing(
                user=str(user),
                rank=int(row["Rank"]),
                old_rating=int(row.get("OldRating", 0)),
                is_rated=bool(row.get("IsRated", False)),
            )
        )
    return result


def history_before(
    payload: list[dict[str, Any]], cutoff: datetime
) -> list[tuple[int, int]]:
    rows: list[tuple[datetime, int, int]] = []
    for item in payload:
        if not item.get("IsRated", False):
            continue
        if int(item.get("Division", 0)) != 0:
            continue
        start = parse_datetime(item["StartTime"])
        if start >= cutoff:
            continue
        rows.append(
            (start, int(item["InnerPerformance"]), int(item["Performance"]))
        )
    rows.sort(key=lambda row: row[0])
    return [(inner, performance) for _, inner, performance in rows]

