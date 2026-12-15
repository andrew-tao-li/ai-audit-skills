import importlib.util
import unittest
from pathlib import Path


MODULE_PATH = Path(__file__).resolve().parents[1] / "skillhub_stats.py"
SPEC = importlib.util.spec_from_file_location("skillhub_stats", MODULE_PATH)
skillhub_stats = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(skillhub_stats)


class MergeSnapshotTests(unittest.TestCase):
    def setUp(self):
        self.previous = {
            "hub": [{"slug": "skill-a", "downloads": 12}],
            "comments": {"skill-a": 2},
            "github": {"stars": 3, "forks": 1},
            "unrelated": "preserve",
        }

    def test_github_refresh_preserves_skillhub_baseline(self):
        merged = skillhub_stats.merge_snapshot(
            self.previous, "github", [], {}, {"stars": 4}, "t2")
        self.assertEqual(merged["hub"], self.previous["hub"])
        self.assertEqual(merged["comments"], self.previous["comments"])
        self.assertEqual(merged["github"], {"stars": 4})
        self.assertEqual(merged["unrelated"], "preserve")

    def test_hub_refresh_preserves_github_snapshot(self):
        merged = skillhub_stats.merge_snapshot(
            self.previous, "hub", [{"slug": "skill-a", "downloads": 13}], {}, {}, "t2")
        self.assertEqual(merged["hub"][0]["downloads"], 13)
        self.assertEqual(merged["github"], self.previous["github"])

    def test_all_refresh_replaces_both_slots(self):
        merged = skillhub_stats.merge_snapshot(
            self.previous, "all", [{"slug": "skill-a", "downloads": 13}],
            {"skill-a": {"comments": 3}}, {"stars": 4}, "t2")
        self.assertEqual(merged["hub"][0]["downloads"], 13)
        self.assertEqual(merged["comments"], {"skill-a": 3})
        self.assertEqual(merged["github"], {"stars": 4})


if __name__ == "__main__":
    unittest.main()
