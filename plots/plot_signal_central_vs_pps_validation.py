#!/usr/bin/env python3
"""Plot unmodified, event-by-event central/PPS pairs from preliminary signal skims.

Requires uproot, numpy, matplotlib; CMSSW and PyROOT are unnecessary.
Selection provenance: fase0_code/ttJets_fase0.cpp, plots/comparisons_new.py,
plots/plots2.py and documentation/plots.pdf (slide 3).
"""

import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import tempfile

os.environ.setdefault("MPLCONFIGDIR", str(Path(tempfile.gettempdir()) / "tau-validation-matplotlib"))
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import MultipleLocator
import numpy as np
import uproot

REPO = Path(__file__).resolve().parents[1]
SAMPLES = REPO.parent / "samples_2018_tautau" / "fase0_2"
NO_PILEUP = "ttJetscode_GammaGammaTauTau_SignalMC_SM_18UL_23k_NANOAODSIM_fase0_no_pileups.root"
PILEUP = "ttJetsCode_GammaGammaTauTau_SignalMC_SM_18UL_23k_NANOAODSIM_fase0.root"
BRANCHES = ("invariant_mass_tt_pair", "p_invariant_mass", "tt_rapidity", "p_rapidity")
SELECTION = (
    "All entries of the existing 'tree' skim; no additional cuts or weights. "
    "Producer: len(Tau_pt) >= 2 AND "
    "HLT_DoubleMediumChargedIsoPFTauHPS40_Trk1_eta2p1_Reg == 1 AND "
    "max(Proton_multiRP_xi[Proton_multiRP_arm == 0]) > 0 AND "
    "max(Proton_multiRP_xi[Proton_multiRP_arm == 1]) > 0. "
    "Select the largest xi in each arm; use tau indices 0 and 1."
)
COUNT_NOTE = (
    "Requested historical reference: 294 no-pileup events. Recovered documentation/plots.pdf "
    "slide 3 instead lists 294 original-signal events and 127 no-pileup events; "
    "updates/25_02_02.pdf records an earlier 700/508 version. "
    "The current producer reads a 25k NoPileupProtons source despite the skim's 23k filename. "
    "Counts are never adjusted to match a reference."
)


def load_sample(path, pileup):
    path = Path(path).expanduser().resolve()
    print(f"\nInput ROOT file: {path}", flush=True)
    print("TTree name: tree")
    print(f"Exact selection used: {SELECTION}")
    with uproot.open(path) as root_file:
        tree = root_file["tree"]
        if tree.classname != "TTree":
            raise ValueError(f"Expected TTree, found {tree.classname}")
        missing = set(BRANCHES) - set(tree.keys())
        if missing:
            raise ValueError(f"Missing verified branches: {sorted(missing)}")
        types = {b: tree[b].typename for b in BRANCHES}
        print(f"Verified branches: {types}")
        arrays = tree.arrays(list(BRANCHES), library="np")
        count = tree.num_entries
    for branch, values in arrays.items():
        if values.shape != (count,) or not np.all(np.isfinite(values)):
            raise ValueError(f"{branch}: non-scalar or nonfinite entries; refusing silent filtering")
    if count < 2:
        raise ValueError("At least two selected events are needed for Pearson rho")
    correlations = {}
    for name, x, y in (("mass", *BRANCHES[:2]), ("rapidity", *BRANCHES[2:])):
        if np.std(arrays[x]) == 0 or np.std(arrays[y]) == 0:
            raise ValueError(f"Undefined Pearson coefficient for {name}: constant branch")
        correlations[name] = float(np.corrcoef(arrays[x], arrays[y])[0, 1])
    print(f"Number of selected events: {count}")
    print(f"Pearson rho(M_tau_tau, M_PPS): {correlations['mass']:.10f}")
    print(f"Pearson rho(y_tau_tau, y_PPS): {correlations['rapidity']:.10f}")
    print(COUNT_NOTE)
    metadata = {
        "input_root_file": str(path), "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "tree": "tree", "branch_types": types, "selection": SELECTION,
        "pileup_protons": pileup, "selected_events": count, "pearson_rho": correlations,
        "ranges": {b: [float(arrays[b].min()), float(arrays[b].max())] for b in BRANCHES},
    }
    return arrays, metadata


def axis_ranges(samples):
    # Common ranges across samples, with padding that includes every actual event.
    ranges = {}
    for b in BRANCHES[:2]:
        lo = min(a[b].min() for a, _ in samples)
        hi = max(a[b].max() for a, _ in samples)
        padding = max(0.05 * (hi - lo), 1.0)
        ranges[b] = [max(0.0, math.floor((lo - padding) / 100) * 100),
                     math.ceil((hi + padding) / 100) * 100]
    extent = max(abs(a[b]).max() for a, _ in samples for b in BRANCHES[2:])
    extent = math.ceil(extent * 1.08 / 0.2) * 0.2
    for b in BRANCHES[2:]:
        ranges[b] = [-extent, extent]
    return ranges


def draw(arrays, metadata, kind, ranges, outdir):
    mass = kind == "mass"
    x, y = BRANCHES[:2] if mass else BRANCHES[2:]
    fig, ax = plt.subplots(figsize=(5.4, 5.3))
    fig.subplots_adjust(left=0.18, right=0.97, bottom=0.16, top=0.80)
    # One marker per TTree entry: no bin-center substitution, fits, or identity line.
    ax.scatter(arrays[x], arrays[y], s=16, color="#1764a3", alpha=0.85,
               linewidths=0, rasterized=False)
    ax.set_xlim(ranges[x])
    ax.set_ylim(ranges[y])
    ax.set_xlabel(r"Visible tau-pair mass, $M_{\tau\tau}$ [GeV]" if mass
                  else r"Visible tau-pair rapidity, $y_{\tau\tau}$", labelpad=9)
    ax.set_ylabel(r"Proton-pair mass, $M_{\mathrm{PPS}}$ [GeV]" if mass
                  else r"Proton-pair rapidity, $y_{\mathrm{PPS}}$", labelpad=9)
    ax.tick_params(which="both", direction="in", top=True, right=True)
    ax.minorticks_on()
    ax.xaxis.set_major_locator(MultipleLocator(200 if mass else 0.5))
    ax.yaxis.set_major_locator(MultipleLocator(400 if mass else 0.5))
    ax.grid(alpha=0.15, linewidth=0.6)
    ax.set_axisbelow(True)
    ax.text(0, 1.20, "CMS", transform=ax.transAxes, fontsize=18, weight="bold")
    ax.text(0, 1.115, "Work in progress", transform=ax.transAxes, fontsize=11, style="italic")
    ax.text(1, 1.20, "Simulation (13 TeV)", transform=ax.transAxes,
            ha="right", fontsize=11)
    label = "With pileup protons" if metadata["pileup_protons"] else "No pileup protons"
    ax.text(0, 1.025, label, transform=ax.transAxes, fontsize=10)
    ax.text(0.97, 0.96,
            rf"$\rho = {metadata['pearson_rho'][kind]:.3f}$" + "\n" +
            rf"$N = {metadata['selected_events']}$",
            transform=ax.transAxes, va="top", ha="right", fontsize=11,
            bbox={"facecolor": "white", "edgecolor": "none", "alpha": 0.9, "pad": 4})
    suffix = "_pileup" if metadata["pileup_protons"] else ""
    stem = f"signal_{kind}_central_vs_pps{suffix}"
    outputs = []
    for extension in ("pdf", "png"):
        destination = outdir / f"{stem}.{extension}"
        fig.savefig(destination, dpi=300, facecolor="white")
        outputs.append(str(destination))
        print(f"Output file: {destination}")
    plt.close(fig)
    return outputs


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=SAMPLES / NO_PILEUP)
    parser.add_argument("--pileup-input", type=Path,
                        help="Explicit corresponding preliminary skim with pileup protons")
    parser.add_argument("--output-dir", type=Path, default=REPO / "plots" / "signal_validation")
    parser.add_argument("--inspect-only", action="store_true")
    args = parser.parse_args()
    samples = [load_sample(args.input, False)]
    if args.pileup_input:
        samples.append(load_sample(args.pileup_input, True))
    else:
        print("Pileup plots skipped: no --pileup-input supplied.")
    if args.inspect_only:
        return
    outdir = args.output_dir.expanduser().resolve()
    planned = [outdir / f"signal_{kind}_central_vs_pps{suffix}.{extension}"
               for suffix in (["", "_pileup"] if args.pileup_input else [""])
               for kind in ("mass", "rapidity") for extension in ("pdf", "png")]
    report_path = outdir / "signal_validation_summary.json"
    existing = [str(p) for p in planned + [report_path] if p.exists()]
    if existing:
        raise FileExistsError(f"Refusing to overwrite existing outputs; use a new --output-dir: {existing}")
    outdir.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11,
                         "axes.labelsize": 12, "xtick.labelsize": 10,
                         "ytick.labelsize": 10, "pdf.fonttype": 42})
    ranges = axis_ranges(samples)
    for arrays, metadata in samples:
        metadata["outputs"] = []
        for kind in ("mass", "rapidity"):
            metadata["outputs"].extend(draw(arrays, metadata, kind, ranges, outdir))
    report = {"samples": [metadata for _, metadata in samples],
              "historical_count_note": COUNT_NOTE, "plot_axis_ranges": ranges,
              "plot_type": "event-by-event scatter, unweighted",
              "software": {"numpy": np.__version__, "uproot": uproot.__version__,
                           "matplotlib": matplotlib.__version__}}
    report_path.write_text(json.dumps(report, indent=2) + "\n")
    print(f"Output file: {report_path}")


if __name__ == "__main__":
    try:
        main()
    except (OSError, KeyError, ValueError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        sys.exit(1)
