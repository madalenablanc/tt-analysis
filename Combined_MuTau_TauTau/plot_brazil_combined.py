"""
Brazil plot for the combined MuTau + TauTau limit at a single mass point.

Default input matches the output of:
  bash run_combined_combine.sh

Usage:
  python3 plot_brazil_combined.py
  python3 plot_brazil_combined.py higgsCombineMyTag.AsymptoticLimits.mH120.root MyOutput
"""

import math
import sys

import ROOT

ROOT.gROOT.SetBatch(True)
ROOT.gStyle.SetOptStat(0)

DEFAULT_INPUT = "higgsCombineMuTauTauTau.AsymptoticLimits.mH120.root"
DEFAULT_OUTPUT = "Combined_MuTau_TauTau_brazil"


def read_limits(path):
    root_file = ROOT.TFile.Open(path)
    if not root_file or root_file.IsZombie():
        raise RuntimeError(f"Cannot open {path}")

    tree = root_file.Get("limit")
    if not tree:
        raise RuntimeError(f"Tree 'limit' not found in {path}")

    results = {}
    for entry in tree:
        q = getattr(entry, "quantileExpected", -1.0)
        val = getattr(entry, "limit", math.nan)
        if q < 0:
            results["obs"] = val
        elif abs(q - 0.500) < 1e-4:
            results["exp0"] = val
        elif abs(q - 0.840) < 1e-4:
            results["exp+1"] = val
        elif abs(q - 0.975) < 1e-4:
            results["exp+2"] = val
        elif abs(q - 0.160) < 1e-4:
            results["exp-1"] = val
        elif abs(q - 0.025) < 1e-4:
            results["exp-2"] = val

    root_file.Close()

    for key in ("obs", "exp0", "exp+1", "exp-1", "exp+2", "exp-2"):
        if key not in results:
            raise RuntimeError(f"Missing '{key}' in limit tree")
    return results


def make_plot(results, output_base):
    canvas = ROOT.TCanvas("c_brazil_combined", "", 900, 360)
    canvas.cd()

    pad = ROOT.gPad
    pad.SetLeftMargin(0.12)
    pad.SetRightMargin(0.06)
    pad.SetTopMargin(0.20)
    pad.SetBottomMargin(0.22)

    x_min = 20.0
    x_max = 180.0
    frame = ROOT.TH2F("frame", "", 10, x_min, x_max, 10, 0.72, 1.28)
    frame.SetStats(0)
    frame.GetXaxis().SetTitle("95% CL limit on r = #sigma / #sigma_{SM}")
    frame.GetXaxis().SetTitleSize(0.052)
    frame.GetXaxis().SetLabelSize(0.040)
    frame.GetXaxis().SetTitleOffset(1.0)
    frame.GetXaxis().SetNdivisions(508)
    frame.GetYaxis().SetNdivisions(0)
    frame.GetYaxis().SetLabelSize(0.0)
    frame.GetYaxis().SetTickLength(0.0)
    frame.Draw()

    y_center = 1.0
    band_half_height_2s = 0.08
    band_half_height_1s = 0.05

    band_2s = ROOT.TBox(results["exp-2"], y_center - band_half_height_2s,
                        results["exp+2"], y_center + band_half_height_2s)
    band_2s.SetFillColor(ROOT.kYellow)
    band_2s.SetLineColor(ROOT.kYellow)
    band_2s.Draw()

    band_1s = ROOT.TBox(results["exp-1"], y_center - band_half_height_1s,
                        results["exp+1"], y_center + band_half_height_1s)
    band_1s.SetFillColor(ROOT.kGreen + 1)
    band_1s.SetLineColor(ROOT.kGreen + 1)
    band_1s.Draw()

    expected = ROOT.TLine(results["exp0"], y_center - band_half_height_1s,
                          results["exp0"], y_center + band_half_height_1s)
    expected.SetLineColor(ROOT.kBlack)
    expected.SetLineWidth(3)
    expected.SetLineStyle(2)
    expected.Draw()

    observed = ROOT.TGraph(1)
    observed.SetPoint(0, results["obs"], y_center)
    observed.SetMarkerStyle(20)
    observed.SetMarkerSize(1.2)
    observed.SetMarkerColor(ROOT.kBlack)

    center_line = ROOT.TLine(x_min, y_center, x_max, y_center)
    center_line.SetLineColor(ROOT.kGray + 1)
    center_line.SetLineStyle(3)
    center_line.SetLineWidth(1)
    center_line.Draw()
    band_2s.Draw()
    band_1s.Draw()
    expected.Draw()
    observed.Draw("P")

    label = ROOT.TLatex()
    label.SetNDC(False)
    label.SetTextFont(42)
    label.SetTextSize(0.040)
    label.SetTextAlign(12)
    label.DrawLatex(21.5, y_center + 0.015, "Combined #mu#tau_{h} + #tau_{h}#tau_{h}")

    legend = ROOT.TLegend(0.68, 0.71, 0.91, 0.88)
    legend.SetBorderSize(0)
    legend.SetFillStyle(0)
    legend.SetTextFont(42)
    legend.SetTextSize(0.032)
    legend.SetMargin(0.18)
    legend.AddEntry(observed, "Observed", "P")
    legend.AddEntry(expected, "Expected", "L")
    legend.AddEntry(band_1s, "Expected #pm1#sigma", "F")
    legend.AddEntry(band_2s, "Expected #pm2#sigma", "F")
    legend.Draw()

    cms = ROOT.TLatex()
    cms.SetNDC(True)
    cms.SetTextFont(62)
    cms.SetTextSize(0.055)
    cms.DrawLatex(0.12, 0.93, "CMS")

    status = ROOT.TLatex()
    status.SetNDC(True)
    status.SetTextFont(52)
    status.SetTextSize(0.042)
    status.DrawLatex(0.12, 0.86, "Work in progress")

    lumi = ROOT.TLatex()
    lumi.SetNDC(True)
    lumi.SetTextFont(62)
    lumi.SetTextSize(0.045)
    lumi.SetTextAlign(31)
    lumi.DrawLatex(0.94, 0.94, "54.9 fb^{-1} (13 TeV)")

    numbers = ROOT.TLatex()
    numbers.SetNDC(False)
    numbers.SetTextFont(42)
    numbers.SetTextSize(0.032)
    numbers.SetTextAlign(12)
    numbers.DrawLatex(72.0, y_center + 0.125, f"Expected {results['exp0']:.1f}")
    numbers.DrawLatex(131.0, y_center + 0.125, f"Observed {results['obs']:.1f}")

    canvas.SaveAs(f"{output_base}.png")
    canvas.SaveAs(f"{output_base}.pdf")

    print(f"Saved {output_base}.png and {output_base}.pdf")
    print(f"Observed:        r < {results['obs']:.4f}")
    print(f"Expected median: r < {results['exp0']:.4f}")
    print(f"Expected -1sigma:r < {results['exp-1']:.4f}")
    print(f"Expected +1sigma:r < {results['exp+1']:.4f}")
    print(f"Expected -2sigma:r < {results['exp-2']:.4f}")
    print(f"Expected +2sigma:r < {results['exp+2']:.4f}")


def main():
    input_file = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_INPUT
    output_base = sys.argv[2] if len(sys.argv) > 2 else DEFAULT_OUTPUT
    results = read_limits(input_file)
    make_plot(results, output_base)


if __name__ == "__main__":
    main()
