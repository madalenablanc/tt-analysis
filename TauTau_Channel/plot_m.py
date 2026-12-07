#!/usr/bin/env python3
"""Stacked TauTau data/background plots after proton processing."""

from __future__ import annotations

import argparse
import math
from pathlib import Path

import ROOT


BASE = Path("/eos/user/m/mblancco/samples_2018_tautau/final_samples")
SCRIPT_DIR = Path(__file__).resolve().parent

DEFAULT_FILES = {
    "data": BASE / "Data_2018_UL_TauTau_TauPD_merged.root",
    "qcd": BASE / "QCD_2018_UL_TauTau_TauPD_merged.root",
    "dy": BASE
    / "DY_2018_UL_TauTau_TauSel_merged_pileup_protons_TauPD.root",
    "ttjets": BASE
    / "ttjets_2018_UL_TauTau_merged_pileup_protons_TauPD.root",
    "signal": SCRIPT_DIR / "TauTau_sinal_SM_2018_july.root",
}

VARIABLES = {
    "acoplanarity": {
        "binning": (20, 0.0, 1.0),
        "title": "Acoplanarity of the central system",
    },
    "mass": {
        "binning": (10, 0.0, 1200.0),
        "title": "Invariant mass of the central system [GeV]",
    },
    "rapidity_matching": {
        "binning": (10, -2.2, 2.2),
        "title": "Rapidity matching",
    },
    "pt": {
        "binning": (10, 0.0, 600.0),
        "title": "Transverse momentum of the central system [GeV]",
    },
    "mass_difference": {
        "binning": (15, -1500.0, 200.0),
        "title": "Mass difference (CMS-PPS) [GeV]",
    },
    "rapidity": {
        "binning": (10, -2.2, 2.2),
        "title": "Rapidity of the central system",
    },
    "tau0_pt": {
        "binning": (15, 100.0, 500.0),
        "title": "Leading hadronic tau p_{T} [GeV]",
    },
    "tau1_pt": {
        "binning": (20, 100.0, 500.0),
        "title": "Subleading hadronic tau p_{T} [GeV]",
    },
    "met": {
        "binning": (20, 0.0, 300.0),
        "title": "Missing transverse momentum [GeV]",
    },
}

SAMPLE_LABELS = {
    "data": "Data (2018)",
    "qcd": "QCD (Data driven)",
    "dy": "Drell Yan",
    "ttjets": "t#bar{t}",
}

FILL_COLORS = {
    "ttjets": ROOT.TColor.GetColor("#66c2a5"),
    "qcd": ROOT.TColor.GetColor("#fc8d62"),
    "dy": ROOT.TColor.GetColor("#ffd92f"),
}

LEGEND_RIGHT = {"mass", "pt", "tau0_pt", "tau1_pt", "met"}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Create TauTau data/MC plots from the merged final samples."
    )
    parser.add_argument("--data-file", type=Path, default=DEFAULT_FILES["data"])
    parser.add_argument("--qcd-file", type=Path, default=DEFAULT_FILES["qcd"])
    parser.add_argument("--dy-file", type=Path, default=DEFAULT_FILES["dy"])
    parser.add_argument("--ttjets-file", type=Path, default=DEFAULT_FILES["ttjets"])
    parser.add_argument("--signal-file", type=Path, default=DEFAULT_FILES["signal"])
    parser.add_argument(
        "--signal-scale",
        type=float,
        default=500.0,
        help="display-only multiplier applied to the signal weight",
    )
    parser.add_argument(
        "--no-signal",
        action="store_true",
        help="make background/data plots without opening a signal file",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=SCRIPT_DIR / "plots_m",
    )
    return parser.parse_args()


def open_tree(path: Path):
    root_file = ROOT.TFile.Open(str(path))
    if not root_file or root_file.IsZombie():
        raise RuntimeError(f"Cannot open ROOT file: {path}")
    tree = root_file.Get("tree")
    if not tree:
        root_file.Close()
        raise RuntimeError(f"TTree 'tree' not found in {path}")
    return root_file, tree


def leaf_value(tree, *names: str, default: float | None = None) -> float:
    for name in names:
        leaf = tree.GetLeaf(name)
        if leaf:
            return float(leaf.GetValue(0))
    if default is not None:
        return default
    raise RuntimeError(
        f"Tree '{tree.GetName()}' has none of the required leaves: {', '.join(names)}"
    )


def proton_pair(tree, vector_protons: bool) -> tuple[float, float]:
    if not vector_protons:
        return (
            leaf_value(tree, "xi_arm1_1", default=-1.0),
            leaf_value(tree, "xi_arm2_1", default=-1.0),
        )

    xi_arm0 = -1.0
    xi_arm1 = -1.0
    arms = tree.proton_multi_arm
    xis = tree.proton_multi_xi
    if len(arms) != len(xis):
        raise RuntimeError("proton_multi_arm and proton_multi_xi lengths differ")
    for arm, xi in zip(arms, xis):
        xi = float(xi)
        if xi <= 0.0:
            continue
        if int(arm) == 0 and xi_arm0 < 0.0:
            xi_arm0 = xi
        elif int(arm) == 1 and xi_arm1 < 0.0:
            xi_arm1 = xi
    return xi_arm0, xi_arm1


def make_histograms(include_signal: bool) -> dict[str, dict[str, ROOT.TH1D]]:
    samples = ["data", "qcd", "dy", "ttjets"]
    if include_signal:
        samples.append("signal")

    histograms = {}
    for variable, config in VARIABLES.items():
        histograms[variable] = {}
        for sample in samples:
            name = f"{variable}_{sample}"
            hist = ROOT.TH1D(name, "", *config["binning"])
            hist.Sumw2()
            hist.SetDirectory(0)
            histograms[variable][sample] = hist
    return histograms


def fill_sample(
    sample: str,
    path: Path,
    histograms: dict[str, dict[str, ROOT.TH1D]],
    signal_scale: float,
    event_callback=None,
) -> dict[str, float]:
    root_file, tree = open_tree(path)
    vector_protons = sample in {"data", "qcd"}

    if vector_protons:
        missing = [
            name
            for name in ("proton_multi_arm", "proton_multi_xi")
            if not tree.GetBranch(name)
        ]
    else:
        missing = [
            name
            for name in ("xi_arm1_1", "xi_arm2_1", "weight")
            if not tree.GetBranch(name)
        ]
    if missing:
        root_file.Close()
        raise RuntimeError(f"{sample} tree is missing branches: {', '.join(missing)}")

    entries = int(tree.GetEntries())
    accepted = 0
    sum_weights = 0.0

    try:
        for index in range(entries):
            if tree.GetEntry(index) <= 0:
                raise RuntimeError(f"Failed to read {sample} event {index}")

            mass = leaf_value(tree, "sist_mass", default=-1.0)
            if mass < 0.0:
                continue

            xi_arm0, xi_arm1 = proton_pair(tree, vector_protons)
            if xi_arm0 <= 0.0 or xi_arm1 <= 0.0:
                continue

            if sample in {"data", "qcd"}:
                weight = 1.0
            else:
                weight = leaf_value(tree, "weight")
                if sample == "signal":
                    weight *= signal_scale

            rapidity = leaf_value(tree, "sist_rap")
            values = {
                "acoplanarity": leaf_value(tree, "sist_acop", "acop"),
                "mass": mass,
                "rapidity_matching": rapidity
                - 0.5 * math.log(xi_arm0 / xi_arm1),
                "pt": leaf_value(tree, "sist_pt"),
                "mass_difference": mass
                - 13_000.0 * math.sqrt(xi_arm0 * xi_arm1),
                "rapidity": rapidity,
                "tau0_pt": leaf_value(tree, "tau0_pt"),
                "tau1_pt": leaf_value(tree, "tau1_pt"),
                "met": leaf_value(tree, "met_pt"),
            }
            for variable, value in values.items():
                histograms[variable][sample].Fill(value, weight)

            if event_callback is not None:
                event_callback(values, weight)

            accepted += 1
            sum_weights += weight
    finally:
        root_file.Close()

    return {
        "input_entries": entries,
        "accepted_entries": accepted,
        "sum_weights": sum_weights,
    }


def style_histograms(histograms: dict[str, dict[str, ROOT.TH1D]]) -> None:
    for sample in ("qcd", "ttjets", "dy"):
        for variable in VARIABLES:
            hist = histograms[variable][sample]
            hist.SetFillColor(FILL_COLORS[sample])
            hist.SetLineColor(ROOT.kBlack)
            hist.SetLineWidth(1)

    for variable in VARIABLES:
        data = histograms[variable]["data"]
        data.SetMarkerStyle(20)
        data.SetMarkerSize(1.0)
        data.SetMarkerColor(ROOT.kBlack)
        data.SetLineColor(ROOT.kBlack)
        data.SetLineWidth(1)

        signal = histograms[variable].get("signal")
        if signal:
            signal.SetLineColor(ROOT.kBlack)
            signal.SetLineWidth(4)
            signal.SetLineStyle(2)
            signal.SetFillStyle(0)


def add_labels() -> None:
    cms = ROOT.TLatex()
    cms.SetNDC(True)
    cms.SetTextFont(62)
    cms.SetTextSize(0.065)
    cms.DrawLatex(0.16, 0.93, "CMS")

    status = ROOT.TLatex()
    status.SetNDC(True)
    status.SetTextFont(52)
    status.SetTextSize(0.052)
    status.DrawLatex(0.16, 0.89, "Work in progress")

    luminosity = ROOT.TLatex()
    luminosity.SetNDC(True)
    luminosity.SetTextFont(62)
    luminosity.SetTextSize(0.052)
    luminosity.SetTextAlign(31)
    luminosity.DrawLatex(0.94, 0.93, "54.9 fb^{-1} (13 TeV)")


def create_legend(variable: str):
    if variable == "mass_difference":
        legend = ROOT.TLegend(0.18, 0.55, 0.64, 0.85)
    elif variable in LEGEND_RIGHT:
        legend = ROOT.TLegend(0.52, 0.62, 0.92, 0.88)
    elif variable in {"rapidity", "rapidity_matching"}:
        legend = ROOT.TLegend(0.18, 0.55, 0.64, 0.85)
    else:
        legend = ROOT.TLegend(0.18, 0.50, 0.64, 0.80)
    legend.SetBorderSize(0)
    legend.SetFillStyle(0)
    legend.SetTextFont(42)
    legend.SetTextSize(0.042)
    legend.SetMargin(0.15)
    return legend


def signal_legend_label(scale: float) -> str:
    if scale == 1.0:
        return "Signal"
    return f"Signal (#times{scale:g})"


def draw_plot(
    variable: str,
    histograms: dict[str, dict[str, ROOT.TH1D]],
    output_dir: Path,
    signal_scale: float,
    ratio_range: tuple[float, float] = (0.55, 1.45),
    trim_to_data: bool = False,
) -> None:
    sample_hists = histograms[variable]
    data = sample_hists["data"]
    first_bin, last_bin = 1, data.GetNbinsX()
    if trim_to_data:
        occupied = [bin_index for bin_index in range(1, data.GetNbinsX() + 1)
                    if data.GetBinContent(bin_index) > 0.0]
        if occupied:
            first_bin, last_bin = occupied[0], occupied[-1]

    stack = ROOT.THStack(f"stack_{variable}", "")
    for sample in ("ttjets", "qcd", "dy"):
        stack.Add(sample_hists[sample])

    total_mc = sample_hists["qcd"].Clone(f"{variable}_total_mc")
    total_mc.Add(sample_hists["ttjets"])
    total_mc.Add(sample_hists["dy"])
    total_mc.SetDirectory(0)
    total_mc.SetFillColor(ROOT.kGray + 2)
    total_mc.SetFillStyle(3354)
    total_mc.SetMarkerSize(0)
    total_mc.SetLineWidth(0)

    canvas = ROOT.TCanvas(f"canvas_{variable}", "", 700, 800)
    main_pad = ROOT.TPad(f"{variable}_main", "", 0.0, 0.3, 1.0, 1.0)
    main_pad.SetLeftMargin(0.16)
    main_pad.SetRightMargin(0.06)
    main_pad.SetTopMargin(0.12)
    main_pad.SetBottomMargin(0.02)
    main_pad.SetTicks(1, 1)
    main_pad.Draw()

    ratio_pad = ROOT.TPad(f"{variable}_ratio_pad", "", 0.0, 0.0, 1.0, 0.3)
    ratio_pad.SetLeftMargin(0.16)
    ratio_pad.SetRightMargin(0.06)
    ratio_pad.SetTopMargin(0.02)
    ratio_pad.SetBottomMargin(0.42)
    ratio_pad.SetTicks(1, 1)
    ratio_pad.Draw()

    main_pad.cd()
    stack.Draw("hist")
    stack.GetXaxis().SetRange(first_bin, last_bin)
    stack.GetYaxis().SetTitle("Events")
    stack.GetYaxis().SetTitleSize(0.055)
    stack.GetYaxis().SetTitleOffset(1.1)
    stack.GetYaxis().SetLabelSize(0.05)
    stack.GetYaxis().SetNdivisions(5)
    stack.GetYaxis().SetMaxDigits(3)
    stack.GetXaxis().SetLabelSize(0)

    maxima = [stack.GetMaximum(), sample_hists["data"].GetMaximum()]
    signal = sample_hists.get("signal")
    if signal:
        maxima.append(signal.GetMaximum())
    stack.SetMinimum(0.0)
    stack.SetMaximum(max(maxima + [1.0]) * 1.5)

    total_mc.Draw("E2 same")
    if signal:
        signal.Draw("hist same")
    sample_hists["data"].Draw("same E")

    legend = create_legend(variable)
    legend.AddEntry(sample_hists["data"], SAMPLE_LABELS["data"], "lep")
    legend.AddEntry(sample_hists["ttjets"], SAMPLE_LABELS["ttjets"], "f")
    legend.AddEntry(sample_hists["dy"], SAMPLE_LABELS["dy"], "f")
    legend.AddEntry(sample_hists["qcd"], SAMPLE_LABELS["qcd"], "f")
    if signal:
        legend.AddEntry(signal, signal_legend_label(signal_scale), "l")
    legend.Draw()
    add_labels()

    ratio_pad.cd()
    ratio = sample_hists["data"].Clone(f"{variable}_ratio")
    ratio.SetDirectory(0)
    ratio.Divide(total_mc)
    ratio.SetTitle("")
    ratio.SetMarkerStyle(20)
    ratio.SetMarkerSize(0.8)
    ratio.SetMarkerColor(ROOT.kBlack)
    ratio.SetLineColor(ROOT.kBlack)
    ratio.GetYaxis().SetTitle("Data / Bkg")
    ratio.GetYaxis().SetTitleSize(0.12)
    ratio.GetYaxis().SetTitleOffset(0.55)
    ratio.GetYaxis().SetLabelSize(0.10)
    ratio.GetYaxis().SetNdivisions(505)
    ratio.GetYaxis().SetRangeUser(*ratio_range)
    ratio.GetXaxis().SetTitle(VARIABLES[variable]["title"])
    ratio.GetXaxis().SetTitleSize(0.10)
    ratio.GetXaxis().SetTitleOffset(1.1)
    ratio.GetXaxis().SetLabelSize(0.10)
    ratio.GetXaxis().SetNdivisions(5)
    ratio.GetXaxis().CenterTitle(True)
    ratio.GetXaxis().SetTickLength(0.08)
    ratio.GetXaxis().SetRange(first_bin, last_bin)
    ratio.Draw("E0")

    unity = ROOT.TLine(
        ratio.GetXaxis().GetBinLowEdge(first_bin),
        1.0,
        ratio.GetXaxis().GetBinUpEdge(last_bin),
        1.0,
    )
    unity.SetLineColor(ROOT.kGray + 2)
    unity.SetLineStyle(2)
    unity.SetLineWidth(2)
    unity.Draw()

    canvas.RedrawAxis()
    canvas.SaveAs(str(output_dir / f"{variable}.png"))
    canvas.SaveAs(str(output_dir / f"{variable}.pdf"))
    canvas.Close()


def write_histograms(
    histograms: dict[str, dict[str, ROOT.TH1D]], output_dir: Path
) -> None:
    output_file = ROOT.TFile.Open(str(output_dir / "plot_m_histograms.root"), "RECREATE")
    if not output_file or output_file.IsZombie():
        raise RuntimeError("Could not create plot_m_histograms.root")
    output_file.cd()
    for sample_hists in histograms.values():
        for hist in sample_hists.values():
            hist.Write()
    output_file.Close()


def main() -> None:
    args = parse_args()
    ROOT.gROOT.SetBatch(True)
    ROOT.gStyle.SetOptStat(0)
    ROOT.gStyle.SetEndErrorSize(0)
    ROOT.TH1.AddDirectory(False)

    if args.signal_scale <= 0.0:
        raise ValueError("--signal-scale must be positive")

    include_signal = not args.no_signal
    histograms = make_histograms(include_signal)
    sample_paths = {
        "data": args.data_file,
        "qcd": args.qcd_file,
        "dy": args.dy_file,
        "ttjets": args.ttjets_file,
    }
    if include_signal:
        sample_paths["signal"] = args.signal_file

    diagnostics = {}
    for sample, path in sample_paths.items():
        print(f"Processing {sample}: {path}")
        diagnostics[sample] = fill_sample(
            sample, path, histograms, args.signal_scale
        )

    print("\n=== TauTau plot yields after the double-arm proton requirement ===")
    for sample, values in diagnostics.items():
        print(
            f"{sample:8s} input={values['input_entries']:8.0f} "
            f"accepted={values['accepted_entries']:8.0f} "
            f"sumw={values['sum_weights']:14.6g}"
        )

    args.output_dir.mkdir(parents=True, exist_ok=True)
    style_histograms(histograms)
    write_histograms(histograms, args.output_dir)
    for variable in VARIABLES:
        draw_plot(variable, histograms, args.output_dir, args.signal_scale)
    print(f"Plots written to: {args.output_dir}")


if __name__ == "__main__":
    main()
