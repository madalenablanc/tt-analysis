# TauTau BDT normalization repair

The supplied lxplus output establishes two different yield sets:

| Process | Visible mass plot | Old raw BDT | Old forced BDT yield |
|---|---:|---:|---:|
| DY | 177.544 | 72.54 | 72.5 |
| QCD | 40 | 24.31 | 24.1 |
| ttjets | 12.1324 | 58.63 | 6.98 |
| Total | 229.6764 | 155.48 | 103.58 |

The old forced total is only 45.1% of the visible mass background total.
However, removing the forced scaling alone is insufficient: the raw BDT inputs
also disagree. The local legacy `TMVAClassificationApplication.C` defaults to
older `/eos/cms/store/user/jjhollar/...` samples, assumes scalar proton branches
for every sample, and uses the stored weight for data/QCD as well as MC.
`plot_m.py` uses the newer final samples and vector protons with unit weights for
data/QCD. These observations concern the local source; the remote source may
have additional changes.

## Regenerate on lxplus

Sync the changed source files to the remote checkout first. From its
`TauTau_Channel/` directory, in an environment with PyROOT and TMVA:

```bash
python3 apply_bdt.py && make -B save_shapes && ./save_shapes
```

This reuses `dataset/weights/TMVAClassification_BDT.weights.xml`; it does not
retrain. It replaces the five `TMVApp_*.root` files, `bdt_output.png/pdf`, and
`TauTau_shapes.root`, and writes `bdt_yields.json`.

Files needed for that command: `apply_bdt.py`, `plot_m.py`, and `save_shapes.cpp`.
The Makefile and `run_bdt_combine.sh` now invoke the same Python application.
The legacy C++ diagnostic `bdt_output.cpp` also preserves physical yields and
requires newly audited input files if used separately.

All five input paths can be overridden with `--data-file`, `--qcd-file`,
`--dy-file`, `--ttjets-file`, and `--signal-file`; use the same paths as your
distribution plots. `--weights` selects the trained XML. `--output-dir` selects
an alternative output directory; `save_shapes` reads/writes in its working
directory. Signal scaling is display only (default 500).

## Validation and interpretation

The application shares `plot_m.fill_sample`, so selection, proton resolution,
kinematic features, and weights come from one event loop. It requires, for each
sample, that the BDT integral equal both the selected sum of weights and the mass
integral including flow bins. It evaluates every selected event; no BDT cut is
applied. The BDT histogram covers [-1, 1], retaining a score of exactly +1 in the
last bin, and rejects non-finite inputs or scores.

Compare the printed `mass visible` yields with the supplied values above when
using unchanged final samples. The BDT total can exceed the visible mass total
because the mass plot stops at 1200 GeV. No rounded reference yields are used
as normalization targets. Data stay unscaled, and uncertainties retain sums of
squared event weights.

Agreement of one-dimensional kinematic plots does not guarantee agreement in
each BDT bin: the BDT also depends on correlations. Any discrepancy remaining
after these yield checks needs a shape/correlation investigation. The repair
does not validate the physics normalization of the final samples independently.

Local checks: `python3 test_bdt_normalization.py` tests double-arm selection,
unit data/QCD weights, signed MC weights, unscaled signal weights, callback
agreement, and BDT endpoint handling without ROOT. Python syntax and shell
syntax were checked. Full TMVA evaluation, C++ compilation, regenerated plots,
and Combine results require the lxplus ROOT environment and EOS inputs; these
were not run locally. Historical fit results and bin edges must not be presented
as results from the repaired pipeline.
