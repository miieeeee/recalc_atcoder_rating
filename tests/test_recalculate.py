import unittest
from datetime import datetime

from recalc_rating.models import Contest, Standing
from recalc_rating.recalculate import fractional_ranks, replay


class RecalculationTests(unittest.TestCase):
    def test_fractional_rank_uses_only_fixed_rated_set(self) -> None:
        rows = [
            Standing("winner", 1, 0, True),
            Standing("unrated", 2, 0, False),
            Standing("tie-a", 3, 0, True),
            Standing("tie-b", 3, 0, True),
            Standing("last", 5, 0, True),
        ]
        self.assertEqual(
            fractional_ranks(rows),
            {"winner": 1.0, "tie-a": 2.5, "tie-b": 2.5, "last": 4.0},
        )

    def test_replay_updates_only_after_all_performances_are_computed(self) -> None:
        contest = Contest(
            "abc430",
            "ABC 430",
            datetime.fromisoformat("2025-11-01T21:00:00+09:00"),
            None,
            1999,
        )
        standings = {
            "abc430": {
                "StandingsData": [
                    {"UserScreenName": "a", "Rank": 1, "OldRating": 0, "IsRated": True},
                    {"UserScreenName": "b", "Rank": 2, "OldRating": 0, "IsRated": True},
                    {"UserScreenName": "c", "Rank": 3, "OldRating": 0, "IsRated": True},
                ]
            }
        }
        changes = replay(
            [contest], standings, {"a": [], "b": [], "c": []}, modern_center=True
        )
        middle = next(change for change in changes if change.user == "b")
        self.assertEqual(middle.inner_performance, 1200)
        self.assertEqual(middle.recalculated_old_rating, 0)
        self.assertEqual(middle.recalculated_new_rating, 147)
        self.assertIsNone(middle.official_new_rating)


if __name__ == "__main__":
    unittest.main()

