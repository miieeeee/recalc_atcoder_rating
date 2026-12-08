"""Small cached HTTP client for public AtCoder data."""

from __future__ import annotations

import json
import os
from pathlib import Path
import threading
import time
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen


class FetchError(RuntimeError):
    pass


class AtCoderClient:
    def __init__(
        self,
        cache_dir: Path,
        cookie: str | None = None,
        refresh: bool = False,
        interval: float = 0.25,
    ) -> None:
        self.cache_dir = cache_dir
        self.cookie = cookie
        self.refresh = refresh
        self.interval = interval
        self._lock = threading.Lock()
        self._last_request = 0.0

    def _request(self, url: str) -> bytes:
        with self._lock:
            delay = self.interval - (time.monotonic() - self._last_request)
            if delay > 0:
                time.sleep(delay)
            self._last_request = time.monotonic()
        headers = {"User-Agent": "atcoder-rating-recalculator/0.1"}
        if self.cookie:
            headers["Cookie"] = self.cookie
        request = Request(url, headers=headers)
        error: Exception | None = None
        for attempt in range(4):
            try:
                with urlopen(request, timeout=30) as response:
                    return response.read()
            except (HTTPError, URLError, TimeoutError) as exc:
                error = exc
                if attempt < 3:
                    time.sleep(2**attempt)
        raise FetchError(f"failed to fetch {url}: {error}")

    def _cached_json(self, relative: Path, url: str) -> Any:
        path = self.cache_dir / relative
        if path.exists() and not self.refresh:
            return json.loads(path.read_text(encoding="utf-8"))
        body = self._request(url)
        try:
            payload = json.loads(body)
        except json.JSONDecodeError as exc:
            if b"Sign In - AtCoder" in body:
                raise FetchError(
                    "AtCoder returned the sign-in page. Set ATCODER_COOKIE to the "
                    "complete Cookie header from a logged-in browser."
                ) from exc
            raise FetchError(f"response from {url} was not JSON") from exc
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary = path.with_suffix(path.suffix + ".tmp")
        temporary.write_text(
            json.dumps(payload, ensure_ascii=False, separators=(",", ":")),
            encoding="utf-8",
        )
        temporary.replace(path)
        return payload

    def archive_page(self, page: int) -> str:
        path = self.cache_dir / "archive" / f"page-{page}.html"
        if path.exists() and not self.refresh:
            return path.read_text(encoding="utf-8")
        url = f"https://atcoder.jp/contests/archive?lang=en&page={page}"
        body = self._request(url)
        text = body.decode("utf-8")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return text

    def standings(self, contest_id: str) -> dict[str, Any]:
        return self._cached_json(
            Path("standings") / f"{contest_id}.json",
            f"https://atcoder.jp/contests/{quote(contest_id)}/standings/json",
        )

    def public_results(self, contest_id: str) -> dict[str, Any]:
        """Return ac-predictor's current result snapshot in standings shape."""

        rows = self._cached_json(
            Path("results") / f"{contest_id}.json",
            f"https://data.ac-predictor.com/results/{quote(contest_id)}.json",
        )
        return {
            "StandingsData": [
                {
                    "UserScreenName": row.get("UserScreenName"),
                    "Rank": row.get("Place"),
                    "OldRating": row.get("OldRating", 0),
                    "IsRated": row.get("IsRated", False),
                }
                for row in rows
            ]
        }

    def history(self, user: str) -> list[dict[str, Any]]:
        # AtCoder handles are restricted, but quoting also keeps cache paths safe.
        encoded = quote(user, safe="")
        return self._cached_json(
            Path("histories") / f"{encoded}.json",
            f"https://atcoder.jp/users/{encoded}/history/json",
        )


def load_cookie(cookie_file: Path | None) -> str | None:
    if cookie_file is not None:
        return cookie_file.read_text(encoding="utf-8").strip()
    return os.environ.get("ATCODER_COOKIE")

