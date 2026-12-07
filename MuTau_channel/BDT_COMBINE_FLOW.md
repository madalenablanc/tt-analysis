# MuTau: BDT → Shapes → Datacard → Combine flow

This documents the full chain that goes from skimmed ntuples to a Combine limit/significance
result for the μτ_h channel, as implemented by the scripts already in this directory. It also
describes [run_bdt_combine.sh](run_bdt_combine.sh), a single script that runs the whole chain
end to end.

## 1. Inputs

Skimmed, pileup/proton-merged ntuples on EOS (`tree` TTree in each file):

| Sample | File |
|---|---|
| Signal | `MuTau_sinal_SM_2018_july.root` (local copy in this dir) |
| DY     | `/eos/home-m/mblancco/samples_2018_mutau/DY_2018_UL_MuTau_nano_merged_pileup_protons.root` |
| ttbar  | `/eos/home-m/mblancco/samples_2018_mutau/ttjets_2018_UL_MuTau_nano_merged_pileup_protons.root` |
| QCD    | `/eos/home-m/mblancco/samples_2018_mutau/QCD_2018_UL_MuTau_nano_merged_proton_vars_new.root` |
| Data   | `/eos/home-m/mblancco/samples_2018_mutau/Data_2018_UL_MuTau_nano_merged_proton_vars.root` |

## 2. Train the BDT — [TMVAClassification.C](TMVAClassification.C)

`root -l -b -q TMVAClassification.C`

- Builds a `TMVA::DataLoader("dataset")`, adds the signal tree and background trees
  (DY + ttbar + QCD), and books a `BDT` method (plus `Likelihood`/`Fisher` for comparison).
- Training variables (order matters, must match the reader in step 3):
  `sist_rap`, `acop`, `sist_pt`, `mu_pt`, `tau_pt`, `sist_mass`,
  `sist_mass - sqrt(13000²·xi1·xi2)`, `met_pt`, `sist_rap - 0.5·log(xi1/xi2)`.
- Output: `dataset/weights/TMVAClassification_BDT.weights.xml` (+ Likelihood/Fisher weight
  files) and `TMVA_allBkg_Mutau_2018.root` (training diagnostics, ROC, etc).
- [run_all_scans.sh](run_all_scans.sh) shows how to swap in different `BookMethod` option
  strings (`OPTS_A/B/C`) to scan BDT hyperparameters — it rewrites
  `TMVAClassification.C` into `TMVAClassification_scan.C` via a regex and reruns the whole
  chain per scan, logging AUC/limits/significance to `scan_results.txt`.

## 3. Apply the BDT to every sample — [run_bdt_all.C](run_bdt_all.C) / [run_bdt_all.sh](run_bdt_all.sh)

`bash run_bdt_all.sh` calls `run_bdt_all.C(inputFile, outputFile, sampleType)` for each of
signal/DY/ttbar/QCD/data.

- Loads the trained weight files from `dataset/weights/`, reads the same 9 variables from
  each sample's tree (data/QCD use array-based `xi1`/`xi2` branches and `muon_pt`; MC uses
  scalar branches — `useArrayXi`/`useMuonPt` switch this), and evaluates `reader->EvaluateMVA`.
- Writes one `MVA_BDT` histogram per sample into `TMVApp_<sample>.root`
  (`TMVApp_sinal.root`, `TMVApp_DY.root`, `TMVApp_ttjets.root`, `TMVApp_QCD.root`,
  `TMVApp_data.root`).

## 4. Build Combine-ready shapes — [save_shapes.cpp](save_shapes.cpp)

`root -l -b -q save_shapes.cpp`

- Re-opens the same skimmed ntuples (for normalization/weights) alongside the
  `TMVApp_*.root` BDT score histograms.
- Applies MC normalization scale factors (`DY_SCALE`, `TTBAR_SCALE` — cross-section ×
  luminosity / sum of generator weights) and clones each `MVA_BDT` histogram under the
  naming Combine expects: `bdt_data`, `bdt_sinal`, `bdt_dy`, `bdt_ttjets`, `bdt_qcd`.
- For the **BDT** shapes specifically, binning is now derived automatically from the total
  expected background (`DY + ttjets + QCD`): the code scans from the highest BDT score
  downward and merges bins until each final bin has expected background at least `0.5`.
  This rule is fixed before looking at the observed data and is meant to avoid
  empty-background tail bins in Combine. `save_shapes.cpp` prints the final BDT bin count
  and exact bin edges it used.
- Output: `MuTau_shapes.root`, referenced directly by the datacard.

## 5. Datacard — [datacards/mutau_bdt_shape.txt](datacards/mutau_bdt_shape.txt)

Single-bin (`mutau`), shape-based datacard with 4 processes (`sinal`, `dy`, `ttjets`, `qcd`),
pointing at `../MuTau_shapes.root`. Nuisances: luminosity, tau ID (VSjet/VSe/VSmu), muon
trigger/ID/reco, proton `xi` acceptance, and flat normalization uncertainties on DY/ttbar/QCD.
`autoMCStats 10` covers per-bin MC statistical uncertainty, and `rateParam` lines
(`beta_dy`, `beta_tt`, `beta_qcd`) let Combine float each background's normalization freely
in `[0,5]` (i.e. those flat `*_norm lnN` lines act as a prior/regularizer, not a hard constraint).

## 6. Combine

From `datacards/`:

```bash
text2workspace.py mutau_bdt_shape.txt -o ws_mutau.root -m 120

combine -M AsymptoticLimits ws_mutau.root -m 120 -n MuTau --cl 0.95
combine -M FitDiagnostics   ws_mutau.root -m 120 -n MuTau \
    --saveShapes --saveWithUncertainties --rMin -1 --rMax 1000
combine -M Significance     ws_mutau.root -m 120 -n MuTau                      # observed
combine -M Significance     ws_mutau.root -m 120 -n MuTau_exp -t -1 --expectSignal=1  # expected (Asimov)
```

This is exactly what [run_all_scans.sh](run_all_scans.sh) does per scan, and what
[run_bdt_combine.sh](run_bdt_combine.sh) does once for the current (non-scan) training —
producing expected limit bands (±1σ/±2σ, median), observed limit, best-fit `r` (`μ̂`), and
observed/expected significance.

## 7. Where results land

- `combine.log` / `fitdiag.log` / `sig_obs.log` / `sig_exp.log` — raw Combine stdout.
- `results.txt` — one-line summary table (AUC, ±2σ/±1σ/median/+1σ/+2σ expected limits,
  observed limit, significance, μ̂), same format as `scan_results.txt`.
- `datacards/` also holds prior plotting outputs (`MuTau_limits.png`, `MuTau_brazil.png`,
  goodness-of-fit jsons) produced by separate plotting scripts (`plot_roc.py`,
  `plot_bdt_sensitivity.py`) — not regenerated by the pipeline script, run those manually
  against the new `higgsCombineMuTau.*.root` files if updated plots are needed.

## Running it

```bash
cd MuTau_channel
bash run_bdt_combine.sh          # train + apply + shapes + datacard + combine, tag "MuTau"
bash run_bdt_combine.sh MyTag    # use a custom -n tag / output prefix instead of "MuTau"
```

Prerequisites: a CMSSW/combine environment must already be sourced (`cmsenv` +
`text2workspace.py`/`combine` on `PATH`), and `root` must be on `PATH`. Must be run from
`MuTau_channel/` (same cwd requirement as the existing `run_bdt_all.sh`/`run_all_scans.sh`).
