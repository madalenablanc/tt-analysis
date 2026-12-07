# MuTau high-score binning and zoom study

This implements the requested check of sparse DY/QCD templates in the MuTau
BDT tail. It is separate from the diagnostic of the TauTau ttbar rate parameter
at its upper bound. Changing MuTau binning need not solve that TauTau issue.

The study starts from the current `MuTau_shapes.root` and `TauTau_shapes.root`.
It snapshots both inputs, records their SHA256 hashes, and prepares four MuTau
versions without retraining or renormalizing:

1. `baseline`: original statistical bins, which may differ from display bins.
2. `merge2`: merge adjacent pairs, retaining the full score range.
3. `merge4`: merge adjacent groups of four.
4. `supported`: merge downward from high score until both DY and QCD have
   positive net yield, nonzero variance and effective count
   `(sum weights)^2 / sum squared weights >= 1` in each bin. Merge any unsupported
   low-score remainder into its neighbor. This rule never uses data or signal.

The fourth version is a support diagnostic, not a claim that one effective
event is sufficient for a final measurement. It can merge a large part of the
tail. Zero yield for an individual background is not automatically an invalid
prediction, and nonzero total background does not establish that each component
has been adequately sampled. Do not add arbitrary events to fill empty bins.

## Run on lxplus

Sync `binning_study.py` and the updated `../MuTau_channel/plot_shapes.py` first.
From `Combined_MuTau_TauTau/` with PyROOT and Combine available:

```bash
python3 binning_study.py --output-dir binning_check_v1 --run
cat binning_check_v1/comparison.md
```

This prepares plots and inputs, then runs limits, robust FitDiagnostics,
observed significance and expected significance for MuTau alone and the
combination, for every version. TauTau templates, physics normalizations,
systematic definitions and parameter bounds stay fixed. Original ROOT files,
datacards, workspaces and result logs are not overwritten. New cards use absolute
paths to snapshots in the study directory; regenerate the study if it is moved.

For plots/inputs first, omit `--run`. To subsequently fit those snapshots:

```bash
python3 binning_study.py --output-dir binning_check_v1 --run-existing
```

Existing fit directories are not overwritten. Use a new output directory for a
new complete study. A failed or interrupted preparation should also be repeated
in a new directory. `--run-existing` assumes preparation finished successfully.

## Outputs and checks

- `<variant>/plots/bdt.png` and `.pdf`: full score range.
- `<variant>/plots/bdt_zoom.png` and `.pdf`: high-score region, starting at the
  bin containing 0.03 by default (`--zoom-min` overrides it).
- `<variant>/bins.csv`: yields, statistical errors and effective counts for each
  process and bin. Zero/negative yields remain visible in this audit.
- `<variant>/mutau/` and `<variant>/combined/`: independent workspaces, ROOT fit
  results, logs and `summary.json`.
- `comparison.md`: compact result table.
- `comparison.csv`: limits, both significances, fit status, covariance quality,
  fitted background factors, parameters at boundaries and warning messages.

Every rebinning checks conservation of the yield including flow bins and the
sum of squared errors for each process. All processes, including observed data
and signal, use identical edges. Existing shape-systematic directives cause an
explicit failure because this tool supports the current normalization-only
cards plus autoMCStats; it must not silently discard systematic templates.

Plots use events per unit BDT score to compare variable bin widths. Signal x5000
is display only. Ratio points with nonpositive total background are omitted
because the ratio is undefined; the bin audit retains the values. The study
chooses a ratio-panel maximum large enough to display the nonzero-background
data ratios and their errors. Zooming changes only the display, not fit inputs.

Compare expected and observed limits, significance, best-fit r, fit validity,
and background-boundary behavior. Do not select a final binning by its observed
significance. Report sensitivity to binning and justify any final choice using
template statistics and analysis design. A smooth result or nonzero DY/QCD
alone does not demonstrate a valid covariance matrix or statistical coverage.

For a standalone baseline zoom from `MuTau_channel/`:

```bash
python3 plot_shapes.py --bdt-only --zoom-min 0.03 \
  --ratio-min 0 --ratio-max 5 --output-dir plots_bdt_zoom
```

Local validation: pure-Python regression checks cover empty tails, effective
counts, signed-weight cancellation, residual-bin merging, full-range grouping
and datacard path rewriting. ROOT plotting and actual statistical comparisons
require the lxplus environment and have not been executed on this Mac.
