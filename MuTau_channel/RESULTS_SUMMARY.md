---
title: "MuTau ($\\mu\\tau_h$) channel — results, plots, weights and selection summary"
author: "Analysis Team"
date: "25/07/2026"
geometry: margin=2cm
fontsize: 10pt
---

# 1. Overview

Central exclusive production analysis $pp \to p(\gamma\gamma \to \tau^+\tau^-)p$ at
$\sqrt{s} = 13$ TeV, 54.9 fb$^{-1}$ (2018 UL), $\mu\tau_h$ decay channel. Goal: set a
limit on the signal strength $r = \sigma/\sigma_{SM}$ ($\sigma_{SM} = 4.7$ fb) and
propagate it to the tau anomalous magnetic moment $a_\tau = (g-2)_\tau/2$.

This document is the single reference for the $\mu\tau_h$ channel: final Combine
results, all control/shape plots, and the complete weight/normalization/selection
chain from Phase 0 (skimming) through Phase 1 (selection) to the BDT/Combine stage.

---

# 2. Final results (Combine)

Scan A: AdaBoost BDT, $N=600$ trees, depth $d=2$, per-arm proton selection.

| Quantity | Value |
|----------|-------|
| Expected $-2\sigma$ | $r < 37.7$ |
| Expected $-1\sigma$ | $r < 57.0$ |
| Expected (median) | $r < 96.5$ |
| Expected $+1\sigma$ | $r < 177.3$ |
| Expected $+2\sigma$ | $r < 292.5$ |
| Observed | $r < 282.4$ |
| Observed significance | $2.47\sigma$ |
| Expected significance (Asimov, $r=1$) | $0.043\sigma$ |
| Best fit $\hat\mu$ | $100.1$ |

Source: `datacards/results.txt` (via `run_bdt_combine.sh`); raw Combine outputs in
`datacards/higgsCombineMuTau_bdt.*.root`, `datacards/fitDiagnosticsMuTau_bdt.root`.

## 2.1 Limit / significance plots

![Brazil-band expected/observed limit vs BDT scan](datacards/MuTau_brazil.pdf){ width=80% }

![Observed vs expected limit summary](datacards/MuTau_limits.pdf){ width=80% }

![Limit at the chosen operating point](datacards/MuTau_limit_point.pdf){ width=80% }

![BDT hyperparameter scan (A/B/C) — limit vs configuration](datacards/MuTau_scan.pdf){ width=80% }

![Goodness-of-fit, Scan A](datacards/gof_scanA.pdf){ width=80% }

![Nuisance-parameter pulls and impacts](datacards/nuisance_pulls_impacts.pdf){ width=90% }

![Top-15 impacts on $r$](datacards/impacts_MuTau_bdt_top15.pdf){ width=90% }

---

# 3. Samples

| Sample | Role | File |
|---|---|---|
| Data | Observed | `Data_2018_UL_MuTau_nano_merged_proton_vars.root` |
| DY (Z/$\gamma^*\to\ell\ell$, $M>50$ GeV) | MC background | `DY_2018_UL_MuTau_nano_merged_pileup_protons.root` |
| ttbar (all decays) | MC background | `ttjets_2018_UL_MuTau_nano_merged_pileup_protons.root` |
| QCD multijet | Data-driven background (same-sign) | `QCD_2018_UL_MuTau_nano_merged_proton_vars_new.root` |
| Signal $\gamma\gamma\to\tau\tau$ (SM) | Signal | `MuTau_sinal_SM_2018_july.root` |

Generators / cross-sections:

- DY: aMC@NLO + Pythia8, $\sigma = 6077.22$ pb (NNLO, FEWZ 3.1)
- ttbar: aMC@NLO + Pythia8, $\sigma = 831.76$ pb (NNLO+NNLL, TOP++ 2.0)
- Integrated luminosity: $L = 54{,}900$ pb$^{-1}$ (2018 UL)

---

# 4. Phase 0 (skimming)

**Scripts:** `fase0_dy.py`, `fase0_ttjets.py`, `fase0_data_mutau.py`, `fase0_qcd_data.py`

- Reads NanoAOD (data: certified-lumi filtered; MC: no lumi filter)
- Trigger: `HLT_IsoMu24 == 1` (single muon)
- Extracts objects (muon, tau, jets, MET) and `generator_weight = Generator_weight`
  for MC; no analysis cuts beyond trigger/basic object presence are applied yet
- Output: flat skimmed ntuples, one chunk per input file

# 5. Phase 1 (selection)

**Scripts:** `fase1_dy.py`, `fase1_ttjets.py`, `fase1_data.py`, `fase1_qcd.py`

Selection cuts (identical structure for MC and data/QCD, applied in RDataFrame
`.Filter()` chain):

| Cut | Requirement |
|---|---|
| Muon ID | tight, `mu_id >= 3` (MC) / `muon_id > 3` (data) |
| Tau ID vs jet | `tau_id1 > 63` (VVTight bit) |
| Tau ID vs electron | `tau_id2 > 7` (Tight bit) |
| Tau ID vs muon | `tau_id3 > 1` (Loose bit) |
| $\Delta R(\mu,\tau)$ | $> 0.4$ |
| Geometric acceptance | $\lvert\eta_\mu\rvert < 2.4$, $\lvert\eta_\tau\rvert < 2.4$ |
| $p_T$ thresholds | $p_T(\mu) > 35$ GeV, $p_T(\tau) > 100$ GeV |
| Charge | opposite sign ($\mu$-charge $\times$ $\tau$-charge $< 0$); QCD uses same-sign |

Per-event scale factors computed in Phase 1:

- `mu_trig_sf` — muon trigger SF (`MuonTrigSF(pt, eta, charge)`)
- `mu_idiso_sf` — muon ID+ISO SF (`MuonIDISOSF(pt, eta)`)
- `mu_reco_sf` — muon reconstruction SF (`muRecoSF(pt, eta)`)

(systematic up/down variants `mu_trig_syst`, `mu_idiso_syst`, `mu_reco_syst` are
also stored)

---

# 6. Weights and MC normalization

## 6.1 General formula

$$
\text{weight} = \frac{L \cdot \sigma}{\Sigma w_{\text{gen}}} \times w_{\text{gen,event}}
\times \text{SF}_{\mu} \times \varepsilon_{\text{proton}}
$$

## 6.2 Sum of generator weights (from `Runs.genEventSumw`, `check_mc_normalization.py`)

| Sample | N events | $\Sigma w_{\text{gen}}$ |
|---|---|---|
| DY | 195,510,810 | $3.323\times10^{12}$ |
| ttbar | 304,895,029 | $6.108\times10^{11}$ |

## 6.3 MC scale factors

| Sample | Calculation | Scale factor |
|---|---|---|
| DY | $(54900 \times 6077.22)/3.323\times10^{12}$ | $1.004\times10^{-4}$ |
| ttbar | $(54900 \times 831.76)/6.108\times10^{11}$ | $7.476\times10^{-5}$ |

## 6.4 Per-sample event weight (Phase 1)

**DY** (`fase1_dy.py`):
```
event_weight = generator_weight * mu_trig_sf * mu_idiso_sf * mu_reco_sf
```

**ttbar** (`fase1_ttjets.py`): uses a hardcoded `0.15` factor instead of the raw
`generator_weight`, because it is mathematically equivalent to
$L\sigma/\Sigma w_{\text{gen}} \times \langle w_{\text{gen}}\rangle \approx 7.476\times10^{-5}\times2000 = 0.1495 \approx 0.15$
(agrees with the empirical constant to 0.3%):
```
event_weight = 0.15 * mu_trig_sf * mu_idiso_sf * mu_reco_sf
```

**Data / QCD:** unit weight, real reconstructed PPS protons kept as-is.

**Signal** (`sinal.py`), fully differential, using Matteo's formula:
```
weight_sample = L * weight_sm[0] / N_gen           # 54900 * weight_sm[0] / 4,000,000
weight_factor = weight_sample * mu_trig_sf * mu_idiso_sf * mu_reco_sf
weight        = weight_factor * rad_damage_weight   # PPS pixel radiation/matching efficiency
```
The signal already contains reconstructed exclusive protons (not pileup-mixed):
it requires $\geq 1$ proton per arm, applies the crossing-angle $\theta_x$ and
era-dependent track-fiducial cuts, and multiplies by the PPS radiation-damage /
matching efficiency read from `pixelEfficiencies_multiRP_reMiniAOD.root` and
`pixelEfficiencies_radiation_reMiniAOD.root` — so no flat 0.245 proton-acceptance
factor is applied to signal (that would double count).

## 6.5 Proton mixing (background MC only) — `merge_pp_mutau.py`

- Merges Phase 1 chunks per sample
- Mixes random pileup protons from the 2018 proton pool onto DY/ttbar (data/QCD
  keep their real measured PPS protons)
- Applies the measured double-arm proton acceptance:
```
weight = event_weight * 0.245
```
`eff_proton = 0.245` = probability of (uncorrelated) pileup protons being
reconstructed on both PPS arms simultaneously.

## 6.6 Weight content of final merged files

| Sample | Weight branch content | Typical value |
|---|---|---|
| DY | `generator_weight * mu_SFs * 0.245` | $\approx 4000$ |
| ttbar | `0.15 * mu_SFs * 0.245` | $\approx 0.036$ |

## 6.7 Plotting-stage scaling (`MuTauPlots_after.C`)

```cpp
const double DY_SCALE = 1.004e-4;   // L*sigma/Sum_w for DY — still applied at plot time
const double TTBAR_SCALE = 1.0;     // ttbar weight branch is already normalized

TString proton_cut_mc   = "xi_arm1_1 >= 0 && xi_arm2_1 >= 0";                         // MC (pileup protons)
TString proton_cut_data = "Sum$(proton_multi_arm==0)>0 && Sum$(proton_multi_arm==1)>0"; // data/QCD (real protons)

h_dy->Scale(DY_SCALE);
h_ttbar->Scale(TTBAR_SCALE);
```

## 6.8 Validation (`validate_normalization.py`)

| Sample | Raw events | $\Sigma$ weights | After scale | Final yield |
|---|---|---|---|---|
| DY | 1,704 | 4,836,853 | $\times 1.004\times10^{-4}$ | **486** |
| ttbar | 26,649 | 954 | $\times 1.0$ | **954** |

## 6.9 Reference values

| Parameter | Value |
|---|---|
| Luminosity | 54,900 pb$^{-1}$ |
| $\sigma$(DY) | 6077.22 pb |
| $\sigma$(ttbar) | 831.76 pb |
| $\Sigma w_{\text{gen}}$(DY) | $3.323\times10^{12}$ |
| $\Sigma w_{\text{gen}}$(ttbar) | $6.108\times10^{11}$ |
| DY scale | $1.004\times10^{-4}$ |
| ttbar scale | $1.0$ (already embeds the $\approx 7.5\times10^{-5}$ factor via the 0.15 constant) |
| Proton acceptance (bkg MC, both arms) | 0.245 |

---

# 7. BDT $\rightarrow$ shapes $\rightarrow$ datacard $\rightarrow$ Combine

1. **Train** (`TMVAClassification.C`): BDT (AdaBoost) + Likelihood/Fisher for
   comparison, trained on signal vs. DY+ttbar+QCD, using variables
   `sist_rap`, `acop`, `sist_pt`, `mu_pt`, `tau_pt`, `sist_mass`,
   `sist_mass - sqrt(13000^2 * xi1 * xi2)`, `met_pt`, `sist_rap - 0.5*log(xi1/xi2)`.
2. **Apply** (`run_bdt_all.C/.sh`): evaluates the trained BDT on every sample,
   producing `TMVApp_<sample>.root` with an `MVA_BDT` histogram each.
3. **Shapes** (`save_shapes.cpp`): applies `DY_SCALE`/`TTBAR_SCALE`, rebins the BDT
   score automatically (scans from the highest score downward, merges bins until
   expected background $\geq 0.5$ per bin — fixed before looking at data), writes
   `MuTau_shapes.root` with `bdt_data`, `bdt_sinal`, `bdt_dy`, `bdt_ttjets`, `bdt_qcd`.
4. **Datacard** (`datacards/mutau_bdt_shape.txt`): single-bin shape datacard, 4
   processes, nuisances for luminosity, tau ID (VSjet/VSe/VSmu), muon
   trigger/ID/reco, proton $\xi$ acceptance, flat DY/ttbar/QCD normalization
   (`*_norm lnN`), `autoMCStats 10`, and `rateParam` floats
   `beta_dy`/`beta_tt`/`beta_qcd` in $[0,5]$.
5. **Combine:**
```bash
text2workspace.py mutau_bdt_shape.txt -o ws_mutau.root -m 120
combine -M AsymptoticLimits ws_mutau.root -m 120 -n MuTau --cl 0.95
combine -M FitDiagnostics   ws_mutau.root -m 120 -n MuTau --saveShapes --saveWithUncertainties --rMin -1 --rMax 1000
combine -M Significance     ws_mutau.root -m 120 -n MuTau                              # observed
combine -M Significance     ws_mutau.root -m 120 -n MuTau_exp -t -1 --expectSignal=1   # expected (Asimov)
```
Wrapper: `bash run_bdt_combine.sh` (see `BDT_COMBINE_FLOW.md` for full detail).

---

# 8. Kinematic and BDT-input distributions (post-selection)

![Di-tau invariant mass](plots_shapes/mass.pdf){ width=48% } ![Mass difference $M_{reco}-M_{PPS}$](plots_shapes/mass_difference.pdf){ width=48% }

![System $p_T$](plots_shapes/pt.pdf){ width=48% } ![System rapidity](plots_shapes/rapidity.pdf){ width=48% }

![Rapidity matching $y_{reco}-y_{PPS}$](plots_shapes/rapidity_matching.pdf){ width=48% } ![Acoplanarity](plots_shapes/aco.pdf){ width=48% }

![Muon $p_T$](plots_shapes/muon_pt.pdf){ width=48% } ![Tau $p_T$](plots_shapes/tau_pt.pdf){ width=48% }

![MET](plots_shapes/met_pt.pdf){ width=48% } ![BDT output score](plots_shapes/bdt.pdf){ width=48% }

![ROC comparison (BDT/Fisher/Likelihood)](plots_shapes/roc_comparison.pdf){ width=48% } ![BDT cumulative sensitivity](plots_shapes/bdt_cumulative_sensitivity.pdf){ width=48% }

---

# 9. Control regions (DY / QCD / ttbar validation)

Data/MC agreement in dedicated control regions, produced by `MuTauPlots_after.C`
family of macros.

![DY CR — mass](output_plots_cr/DY_CR_mass.pdf){ width=48% } ![DY CR — acoplanarity](output_plots_cr/DY_CR_aco.pdf){ width=48% }

![QCD CR — mass](output_plots_cr/QCD_CR_mass.pdf){ width=48% } ![QCD CR — acoplanarity](output_plots_cr/QCD_CR_aco.pdf){ width=48% }

![ttbar CR — mass](output_plots_cr/TT_CR_mass.pdf){ width=48% } ![ttbar CR — acoplanarity](output_plots_cr/TT_CR_aco.pdf){ width=48% }

![Combined control-region summary (all three CRs, all variables)](output_plots_cr/combined_control_regions.pdf){ width=90% }

---

# 10. File locations (EOS)

```
/eos/user/m/mblancco/samples_2018_mutau/
  - Data_2018_UL_MuTau_nano_merged_proton_vars.root
  - QCD_2018_UL_MuTau_nano_merged_proton_vars_new.root
  - DY_2018_UL_MuTau_nano_merged_pileup_protons.root
  - ttjets_2018_UL_MuTau_nano_merged_pileup_protons.root

/eos/user/m/mblancco/tau_analysis/MuTau_channel/
  - MuTau_sinal_SM_2018_july.root
```

# 11. Script reference

| Script | Purpose |
|---|---|
| `fase0_data_mutau.py`, `fase0_dy.py`, `fase0_qcd_data.py` | Phase 0 skims |
| `fase1_data.py`, `fase1_dy.py`, `fase1_ttjets.py`, `fase1_qcd.py` | Phase 1 selection + weights |
| `sinal.py` | Signal processing (full weight/proton chain) |
| `merge_pp_mutau.py` | Phase 1 merge + pileup-proton mixing + 0.245 acceptance |
| `check_mc_normalization.py` | Computes $\Sigma w_{\text{gen}}$ from original NanoAOD |
| `validate_normalization.py` | Cross-checks yields after normalization |
| `TMVAClassification.C` | BDT training |
| `run_bdt_all.C` / `run_bdt_all.sh` | Apply BDT to every sample |
| `save_shapes.cpp` | Build Combine shapes (`MuTau_shapes.root`) |
| `run_bdt_combine.sh` | End-to-end train → apply → shapes → datacard → Combine |
| `MuTauPlots_after.C` | Kinematic/CR plotting with normalization applied |

---

# 12. Cross-section references

- DY (NNLO): FEWZ 3.1, Phys.Rev.D 86 (2012) 094034
- ttbar (NNLO+NNLL): TOP++ 2.0, Comput.Phys.Commun. 185 (2014) 2930
- CMS Standard Model cross-sections: https://twiki.cern.ch/twiki/bin/viewauth/CMS/StandardModelCrossSectionsat13TeV
