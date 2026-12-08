"""Command-line interface."""

from __future__ import annotations

import argparse
import csv
from concurrent.futures import ThreadPoolExecutor, as_completed
import json
from pathlib import Path
import sys
from typing import Any

from .archive import parse_archive
from .client import AtCoderClient, FetchError, load_cookie
from .models import Contest, parse_standings
from .recalculate import RatingChange, replay
from .webdata import write_web_data


def discover_contests(client: AtCoderClient, anchor: str) -> list[Contest]:
    contests: list[Contest] = []
    found = False
    for page in range(1, 101):
        rows = parse_archive(client.archive_page(page))
        if not rows:
            break
        for contest in rows:
            contests.append(contest)
            if contest.contest_id == anchor:
                found = True
                break
        if found:
            break
    if not found:
        raise FetchError(f"contest {anchor!r} was not found in the official archive")
    # Archive order is newest first. Discard anything older than the anchor.
    anchor_index = next(i for i, item in enumerate(contests) if item.contest_id == anchor)
    return sorted(contests[: anchor_index + 1], key=lambda item: item.start_time)


def find_contest(client: AtCoderClient, contest_id: str) -> Contest:
    for page in range(1, 101):
        rows = parse_archive(client.archive_page(page))
        for contest in rows:
            if contest.contest_id == contest_id:
                return contest
        if not rows:
            break
    raise FetchError(f"contest {contest_id!r} was not found in the official archive")


def fetch_inputs(
    client: AtCoderClient, contests: list[Contest], workers: int
) -> tuple[dict[str, dict[str, Any]], dict[str, list[dict[str, Any]]]]:
    standings: dict[str, dict[str, Any]] = {}
    users: set[str] = set()
    for index, contest in enumerate(contests, 1):
        print(
            f"[{index}/{len(contests)}] standings: {contest.contest_id}",
            file=sys.stderr,
        )
        payload = client.standings(contest.contest_id)
        standings[contest.contest_id] = payload
        users.update(row.user for row in parse_standings(payload) if row.is_rated)

    histories: dict[str, list[dict[str, Any]]] = {}
    total = len(users)
    print(f"rating histories: {total} users", file=sys.stderr)
    with ThreadPoolExecutor(max_workers=workers) as executor:
        futures = {executor.submit(client.history, user): user for user in users}
        for index, future in enumerate(as_completed(futures), 1):
            user = futures[future]
            histories[user] = future.result()
            if index == total or index % 250 == 0:
                print(f"  {index}/{total}", file=sys.stderr)
    return standings, histories


def fetch_public_inputs(
    result_client: AtCoderClient,
    history_client: AtCoderClient,
    contests: list[Contest],
    workers: int,
) -> tuple[dict[str, dict[str, Any]], dict[str, list[dict[str, Any]]]]:
    standings: dict[str, dict[str, Any]] = {}
    users: set[str] = set()
    for index, contest in enumerate(contests, 1):
        print(
            f"[{index}/{len(contests)}] public results: {contest.contest_id}",
            file=sys.stderr,
        )
        payload = result_client.public_results(contest.contest_id)
        standings[contest.contest_id] = payload
        users.update(row.user for row in parse_standings(payload) if row.is_rated)

    histories: dict[str, list[dict[str, Any]]] = {}
    total = len(users)
    print(f"baseline histories: {total} users", file=sys.stderr)
    with ThreadPoolExecutor(max_workers=workers) as executor:
        futures = {executor.submit(history_client.history, user): user for user in users}
        for index, future in enumerate(as_completed(futures), 1):
            user = futures[future]
            histories[user] = future.result()
            if index == total or index % 250 == 0:
                print(f"  {index}/{total}", file=sys.stderr)
    return standings, histories


def write_output(path: Path, changes: list[RatingChange]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    records = [change.to_dict() for change in changes]
    if path.suffix.lower() == ".json":
        path.write_text(
            json.dumps(records, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        return
    fieldnames = list(records[0]) if records else [
        "contest_id",
        "user",
        "rank",
        "official_old_rating",
        "official_new_rating",
        "recalculated_old_rating",
        "recalculated_new_rating",
        "official_inner_performance",
        "inner_performance",
        "official_performance",
        "performance",
        "rating_difference",
    ]
    with path.open("w", encoding="utf-8", newline="") as output:
        writer = csv.DictWriter(output, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(records)


def add_common_options(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--cache-dir", type=Path, default=Path(".cache/recalc-rating")
    )
    parser.add_argument(
        "--cookie-file",
        type=Path,
        help="file containing the complete Cookie request header",
    )
    parser.add_argument("--refresh", action="store_true", help="ignore cached files")
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument(
        "--interval",
        type=float,
        default=0.25,
        help="minimum seconds between HTTP requests (default: 0.25)",
    )


def make_client(args: argparse.Namespace) -> AtCoderClient:
    return AtCoderClient(
        args.cache_dir,
        cookie=load_cookie(args.cookie_file),
        refresh=args.refresh,
        interval=args.interval,
    )


def command_discover(args: argparse.Namespace) -> int:
    contests = discover_contests(make_client(args), args.from_contest)
    for contest in contests:
        bounds = f"{contest.rated_lower}..{contest.rated_upper}"
        print(f"{contest.start_time.isoformat()}\t{contest.contest_id}\t{bounds}\t{contest.title}")
    print(f"{len(contests)} contests", file=sys.stderr)
    return 0


def command_run(args: argparse.Namespace) -> int:
    client = make_client(args)
    contests = discover_contests(client, args.from_contest)
    print(f"selected {len(contests)} contests from {args.from_contest}", file=sys.stderr)
    standings, histories = fetch_inputs(client, contests, args.workers)
    changes = replay(contests, standings, histories, modern_center=True)
    write_output(args.output, changes)
    print(
        f"wrote {len(changes)} rating updates to {args.output}",
        file=sys.stderr,
    )
    return 0


def command_verify(args: argparse.Namespace) -> int:
    client = make_client(args)
    contest = find_contest(client, args.contest_id)
    standings, histories = fetch_inputs(client, [contest], args.workers)
    changes = replay([contest], standings, histories, modern_center=False)
    mismatches: list[tuple[RatingChange, int | None]] = []
    for change in changes:
        official_new = change.official_new_rating
        if (
            change.recalculated_old_rating != change.official_old_rating
            or official_new is None
            or change.recalculated_new_rating != official_new
            or change.inner_performance != change.official_inner_performance
            or change.performance != change.official_performance
        ):
            mismatches.append((change, official_new))
    print(
        f"{contest.contest_id}: checked {len(changes)} rated users; "
        f"mismatches={len(mismatches)}"
    )
    for change, official_new in mismatches[:20]:
        print(
            f"  {change.user}: old {change.official_old_rating}/"
            f"{change.recalculated_old_rating}, new {official_new}/"
            f"{change.recalculated_new_rating}"
        )
    return 1 if mismatches else 0


def command_build_web_data(args: argparse.Namespace) -> int:
    # Result/archive snapshots must be fresh; pre-ABC430 history cache is immutable.
    result_client = AtCoderClient(
        args.cache_dir,
        refresh=True,
        interval=args.interval,
    )
    history_client = AtCoderClient(
        args.cache_dir,
        refresh=False,
        interval=args.interval,
    )
    contests = discover_contests(result_client, args.from_contest)
    print(f"selected {len(contests)} contests from {args.from_contest}", file=sys.stderr)
    standings, histories = fetch_public_inputs(
        result_client, history_client, contests, args.workers
    )
    changes = replay(contests, standings, histories, modern_center=True)
    write_web_data(
        args.output_dir,
        changes,
        contest_count=len(contests),
        from_contest=args.from_contest,
    )
    print(
        f"wrote web data for {len(histories)} users to {args.output_dir}",
        file=sys.stderr,
    )
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="recalc-rating",
        description="Recalculate AtCoder algorithm ratings chronologically.",
    )
    commands = parser.add_subparsers(dest="command", required=True)

    discover = commands.add_parser("discover", help="list selected official contests")
    discover.add_argument("--from", dest="from_contest", default="abc430")
    add_common_options(discover)
    discover.set_defaults(handler=command_discover)

    run = commands.add_parser("run", help="download data and replay rating updates")
    run.add_argument("--from", dest="from_contest", default="abc430")
    run.add_argument("--output", type=Path, default=Path("recalculated.csv"))
    add_common_options(run)
    run.set_defaults(handler=command_run)

    verify = commands.add_parser(
        "verify", help="replay an old contest and compare official ratings"
    )
    verify.add_argument("contest_id")
    add_common_options(verify)
    verify.set_defaults(handler=command_verify)

    web_data = commands.add_parser(
        "build-web-data",
        help="replay current public results and generate GitHub Pages data",
    )
    web_data.add_argument("--from", dest="from_contest", default="abc430")
    web_data.add_argument("--output-dir", type=Path, default=Path("docs/data"))
    add_common_options(web_data)
    web_data.set_defaults(handler=command_build_web_data)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.workers < 1:
        parser.error("--workers must be at least 1")
    if args.interval < 0:
        parser.error("--interval must not be negative")
    try:
        return int(args.handler(args))
    except (FetchError, OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())

