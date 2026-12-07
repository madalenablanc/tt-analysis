#!/usr/bin/env python3
"""TauTau control-region plots following MuTau/plot_cr.cpp styling."""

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
    / "DY_2018_UL_TauTau_CR_all_merged_pileup_protons_TauPD.root",
    "ttjets": BASE
    / "ttjets_2018_UL_TauTau_CR_all_merged_pileup_protons_TauPD.root",
}

VARIABLES = {
    "acoplanarity": "Acoplanarity of the central system",
    "mass": "Invariant mass of the central system [GeV]",
    "rapidity": "Rapidity of the central system",
    "pt": "Transverse momentum of the central system [GeV]",
}

# Binning follows the established TauTau reference CR figure. The mass
# observable is the visible mass in the DY CR and sist_mass in the TT/QCD CRs.
CR_CONFIG = {
    "DY": {
        "label": "DY CR",
        "stack": ("qcd", "ttjets", "dy"),
        "legend": ("dy", "qcd", "ttjets"),
        "bins": {
            "acoplanarity": (5, 0.0, 0.25),
            "mass": (6, 70.0, 100.0),
            "rapidity": (5, -2.0, 2.0),
            "pt": (10, 200.0, 350.0),
        },
    },
    "TT": {
        "label": "t#bar{t} CR",
        "stack": ("qcd", "dy", "ttjets"),
        "legend": ("ttjets", "qcd", "dy"),
        "bins": {
            "acoplanarity": (10, 0.5, 1.0),
            "mass": (7, 200.0, 650.0),
            "rapidity": (10, -2.0, 2.0),
            "pt": (5, 0.0, 200.0),
        },
    },
    "QCD": {
        "label": "QCD CR",
        "stack": ("dy", "ttjets", "qcd"),
        "legend": ("qcd", "dy", "ttjets"),
        "bins": {
            "acoplanarity": (6, 0.8, 1.0),
            "mass": (8, 200.0, 300.0),
            "rapidity": (10, -2.0, 2.0),
            "pt": (4, 0.0, 80.0),
        },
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


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Create TauTau DY, ttbar, and QCD control-region plots."
    )
    parser.add_argument("--data-file", type=Path, default=DEFAULT_FILES["data"])
    parser.add_argument("--qcd-file", type=Path, default=DEFAULT_FILES["qcd"])
    parser.add_argument("--dy-file", type=Path, default=DEFAULT_FILES["dy"])
    parser.add_argument(
        "--ttjets-file", type=Path, default=DEFAULT_FILES["ttjets"]
    )
    parser.add_argument(
        "--output-dir", type=Path, default=SCRIPT_DIR / "output_plots_cr"
    )
    parser.add_argument(
        "--no-combined",
        action="store_true",
        help="skip the optional matplotlib 3x4 summary figure",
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
        f"Tree '{tree.GetName()}' has none of: {', '.join(names)}"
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


def visible_mass(tree) -> float:
    pt0 = leaf_value(tree, "tau0_pt")
    pt1 = leaf_value(tree, "tau1_pt")
    eta0 = leaf_value(tree, "tau0_eta")
    eta1 = leaf_value(tree, "tau1_eta")
    phi0 = leaf_value(tree, "tau0_phi")
    phi1 = leaf_value(tree, "tau1_phi")
    delta_phi = abs(phi1 - phi0)
    if delta_phi > math.pi:
        delta_phi = 2.0 * math.pi - delta_phi
    mass_squared = 2.0 * pt0 * pt1 * (
        math.cosh(eta1 - eta0) - math.cos(delta_phi)
    )
    return math.sqrt(max(0.0, mass_squared))


def selected_regions(
    mass: float,
    acoplanarity: float,
    ditau_pt: float,
    n_b_jets: int,
    tau0_eta: float,
    tau1_eta: float,
) -> dict[str, bool]:
    if abs(tau0_eta) >= 2.4 or abs(tau1_eta) >= 2.4:
        return {region: False for region in CR_CONFIG}

    return {
        "DY": (
            40.0 <= mass <= 100.0
            and acoplanarity < 0.3
            and n_b_jets == 0
        ),
        "TT": (
            200.0 <= mass <= 650.0
            and acoplanarity > 0.5
            and ditau_pt < 125.0
            and n_b_jets >= 1
        ),
        "QCD": (
            100.0 <= mass <= 300.0
            and acoplanarity > 0.8
            and ditau_pt < 75.0
            and n_b_jets == 0
        ),
    }


def make_histograms() -> dict[str, dict[str, dict[str, ROOT.TH1D]]]:
    histograms = {}
    for region, config in CR_CONFIG.items():
        histograms[region] = {}
        for variable, binning in config["bins"].items():
            histograms[region][variable] = {}
            for sample in ("data", "dy", "qcd", "ttjets"):
                hist = ROOT.TH1D(
                    f"{region}_{variable}_{sample}", "", *binning
                )
                hist.Sumw2()
                hist.SetDirectory(0)
                histograms[region][variable][sample] = hist
    return histograms


def validate_sample_schema(tree, sample: str) -> None:
    common = (
        "sist_mass",
        "sist_acop",
        "sist_pt",
        "sist_rap",
        "n_b_jet",
        "tau0_pt",
        "tau1_pt",
        "tau0_eta",
        "tau1_eta",
        "tau0_phi",
        "tau1_phi",
        "tau0_charge",
        "tau1_charge",
    )
    proton = (
        ("proton_multi_arm", "proton_multi_xi")
        if sample in {"data", "qcd"}
        else ("xi_arm1_1", "xi_arm2_1", "weight")
    )
    missing = [name for name in common + proton if not tree.GetBranch(name)]
    if missing:
        raise RuntimeError(
            f"{sample} tree is missing required branches: {', '.join(missing)}"
        )


def fill_sample(
    sample: str,
    path: Path,
    histograms: dict[str, dict[str, dict[str, ROOT.TH1D]]],
) -> dict[str, float]:
    root_file, tree = open_tree(path)
    validate_sample_schema(tree, sample)
    entries = int(tree.GetEntries())
    double_arm = 0
    selected = {region: 0 for region in CR_CONFIG}
    sum_weights = {region: 0.0 for region in CR_CONFIG}

    try:
        for index in range(entries):
            if tree.GetEntry(index) <= 0:
                raise RuntimeError(f"Failed to read {sample} event {index}")

            # The OS data used for DY/ttbar must match the proton-tagged MC
            # normalization. Keep the SS QCD estimate inclusive to retain its
            # data-driven statistics.
            xi0, xi1 = proton_pair(tree, sample in {"data", "qcd"})
            if xi0 > 0.0 and xi1 > 0.0:
                double_arm += 1
            if sample == "data" and (xi0 <= 0.0 or xi1 <= 0.0):
                continue

            charge_product = leaf_value(tree, "tau0_charge") * leaf_value(
                tree, "tau1_charge"
            )
            if sample == "data" and charge_product >= 0.0:
                continue
            if sample == "qcd" and charge_product <= 0.0:
                continue

            central_mass = leaf_value(tree, "sist_mass", default=-1.0)
            if central_mass < 0.0:
                continue
            tau_mass = visible_mass(tree)
            acoplanarity = leaf_value(tree, "sist_acop", "acop")
            ditau_pt = leaf_value(tree, "sist_pt")
            rapidity = leaf_value(tree, "sist_rap")
            n_b_jets = int(leaf_value(tree, "n_b_jet"))
            tau0_eta = leaf_value(tree, "tau0_eta")
            tau1_eta = leaf_value(tree, "tau1_eta")
            regions = selected_regions(
                tau_mass,
                acoplanarity,
                ditau_pt,
                n_b_jets,
                tau0_eta,
                tau1_eta,
            )
            weight = (
                1.0
                if sample in {"data", "qcd"}
                else leaf_value(tree, "weight")
            )

            for region, passes in regions.items():
                if not passes:
                    continue

                # OS data provide DY/TT observations. SS data provide the QCD
                # estimate in every region and the observations in the QCD CR.
                if sample == "data" and region == "QCD":
                    continue
                if sample in {"dy", "ttjets"}:
                    requires_ss = region == "QCD"
                    if requires_ss and charge_product <= 0.0:
                        continue
                    if not requires_ss and charge_product >= 0.0:
                        continue

                values = {
                    "acoplanarity": acoplanarity,
                    "mass": tau_mass if region == "DY" else central_mass,
                    "rapidity": rapidity,
                    "pt": ditau_pt,
                }

                if sample == "qcd" and region == "QCD":
                    for variable, value in values.items():
                        histograms[region][variable]["data"].Fill(value, weight)

                for variable, value in values.items():
                    histograms[region][variable][sample].Fill(value, weight)
                selected[region] += 1
                sum_weights[region] += weight
    finally:
        root_file.Close()

    result = {"input": float(entries), "double_arm": float(double_arm)}
    for region in CR_CONFIG:
        result[f"{region}_events"] = float(selected[region])
        result[f"{region}_sumw"] = sum_weights[region]
    return result


def add_labels() -> None:
    cms = ROOT.TLatex()
    cms.SetNDC(True)
    cms.SetTextFont(62)
    cms.SetTextSize(0.062)
    cms.DrawLatex(0.16, 0.93, "CMS")

    status = ROOT.TLatex()
    status.SetNDC(True)
    status.SetTextFont(52)
    status.SetTextSize(0.048)
    status.DrawLatex(0.16, 0.885, "Work in progress")

    luminosity = ROOT.TLatex()
    luminosity.SetNDC(True)
    luminosity.SetTextFont(62)
    luminosity.SetTextSize(0.048)
    luminosity.SetTextAlign(31)
    luminosity.DrawLatex(0.94, 0.93, "54.9 fb^{-1} (13 TeV)")


def make_total(histograms, region: str, variable: str):
    total = histograms[region][variable]["qcd"].Clone(
        f"{region}_{variable}_total"
    )
    total.Add(histograms[region][variable]["dy"])
    total.Add(histograms[region][variable]["ttjets"])
    total.SetDirectory(0)
    return total


def draw_plot(region: str, variable: str, histograms, output_dir: Path) -> None:
    sample_hists = histograms[region][variable]
    config = CR_CONFIG[region]

    stack = ROOT.THStack(f"stack_{region}_{variable}", "")
    for sample in config["stack"]:
        hist = sample_hists[sample]
        hist.SetFillColor(FILL_COLORS[sample])
        hist.SetLineColor(ROOT.kBlack)
        hist.SetLineWidth(1)
        stack.Add(hist)

    data = sample_hists["data"]
    data.SetMarkerStyle(2)
    data.SetMarkerSize(0.8)
    data.SetMarkerColor(ROOT.kBlack)
    data.SetLineColor(ROOT.kBlack)

    total = make_total(histograms, region, variable)
    total.SetFillColor(ROOT.kGray + 2)
    total.SetFillStyle(3354)
    total.SetMarkerSize(0)
    total.SetLineWidth(0)

    canvas_name = f"canvas_{region}_{variable}"
    canvas = ROOT.TCanvas(canvas_name, "", 700, 800)
    main_pad = ROOT.TPad(f"{canvas_name}_main", "", 0.0, 0.3, 1.0, 1.0)
    main_pad.SetLeftMargin(0.16)
    main_pad.SetRightMargin(0.06)
    main_pad.SetTopMargin(0.12)
    main_pad.SetBottomMargin(0.02)
    main_pad.SetTicks(1, 1)
    main_pad.Draw()

    ratio_pad = ROOT.TPad(f"{canvas_name}_ratio", "", 0.0, 0.0, 1.0, 0.3)
    ratio_pad.SetLeftMargin(0.16)
    ratio_pad.SetRightMargin(0.06)
    ratio_pad.SetTopMargin(0.02)
    ratio_pad.SetBottomMargin(0.42)
    ratio_pad.SetTicks(1, 1)
    ratio_pad.Draw()

    main_pad.cd()
    stack.Draw("hist")
    stack.SetMinimum(0.0)
    stack.SetMaximum(max(stack.GetMaximum(), data.GetMaximum(), 1.0) * 1.5)
    stack.GetYaxis().SetTitle("Events")
    stack.GetYaxis().SetTitleSize(0.055)
    stack.GetYaxis().SetTitleOffset(1.1)
    stack.GetYaxis().SetLabelSize(0.05)
    stack.GetYaxis().SetNdivisions(5)
    stack.GetYaxis().SetMaxDigits(3)
    stack.GetXaxis().SetLabelSize(0)
    total.Draw("E2 same")
    data.Draw("E same")

    if variable == "acoplanarity":
        legend = ROOT.TLegend(0.20, 0.47, 0.45, 0.77)
    else:
        legend = ROOT.TLegend(0.65, 0.55, 0.90, 0.85)
    legend.SetBorderSize(0)
    legend.SetFillStyle(0)
    legend.SetTextFont(42)
    legend.SetTextSize(0.040)
    legend.AddEntry(data, SAMPLE_LABELS["data"], "lep")
    for sample in config["legend"]:
        legend.AddEntry(sample_hists[sample], SAMPLE_LABELS[sample], "f")
    legend.Draw()

    add_labels()
    region_label = ROOT.TLatex()
    region_label.SetNDC(True)
    region_label.SetTextFont(62)
    region_label.SetTextSize(0.045)
    region_label.DrawLatex(0.17, 0.80, config["label"])

    ratio_pad.cd()
    ratio = data.Clone(f"ratio_{region}_{variable}")
    ratio.SetDirectory(0)
    ratio.SetTitle("")
    ratio.SetMarkerStyle(2)
    ratio.SetMarkerSize(0.8)
    ratio.SetLineColor(ROOT.kBlack)
    ratio.GetYaxis().SetTitle("Data/Simulation")
    ratio.GetYaxis().SetTitleSize(0.12)
    ratio.GetYaxis().SetTitleOffset(0.55)
    ratio.GetYaxis().SetLabelSize(0.10)
    ratio.GetYaxis().SetNdivisions(505)
    ratio.GetXaxis().SetTitle(VARIABLES[variable])
    ratio.GetXaxis().SetTitleSize(0.10)
    ratio.GetXaxis().SetTitleOffset(1.1)
    ratio.GetXaxis().SetLabelSize(0.10)
    ratio.GetXaxis().SetNdivisions(5)
    ratio.GetXaxis().CenterTitle(True)
    ratio.GetXaxis().SetTickLength(0.08)

    # Do not create meaningless ratios for empty or negative weighted MC bins.
    # The y-axis remains automatic, but pathological bins no longer dominate it.
    for bin_index in range(1, ratio.GetNbinsX() + 1):
        mc_content = total.GetBinContent(bin_index)
        data_content = data.GetBinContent(bin_index)
        if mc_content > 0.0:
            ratio.SetBinContent(bin_index, data_content / mc_content)
            ratio.SetBinError(
                bin_index, data.GetBinError(bin_index) / mc_content
            )
        else:
            ratio.SetBinContent(bin_index, 0.0)
            ratio.SetBinError(bin_index, 0.0)

    ratio.Draw("E0")
    unity = ROOT.TLine(
        ratio.GetXaxis().GetXmin(),
        1.0,
        ratio.GetXaxis().GetXmax(),
        1.0,
    )
    unity.SetLineColor(ROOT.kGray + 2)
    unity.SetLineStyle(2)
    unity.SetLineWidth(2)
    unity.Draw()

    output_base = output_dir / f"{region}_CR_{variable}"
    canvas.SaveAs(str(output_base.with_suffix(".png")))
    canvas.SaveAs(str(output_base.with_suffix(".pdf")))
    canvas.Close()


def write_histograms(histograms, output_dir: Path) -> None:
    output_file = ROOT.TFile.Open(
        str(output_dir / "control_region_histograms.root"), "RECREATE"
    )
    if not output_file or output_file.IsZombie():
        raise RuntimeError("Could not create control_region_histograms.root")
    output_file.cd()
    for region_hists in histograms.values():
        for variable_hists in region_hists.values():
            for hist in variable_hists.values():
                hist.Write()
    output_file.Close()


def combine_plots(output_dir: Path) -> None:
    try:
        import matplotlib.image as mpimg
        import matplotlib.pyplot as plt
    except ImportError as exc:
        print(f"Skipping combined figure: {exc}")
        return

    regions = ("DY", "TT", "QCD")
    variables = tuple(VARIABLES)
    figure, axes = plt.subplots(3, 4, figsize=(22, 16))
    for row, region in enumerate(regions):
        for column, variable in enumerate(variables):
            path = output_dir / f"{region}_CR_{variable}.png"
            axes[row, column].imshow(mpimg.imread(path))
            axes[row, column].axis("off")
            if row == 0:
                axes[row, column].set_title(VARIABLES[variable], fontsize=11)
    figure.suptitle(
        "TauTau control regions: DY (top), ttbar (middle), QCD (bottom)",
        fontsize=14,
        y=0.99,
    )
    figure.tight_layout(rect=(0.08, 0.01, 0.99, 0.97))
    figure.subplots_adjust(hspace=0.04, wspace=0.04, left=0.08)
    for row, region in enumerate(regions):
        row_position = axes[row, 0].get_position()
        figure.text(
            0.025,
            row_position.y0 + row_position.height / 2.0,
            CR_CONFIG[region]["label"].replace("#bar{t}", "ttbar"),
            fontsize=12,
            fontweight="bold",
            rotation=90,
            va="center",
            ha="center",
        )
    figure.savefig(
        output_dir / "combined_control_regions.png",
        dpi=200,
        bbox_inches="tight",
        facecolor="white",
    )
    figure.savefig(
        output_dir / "combined_control_regions.pdf",
        bbox_inches="tight",
        facecolor="white",
    )
    plt.close(figure)


def main() -> None:
    args = parse_args()
    ROOT.gROOT.SetBatch(True)
    ROOT.gStyle.SetOptStat(0)
    ROOT.gStyle.SetEndErrorSize(0)
    ROOT.TH1.AddDirectory(False)

    histograms = make_histograms()
    sample_paths = {
        "data": args.data_file,
        "qcd": args.qcd_file,
        "dy": args.dy_file,
        "ttjets": args.ttjets_file,
    }
    diagnostics = {}
    for sample, path in sample_paths.items():
        print(f"Processing {sample}: {path}")
        diagnostics[sample] = fill_sample(sample, path, histograms)

    print("\n=== TauTau control-region yields after CR selection ===")
    for sample, values in diagnostics.items():
        print(
            f"{sample:8s} input={values['input']:8.0f} "
            f"double-arm diagnostic={values['double_arm']:8.0f}"
        )
        for region in CR_CONFIG:
            print(
                f"  {region:3s}: events={values[f'{region}_events']:8.0f} "
                f"sumw={values[f'{region}_sumw']:12.6g}"
            )

    args.output_dir.mkdir(parents=True, exist_ok=True)
    write_histograms(histograms, args.output_dir)
    for region in CR_CONFIG:
        for variable in VARIABLES:
            draw_plot(region, variable, histograms, args.output_dir)
    if not args.no_combined:
        combine_plots(args.output_dir)
    print(f"Plots written to: {args.output_dir}")


if __name__ == "__main__":
    main()
