#!/usr/bin/env python3
"""Add 2018 pileup protons to merged TauTau MC samples."""

from __future__ import annotations

import argparse
import os
import sys
from array import array
from pathlib import Path

import ROOT

from measure_proton_acceptance_tautau import (
    DEFAULT_DATA_FILE,
    LEGACY_TAUTAU_ACCEPTANCE,
    measure_acceptance,
    print_result,
)


BASE = Path("/eos/user/m/mblancco/samples_2018_tautau")
FINAL_DIR = BASE / "final_samples"
PROTON_FILE = Path(
    "/eos/cms/store/group/phys_smp/Exclusive_DiTau/"
    "proton_pool_2018/proton_pool_2018.root"
)

SAMPLES = {
    "dy": {
        "input": FINAL_DIR / "DY_2018_UL_TauTau_TauSel_merged.root",
        "output": FINAL_DIR
        / "DY_2018_UL_TauTau_TauSel_merged_pileup_protons_TauPD.root",
    },
    "ttjets": {
        "input": FINAL_DIR / "ttjets_2018_UL_TauTau_merged.root",
        "output": FINAL_DIR
        / "ttjets_2018_UL_TauTau_merged_pileup_protons_TauPD.root",
    },
    "dy_cr": {
        "input": FINAL_DIR / "DY_2018_UL_TauTau_CR_all_merged.root",
        "output": FINAL_DIR
        / "DY_2018_UL_TauTau_CR_all_merged_pileup_protons_TauPD.root",
    },
    "ttjets_cr": {
        "input": FINAL_DIR / "ttjets_2018_UL_TauTau_CR_all_merged.root",
        "output": FINAL_DIR
        / "ttjets_2018_UL_TauTau_CR_all_merged_pileup_protons_TauPD.root",
    },
}

DEFAULT_SAMPLES = ("dy", "ttjets")

# Relative rates for the four proton multiplicity topologies, conditional on
# accepting an event with at least one proton in each arm.
P11 = 0.08
P12 = 0.02
P21 = 0.02
P22 = 0.005


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Mix pileup protons into merged TauTau DY/TTJets samples. "
            "Data and QCD keep their measured proton branches and are not processed here."
        )
    )
    parser.add_argument(
        "samples",
        nargs="*",
        metavar="SAMPLE",
        help="MC samples to process; defaults to dy and ttjets",
    )
    parser.add_argument(
        "--proton-file",
        type=Path,
        default=PROTON_FILE,
        help="ROOT file containing tree/proton_arm/proton_xi",
    )
    parser.add_argument(
        "--data-file",
        type=Path,
        default=DEFAULT_DATA_FILE,
        help="merged TauTau data file used to measure double-arm proton acceptance",
    )
    parser.add_argument(
        "--proton-acceptance",
        type=float,
        help=(
            "explicit acceptance override; by default it is measured from "
            "--data-file"
        ),
    )
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="replace existing pileup-proton output files",
    )
    args = parser.parse_args()
    if not args.samples:
        args.samples = list(DEFAULT_SAMPLES)
    else:
        invalid = sorted(set(args.samples) - set(SAMPLES))
        if invalid:
            parser.error(
                f"invalid sample(s): {', '.join(invalid)} "
                f"(choose from {', '.join(sorted(SAMPLES))})"
            )
    return args


def open_root_file(path: Path, mode: str = "READ"):
    root_file = ROOT.TFile.Open(str(path), mode)
    if not root_file or root_file.IsZombie():
        raise RuntimeError(f"Could not open ROOT file: {path}")
    return root_file


def get_tree(root_file, names: tuple[str, ...] = ("tree", "tree_out")):
    for name in names:
        tree = root_file.Get(name)
        if tree:
            return tree
    raise RuntimeError(
        f"Could not find any of {names} in ROOT file {root_file.GetName()}"
    )


def require_branches(tree, names: tuple[str, ...]) -> None:
    missing = [name for name in names if not tree.GetBranch(name)]
    if missing:
        raise RuntimeError(
            f"Tree {tree.GetName()} is missing required branches: {', '.join(missing)}"
        )


class ProtonPool:
    def __init__(self, proton_file: Path):
        self.file = open_root_file(proton_file)
        self.tree = get_tree(self.file, ("tree",))
        require_branches(self.tree, ("proton_arm", "proton_xi"))
        self.entries = int(self.tree.GetEntries())
        if self.entries <= 0:
            raise RuntimeError(f"Proton pool is empty: {proton_file}")
        self.position = 0
        self._check_arms()

    def _check_arms(self) -> None:
        found = set()
        for index in range(self.entries):
            self.tree.GetEntry(index)
            found.add(int(self.tree.GetLeaf("proton_arm").GetValue()))
            if found.issuperset({0, 1}):
                return
        raise RuntimeError("Proton pool does not contain entries for both PPS arms")

    def reset(self) -> None:
        self.position = 0

    def next_for_arm(self, requested_arm: int) -> float:
        for _ in range(self.entries):
            self.tree.GetEntry(self.position)
            self.position = (self.position + 1) % self.entries
            arm = int(self.tree.GetLeaf("proton_arm").GetValue())
            if arm == requested_arm:
                return float(self.tree.GetLeaf("proton_xi").GetValue())
        raise RuntimeError(f"Could not find a proton for arm {requested_arm}")


def topology_for_event(index: int, entries: int) -> tuple[int, int]:
    total = P11 + P12 + P21 + P22
    boundaries = (
        P11 / total,
        (P11 + P12) / total,
        (P11 + P12 + P21) / total,
    )
    fraction = (index + 0.5) / entries
    if fraction < boundaries[0]:
        return 1, 1
    if fraction < boundaries[1]:
        return 1, 2
    if fraction < boundaries[2]:
        return 2, 1
    return 2, 2


def enrich_sample(
    sample: str,
    pool: ProtonPool,
    proton_acceptance: float,
    overwrite: bool,
) -> None:
    input_path = SAMPLES[sample]["input"]
    output_path = SAMPLES[sample]["output"]

    if not input_path.is_file():
        raise RuntimeError(
            f"Merged input does not exist: {input_path}\n"
            "Run merge_final_samples.sh before proton mixing."
        )
    if output_path.exists() and not overwrite:
        raise RuntimeError(
            f"Output already exists: {output_path}\n"
            "Use --overwrite only if you intentionally want to replace it."
        )

    input_file = open_root_file(input_path)
    input_tree = get_tree(input_file)
    require_branches(input_tree, ("weight", "event_weight"))
    for name in ("xi_arm1_1", "xi_arm1_2", "xi_arm2_1", "xi_arm2_2"):
        if input_tree.GetBranch(name):
            raise RuntimeError(
                f"Input {input_path} already contains {name}; refusing to mix twice"
            )

    entries = int(input_tree.GetEntries())
    if entries <= 0:
        raise RuntimeError(f"Merged input tree is empty: {input_path}")

    output_path.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = output_path.with_name(f"{output_path.stem}.part.root")
    if temporary_path.exists():
        temporary_path.unlink()

    # Clone all active input branches except weight. A new weight branch is
    # written because proton acceptance must multiply the phase-1 event_weight.
    input_tree.SetBranchStatus("*", 1)
    input_tree.SetBranchStatus("weight", 0)

    output_file = open_root_file(temporary_path, "RECREATE")
    output_file.cd()
    output_tree = input_tree.CloneTree(0)
    output_tree.SetName("tree")
    output_tree.SetTitle("TauTau phase-1 sample with mixed 2018 pileup protons")

    weight = array("d", [0.0])
    xi_arm1_1 = array("d", [-1.0])
    xi_arm1_2 = array("d", [-1.0])
    xi_arm2_1 = array("d", [-1.0])
    xi_arm2_2 = array("d", [-1.0])
    output_tree.Branch("weight", weight, "weight/D")
    output_tree.Branch("xi_arm1_1", xi_arm1_1, "xi_arm1_1/D")
    output_tree.Branch("xi_arm1_2", xi_arm1_2, "xi_arm1_2/D")
    output_tree.Branch("xi_arm2_1", xi_arm2_1, "xi_arm2_1/D")
    output_tree.Branch("xi_arm2_2", xi_arm2_2, "xi_arm2_2/D")

    event_weight_leaf = input_tree.GetLeaf("event_weight")
    pool.reset()
    input_weight_sum = 0.0
    output_weight_sum = 0.0

    try:
        for index in range(entries):
            read_status = input_tree.GetEntry(index)
            if read_status <= 0:
                raise RuntimeError(f"Failed to read event {index} from {input_path}")

            event_weight = float(event_weight_leaf.GetValue())
            weight[0] = event_weight * proton_acceptance
            input_weight_sum += event_weight
            output_weight_sum += weight[0]

            xi_arm1_1[0] = pool.next_for_arm(0)
            xi_arm1_2[0] = -1.0
            xi_arm2_1[0] = pool.next_for_arm(1)
            xi_arm2_2[0] = -1.0

            arm0_count, arm1_count = topology_for_event(index, entries)
            if arm0_count == 2:
                xi_arm1_2[0] = pool.next_for_arm(0)
            if arm1_count == 2:
                xi_arm2_2[0] = pool.next_for_arm(1)

            output_tree.Fill()
            if (index + 1) % 100_000 == 0 or index + 1 == entries:
                print(f"  {sample}: {index + 1:,}/{entries:,} events")

        output_file.cd()
        output_tree.Write()
        output_file.Close()
        input_file.Close()
        os.replace(temporary_path, output_path)
    except Exception:
        output_file.Close()
        input_file.Close()
        if temporary_path.exists():
            temporary_path.unlink()
        raise

    ratio = output_weight_sum / input_weight_sum if input_weight_sum else float("nan")
    print(f"Completed {sample}: {output_path}")
    print(f"  entries: {entries:,}")
    print(f"  sum(event_weight): {input_weight_sum:.12g}")
    print(f"  sum(weight):       {output_weight_sum:.12g}")
    print(f"  weight ratio:      {ratio:.12g} (expected {proton_acceptance})")


def main() -> int:
    args = parse_args()
    try:
        if args.proton_acceptance is None:
            acceptance_result = measure_acceptance(args.data_file)
            print_result(args.data_file, acceptance_result)
            proton_acceptance = acceptance_result.acceptance
        else:
            proton_acceptance = float(args.proton_acceptance)
            print(f"Using explicit proton acceptance: {proton_acceptance:.8f}")
            print(
                "Legacy TauTau acceptance comparison: "
                f"{proton_acceptance - LEGACY_TAUTAU_ACCEPTANCE:+.8f}"
            )

        if not 0.0 < proton_acceptance < 1.0:
            raise ValueError(
                f"Proton acceptance must be between zero and one: {proton_acceptance}"
            )

        pool = ProtonPool(args.proton_file)
        for sample in args.samples:
            enrich_sample(sample, pool, proton_acceptance, args.overwrite)
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
