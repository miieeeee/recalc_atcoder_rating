"""Generate compact, user-sharded data for the GitHub Pages frontend."""

from __future__ import annotations

from collections import defaultdict
from datetime import UTC, datetime
import json
from pathlib import Path
from typing import Any

from .recalculate import RatingChange


def shard_name(user: str) -> str:
    first = user[:1].lower()
    return first if first.isascii() and first.isalnum() else "_"


def write_web_data(
    output_dir: Path,
    changes: list[RatingChange],
    contest_count: int,
    from_contest: str,
) -> None:
    users: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for change in changes:
        users[change.user].append(
            {
                "c": change.contest_id,
                "r": change.recalculated_new_rating,
                "p": change.performance,
                "i": change.inner_performance,
                "o": change.official_new_rating,
                "op": change.official_performance,
            }
        )

    shards: dict[str, dict[str, list[dict[str, Any]]]] = defaultdict(dict)
    for user, records in users.items():
        shards[shard_name(user)][user] = records

    output_dir.mkdir(parents=True, exist_ok=True)
    for old_shard in output_dir.glob("users-*.json"):
        old_shard.unlink()
    for name, payload in sorted(shards.items()):
        (output_dir / f"users-{name}.json").write_text(
            json.dumps(payload, ensure_ascii=False, separators=(",", ":")),
            encoding="utf-8",
        )

    manifest = {
        "generatedAt": datetime.now(UTC).isoformat(),
        "fromContest": from_contest,
        "contestCount": contest_count,
        "userCount": len(users),
        "shards": sorted(shards),
    }
    (output_dir / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
