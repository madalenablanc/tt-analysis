# One-run BDT input repair and validation

Run from the synced `Combined_MuTau_TauTau/` directory on lxplus, inside the
ROOT/Combine environment:

```bash
python3 repair_bdt_inputs.py
```

The run creates a timestamped `bdt_repair_YYYYMMDD_HHMMSS/` directory. It does
not overwrite the existing analyses, regenerate event trees or retrain BDTs.
Required synced sources: `repair_bdt_inputs.py`, `binning_study.py`, and
`../MuTau_channel/plot_shapes.py`.

## What the existing outputs establish

- The TauTau standalone `fitdiag_TauTau_normfix.log` reports failed covariance
  estimation in both the background-only and signal-plus-background fits.
- Changing only MuTau bins did not resolve the combined failures. All four
  variants put the TauTau ttbar scale at 5 and QCD near zero.
- The old TauTau bin rule requires only total background >= 0.5. It permits
  individual components with zero net yield and nonzero statistical variance.
  Its residual low-score group can also be empty or below threshold.
- The merge4 combined expected limit of 244.25 is printed by Combine itself,
  not introduced by the comparison-table parser. Its log contains no explicit
  AsymptoticLimits warning, so silence alone cannot establish result stability.

## Repair implemented

Use a fixed background-only rule in BOTH channels: starting at high score,
merge adjacent bins until each of DY, QCD and ttbar has positive net yield,
nonzero variance and at least one effective event (`sumw^2/sumw2 >= 1`), and
total expected background is at least five events. Merge the residual low-score
group into its neighbor and recheck support, including signed-weight
cancellations. Data and signal do not determine bin edges. All five processes
are rebinned identically. No fake yield is inserted and no bin is discarded.

This is a conservative template-support prescription; the thresholds are not
a proof of statistical coverage. It can reduce sensitivity. Its purpose is to
address sparse templates without choosing bins to increase significance or
make a fit pass. It does not establish that sparse templates are the only cause
of the current failures. Input normalizations, systematic nuisances and all
rate-parameter bounds remain unchanged.

Before fitting, check every process's yield, sum of squared errors, underflow
and overflow against the original. Write before/after audits, exact edges,
input hashes, and full-range/zoomed plots. Plot densities account for unequal
bin widths. Signal display scaling never enters the statistical templates.

Run the two individual channels and their combination. Check both background
and signal-plus-background fit status and covariance quality, warnings, result
completeness and background parameters at boundaries. A ttbar factor at its
upper bound triggers the previously proposed expanded-ceiling diagnostic
automatically, in separate output files; those results are not substituted
into the nominal model.

## Results

- `REPORT.md`: compact results, edges, warnings and numerical review status.
- `input_audit.json`: original/rebinned yields, variances and problematic bins.
- `mutau_bins.csv`, `tautau_bins.csv`: per-bin component yields and effective counts.
- `plots_mutau/`, `plots_tautau/`: full distributions and high-score zooms.
- `mutau/`, `tautau/`, `combined/`: workspace, fits, logs, and diagnostics.
- `results.csv`, `results.json`: machine-readable results.
- `tables.tex`: produced only when all three channels pass the conservative
  numerical checks and have no background parameter at a boundary. Physics
  review is still needed; convergence alone does not validate the model.

If the checks fail, the report explicitly says `FIT REVIEW STILL REQUIRED`
and no apparently final LaTeX tables are produced. All evidence is retained
together for inspection, rather than requiring a sequence of manual ROOT
commands. Do not replace thesis numbers with failed-fit outputs.

Local validation covers grouping, effective counts, signed-weight cancellation,
the low-score remainder, total-yield requirements and card rewriting. Runtime
ROOT/Combine validation remains pending on lxplus; this Mac has neither.
