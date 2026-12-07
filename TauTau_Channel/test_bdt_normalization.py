"""Selection/weight regression checks that do not require a ROOT installation."""

import importlib.util
import math
from pathlib import Path
import sys
import types
import unittest
from unittest.mock import patch

BASE = Path(__file__).resolve().parent


def load_module(name):
    spec = importlib.util.spec_from_file_location(name, BASE / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class Histogram:
    def __init__(self):
        self.entries = []

    def Fill(self, value, weight):
        self.entries.append((value, weight))


class Tree:
    def __init__(self, events):
        self.events = events

    def GetEntries(self):
        return len(self.events)

    def GetEntry(self, index):
        self.event = self.events[index]
        self.proton_multi_arm = self.event.get("arms", [])
        self.proton_multi_xi = self.event.get("xis", [])
        return 1

    def GetBranch(self, name):
        return True

    def GetLeaf(self, name):
        if name not in self.event:
            return None
        return types.SimpleNamespace(GetValue=lambda index: self.event[name])


class NormalizationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root = types.SimpleNamespace(TColor=types.SimpleNamespace(GetColor=lambda x: x))
        with patch.dict(sys.modules, {"ROOT": root}):
            cls.plots = load_module("plot_m")
            with patch.dict(sys.modules, {"plot_m": cls.plots}):
                cls.bdt = load_module("apply_bdt")

    def event(self, **changes):
        event = dict(sist_mass=300., sist_rap=0.2, sist_pt=40., sist_acop=0.1,
                     tau0_pt=150., tau1_pt=120., met_pt=20.,
                     xi_arm1_1=0.05, xi_arm2_1=0.06, weight=0.25,
                     arms=[0, 1], xis=[0.05, 0.06])
        event.update(changes)
        return event

    def selected(self, sample, events):
        hists = {key: {sample: Histogram()} for key in self.plots.VARIABLES}
        seen = []
        closed = []
        file = types.SimpleNamespace(Close=lambda: closed.append(True))
        with patch.object(self.plots, "open_tree", return_value=(file, Tree(events))):
            result = self.plots.fill_sample(
                sample, Path("test.root"), hists, 1.0,
                event_callback=lambda values, weight: seen.append((values, weight)))
        self.assertEqual(closed, [True])
        self.assertEqual(result["accepted_entries"], len(seen))
        self.assertEqual(hists["mass"][sample].entries,
                         [(values["mass"], weight) for values, weight in seen])
        return result, seen

    def test_data_qcd_unit_weights_and_vector_double_arm(self):
        for sample in ("data", "qcd"):
            result, seen = self.selected(sample, [
                self.event(weight=99.), self.event(arms=[0], xis=[0.05]),
                self.event(sist_mass=-1.), self.event(sist_mass=1400.)])
            self.assertEqual(result["sum_weights"], 2.)
            self.assertEqual([weight for _, weight in seen], [1., 1.])
            self.assertAlmostEqual(seen[0][0]["mass_difference"],
                                   300. - 13000. * math.sqrt(0.05 * 0.06))

    def test_mc_signed_weights_signal_physical_scale(self):
        for sample in ("dy", "ttjets", "signal"):
            result, seen = self.selected(sample, [self.event(), self.event(weight=-0.1),
                                                 self.event(xi_arm2_1=-1.)])
            self.assertAlmostEqual(result["sum_weights"], 0.15)
            self.assertEqual(len(seen), 2)

    def test_score_endpoint_and_invalid_scores(self):
        for score in (-1., 1., float("nan"), 1.1):
            reader = types.SimpleNamespace(EvaluateMVA=lambda name: score)
            hist = Histogram()
            if not math.isfinite(score) or score > 1:
                with self.assertRaises(ValueError):
                    self.bdt.fill_bdt(reader, [], hist, {}, 0.25)
            else:
                self.bdt.fill_bdt(reader, [], hist, {}, 0.25)
                value, weight = hist.entries[0]
                self.assertTrue(-1. <= value < 1.)
                self.assertEqual(weight, 0.25)


if __name__ == "__main__":
    unittest.main()
