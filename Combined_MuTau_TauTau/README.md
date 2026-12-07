# Combined MuTau + TauTau BDT analysis

This folder contains the two-channel Combine setup that combines:
- `../MuTau_channel`
- `../TauTau_Channel`

It does not modify the single-channel folders.

## Inputs

Required shape files:
- `../MuTau_channel/MuTau_shapes.root`
- `../TauTau_Channel/TauTau_shapes.root`

Required datacard:
- `datacards/mutau_tautau_bdt_combined.txt`

## Nuisance treatment

Correlated across channels:
- `Luminosity`
- `tau_idVSjet`
- `tau_idVSe`
- `tau_idVSmu`
- `xiProton`

Channel-specific:
- `Mu_trig`
- `Mu_idiso`
- `Mu_reco`
- `tau_trig`
- background normalization nuisances (`mutau_*`, `tautau_*`)
- background `rateParam`s (`beta_*_mutau`, `beta_*_tautau`)

## Outputs

Main outputs from `run_combined_combine.sh`:
- `datacards/ws_<TAG>.root`
- `combine_<TAG>.log`
- `fitdiag_<TAG>.log`
- `sig_obs_<TAG>.log`
- `sig_exp_<TAG>.log`
- `results_<TAG>.txt`
- `higgsCombine<TAG>.AsymptoticLimits.mH120.root`

For a Brazil plot from the combined limit ROOT file:

```bash
python3 plot_brazil_combined.py
```

Or with an explicit tag:

```bash
python3 plot_brazil_combined.py higgsCombineMuTauTauTau.AsymptoticLimits.mH120.root Combined_MuTau_TauTau_brazil
```

## Run

```bash
cd Combined_MuTau_TauTau
bash run_combined_combine.sh
```

Optional custom tag:

```bash
bash run_combined_combine.sh MyCombinedTag
```
