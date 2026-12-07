#!/usr/bin/env python3
"""Measure the double-arm PPS acceptance in selected TauTau data."""

from __future__ import annotations

import argparse
import math
import sys
from dataclasses import dataclass
from pathlib import Path

import ROOT


DEFAULT_DATA_FILE = Path(
    "/eos/user/m/mblancco/samples_2018_tautau/final_samples/"
    "Data_2018_UL_TauTau_TauPD_merged.root"
)
LEGACY_TAUTAU_ACCEPTANCE = 0.13
MUTAU_ACCEPTANCE = 0.245


@dataclass(frozen=True)
class AcceptanceResult:
    total: int
    neither_arm: int
    arm0_only: int
    arm1_only: int
    both_arms: int

    @property
    def acceptance(self) -> float:
        return self.both_arms / self.total if self.total else 0.0

    @property
    def statistical_uncertainty(self) -> float:
        if not self.total:
            return 0.0
        probability = self.acceptance
        return math.sqrt(probability * (1.0 - probability) / self.total)


def open_data_tree(data_file: Path):
    root_file = ROOT.TFile.Open(str(data_file))
    if not root_file or root_file.IsZombie():
        raise RuntimeError(f"Could not open TauTau data file: {data_file}")

    tree = root_file.Get("tree")
    if not tree:
        root_file.Close()
        raise RuntimeError(f"Could not find tree 'tree' in {data_file}")

    required = ("proton_multi_arm", "proton_multi_xi")
    missing = [name for name in required if not tree.GetBranch(name)]
    if missing:
        root_file.Close()
        raise RuntimeError(
            f"TauTau data tree is missing required branches: {', '.join(missing)}"
        )
    return root_file, tree


def measure_acceptance(data_file: Path, progress: bool = True) -> AcceptanceResult:
    root_file, tree = open_data_tree(data_file)
    total = int(tree.GetEntries())
    neither_arm = 0
    arm0_only = 0
    arm1_only = 0
    both_arms = 0

    try:
        for index in range(total):
            if tree.GetEntry(index) <= 0:
                raise RuntimeError(f"Failed to read event {index} from {data_file}")

            has_arm0 = False
            has_arm1 = False
            arms = tree.proton_multi_arm
            xis = tree.proton_multi_xi
            if len(arms) != len(xis):
                raise RuntimeError(
                    f"Proton arm/xi vector length mismatch at event {index}"
                )

            for arm, xi in zip(arms, xis):
                if float(xi) <= 0.0:
                    continue
                if int(arm) == 0:
                    has_arm0 = True
                elif int(arm) == 1:
                    has_arm1 = True

            if has_arm0 and has_arm1:
                both_arms += 1
            elif has_arm0:
                arm0_only += 1
            elif has_arm1:
                arm1_only += 1
            else:
                neither_arm += 1

            if progress and ((index + 1) % 100_000 == 0 or index + 1 == total):
                print(f"  acceptance: {index + 1:,}/{total:,} events")
    finally:
        root_file.Close()

    return AcceptanceResult(
        total=total,
        neither_arm=neither_arm,
        arm0_only=arm0_only,
        arm1_only=arm1_only,
        both_arms=both_arms,
    )


def print_result(data_file: Path, result: AcceptanceResult) -> None:
    if result.total <= 0:
        raise RuntimeError(f"TauTau data tree is empty: {data_file}")

    acceptance = result.acceptance
    uncertainty = result.statistical_uncertainty
    difference = acceptance - LEGACY_TAUTAU_ACCEPTANCE
    mutau_difference = acceptance - MUTAU_ACCEPTANCE

    print(f"TauTau data file: {data_file}")
    print(f"Total selected events:       {result.total:,}")
    print(f"No positive-xi proton:       {result.neither_arm:,}")
    print(f"Positive-xi proton arm 0:    {result.arm0_only:,}")
    print(f"Positive-xi proton arm 1:    {result.arm1_only:,}")
    print(f"Positive-xi protons both:    {result.both_arms:,}")
    print(
        f"Measured acceptance:         {acceptance:.8f} "
        f"+/- {uncertainty:.8f} (stat.)"
    )
    print(f"Legacy TauTau value:         {LEGACY_TAUTAU_ACCEPTANCE:.8f}")
    print(f"Measured minus legacy:       {difference:+.8f}")
    print(f"Measured MuTau value:        {MUTAU_ACCEPTANCE:.8f}")
    print(f"Measured minus MuTau:        {mutau_difference:+.8f}")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Measure the fraction of selected TauTau data events with at least "
            "one positive-xi multiRP proton in each PPS arm."
        )
    )
    parser.add_argument(
        "--data-file",
        type=Path,
        default=DEFAULT_DATA_FILE,
        help="merged phase-1 TauTau data ROOT file",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    try:
        result = measure_acceptance(args.data_file)
        print_result(args.data_file, result)
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
