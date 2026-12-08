import unittest

from recalc_rating.archive import parse_archive


HTML = """
<table><tbody>
<tr>
  <td><time>2026-12-05 21:00:00+0900</time></td>
  <td><span title="Algorithm">Ⓐ</span><span>◉</span>
      <a href="/contests/abc487">AtCoder Beginner Contest 487</a></td>
  <td>01:40</td><td> - 1999</td>
</tr>
<tr>
  <td><time>2026-11-29 19:00:00+0900</time></td>
  <td><span title="Heuristic">Ⓗ</span><a href="/contests/ahc075">AHC 075</a></td>
  <td>04:00</td><td>All</td>
</tr>
<tr>
  <td><time>2026-11-08 21:00:00+0900</time></td>
  <td><span title="Algorithm">Ⓐ</span><a href="/contests/agc079">AGC 079</a></td>
  <td>03:30</td><td>2000 -</td>
</tr>
</tbody></table>
"""


class ArchiveTests(unittest.TestCase):
    def test_selects_only_rated_algorithm_contests_and_bounds(self) -> None:
        contests = parse_archive(HTML)
        self.assertEqual([contest.contest_id for contest in contests], ["abc487", "agc079"])
        self.assertEqual(contests[0].rated_upper, 1999)
        self.assertIsNone(contests[0].rated_lower)
        self.assertEqual(contests[1].rated_lower, 2000)
        self.assertIsNone(contests[1].rated_upper)


if __name__ == "__main__":
    unittest.main()

