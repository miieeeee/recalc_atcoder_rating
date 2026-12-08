import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from recalc_rating.recalculate import RatingChange
from recalc_rating.webdata import shard_name, write_web_data


class WebDataTests(unittest.TestCase):
    def test_shards_and_writes_compact_user_records(self) -> None:
        change = RatingChange(
            contest_id="abc430",
            user="Tourist",
            rank=1,
            official_old_rating=100,
            official_new_rating=120,
            recalculated_old_rating=100,
            recalculated_new_rating=125,
            official_inner_performance=1500,
            inner_performance=1510,
            official_performance=1500,
            performance=1510,
        )
        with TemporaryDirectory() as directory:
            output = Path(directory)
            write_web_data(output, [change], 1, "abc430")
            users = json.loads((output / "users-t.json").read_text())
            manifest = json.loads((output / "manifest.json").read_text())
        self.assertEqual(users["Tourist"][0]["r"], 125)
        self.assertEqual(users["Tourist"][0]["p"], 1510)
        self.assertEqual(manifest["userCount"], 1)
        self.assertEqual(shard_name("_name"), "_")


if __name__ == "__main__":
    unittest.main()
