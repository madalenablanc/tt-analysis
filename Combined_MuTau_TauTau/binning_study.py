#!/usr/bin/env python3
"""Prepare isolated MuTau binning variants and compare MuTau/combined fits.

Requires PyROOT; --run also requires text2workspace.py and combine.
No training, normalization changes, or overwriting of baseline inputs.
"""

import argparse
from array import array
import csv
import hashlib
import json
import math
from pathlib import Path
import shutil
import subprocess
import sys

BASE = Path(__file__).resolve().parent
REPO = BASE.parent
PROCESSES = ("data", "dy", "qcd", "ttjets", "sinal")


def grouped_edges(edges, factor):
    """Merge adjacent bins, retaining the last partial group and full range."""
    selected = list(edges[::factor])
    if selected[-1] != edges[-1]:
        selected.append(edges[-1])
    return selected


def supported_edges(edges, templates, min_neff=1.0, required=("dy", "qcd"), min_total=0.0):
    """Merge from high score using DY/QCD only, never data or signal.

    templates maps process -> (bin sums of weights, bin sums of squared weights).
    Every group requires positive yield, nonzero variance and effective count
    sumw**2/sumw2 >= min_neff in BOTH DY and QCD. Any residual low-score group is
    merged into its neighbor. A cancellation that breaks support triggers an
    additional merge. Fail if the full range cannot satisfy the rule.
    """
    n = len(edges) - 1
    if min_neff <= 0 or not math.isfinite(min_neff):
        raise ValueError("min_neff must be finite and positive")
    if not math.isfinite(min_total) or min_total < 0:
        raise ValueError("min_total must be finite and nonnegative")
    if any(len(w) != n or len(v) != n for w, v in templates.values()):
        raise ValueError("Template lengths do not match edges")

    def valid(lo, hi):
        for name in required:
            weights, variances = templates[name]
            total, variance = sum(weights[lo:hi]), sum(variances[lo:hi])
            if total <= 0 or variance <= 0 or total * total / variance < min_neff:
                return False
        return sum(sum(weights[lo:hi]) for weights, _ in templates.values()) >= min_total

    descending = [n]
    hi = n
    for lo in range(n - 1, -1, -1):
        if valid(lo, hi):
            descending.append(lo)
            hi = lo
    if descending[-1] != 0:
        if len(descending) == 1:
            raise ValueError("DY/QCD support rule cannot be met even in one bin")
        descending[-1] = 0
    indices = sorted(descending)
    while len(indices) > 2 and not valid(indices[0], indices[1]):
        del indices[1]
    if not valid(indices[0], indices[1]):
        raise ValueError("Low-score remainder prevents a supported partition")
    return [edges[i] for i in indices]


def read_histograms(path):
    import ROOT
    file = ROOT.TFile.Open(str(path))
    if not file or file.IsZombie():
        raise RuntimeError(f"Cannot open {path}")
    histograms = {}
    try:
        for process in PROCESSES:
            hist = file.Get(f"bdt_{process}")
            if not hist or not hist.InheritsFrom("TH1") or hist.GetDimension() != 1:
                raise RuntimeError(f"Missing 1D bdt_{process} in {path}")
            hist.SetDirectory(0)
            histograms[process] = hist
    finally:
        file.Close()
    reference = axis_edges(histograms["data"])
    for name, hist in histograms.items():
        if axis_edges(hist) != reference:
            raise ValueError(f"{name} has different BDT edges")
        for i in range(hist.GetNbinsX() + 2):
            if not all(math.isfinite(v) for v in (hist.GetBinContent(i), hist.GetBinError(i))):
                raise ValueError(f"Non-finite {name} bin {i}")
    return histograms


def axis_edges(hist):
    return [hist.GetXaxis().GetBinLowEdge(i) for i in range(1, hist.GetNbinsX() + 2)]


def bin_report(histograms):
    rows = []
    edges = axis_edges(histograms["data"])
    for i in range(1, len(edges)):
        row = {"bin": i, "low": edges[i - 1], "high": edges[i]}
        for name, hist in histograms.items():
            value, error = hist.GetBinContent(i), hist.GetBinError(i)
            row[name] = value
            row[f"{name}_error"] = error
            row[f"{name}_neff"] = value * value / error**2 if error > 0 else None
        rows.append(row)
    return rows


def rebin_write(histograms, edges, path):
    import ROOT
    output_hists = {}
    for name, hist in histograms.items():
        rebinned = hist.Rebin(len(edges) - 1, f"bdt_{name}", array("d", edges))
        rebinned.SetDirectory(0)
        for measure in (lambda h: h.Integral(0, h.GetNbinsX() + 1),
                        lambda h: sum(h.GetBinError(i)**2 for i in range(h.GetNbinsX() + 2))):
            if not math.isclose(measure(hist), measure(rebinned), rel_tol=1e-9, abs_tol=1e-8):
                raise RuntimeError(f"Rebinning changed {name} yield or variance")
        output_hists[name] = rebinned
    file = ROOT.TFile.Open(str(path), "RECREATE")
    if not file or file.IsZombie():
        raise RuntimeError(f"Cannot create {path}")
    file.cd()
    for hist in output_hists.values():
        hist.Write()
    file.Close()
    return output_hists


def write_card(source, target, shape_paths):
    lines = []
    for line in source.read_text().splitlines():
        fields = line.split()
        # Current cards have only normalization and automatic statistical nuisances.
        # Do not silently create an incomplete variant if shape nuisances are added.
        if len(fields) > 1 and fields[1].startswith("shape"):
            raise ValueError(f"Shape-systematic rebinning is not implemented: {line}")
        if fields and fields[0] == "shapes":
            if len(fields) != 5 or fields[2] not in shape_paths:
                raise ValueError(f"Unsupported shapes directive: {line}")
            fields[3] = str(shape_paths[fields[2]].resolve())
            line = " ".join(fields)
        lines.append(line)
    target.write_text("\n".join(lines) + "\n")


def command_log(command, cwd, log):
    print(f"Running in {cwd}: {' '.join(command)}", flush=True)
    with log.open("w") as handle:
        result = subprocess.run(command, cwd=cwd, stdout=handle, stderr=subprocess.STDOUT)
    return result.returncode


def root_limits(path):
    import ROOT
    file = ROOT.TFile.Open(str(path))
    if not file or file.IsZombie():
        return {}
    values = {}
    tree = file.Get("limit")
    if tree:
        for row in tree:
            q = float(row.quantileExpected)
            key = "observed" if q < 0 else min(
                (("minus2", .025), ("minus1", .16), ("expected", .5),
                 ("plus1", .84), ("plus2", .975)), key=lambda pair: abs(pair[1] - q))[0]
            values[key] = float(row.limit)
    file.Close()
    return values


def run_fits(directory, channel):
    import ROOT
    work = directory / channel
    work.mkdir(exist_ok=True)
    row = {"variant": directory.name, "channel": channel}
    commands = [
        ("workspace", ["text2workspace.py", str(directory / f"{channel}.txt"), "-o", "workspace.root", "-m", "120"]),
        ("limits", ["combine", "-M", "AsymptoticLimits", "workspace.root", "-m", "120", "-n", "Study", "--cl", "0.95"]),
        ("fit", ["combine", "-M", "FitDiagnostics", "workspace.root", "-m", "120", "-n", "Study",
                 "--rMin", "0", "--rMax", "1000", "--robustFit", "1", "--cminDefaultMinimizerStrategy", "1"]),
        ("sig_obs", ["combine", "-M", "Significance", "workspace.root", "-m", "120", "-n", "StudyObs"]),
        ("sig_exp", ["combine", "-M", "Significance", "workspace.root", "-m", "120", "-n", "StudyExp", "-t", "-1", "--expectSignal", "1"]),
    ]
    for stage, command in commands:
        code = command_log(command, work, work / f"{stage}.log")
        row[f"{stage}_exit"] = code
        if stage == "workspace" and code:
            return row
    row.update(root_limits(work / "higgsCombineStudy.AsymptoticLimits.mH120.root"))
    for key, tag in (("sig_obs", "StudyObs"), ("sig_exp", "StudyExp")):
        result = root_limits(work / f"higgsCombine{tag}.Significance.mH120.root")
        row[key] = next(iter(result.values()), None)
    fitfile = ROOT.TFile.Open(str(work / "fitDiagnosticsStudy.root"))
    if fitfile and not fitfile.IsZombie():
        background_fit = fitfile.Get("fit_b")
        if background_fit:
            row["background_fit_status"] = background_fit.status()
            row["background_covariance_quality"] = background_fit.covQual()
        fit = fitfile.Get("fit_s")
        if fit:
            row.update(fit_status=fit.status(), covariance_quality=fit.covQual(), edm=fit.edm())
            parameters = fit.floatParsFinal()
            row["r_hat"] = parameters.find("r").getVal()
            boundaries = []
            for i in range(parameters.getSize()):
                par = parameters.at(i)
                if par.GetName().startswith("beta_"):
                    row[par.GetName()] = par.getVal()
                    if min(abs(par.getVal() - par.getMin()), abs(par.getVal() - par.getMax())) < 1e-4:
                        boundaries.append(par.GetName())
            row["boundary_parameters"] = ",".join(boundaries)
        fitfile.Close()
    warnings = []
    for log in work.glob("*.log"):
        for line in log.read_text().splitlines():
            if any(token in line.lower() for token in ("warning", "failed", "error in", "forced positive")):
                warnings.append(f"{log.name}: {line.strip()}")
    row["warnings"] = " | ".join(warnings)
    row["fit_valid"] = (row.get("fit_status") == 0 and row.get("covariance_quality") == 3
                        and row.get("background_fit_status") == 0 and row.get("background_covariance_quality") == 3
                        and not warnings and all(row.get(f"{stage}_exit") == 0 for stage, _ in commands))
    (work / "summary.json").write_text(json.dumps(row, indent=2) + "\n")
    return row


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=BASE / "binning_study")
    parser.add_argument("--mutau-shapes", type=Path, default=REPO / "MuTau_channel/MuTau_shapes.root")
    parser.add_argument("--tautau-shapes", type=Path, default=REPO / "TauTau_Channel/TauTau_shapes.root")
    parser.add_argument("--min-neff", type=float, default=1.0)
    parser.add_argument("--zoom-min", type=float, default=0.03)
    parser.add_argument("--run", action="store_true", help="Run MuTau and combined fits for all variants")
    parser.add_argument("--run-existing", action="store_true", help="Run fits on a previously prepared study")
    args = parser.parse_args()
    import ROOT
    ROOT.gROOT.SetBatch(True)
    ROOT.TH1.AddDirectory(False)
    out = args.output_dir.resolve()
    if args.run or args.run_existing:
        for name in ("combine", "text2workspace.py"):
            if not shutil.which(name):
                parser.error(f"{name} not found; activate your Combine environment")
    if not args.run_existing:
        if out.exists():
            parser.error("Output already exists. Choose a new directory or use --run-existing.")
        hists = read_histograms(args.mutau_shapes)
        read_histograms(args.tautau_shapes)
        edges = axis_edges(hists["data"])
        templates = {name: ([hists[name].GetBinContent(i) for i in range(1, len(edges))],
                            [hists[name].GetBinError(i)**2 for i in range(1, len(edges))])
                     for name in ("dy", "qcd")}
        variants = {"baseline": edges, "merge2": grouped_edges(edges, 2),
                    "merge4": grouped_edges(edges, 4),
                    "supported": supported_edges(edges, templates, args.min_neff)}
        out.mkdir(parents=True)
        shutil.copy2(args.tautau_shapes, out / "TauTau_shapes.root")
        shutil.copy2(args.mutau_shapes, out / "MuTau_original.root")
        manifest = {"zoom_min": args.zoom_min, "min_neff": args.min_neff,
                    "variants": variants, "inputs": {}}
        for path in (args.mutau_shapes, args.tautau_shapes):
            manifest["inputs"][str(path.resolve())] = hashlib.sha256(path.read_bytes()).hexdigest()
        (out / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
        for variant, new_edges in variants.items():
            directory = out / variant
            directory.mkdir()
            shapes = directory / "MuTau_shapes.root"
            rebinned = rebin_write(hists, new_edges, shapes)
            report = bin_report(rebinned)
            print(f"{variant}: DY/QCD bins with zero or negative yield: "
                  f"{sum(row['dy'] <= 0 for row in report)}/"
                  f"{sum(row['qcd'] <= 0 for row in report)}", flush=True)
            with (directory / "bins.csv").open("w") as handle:
                writer = csv.DictWriter(handle, fieldnames=list(report[0]))
                writer.writeheader()
                writer.writerows(report)
            write_card(REPO / "MuTau_channel/datacards/mutau_bdt_shape.txt", directory / "mutau.txt", {"mutau": shapes})
            write_card(BASE / "datacards/mutau_tautau_bdt_combined.txt", directory / "combined.txt",
                       {"mutau": shapes, "tautau": out / "TauTau_shapes.root"})
            ratio_max = max([5.] + [(row["data"] + row["data_error"]) / sum(row[k] for k in ("dy", "qcd", "ttjets")) * 1.1
                                   for row in report if sum(row[k] for k in ("dy", "qcd", "ttjets")) > 0])
            subprocess.run([sys.executable, str(REPO / "MuTau_channel/plot_shapes.py"),
                            "--input", str(shapes), "--output-dir", str(directory / "plots"),
                            "--bdt-only", "--zoom-min", str(args.zoom_min), "--density",
                            "--ratio-min", "0", "--ratio-max", str(ratio_max)], check=True)
            print(f"{variant}: {len(new_edges) - 1} bins; edges={new_edges}", flush=True)
        manifest["preparation_complete"] = True
        (out / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    if args.run or args.run_existing:
        manifest = json.loads((out / "manifest.json").read_text())
        if not manifest.get("preparation_complete"):
            parser.error("Study preparation did not finish; prepare a new output directory")
        for variant in manifest["variants"]:
            for channel in ("mutau", "combined"):
                if (out / variant / channel).exists():
                    parser.error("Fit outputs already exist; choose a new study directory")
        rows = []
        for variant in manifest["variants"]:
            for channel in ("mutau", "combined"):
                work = out / variant / channel
                if work.exists():
                    parser.error(f"Fit directory already exists: {work}; use a new study directory")
                rows.append(run_fits(out / variant, channel))
                keys = list(dict.fromkeys(key for row in rows for key in row))
                with (out / "comparison.csv").open("w") as handle:
                    writer = csv.DictWriter(handle, fieldnames=keys)
                    writer.writeheader()
                    writer.writerows(rows)
                summary = ["# MuTau binning comparison", "",
                           "Only MuTau binning varies; TauTau shapes and nuisance definitions stay fixed.",
                           "Fit-valid is a diagnostic flag, not a physics-model validation.", "",
                           "| Variant | Channel | Expected limit | Observed limit | Obs. significance | Best-fit r | Fit valid | Boundary parameters |",
                           "|---|---|---:|---:|---:|---:|---|---|"]
                for row in rows:
                    values = [row.get(key, "missing") for key in
                              ("variant", "channel", "expected", "observed", "sig_obs", "r_hat", "fit_valid", "boundary_parameters")]
                    summary.append("| " + " | ".join(f"{v:.6g}" if isinstance(v, float) else str(v) for v in values) + " |")
                (out / "comparison.md").write_text("\n".join(summary) + "\n")
        print(f"Results and fit validity: {out / 'comparison.csv'}")
    print(f"Study saved to {out}")


if __name__ == "__main__":
    main()
