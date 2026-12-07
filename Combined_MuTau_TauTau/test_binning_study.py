"""Run without ROOT: python3 -m unittest discover -s Combined_MuTau_TauTau -p 'test_binning_study.py'."""

from pathlib import Path
import tempfile
import unittest

from binning_study import grouped_edges, supported_edges, write_card


class BinningTests(unittest.TestCase):
    def test_fixed_groups_preserve_full_range(self):
        self.assertEqual(grouped_edges([0, 1, 2, 3, 4, 5], 2), [0, 2, 4, 5])

    def test_empty_tail_is_merged_back_to_both_processes(self):
        templates = {"dy": ([1, 2, 0, 0], [1, 2, 0, 0]),
                     "qcd": ([1, 0, 1, 0], [1, 0, 1, 0])}
        self.assertEqual(supported_edges([0, 1, 2, 3, 4], templates), [0, 1, 4])

    def test_low_score_remainder_is_not_left_unsupported(self):
        templates = {"dy": ([0, 1, 1], [0, 1, 1]),
                     "qcd": ([0, 1, 1], [0, 1, 1])}
        self.assertEqual(supported_edges([0, 1, 2, 3], templates), [0, 2, 3])

    def test_signed_weight_cancellation_requires_another_merge(self):
        templates = {"dy": ([-1.5, 1, 3], [2.25, 1, 3]),
                     "qcd": ([1, 1, 3], [1, 1, 3])}
        self.assertEqual(supported_edges([0, 1, 2, 3], templates), [0, 3])

    def test_positive_but_low_effective_count_requires_merging(self):
        templates = {name: ([2, .5], [2, 1]) for name in ("dy", "qcd")}
        self.assertEqual(supported_edges([0, 1, 2], templates), [0, 2])

    def test_impossible_support_fails(self):
        templates = {"dy": ([1, 1], [1, 1]), "qcd": ([0, 0], [0, 0])}
        with self.assertRaises(ValueError):
            supported_edges([0, 1, 2], templates)

    def test_all_backgrounds_and_total_yield_requirement(self):
        templates = {name: ([1, 1, 1, 1], [1, 1, 1, 1]) for name in ("dy", "qcd", "ttjets")}
        self.assertEqual(supported_edges([0, 1, 2, 3, 4], templates,
                                        required=("dy", "qcd", "ttjets"), min_total=5), [0, 2, 4])

    def test_zero_net_ttbar_with_variance_is_merged(self):
        templates = {"dy": ([3, 3], [3, 3]), "qcd": ([3, 3], [3, 3]),
                     "ttjets": ([2, 0], [2, 1])}
        self.assertEqual(supported_edges([0, 1, 2], templates,
                                        required=("dy", "qcd", "ttjets"), min_total=5), [0, 2])

    def test_empty_low_score_bin_is_absorbed(self):
        templates = {name: ([0, 2, 2], [0, 2, 2]) for name in ("dy", "qcd", "ttjets")}
        self.assertEqual(supported_edges([0, 1, 2, 3], templates,
                                        required=("dy", "qcd", "ttjets"), min_total=5), [0, 2, 3])

    def test_card_only_changes_shape_paths(self):
        with tempfile.TemporaryDirectory() as temp:
            directory = Path(temp)
            source, target = directory / "source.txt", directory / "target.txt"
            source.write_text("shapes dy mutau old.root bdt_dy\nbeta rateParam mutau dy 1 [0,5]\n")
            write_card(source, target, {"mutau": directory / "new.root"})
            self.assertIn(f"shapes dy mutau {(directory / 'new.root').resolve()} bdt_dy", target.read_text())
            self.assertIn("beta rateParam mutau dy 1 [0,5]", target.read_text())

    def test_shape_systematics_are_not_silently_dropped(self):
        with tempfile.TemporaryDirectory() as temp:
            source = Path(temp) / "source.txt"
            source.write_text("jes shape 1 1 -\n")
            with self.assertRaises(ValueError):
                write_card(source, Path(temp) / "out.txt", {})


if __name__ == "__main__":
    unittest.main()
