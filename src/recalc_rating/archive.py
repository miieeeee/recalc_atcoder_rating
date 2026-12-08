"""Discover rated algorithm contests from AtCoder's official archive."""

from __future__ import annotations

from datetime import datetime
from html.parser import HTMLParser
import re

from .models import Contest


_CONTEST_LINK = re.compile(r"^/contests/([A-Za-z0-9_-]+)$")
_INTEGER = re.compile(r"\d+")


class _ArchiveParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.rows: list[Contest] = []
        self._in_row = False
        self._in_cell = False
        self._cell_parts: list[str] = []
        self._cells: list[str] = []
        self._algorithm = False
        self._contest_id: str | None = None
        self._title = ""

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        values = dict(attrs)
        if tag == "tr":
            self._in_row = True
            self._cells = []
            self._algorithm = False
            self._contest_id = None
            self._title = ""
        elif tag == "td" and self._in_row:
            self._in_cell = True
            self._cell_parts = []
        elif self._in_row and tag == "span" and values.get("title") == "Algorithm":
            self._algorithm = True
        elif self._in_row and tag == "a":
            match = _CONTEST_LINK.match(values.get("href", ""))
            if match:
                self._contest_id = match.group(1)

    def handle_data(self, data: str) -> None:
        if self._in_cell:
            self._cell_parts.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "td" and self._in_cell:
            value = " ".join("".join(self._cell_parts).split())
            self._cells.append(value)
            if len(self._cells) == 2:
                self._title = value.replace("Ⓐ", "").replace("◉", "").strip()
            self._in_cell = False
        elif tag == "tr" and self._in_row:
            self._finish_row()
            self._in_row = False

    def _finish_row(self) -> None:
        if not self._algorithm or not self._contest_id or len(self._cells) < 4:
            return
        rated_text = self._cells[3]
        if rated_text.strip() == "-":
            return
        numbers = [int(value) for value in _INTEGER.findall(rated_text)]
        lower: int | None = None
        upper: int | None = None
        if len(numbers) >= 2:
            lower, upper = numbers[0], numbers[1]
        elif numbers:
            if rated_text.lstrip().startswith(("-", "~")):
                upper = numbers[0]
            else:
                lower = numbers[0]
        start = datetime.strptime(self._cells[0], "%Y-%m-%d %H:%M:%S%z")
        self.rows.append(
            Contest(self._contest_id, self._title, start, lower, upper)
        )


def parse_archive(html: str) -> list[Contest]:
    parser = _ArchiveParser()
    parser.feed(html)
    return parser.rows

