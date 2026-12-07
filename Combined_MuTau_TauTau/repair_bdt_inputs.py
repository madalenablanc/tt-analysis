#!/usr/bin/env python3
"""Rebuild supported BDT templates for BOTH channels and run one complete check.

Run on lxplus: python3 repair_bdt_inputs.py
Outputs are isolated in bdt_repair_<timestamp>; the existing analysis is preserved.
"""

import argparse
import csv
from datetime import datetime
import hashlib
import json
import math
from pathlib import Path
import shutil
import subprocess
import sys

from binning_study import (BASE, REPO, axis_edges, bin_report, read_histograms,
                           rebin_write, run_fits, supported_edges, write_card)

BACKGROUNDS = ("dy", "qcd", "ttjets")


def build_supported(hists):
    edges = axis_edges(hists["data"])
    templates = {
        name: ([hists[name].GetBinContent(i) for i in range(1, len(edges))],
               [hists[name].GetBinError(i)**2 for i in range(1, len(edges))])
        for name in BACKGROUNDS
    }
    # Fix the rule before fitting: each background must have positive yield and
    # >= 1 effective event. Also require >= 5 total expected background events.
    # This is a conservative template-support study, not a coverage guarantee.
    return supported_edges(edges, templates, min_neff=1.0,
                           required=BACKGROUNDS, min_total=5.0)


def write_csv(path, rows):
    fields = list(dict.fromkeys(key for row in rows for key in row))
    with path.open("w") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def template_audit(hists):
    audit = {}
    for name, hist in hists.items():
        bins = range(1, hist.GetNbinsX() + 1)
        audit[name] = {
            "yield": hist.Integral(),
            "variance": sum(hist.GetBinError(i)**2 for i in bins),
            "underflow": hist.GetBinContent(0),
            "overflow": hist.GetBinContent(hist.GetNbinsX() + 1),
            "nonpositive_bins": [i for i in bins if hist.GetBinContent(i) <= 0],
            "nonpositive_with_error": [i for i in bins if hist.GetBinContent(i) <= 0 and hist.GetBinError(i) > 0],
        }
    return audit


def publish_report(out, rows, audit):
    write_csv(out / "results.csv", rows)
    (out / "results.json").write_text(json.dumps(rows, indent=2) + "\n")
    result_keys = ("minus2", "minus1", "expected", "plus1", "plus2", "observed", "sig_obs", "sig_exp", "r_hat")
    all_pass = all(row.get("fit_valid") and not row.get("boundary_parameters")
                   and all(isinstance(row.get(key), (int, float)) and math.isfinite(row[key]) for key in result_keys)
                   for row in rows) and len(rows) == 3
    status = "READY FOR PHYSICS REVIEW" if all_pass else "FIT REVIEW STILL REQUIRED"
    lines = [f"# {status}", "",
             "Both channels use the same background-only binning rule. Event weights,",
             "nuisance definitions and rate-parameter ranges are unchanged.",
             "Numerical checks do not establish physics-model validity or coverage.", "",
             "| Channel | Bins | Expected 95% limit | Observed 95% limit | Observed significance | Best-fit r | Fit checks | Boundary parameters |",
             "|---|---:|---:|---:|---:|---:|---|---|"]
    for row in rows:
        channel = row["channel"]
        count = str(len(audit[channel]["edges"]) - 1) if channel != "combined" else " + ".join(str(len(audit[c]["edges"]) - 1) for c in ("mutau", "tautau"))
        numbers = [f"{row[key]:.6g}" if isinstance(row.get(key), (int, float)) else "missing"
                   for key in ("expected", "observed", "sig_obs", "r_hat")]
        lines.append("| " + " | ".join([channel, count] + numbers + [str(row.get("fit_valid", False)), row.get("boundary_parameters", "")]) + " |")
        if row.get("warnings"):
            lines.extend(["", f"{channel} warnings: `{row['warnings']}`", ""])
    lines.extend(["", "## Binning and conservation", ""])
    for channel in ("mutau", "tautau"):
        lines.append(f"- {channel}: edges `{audit[channel]['edges']}`; per-process yields and summed variances conserved.")
    lines.extend(["", "Detailed inputs, before/after bin support, and hashes: `input_audit.json`.",
                  "All fit diagnostics and any automatic boundary test are retained in their channel folders."])
    (out / "REPORT.md").write_text("\n".join(lines) + "\n")
    # Do not generate apparently final thesis tables from a failed numerical fit.
    if all_pass:
        tables = []
        labels = (("minus2", r"Expected $-2\sigma$"), ("minus1", r"Expected $-1\sigma$"),
                  ("expected", "Expected (median)"), ("plus1", r"Expected $+1\sigma$"),
                  ("plus2", r"Expected $+2\sigma$"), ("observed", "Observed"))
        for row in rows:
            tables += [f"% {row['channel']}: numerical checks passed; physics review still required.",
                       r"\begin{tabular}{lr}", r"Quantity & Value \\", r"\hline"]
            for key, label in labels:
                tables.append(f"{label} & $r < {row[key]:.1f}$ " + r"\\")
            tables += [f"Observed significance & ${row['sig_obs']:.2f}\\sigma$ " + r"\\",
                       f"Expected significance & ${row['sig_exp']:.3f}\\sigma$ " + r"\\",
                       f"Best fit $\\hat{{r}}$ & ${row['r_hat']:.3g}$ " + r"\\", r"\end{tabular}", ""]
        (out / "tables.tex").write_text("\n".join(tables) + "\n")
    return status


def boundary_test(directory, row):
    """Automatically collect the previously requested ceiling diagnostic.

    It is never substituted into the nominal result or used to select binning.
    """
    from binning_study import command_log
    bound_name = "beta_tt_tautau" if row["channel"] == "combined" else "beta_tt"
    if row["channel"] not in ("tautau", "combined") or row.get(bound_name, 0) < 4.999:
        return
    work = directory / row["channel"]
    command = ["combine", "-M", "MultiDimFit", "workspace.root", "-m", "120", "-n", "BoundaryDiagnostic",
               "--algo", "none", "--saveFitResult", "--rMin", "0", "--rMax", "1000",
               "--setParameterRanges", f"{bound_name}=0,20", "--trackParameters", bound_name,
               "--cminDefaultMinimizerStrategy", "1"]
    command_log(command, work, work / "boundary_diagnostic.log")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path)
    parser.add_argument("--prepare-only", action="store_true")
    args = parser.parse_args()
    import ROOT
    ROOT.gROOT.SetBatch(True)
    ROOT.TH1.AddDirectory(False)
    if not args.prepare_only:
        for command in ("combine", "text2workspace.py"):
            if not shutil.which(command):
                parser.error(f"Activate the Combine environment: {command} is unavailable")
    out = (args.output_dir or BASE / datetime.now().strftime("bdt_repair_%Y%m%d_%H%M%S")).resolve()
    if out.exists():
        parser.error("Output directory already exists; choose a new directory")
    inputs = {"mutau": REPO / "MuTau_channel/MuTau_shapes.root",
              "tautau": REPO / "TauTau_Channel/TauTau_shapes.root"}
    originals = {channel: read_histograms(path) for channel, path in inputs.items()}
    edges = {channel: build_supported(hists) for channel, hists in originals.items()}
    out.mkdir(parents=True)
    audit = {}
    paths = {}
    for channel, hists in originals.items():
        paths[channel] = out / f"{channel}_shapes.root"
        shutil.copy2(inputs[channel], out / f"{channel}_original.root")
        fixed = rebin_write(hists, edges[channel], paths[channel])
        before, after = template_audit(hists), template_audit(fixed)
        for process in hists:
            for key in ("yield", "variance", "underflow", "overflow"):
                if not math.isclose(before[process][key], after[process][key], rel_tol=1e-9, abs_tol=1e-8):
                    raise RuntimeError(f"{channel}/{process}: {key} changed")
        for row in bin_report(fixed):
            if any(row[name] <= 0 or row[f"{name}_neff"] < 1 - 1e-9 for name in BACKGROUNDS):
                raise RuntimeError(f"Unsupported output bin: {channel} {row['bin']}")
        audit[channel] = {"input": str(inputs[channel]),
                          "sha256": hashlib.sha256(inputs[channel].read_bytes()).hexdigest(),
                          "edges": edges[channel], "before": before, "after": after}
        write_csv(out / f"{channel}_bins.csv", bin_report(fixed))
        source_card = REPO / ("MuTau_channel/datacards/mutau_bdt_shape.txt" if channel == "mutau"
                              else "TauTau_Channel/datacards/tautau_bdt_shape.txt")
        write_card(source_card, out / f"{channel}.txt", {channel: paths[channel]})
        ratio_max = max([5.] + [(row["data"] + row["data_error"]) / sum(row[name] for name in BACKGROUNDS) * 1.1
                               for row in bin_report(fixed)])
        plot_command = [sys.executable, str(REPO / "MuTau_channel/plot_shapes.py"),
                        "--input", str(paths[channel]), "--output-dir", str(out / f"plots_{channel}"),
                        "--bdt-only", "--zoom-min", "0.03", "--density", "--ratio-min", "0",
                        "--ratio-max", str(ratio_max), "--signal-scale", "5000" if channel == "mutau" else "500"]
        subprocess.run(plot_command, check=True)
        print(f"{channel}: {len(edges[channel]) - 1} supported bins, edges={edges[channel]}", flush=True)
    write_card(BASE / "datacards/mutau_tautau_bdt_combined.txt", out / "combined.txt", paths)
    audit["rule"] = {"required_backgrounds": BACKGROUNDS, "min_effective_count_each": 1, "min_total_background": 5,
                     "uses_observed_data_to_choose_edges": False}
    (out / "input_audit.json").write_text(json.dumps(audit, indent=2) + "\n")
    if not args.prepare_only:
        rows = []
        for channel in ("mutau", "tautau", "combined"):
            row = run_fits(out, channel)
            rows.append(row)
            boundary_test(out, row)
            status = publish_report(out, rows, audit)
        print(f"\n{status}\nRead: {out / 'REPORT.md'}", flush=True)
    else:
        print(f"Inputs and plots prepared: {out}")


if __name__ == "__main__":
    main()
