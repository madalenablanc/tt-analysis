# Thesis update for my_thesis (30).pdf

This package contains replacement LaTeX and a compiled three-page preview. It does not modify the supplied thesis PDF. It uses the latest completed results available locally on 17 September 2026; no output from the proposed bdt_repair run was present.

## Files

- `preview.pdf`: read the proposed results, binning comparison, zoom figures and revised conclusions.
- `results_update.tex`: replacement results discussion with consolidated baseline and binning tables. Retain the existing statistical-model and nuisance-correlation description when integrating this text.
- `ju.tex`: consistent replacement for Table 8.4. Its columns also supply Tables 8.1–8.3 if retaining the individual tables.
- `binning_table.tex`: new binning-study table.
- `conclusions_replacement.tex`: replace Section 9.4, stopping before Outlook.
- `abstract_results_replacement.tex`: replacement results paragraph for the abstract.
- `figures/`: saved baseline and supported high-score BDT plots, with their original labels preserved.
- `provenance.json`: full-precision values and paths to their sources.

Copy the .tex files and figures into the LaTeX project root to resolve the relative input paths. The snippets require graphicx and amsmath; the preview provides a minimal example. The current editable thesis source has not been confirmed. A September 4 archive exists in Downloads but already differs from the supplied PDF, so it has not been silently substituted for the current source.

## Locations requiring updates in the supplied PDF

1. Abstract: retain expected 95.0 / observed 281.6; use 2.41 sigma if reporting MuTau significance and qualify the combined fit status.
2. Table 8.1 (printed page 39): replace the older MuTau values with the latest baseline column.
3. Section 8.3 (page 39): remove the obsolete 14-bin edge list. The normalization-corrected templates must be described using their own binning, not the earlier template's edges. Do not substitute the later proposed repair binning without a completed run.
4. Table 8.2 (page 39): the existing rounded limits are current; add sigma to the zero significance and identify the failed fit-uncertainty diagnostic.
5. Table 8.3 and Sections 8.4.2–8.4.4 (page 40): use the new combined column, with provisional status. Remove claims of an established combined sensitivity improvement.
6. Table 8.4 (page 41): replace all three columns together using results_table.tex.
7. Add the binning comparison and high-score zoom figures to the results discussion. Only MuTau varies in this completed study.
8. Section 8.5.1 and the diagnostic appendix: identify the existing GOF and impact plots as an earlier configuration. The old p=0.190 does not validate the new templates.
9. Section 9.4 (page 44): replace the old 56.3 / 125.0 / 45.3 / 2.21 sigma conclusions with conclusions_replacement.tex.
10. Remove or qualify nearby claims of a validated final two-channel statistical result. No fit uncertainty is supplied because the covariance checks failed.

## Status

MuTau baseline passes the numerical diagnostic recorded by the original binning-study runner (signal-plus-background status 0, covariance quality 3). This is not a full model-validation claim. TauTau FitDiagnostics reports unavailable uncertainties for both fits. Every combined binning variant has fit_valid=false. The striking merge4 combined expected limit is an actual recorded output, but is not treated as a validated result.

The replacement tables use one decimal for the baseline limits, two decimals for observed significance, and three for expected significance. Full precision is retained in provenance.json. No new statistical fits were run to prepare this document package.
