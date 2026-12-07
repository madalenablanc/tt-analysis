# TauTau Baseline Summary

Date: July 18, 2026


## Files and pipeline

Main pieces:
- `TMVAClassification.C`
- `TMVAClassificationApplication.C`
- `save_shapes.cpp`
- `datacards/tautau_bdt_shape.txt`
- `run_bdt_combine.sh`

Signal source now used consistently:
- `TauTau_sinal_SM_2018_july.root`

Shape file produced for Combine:
- `TauTau_shapes.root`

## Signal normalization status

The audited signal file from `sinal.py` is now the active signal input for both:
- training
- TMVA application

The final signal yield used by Combine is taken directly from
`TMVApp_sinal.root`, without any extra hard-coded rescaling in `save_shapes.cpp`.

Observed signal-weight audit:
- `TMVAClassificationApplication -t signal`
  - processed/skipped events: `13676 / 0`
  - sum input `event.weight`: `0.0909651` for the old PIC file
- `python3 sinal.py --overwrite`
  - final audited `sum output weight`: `0.134615909747`

This mismatch was resolved by switching the pipeline to
`TauTau_sinal_SM_2018_july.root`.

## Shape-binning rule

Current TauTau BDT binning is no longer chosen manually.

Rule:
- start from the native `MVA_BDT` histogram
- build total expected background = `DY + ttjets + QCD`
- scan from the highest BDT score downward
- merge bins until each final bin has expected background at least `0.5`

This rule is encoded in `save_shapes.cpp` and is fixed before inspecting the
observed data.

Example output from the current baseline:
- `BDT bins after rebinning: 14`
- `BDT bin edges: -0.8 -0.72 -0.64 -0.56 -0.48 -0.4 -0.32 -0.24 -0.16 -0.08 0 0.08 0.16 0.32 0.8`

## Current datacard model

Processes:
- `sinal`
- `dy`
- `ttjets`
- `qcd`

Nuisances:
- `Luminosity`
- `tau_idVSjet`
- `tau_idVSe`
- `tau_idVSmu`
- `tau_trig`
- `xiProton`
- `dy_norm`
- `ttjets_norm`
- `qcd_norm`
- `autoMCStats 10`

Floating background normalizations:
- `beta_dy`
- `beta_tt`
- `beta_qcd`

## Current baseline result

From the latest stable TauTau run:

- Expected 2.5%: `33.9551`
- Expected 16.0%: `48.1635`
- Expected 50.0%: `76.2500`
- Expected 84.0%: `129.7427`
- Expected 97.5%: `212.7172`
- Observed: `103.2860`
- Observed significance: `0.807571`
- Expected significance: `0.0840217`
- Best-fit signal strength (`mu_hat` / `r_hat`): `22.3608`

## Interpretation

This baseline is technically usable and statistically much more defensible than
the earlier hand-tuned tail-binning variants.

Main interpretation:
- no significant evidence for signal
- observed data show only a mild upward fluctuation
- expected sensitivity of the current TauTau setup remains weak

This should be treated as the TauTau reference point unless the binning rule,
signal model, or upstream event selection is changed deliberately.
