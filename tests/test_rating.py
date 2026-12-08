import math
import unittest

from recalc_rating.rating import (
    UserState,
    displayed_rating,
    inner_performance,
    low_rating_adjustment,
    participation_penalty,
    round_half_up,
)


class RatingFormulaTests(unittest.TestCase):
    def test_atcoder_weighted_inner_rating_examples(self) -> None:
        state = UserState()
        state.add(800, 800)
        self.assertAlmostEqual(state.average_inner_rating, 800.0)
        state.add(1600, 1600)
        self.assertAlmostEqual(state.average_inner_rating, 1221.0526315789473)
        state.add(2400, 2400)
        self.assertAlmostEqual(state.average_inner_rating, 1656.0885608856088)

    def test_participation_penalty_published_values(self) -> None:
        self.assertAlmostEqual(participation_penalty(1), 1200.0, places=9)
        self.assertAlmostEqual(participation_penalty(2), 745.4132091674061)
        self.assertAlmostEqual(participation_penalty(10), 156.83200284236497)

    def test_mercy_adjustment(self) -> None:
        self.assertAlmostEqual(low_rating_adjustment(400), 400)
        self.assertAlmostEqual(low_rating_adjustment(0), 400 / math.e)
        self.assertAlmostEqual(low_rating_adjustment(-400), 400 / math.e**2)

    def test_historical_first_contest_ratings_are_unchanged(self) -> None:
        # Actual old AtCoder history entries: tourist/AGC004,
        # chokudai/ARC061 and anqooqie/SoundHound 2018 qualifier.
        self.assertEqual(displayed_rating([3920]), 2720)
        self.assertEqual(displayed_rating([2455]), 1255)
        self.assertEqual(displayed_rating([1423]), 257)

    def test_incremental_and_batch_rating_agree(self) -> None:
        performances = [800, 1600, 2400, 1200]
        state = UserState()
        for value in performances:
            state.add(value, value)
        self.assertEqual(state.rating, displayed_rating(performances))

    def test_symmetric_performance(self) -> None:
        # A middle fractional rank in a symmetric field yields its center.
        self.assertEqual(inner_performance([1200, 1200, 1200], 2.0), 1200)

    def test_rounding_is_not_bankers_rounding(self) -> None:
        self.assertEqual(round_half_up(2.5), 3)
        self.assertEqual(round_half_up(-2.5), -2)


if __name__ == "__main__":
    unittest.main()

