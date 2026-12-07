#!/usr/bin/env python3
"""Apply the existing BDT using exactly the plot_m.py events and weights."""

import argparse
from array import array
import hashlib
import json
import math
from pathlib import Path
import xml.etree.ElementTree as ET

import ROOT
import plot_m


POLICY = "plot_m_double_arm_v1"
OUTPUT_NAMES = {
    "data": "TMVApp_dados.root", "qcd": "TMVApp_QCD.root",
    "dy": "TMVApp_DY.root", "ttjets": "TMVApp_ttjets.root",
    "signal": "TMVApp_sinal.root",
}
FEATURES = {
    "sist_acop": "acoplanarity", "sist_pt": "pt", "sist_mass": "mass",
    "sist_rap": "rapidity", "met_pt": "met",
    "sist_mass-sqrt(13000.0*13000.0*xi_arm1_1*xi_arm2_1)": "mass_difference",
    "sist_rap-0.5*log(xi_arm1_1/xi_arm2_1)": "rapidity_matching",
}


def make_reader(path):
    xml = ET.parse(path).getroot()
    variables = sorted(xml.findall("Variables/Variable"),
                       key=lambda item: int(item.attrib["VarIndex"]))
    if not variables or xml.findall("Spectators/Spectator"):
        raise ValueError("Expected BDT variables and no spectators")
    reader = ROOT.TMVA.Reader("!Color:!Silent")
    buffers = []
    for variable in variables:
        expression = variable.attrib["Expression"]
        key = FEATURES.get("".join(expression.split()))
        if key is None:
            raise ValueError(f"Unsupported trained variable: {expression}")
        buffer = array("f", [0.0])
        reader.AddVariable(expression, buffer)
        buffers.append((key, buffer))
    reader.BookMVA("BDT", str(path))
    return reader, buffers


def fill_bdt(reader, buffers, hist, values, weight):
    if not math.isfinite(weight):
        raise ValueError("Non-finite event weight")
    for key, buffer in buffers:
        buffer[0] = values[key]
        if not math.isfinite(buffer[0]):
            raise ValueError(f"Non-finite BDT input: {key}")
    score = float(reader.EvaluateMVA("BDT"))
    if not math.isfinite(score) or not -1.0 <= score <= 1.0:
        raise ValueError(f"Invalid BDT score: {score}")
    # ROOT puts x == xmax in overflow. Retain the endpoint in the last bin.
    hist.Fill(min(score, math.nextafter(1.0, 0.0)), weight)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for sample, path in plot_m.DEFAULT_FILES.items():
        parser.add_argument(f"--{sample}-file", type=Path, default=path)
    parser.add_argument("--weights", type=Path, default=plot_m.SCRIPT_DIR /
                        "dataset/weights/TMVAClassification_BDT.weights.xml")
    parser.add_argument("--output-dir", type=Path, default=plot_m.SCRIPT_DIR)
    parser.add_argument("--signal-scale", type=float, default=500.0,
                        help="Display only; saved signal weights stay physical")
    args = parser.parse_args()
    if not math.isfinite(args.signal_scale) or args.signal_scale <= 0:
        parser.error("--signal-scale must be finite and positive")
    ROOT.gROOT.SetBatch(True)
    ROOT.gStyle.SetOptStat(0)
    ROOT.TH1.AddDirectory(False)
    reader, buffers = make_reader(args.weights)
    kinematics = plot_m.make_histograms(True)
    bdt = {}
    audit = {"policy": POLICY, "weights": str(args.weights.resolve()),
             "weights_sha256": hashlib.sha256(args.weights.read_bytes()).hexdigest(),
             "samples": {}}
    # Complete and validate every sample before replacing any output files.
    for sample in OUTPUT_NAMES:
        path = getattr(args, f"{sample}_file")
        hist = ROOT.TH1D(f"bdt_{sample}", "", 80, -1.0, 1.0)
        hist.SetDirectory(0)
        hist.Sumw2()
        print(f"Processing {sample}: {path}", flush=True)
        diagnostics = plot_m.fill_sample(
            sample, path, kinematics, 1.0,
            event_callback=lambda values, weight: fill_bdt(
                reader, buffers, hist, values, weight),
        )
        mass = kinematics["mass"][sample]
        diagnostics.update({"input_file": str(path),
                            "mass_visible": mass.Integral(),
                            "mass_with_flow": mass.Integral(0, mass.GetNbinsX() + 1),
                            "bdt_yield": hist.Integral()})
        for key in ("mass_with_flow", "bdt_yield"):
            if not math.isclose(diagnostics[key], diagnostics["sum_weights"],
                                rel_tol=1e-9, abs_tol=1e-8):
                raise RuntimeError(f"{sample}: {key} differs from selected event yield")
        print(f"{sample}: mass visible={diagnostics['mass_visible']:.9g}, "
              f"mass incl. flow={diagnostics['mass_with_flow']:.9g}, "
              f"BDT={diagnostics['bdt_yield']:.9g}", flush=True)
        audit["samples"][sample] = diagnostics
        bdt[sample] = hist

    args.output_dir.mkdir(parents=True, exist_ok=True)
    for sample, filename in OUTPUT_NAMES.items():
        output = ROOT.TFile.Open(str(args.output_dir / filename), "RECREATE")
        if not output or output.IsZombie():
            raise RuntimeError(f"Cannot create {filename}")
        output.cd()
        bdt[sample].Write("MVA_BDT")
        ROOT.TNamed("normalization_policy", POLICY).Write()
        ROOT.TNamed("bdt_audit", json.dumps(audit)).Write()
        output.Close()
    (args.output_dir / "bdt_yields.json").write_text(json.dumps(audit, indent=2) + "\n")

    # Reuse the distribution plotting style with a wider BDT ratio panel.
    # Scaling and rebinning here happen only after saving physical histograms.
    plot_m.VARIABLES["bdt_output"] = {"title": "BDT output"}
    plot_m.LEGEND_RIGHT.add("bdt_output")
    for hist in bdt.values():
        hist.Rebin(4)
    bdt["signal"].Scale(args.signal_scale)
    plots = {"bdt_output": bdt}
    # style_histograms visits VARIABLES, so supply only the plotted variable.
    plot_m.VARIABLES = {"bdt_output": plot_m.VARIABLES["bdt_output"]}
    plot_m.style_histograms(plots)
    plot_m.draw_plot("bdt_output", plots, args.output_dir, args.signal_scale,
                     ratio_range=(0.0, 5.0), trim_to_data=True)


if __name__ == "__main__":
    main()
