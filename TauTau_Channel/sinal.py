#!/usr/bin/env python3
"""Process the 2018 exclusive TauTau signal with auditable event weights."""

from __future__ import annotations

import argparse
import math
import os
from array import array
from pathlib import Path

import ROOT


ROOT.gROOT.SetBatch(True)

BASE_DIR = Path(__file__).resolve().parent
DEFAULT_INPUT = Path(
    "/eos/cms/store/user/jjhollar/TauTau_NanoAOD_Madalena/SignalSamples/"
    "TauhTauh/GammaGammaTauTau_2018_UL_TauTau_SMandBSMweights_ntuplesfrommini.root"
)
DEFAULT_OUTPUT = BASE_DIR / "TauTau_sinal_SM_2018_july.root"
LUMINOSITY_PB = 54_900.0
GENERATED_EVENTS = 4_000_000.0
SM_BSM_INDEX = 51

XANGLE_BOUNDS = (
    (0.134, 130.0),
    (0.149, 131.0),
    (0.166, 132.0),
    (0.185, 133.0),
    (0.205, 134.0),
    (0.227, 135.0),
    (0.251, 136.0),
    (0.277, 137.0),
    (0.303, 138.0),
    (0.331, 139.0),
    (0.362, 140.0),
    (0.390, 141.0),
    (0.420, 142.0),
    (0.450, 143.0),
    (0.488, 144.0),
    (0.521, 145.0),
    (0.556, 146.0),
    (0.595, 147.0),
    (0.633, 148.0),
    (0.673, 149.0),
    (0.713, 150.0),
    (0.748, 151.0),
    (0.783, 152.0),
    (0.816, 153.0),
    (0.849, 154.0),
    (0.879, 155.0),
    (0.901, 156.0),
    (0.916, 157.0),
    (0.924, 158.0),
    (0.925, 159.0),
    (1.000, 160.0),
)

# Per-era [xmin, xmax, ymin, ymax] fiducial windows for near/far stations.
TRACK_WINDOWS = {
    "2018A": {
        0: ((2.710, 17.927, -11.589, 3.698), (2.278, 24.620, -10.898, 4.398)),
        1: ((3.000, 18.498, -11.298, 4.098), (2.420, 25.045, -10.398, 5.098)),
    },
    "2018B1": {
        0: ((2.850, 17.927, -11.589, 3.698), (2.420, 24.620, -10.798, 4.298)),
        1: ((3.000, 18.070, -11.198, 4.098), (2.420, 25.045, -10.398, 5.098)),
    },
    "2018B2": {
        0: ((2.562, 17.640, -11.098, 4.198), (2.135, 24.620, -11.398, 3.798)),
        1: ((3.000, 17.931, -10.498, 4.698), (2.279, 24.760, -10.598, 4.498)),
    },
    "2018C": {
        0: ((2.564, 17.930, -11.098, 4.198), (2.278, 24.620, -11.398, 3.698)),
        1: ((3.000, 17.931, -10.498, 4.698), (2.279, 24.760, -10.598, 4.398)),
    },
    "2018D1": {
        0: ((2.847, 17.930, -11.098, 4.098), (2.278, 24.620, -11.398, 3.698)),
        1: ((3.000, 17.931, -10.498, 4.698), (2.279, 24.760, -10.598, 4.398)),
    },
    "2018D2": {
        0: ((2.847, 17.931, -11.598, 4.498), (2.278, 24.620, -11.598, 3.398)),
        1: ((3.000, 17.931, -9.998, 4.698), (2.279, 24.760, -10.598, 3.898)),
    },
}

SCALAR_BRANCHES = (
    "tau0_id1",
    "tau0_id2",
    "tau0_id3",
    "tau1_id1",
    "tau1_id2",
    "tau1_id3",
    "tau0_pt",
    "tau1_pt",
    "tau0_charge",
    "tau1_charge",
    "tau0_eta",
    "tau1_eta",
    "tau_n",
    "tau0_phi",
    "tau1_phi",
    "tau0_mass",
    "tau1_mass",
    "tau0_energy",
    "tau1_energy",
    "tau0_decay",
    "tau1_decay",
    "sist_mass",
    "sist_acop",
    "sist_pt",
    "sist_rap",
    "met_pt",
    "met_phi",
    "jet_pt",
    "jet_eta",
    "jet_phi",
    "jet_mass",
    "jet_btag",
    "n_b_jet",
    "xi_arm1_1",
    "xi_arm1_2",
    "xi_arm2_1",
    "xi_arm2_2",
    "n_protons_arm0",
    "n_protons_arm1",
    "pps_has_arm0",
    "pps_has_arm1",
    "pps_has_both_arms",
    "xi_arm1_1_up",
    "xi_arm1_1_dw",
    "xi_arm2_1_up",
    "xi_arm2_1_dw",
    "tau0_id_sf",
    "tau1_id_sf",
    "tau_id_sf",
    "tau_id_sf_up",
    "tau_id_sf_down",
    "tau0_trigger_sf",
    "tau1_trigger_sf",
    "tau_trigger_sf",
    "tau_trigger_sf_up",
    "tau_trigger_sf_down",
    "signal_luminosity_pb",
    "signal_generated_events",
    "signal_normalization",
    "signal_sm_weight",
    "weight_sm",
    "generator_weight",
    "weight_sample",
    "event_weight",
    "weight_factor",
    "pps_efficiency_weight",
    "weight",
    "weight_tau_id_up",
    "weight_tau_id_down",
    "weight_trigger_up",
    "weight_trigger_down",
    "thx1",
    "thx2",
    "thy1",
    "thy2",
    "trackx1_1",
    "trackx1_2",
    "trackx2_1",
    "trackx2_2",
    "tracky1_1",
    "tracky1_2",
    "tracky2_1",
    "tracky2_2",
)

INPUT_BRANCHES = (
    "tau_pt",
    "tau_charge",
    "tau_id_full",
    "tau_eta",
    "tau_phi",
    "tau_energy",
    "tau_id",
    "tau_id_antimu",
    "tau_id_antie",
    "tau_id_antij",
    "tau_decay",
    "met_pt",
    "met_phi",
    "jet_pt",
    "jet_eta",
    "jet_phi",
    "jet_mass",
    "jet_btag",
    "proton_xi",
    "proton_arm",
    "proton_thx",
    "proton_thy",
    "proton_trackx1",
    "proton_trackx2",
    "proton_tracky1",
    "proton_tracky2",
    "weight_sm",
    "bsm_weights",
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Create the weighted 2018 exclusive TauTau signal tree."
    )
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--luminosity-pb", type=float, default=LUMINOSITY_PB)
    parser.add_argument("--generated-events", type=float, default=GENERATED_EVENTS)
    parser.add_argument("--sm-bsm-index", type=int, default=SM_BSM_INDEX)
    parser.add_argument("--overwrite", action="store_true")
    parser.add_argument(
        "--max-events",
        type=int,
        default=-1,
        help="process only this many entries for validation; -1 processes all",
    )
    return parser.parse_args()


def open_root(path: Path, mode: str = "READ"):
    root_file = ROOT.TFile.Open(str(path), mode)
    if not root_file or root_file.IsZombie():
        raise RuntimeError(f"Could not open ROOT file: {path}")
    return root_file


def get_object(root_file, name: str):
    obj = root_file.Get(name)
    if not obj:
        raise RuntimeError(f"Object '{name}' not found in {root_file.GetName()}")
    return obj


def clamp_hist_value(hist, value: float) -> float:
    axis = hist.GetXaxis()
    epsilon = 1e-6
    return max(axis.GetXmin() + epsilon, min(axis.GetXmax() - epsilon, value))


def trigger_sf(hist, pt: float, shift: int = 0) -> float:
    bin_index = hist.FindBin(clamp_hist_value(hist, pt))
    central = float(hist.GetBinContent(bin_index))
    if shift > 0:
        return central + float(hist.GetBinErrorUp(bin_index))
    if shift < 0:
        return central - float(hist.GetBinErrorLow(bin_index))
    return central


def tes_value(hist, decay_mode: float, shift: int = 0) -> float:
    bin_index = hist.FindBin(decay_mode)
    central = float(hist.GetBinContent(bin_index))
    error = float(hist.GetBinError(bin_index))
    if shift > 0:
        return central + error
    if shift < 0:
        return central - error
    return central


def first_proton_index(arms, target_arm: int) -> int:
    for index, arm in enumerate(arms):
        if int(arm) == target_arm:
            return index
    return -1


def proton_value(values, arms, target_arm: int, occurrence: int) -> float:
    seen = 0
    for arm, value in zip(arms, values):
        if int(arm) != target_arm:
            continue
        if seen == occurrence:
            return float(value)
        seen += 1
    return -1.0


def crossing_angle(fraction: float) -> float:
    for upper_bound, angle in XANGLE_BOUNDS:
        if fraction <= upper_bound:
            return angle
    return 160.0


def theta_x_upper(arm: int, xangle: float, xi: float) -> float:
    if arm == 0:
        pivot = 0.000247185 * xangle + 0.101599
        base = -(8.44219e-7 * xangle - 0.000100957)
        if xi < pivot:
            slope = -(1.40289e-5 * xangle - 0.00727237)
        else:
            slope = -(0.000107811 * xangle - 0.0261867)
    else:
        pivot = 0.000727859 * xangle + 0.0722653
        base = -(-4.74758e-7 * xangle + 3.0881e-5)
        if xi < pivot:
            slope = -(2.43968e-5 * xangle - 0.0085461)
        else:
            slope = -(7.19216e-5 * xangle - 0.0148267)
    return -(base + slope * (xi - pivot))


def era_for_fraction(fraction: float) -> str:
    if fraction <= 0.21:
        return "2018A"
    if fraction <= 0.29:
        return "2018B1"
    if fraction <= 0.37:
        return "2018B2"
    if fraction <= 0.50:
        return "2018C"
    if fraction <= 0.77:
        return "2018D1"
    return "2018D2"


def in_window(x_value: float, y_value: float, window) -> bool:
    xmin, xmax, ymin, ymax = window
    return xmin <= x_value <= xmax and ymin <= y_value <= ymax


def passes_track_fiducial(
    era: str,
    idx0: int,
    idx1: int,
    trackx1,
    trackx2,
    tracky1,
    tracky2,
) -> bool:
    for arm, index in ((0, idx0), (1, idx1)):
        near_window, far_window = TRACK_WINDOWS[era][arm]
        if not in_window(trackx1[index], tracky1[index], near_window):
            return False
        if not in_window(trackx2[index], tracky2[index], far_window):
            return False
    return True


def get_hist(root_file, name: str, cache: dict):
    if name not in cache:
        cache[name] = get_object(root_file, name)
    return cache[name]


def pixel_efficiency(
    era: str,
    idx0: int,
    idx1: int,
    trackx1,
    tracky1,
    radiation_file,
    matching_file,
    radiation_cache: dict,
    matching_cache: dict,
) -> float:
    efficiency = 1.0
    for arm_name, index in (("45", idx0), ("56", idx1)):
        radiation = get_hist(
            radiation_file,
            f"Pixel/2018/{era}/h{arm_name}_210_{era}_all_2D",
            radiation_cache,
        )
        matching = get_hist(
            matching_file,
            f"Pixel/2018/{era}/h{arm_name}_220_{era}_all_2D",
            matching_cache,
        )
        x_value = float(trackx1[index])
        y_value = float(tracky1[index])
        efficiency *= float(
            radiation.GetBinContent(radiation.FindBin(x_value, y_value))
        )
        efficiency *= float(
            matching.GetBinContent(matching.FindBin(x_value, y_value))
        )
    return efficiency


def load_xi_systematics():
    source = open_root(BASE_DIR / "POGCorrections/reco_charactersitics_version1.root")
    graph0 = get_object(
        source, "2018_TS1_TS2/multi rp-0/xi/g_systematics_vs_xi"
    )
    graph1 = get_object(
        source, "2018_TS1_TS2/multi rp-1/xi/g_systematics_vs_xi"
    )
    fit0 = ROOT.TF1("tautau_xi_syst_arm0", "pol20", 0.0, 10.0)
    fit1 = ROOT.TF1("tautau_xi_syst_arm1", "pol20", 0.0, 10.0)
    fit0.SetParLimits(0, -0.8, 0.1)
    fit0.SetParLimits(1, 0.1, 1.0)
    fit1.SetParLimits(0, -1.0, 0.1)
    fit1.SetParLimits(1, 0.1, 1.0)
    graph0.Fit(fit0, "Q0")
    graph1.Fit(fit1, "Q0")
    return source, fit0, fit1


def set_scalar(buffers: dict, name: str, value) -> None:
    buffers[name][0] = float(value)


def create_output_tree(output_file):
    output_file.cd()
    tree = ROOT.TTree("tree", "Weighted exclusive TauTau signal")
    scalars = {name: array("d", [0.0]) for name in SCALAR_BRANCHES}
    for name, buffer in scalars.items():
        tree.Branch(name, buffer, f"{name}/D")

    weights_bsm_sf = ROOT.std.vector("float")()
    proton_xi = ROOT.std.vector("float")()
    proton_arm = ROOT.std.vector("float")()
    tree.Branch("weights_bsm_sf", weights_bsm_sf)
    tree.Branch("proton_xi", proton_xi)
    tree.Branch("proton_arm", proton_arm)
    return tree, scalars, weights_bsm_sf, proton_xi, proton_arm


def validate_input_tree(tree) -> None:
    missing = [name for name in INPUT_BRANCHES if not tree.GetBranch(name)]
    if missing:
        raise RuntimeError(f"Signal input tree is missing: {', '.join(missing)}")


def main() -> None:
    args = parse_args()
    if args.generated_events <= 0.0:
        raise ValueError("--generated-events must be positive")
    if args.luminosity_pb <= 0.0:
        raise ValueError("--luminosity-pb must be positive")
    if args.output.exists() and not args.overwrite:
        raise RuntimeError(
            f"Output exists: {args.output}. Use --overwrite to replace it."
        )

    input_file = open_root(args.input)
    input_tree = get_object(input_file, "ntp1")
    validate_input_tree(input_tree)

    id_file = open_root(
        BASE_DIR / "TauID_SF_pt_DeepTau2017v2p1VSjet_UL2018.root"
    )
    trigger_file = open_root(
        BASE_DIR / "POGCorrections/2018UL_tauTriggerEff_DeepTau2017v2p1.root"
    )
    tes_file = open_root(BASE_DIR / "TauES_dm_DeepTau2017v2p1VSjet_UL2018.root")
    matching_file = open_root(BASE_DIR / "pixelEfficiencies_multiRP_reMiniAOD.root")
    radiation_file = open_root(
        BASE_DIR / "pixelEfficiencies_radiation_reMiniAOD.root"
    )
    xi_file, xi_syst0, xi_syst1 = load_xi_systematics()

    id_central = get_object(id_file, "VTight_cent")
    id_up = get_object(id_file, "VTight_up")
    id_down = get_object(id_file, "VTight_down")
    trigger_hist = get_object(trigger_file, "sf_ditau_VTight_dmall_fitted")
    tes_hist = get_object(tes_file, "tes")

    args.output.parent.mkdir(parents=True, exist_ok=True)
    temporary = args.output.with_name(f"{args.output.stem}.part.root")
    if temporary.exists():
        temporary.unlink()
    output_file = open_root(temporary, "RECREATE")
    output_tree, scalars, weights_bsm_sf, proton_xi_out, proton_arm_out = (
        create_output_tree(output_file)
    )

    normalization = args.luminosity_pb / args.generated_events
    total_entries = int(input_tree.GetEntries())
    entries = total_entries
    if args.max_events >= 0:
        entries = min(entries, args.max_events)
    if entries <= 0:
        raise RuntimeError("Signal input tree has no entries to process")

    cutflow_labels = (
        "all",
        "two taus",
        "tau ID/eta/dR/decay",
        "tau pT",
        "opposite sign",
        "one proton per arm",
        "theta-x fiducial",
        "track fiducial",
        "output",
    )
    cutflow_counts = [0] * len(cutflow_labels)
    cutflow_weights = [0.0] * len(cutflow_labels)
    sum_input_sm_weights = 0.0
    sum_output_weights = 0.0
    radiation_cache = {}
    matching_cache = {}

    tau0_vector = ROOT.TLorentzVector()
    tau1_vector = ROOT.TLorentzVector()

    try:
        for index in range(entries):
            if input_tree.GetEntry(index) <= 0:
                raise RuntimeError(f"Failed to read signal entry {index}")
            if index > 0 and index % 50_000 == 0:
                print(f"Processed {index:,}/{entries:,} signal entries")

            weight_sm = input_tree.weight_sm
            if len(weight_sm) == 0:
                raise RuntimeError(f"weight_sm is empty at entry {index}")
            sm_weight = float(weight_sm[0])
            if not math.isfinite(sm_weight):
                raise RuntimeError(f"Non-finite weight_sm[0] at entry {index}")
            weight_sample = normalization * sm_weight
            sum_input_sm_weights += sm_weight
            cutflow_counts[0] += 1
            cutflow_weights[0] += weight_sample

            tau_pt = input_tree.tau_pt
            tau_charge = input_tree.tau_charge
            tau_id_full = input_tree.tau_id_full
            tau_eta = input_tree.tau_eta
            tau_phi = input_tree.tau_phi
            tau_energy = input_tree.tau_energy
            tau_decay = input_tree.tau_decay
            tau_id = input_tree.tau_id
            tau_id_antie = input_tree.tau_id_antie
            tau_id_antimu = input_tree.tau_id_antimu
            tau_id_antij = input_tree.tau_id_antij
            if min(
                len(tau_pt),
                len(tau_charge),
                len(tau_id_full),
                len(tau_eta),
                len(tau_phi),
                len(tau_energy),
                len(tau_decay),
                len(tau_id),
                len(tau_id_antie),
                len(tau_id_antimu),
                len(tau_id_antij),
            ) < 2:
                continue
            cutflow_counts[1] += 1
            cutflow_weights[1] += weight_sample

            dphi = abs(float(tau_phi[0]) - float(tau_phi[1]))
            if dphi > math.pi:
                dphi = 2.0 * math.pi - dphi
            delta_eta = float(tau_eta[0]) - float(tau_eta[1])
            delta_r = math.sqrt(dphi * dphi + delta_eta * delta_eta)
            decay0 = float(tau_decay[0])
            decay1 = float(tau_decay[1])
            if not (
                float(tau_id_full[0]) > 0.5
                and float(tau_id_full[1]) > 0.5
                and abs(float(tau_eta[0])) < 2.3
                and abs(float(tau_eta[1])) < 2.3
                and delta_r > 0.5
                and int(decay0) not in {5, 6}
                and int(decay1) not in {5, 6}
            ):
                continue

            tau0_id_sf = float(id_central.Eval(float(tau_pt[0])))
            tau1_id_sf = float(id_central.Eval(float(tau_pt[1])))
            tau_id_sf = tau0_id_sf * tau1_id_sf
            tau_id_sf_up = float(id_up.Eval(float(tau_pt[0]))) * float(
                id_up.Eval(float(tau_pt[1]))
            )
            tau_id_sf_down = float(id_down.Eval(float(tau_pt[0]))) * float(
                id_down.Eval(float(tau_pt[1]))
            )
            tau0_trigger_sf = trigger_sf(trigger_hist, float(tau_pt[0]))
            tau1_trigger_sf = trigger_sf(trigger_hist, float(tau_pt[1]))
            tau_trigger_sf = tau0_trigger_sf * tau1_trigger_sf
            tau_trigger_sf_up = trigger_sf(
                trigger_hist, float(tau_pt[0]), +1
            ) * trigger_sf(trigger_hist, float(tau_pt[1]), +1)
            tau_trigger_sf_down = trigger_sf(
                trigger_hist, float(tau_pt[0]), -1
            ) * trigger_sf(trigger_hist, float(tau_pt[1]), -1)
            event_weight = weight_sample * tau_id_sf * tau_trigger_sf
            cutflow_counts[2] += 1
            cutflow_weights[2] += event_weight

            tes0 = tes_value(tes_hist, decay0)
            tes1 = tes_value(tes_hist, decay1)
            corrected_pt0 = tes0 * float(tau_pt[0])
            corrected_pt1 = tes1 * float(tau_pt[1])
            corrected_energy0 = tes0 * float(tau_energy[0])
            corrected_energy1 = tes1 * float(tau_energy[1])
            if corrected_pt0 <= 100.0 or corrected_pt1 <= 100.0:
                continue
            cutflow_counts[3] += 1
            cutflow_weights[3] += event_weight

            if float(tau_charge[0]) * float(tau_charge[1]) >= 0.0:
                continue
            cutflow_counts[4] += 1
            cutflow_weights[4] += event_weight

            arms = input_tree.proton_arm
            xis = input_tree.proton_xi
            idx0 = first_proton_index(arms, 0)
            idx1 = first_proton_index(arms, 1)
            if idx0 < 0 or idx1 < 0:
                continue
            proton_vectors = (
                input_tree.proton_thx,
                input_tree.proton_thy,
                input_tree.proton_trackx1,
                input_tree.proton_trackx2,
                input_tree.proton_tracky1,
                input_tree.proton_tracky2,
            )
            max_index = max(idx0, idx1)
            if len(xis) <= max_index or any(
                len(values) <= max_index for values in proton_vectors
            ):
                raise RuntimeError(
                    f"Inconsistent proton vector lengths at entry {index}"
                )
            xi0 = float(xis[idx0])
            xi1 = float(xis[idx1])
            if xi0 <= 0.0 or xi1 <= 0.0:
                continue
            cutflow_counts[5] += 1
            cutflow_weights[5] += event_weight

            fraction = index / total_entries
            xangle = crossing_angle(fraction)
            thx = input_tree.proton_thx
            if float(thx[idx0]) > theta_x_upper(0, xangle, xi0):
                continue
            if float(thx[idx1]) > theta_x_upper(1, xangle, xi1):
                continue
            cutflow_counts[6] += 1
            cutflow_weights[6] += event_weight

            era = era_for_fraction(fraction)
            trackx1 = input_tree.proton_trackx1
            trackx2 = input_tree.proton_trackx2
            tracky1 = input_tree.proton_tracky1
            tracky2 = input_tree.proton_tracky2
            if not passes_track_fiducial(
                era, idx0, idx1, trackx1, trackx2, tracky1, tracky2
            ):
                continue
            cutflow_counts[7] += 1
            cutflow_weights[7] += event_weight

            pps_efficiency = pixel_efficiency(
                era,
                idx0,
                idx1,
                trackx1,
                tracky1,
                radiation_file,
                matching_file,
                radiation_cache,
                matching_cache,
            )
            final_weight = event_weight * pps_efficiency
            if not math.isfinite(final_weight) or pps_efficiency < 0.0:
                raise RuntimeError(
                    f"Invalid PPS efficiency/weight at signal entry {index}"
                )

            tau0_vector.SetPtEtaPhiE(
                corrected_pt0,
                float(tau_eta[0]),
                float(tau_phi[0]),
                corrected_energy0,
            )
            tau1_vector.SetPtEtaPhiE(
                corrected_pt1,
                float(tau_eta[1]),
                float(tau_phi[1]),
                corrected_energy1,
            )
            central_system = tau0_vector + tau1_vector

            set_scalar(scalars, "tau0_id1", tau_id_antij[0])
            set_scalar(scalars, "tau0_id2", tau_id_antie[0])
            set_scalar(scalars, "tau0_id3", tau_id_antimu[0])
            set_scalar(scalars, "tau1_id1", tau_id_antij[1])
            set_scalar(scalars, "tau1_id2", tau_id_antie[1])
            set_scalar(scalars, "tau1_id3", tau_id_antimu[1])
            set_scalar(scalars, "tau0_pt", corrected_pt0)
            set_scalar(scalars, "tau1_pt", corrected_pt1)
            set_scalar(scalars, "tau0_charge", tau_charge[0])
            set_scalar(scalars, "tau1_charge", tau_charge[1])
            set_scalar(scalars, "tau0_eta", tau_eta[0])
            set_scalar(scalars, "tau1_eta", tau_eta[1])
            set_scalar(scalars, "tau_n", len(tau_pt))
            set_scalar(scalars, "tau0_phi", tau_phi[0])
            set_scalar(scalars, "tau1_phi", tau_phi[1])
            set_scalar(scalars, "tau0_mass", tau0_vector.M())
            set_scalar(scalars, "tau1_mass", tau1_vector.M())
            set_scalar(scalars, "tau0_energy", corrected_energy0)
            set_scalar(scalars, "tau1_energy", corrected_energy1)
            set_scalar(scalars, "tau0_decay", decay0)
            set_scalar(scalars, "tau1_decay", decay1)
            set_scalar(scalars, "sist_mass", central_system.M())
            set_scalar(scalars, "sist_acop", dphi / math.pi)
            set_scalar(scalars, "sist_pt", central_system.Pt())
            set_scalar(scalars, "sist_rap", central_system.Rapidity())
            met_pt = input_tree.met_pt
            met_phi = input_tree.met_phi
            if len(met_pt) == 0 or len(met_phi) == 0:
                raise RuntimeError(f"Missing MET value at signal entry {index}")
            set_scalar(scalars, "met_pt", met_pt[0])
            set_scalar(scalars, "met_phi", met_phi[0])

            jet_pt = input_tree.jet_pt
            jet_eta = input_tree.jet_eta
            jet_phi = input_tree.jet_phi
            jet_mass = input_tree.jet_mass
            jet_btag = input_tree.jet_btag
            if len(jet_pt) > 0:
                if min(len(jet_eta), len(jet_phi), len(jet_mass), len(jet_btag)) == 0:
                    raise RuntimeError(
                        f"Inconsistent jet vector lengths at signal entry {index}"
                    )
                set_scalar(scalars, "jet_pt", jet_pt[0])
                set_scalar(scalars, "jet_eta", jet_eta[0])
                set_scalar(scalars, "jet_phi", jet_phi[0])
                set_scalar(scalars, "jet_mass", jet_mass[0])
                set_scalar(scalars, "jet_btag", jet_btag[0])
            else:
                for name, value in (
                    ("jet_pt", -999.0),
                    ("jet_eta", -999.0),
                    ("jet_phi", -999.0),
                    ("jet_mass", -999.0),
                    ("jet_btag", -999.0),
                ):
                    set_scalar(scalars, name, value)
            set_scalar(
                scalars,
                "n_b_jet",
                sum(1 for score in jet_btag if float(score) > 0.4506),
            )

            set_scalar(scalars, "xi_arm1_1", xi0)
            set_scalar(scalars, "xi_arm1_2", proton_value(xis, arms, 0, 1))
            set_scalar(scalars, "xi_arm2_1", xi1)
            set_scalar(scalars, "xi_arm2_2", proton_value(xis, arms, 1, 1))
            n_arm0 = sum(1 for arm in arms if int(arm) == 0)
            n_arm1 = sum(1 for arm in arms if int(arm) == 1)
            set_scalar(scalars, "n_protons_arm0", n_arm0)
            set_scalar(scalars, "n_protons_arm1", n_arm1)
            set_scalar(scalars, "pps_has_arm0", n_arm0 > 0)
            set_scalar(scalars, "pps_has_arm1", n_arm1 > 0)
            set_scalar(scalars, "pps_has_both_arms", n_arm0 > 0 and n_arm1 > 0)
            shift0 = float(xi_syst0.Eval(xi0))
            shift1 = float(xi_syst1.Eval(xi1))
            set_scalar(scalars, "xi_arm1_1_up", xi0 + shift0)
            set_scalar(scalars, "xi_arm1_1_dw", xi0 - shift0)
            set_scalar(scalars, "xi_arm2_1_up", xi1 + shift1)
            set_scalar(scalars, "xi_arm2_1_dw", xi1 - shift1)

            set_scalar(scalars, "tau0_id_sf", tau0_id_sf)
            set_scalar(scalars, "tau1_id_sf", tau1_id_sf)
            set_scalar(scalars, "tau_id_sf", tau_id_sf)
            set_scalar(scalars, "tau_id_sf_up", tau_id_sf_up)
            set_scalar(scalars, "tau_id_sf_down", tau_id_sf_down)
            set_scalar(scalars, "tau0_trigger_sf", tau0_trigger_sf)
            set_scalar(scalars, "tau1_trigger_sf", tau1_trigger_sf)
            set_scalar(scalars, "tau_trigger_sf", tau_trigger_sf)
            set_scalar(scalars, "tau_trigger_sf_up", tau_trigger_sf_up)
            set_scalar(scalars, "tau_trigger_sf_down", tau_trigger_sf_down)
            set_scalar(scalars, "signal_luminosity_pb", args.luminosity_pb)
            set_scalar(scalars, "signal_generated_events", args.generated_events)
            set_scalar(scalars, "signal_normalization", normalization)
            set_scalar(scalars, "signal_sm_weight", sm_weight)
            set_scalar(scalars, "weight_sm", sm_weight)
            set_scalar(scalars, "generator_weight", sm_weight)
            set_scalar(scalars, "weight_sample", weight_sample)
            set_scalar(scalars, "event_weight", event_weight)
            set_scalar(scalars, "weight_factor", event_weight)
            set_scalar(scalars, "pps_efficiency_weight", pps_efficiency)
            set_scalar(scalars, "weight", final_weight)
            set_scalar(
                scalars,
                "weight_tau_id_up",
                weight_sample * tau_id_sf_up * tau_trigger_sf * pps_efficiency,
            )
            set_scalar(
                scalars,
                "weight_tau_id_down",
                weight_sample * tau_id_sf_down * tau_trigger_sf * pps_efficiency,
            )
            set_scalar(
                scalars,
                "weight_trigger_up",
                weight_sample * tau_id_sf * tau_trigger_sf_up * pps_efficiency,
            )
            set_scalar(
                scalars,
                "weight_trigger_down",
                weight_sample * tau_id_sf * tau_trigger_sf_down * pps_efficiency,
            )

            proton_thy = input_tree.proton_thy
            set_scalar(scalars, "thx1", thx[idx0])
            set_scalar(scalars, "thx2", thx[idx1])
            set_scalar(scalars, "thy1", proton_thy[idx0])
            set_scalar(scalars, "thy2", proton_thy[idx1])
            set_scalar(scalars, "trackx1_1", trackx1[idx0])
            set_scalar(scalars, "trackx1_2", trackx1[idx1])
            set_scalar(scalars, "trackx2_1", trackx2[idx0])
            set_scalar(scalars, "trackx2_2", trackx2[idx1])
            set_scalar(scalars, "tracky1_1", tracky1[idx0])
            set_scalar(scalars, "tracky1_2", tracky1[idx1])
            set_scalar(scalars, "tracky2_1", tracky2[idx0])
            set_scalar(scalars, "tracky2_2", tracky2[idx1])

            weights_bsm_sf.clear()
            bsm_weights = input_tree.bsm_weights
            if not 0 <= args.sm_bsm_index < len(bsm_weights):
                raise RuntimeError(
                    f"BSM SM index {args.sm_bsm_index} is invalid at entry {index}"
                )
            sm_reference = float(bsm_weights[args.sm_bsm_index])
            if sm_reference == 0.0:
                raise RuntimeError(f"Zero BSM SM-reference weight at entry {index}")
            for value in bsm_weights:
                weights_bsm_sf.push_back(float(value) / sm_reference)

            proton_xi_out.clear()
            proton_arm_out.clear()
            for value in xis:
                proton_xi_out.push_back(float(value))
            for value in arms:
                proton_arm_out.push_back(float(value))

            output_tree.Fill()
            cutflow_counts[8] += 1
            cutflow_weights[8] += final_weight
            sum_output_weights += final_weight

        print(f"Processed {entries:,}/{entries:,} signal entries")

        output_file.cd()
        output_tree.Write()
        output_file.Close()
        os.replace(temporary, args.output)
    except Exception:
        output_file.Close()
        if temporary.exists():
            temporary.unlink()
        raise
    finally:
        xi_file.Close()
        radiation_file.Close()
        matching_file.Close()
        tes_file.Close()
        trigger_file.Close()
        id_file.Close()
        input_file.Close()

    print("\n=== TauTau signal cutflow ===")
    for label, count, weight_sum in zip(
        cutflow_labels, cutflow_counts, cutflow_weights
    ):
        print(f"{label:28s} {count:10d} {weight_sum:16.8g}")
    print("\n=== TauTau signal normalization audit ===")
    print(f"luminosity_pb:         {args.luminosity_pb:.12g}")
    print(f"generated_events:      {args.generated_events:.12g}")
    print(f"L/N_generated:         {normalization:.12g}")
    print(f"sum input weight_sm:   {sum_input_sm_weights:.12g}")
    print(
        "implied preselection cross section: "
        f"{sum_input_sm_weights / args.generated_events:.12g} pb"
    )
    print(f"output entries:        {cutflow_counts[-1]:,}")
    print(f"sum output weight:     {sum_output_weights:.12g}")
    print(f"output:                {args.output}")


if __name__ == "__main__":
    main()
