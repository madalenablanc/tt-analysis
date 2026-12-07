---
title: "TauTau ($\\tau_h\\tau_h$) channel — results, plots, weights and selection summary"
author: "Analysis Team"
date: "25/07/2026"
geometry: margin=2cm
fontsize: 10pt
---

# 1. Overview

Central exclusive production analysis $pp \to p(\gamma\gamma \to \tau^+\tau^-)p$ at
$\sqrt{s} = 13$ TeV, 54.9 fb$^{-1}$ (2018 UL), fully-hadronic $\tau_h\tau_h$ decay
channel. This document is the single reference for the $\tau_h\tau_h$ channel:
current Combine baseline results, control/shape plots, and the complete
weight/normalization/selection chain from Phase 0 (skimming) through Phase 1
(selection) to the BDT/Combine stage. It consolidates
`MC_NORMALIZATION.md`, `SIGNAL_NORMALIZATION.md`, `TAUTAU_DATA_REPROCESSING.md`,
`TAUTAU_MERGE_AND_PROTONS.md`, `TAUTAU_BASELINE_SUMMARY.md`, and
`BDT_COMBINE_FLOW.md`, which remain the detailed per-topic references.

**Status:** this is a working baseline, not yet as mature as the $\mu\tau_h$
channel — no significant excess is seen, and expected sensitivity is currently
weak (see §2).

---

# 2. Current baseline results (Combine)

Single-bin/shape BDT datacard (`datacards/tautau_bdt_shape.txt`), 14 automatically
rebinned BDT bins (see §7).

| Quantity | Value |
|----------|-------|
| Expected 2.5% | $r < 34.0$ |
| Expected 16.0% | $r < 48.2$ |
| Expected (median, 50%) | $r < 76.3$ |
| Expected 84.0% | $r < 129.7$ |
| Expected 97.5% | $r < 212.7$ |
| Observed | $r < 103.3$ |
| Observed significance | $0.808\sigma$ |
| Expected significance (Asimov, $r=1$) | $0.084\sigma$ |
| Best fit $\hat\mu$ | $22.36$ |

Source: `results_TauTau.txt`, `sig_obs_TauTau.log`, `sig_exp_TauTau.log`,
`fitDiagnosticsTauTau.root`, `higgsCombineTauTau.*.root`.

Interpretation: no significant evidence for signal; observed data show only a
mild upward fluctuation. Treat as the reference point unless the BDT binning
rule, signal model, or upstream selection changes deliberately
(`TAUTAU_BASELINE_SUMMARY.md`).

---

# 3. Samples

| Sample | Role | File |
|---|---|---|
| Data | Observed | `Data_2018_UL_TauTau_TauPD_merged.root` |
| DY (Z/$\gamma^*\to\ell\ell$, $M>50$ GeV) | MC background | `DY_2018_UL_TauTau_TauSel_merged_pileup_protons_TauPD.root` |
| ttbar (all decays) | MC background | `ttjets_2018_UL_TauTau_merged_pileup_protons_TauPD.root` |
| QCD multijet | Data-driven background (same-sign) | `QCD_2018_UL_TauTau_TauPD_merged.root` |
| Signal $\gamma\gamma\to\tau\tau$ (SM) | Signal | `TauTau_sinal_SM_2018_july.root` |

Generators / cross-sections:

- DY: aMC@NLO + Pythia8, $\sigma = 6077.22$ pb, 204 source files
- ttbar: aMC@NLO + Pythia8, $\sigma = 831.76$ pb, 354 source files
- Integrated luminosity: $L = 54{,}900$ pb$^{-1}$ (2018 UL)
- The data-driven chain uses the 2018 `Tau` primary dataset (`Tau_2018_UL.txt`,
  generated per-era A–D); the old `QCD_2018_UL.txt` is the ETau `EGamma` list
  and must **not** be reused here.

---

# 4. Phase 0 (skimming)

**Scripts:** `fase0_data.py` (shared data/QCD skim), `fase0_dy.py`, `fase0_ttjets.py`

- Requires $\geq 2$ reconstructed taus (`Tau_pt.size() >= 2`)
- Trigger: double-medium hadronic-tau HLT — data/QCD use
  `HLT_DoubleMediumChargedIsoPFTauHPS35_Trk1_eta2p1_Reg`; DY/ttbar use
  `HLT_DoubleMediumChargedIsoPFTauHPS40_Trk1_eta2p1_Reg`
- Certified-luminosity filter applied to collision data only (not MC)
- For DY, the 100 GeV $p_T$ thresholds used downstream are evaluated after the
  nominal tau-energy-scale correction

# 5. Phase 1 (selection)

**Scripts:** `fase1_data.py`, `fase1_qcd.py`, `fase1_dy.py`, `fase1_ttjets.py`
(shared cut logic lives in `tautau_rdf_common.py`)

| Sample | Tau ID vs jet | Tau ID vs e | Tau ID vs $\mu$ | Tau $p_T$ | $\Delta R$ | $\lvert\eta\rvert$ | Charge |
|---|---:|---:|---:|---:|---:|---:|---|
| Data | $>64$ | $>8$ | $>2$ | both $>100$ GeV | $>0.4$ | $<2.4$ | opposite |
| QCD | $>64$ | $>8$ | $>2$ | both $>100$ GeV | $>0.4$ | $<2.4$ | same |
| ttbar | $>64$ | $>8$ | $>2$ | both $>100$ GeV | $>0.4$ | $<2.4$ | opposite |
| DY | $>64$ | $>8$ | $>2$ | both $>100$ GeV | $>0.4$ | $<2.3$ | opposite |

(DY uses a slightly tighter $\lvert\eta\rvert<2.3$ acceptance than the other
samples; this was a deliberate, documented choice — not a bug.) DY phase 1 also
requires $\Delta R>0.4$ (regenerated from the earlier $\Delta R>0.5$ chunks to
match the documented selection).

Per-event scale factors computed in Phase 1: `tau0_id_sf`, `tau1_id_sf` (tau
identification, applied per genuine/fake origin via `Tau_genPartFlav`), and
`tau0_trigger_sf`, `tau1_trigger_sf` (di-tau trigger, genuine hadronic legs).
Nominal/up/down variations of both are stored.

---

# 6. Weights and MC normalization

## 6.1 Phase 1 event weight (DY, ttbar)

```
mc_normalization = luminosity_pb * cross_section_pb / sum_gen_weights

event_weight = Generator_weight
             * mc_normalization
             * tau0_id_sf * tau1_id_sf
             * tau0_trigger_sf * tau1_trigger_sf
```
`weight` and `event_weight` hold the same value at the end of Phase 1 (proton
acceptance is not yet applied — see §6.3). `sum_gen_weights` is **not**
hardcoded: it is summed live from `Runs.genEventSumw` across every source
NanoAOD file by `calculate_mc_normalization.py` (cached in
`.tautau_mc_normalization.json`); the calculation fails loudly rather than
silently normalizing to a partial dataset. Legacy constants `1.81` and `0.15`
are **not** used for TauTau (unlike the historical MuTau ttbar shortcut).

Run explicitly:
```bash
python3 calculate_mc_normalization.py all
```

## 6.2 Data / QCD

Unit weight: `weight = event_weight = 1`. Real measured PPS proton branches
(`proton_multi_xi`, `proton_multi_arm`, …) are kept as-is.

## 6.3 Proton mixing (DY, ttbar only) — `merge_pp_tautau.py`

1. Merge every Phase 1 chunk per sample (`merge_final_samples.sh`)
2. Keep data/QCD with real PPS proton vectors, unit weight
3. Measure the TauTau double-arm pileup-proton acceptance directly from
   selected data (`measure_proton_acceptance_tautau.py`) — **not** copied from
   MuTau ($0.245$) or the legacy TauTau constant ($0.13$), since acceptance
   depends on the channel-specific selection
4. Mix pileup protons from the shared 2018 proton pool
   (`/eos/cms/store/group/phys_smp/Exclusive_DiTau/proton_pool_2018/proton_pool_2018.root`)
   onto DY/ttbar only, with topology rates:
```
1+1 protons: 0.08   1+2: 0.02   2+1: 0.02   2+2: 0.005
```
5. Apply the measured acceptance:
```
weight = event_weight * measured_TauTau_double_arm_proton_acceptance
```
No additional DY/ttbar cross-section factor is applied afterward — Phase 1
`event_weight` already carries the full MC normalization. An explicit override
is available for an approved alternate value:
```bash
python3 merge_pp_tautau.py --proton-acceptance 0.13
```
Output branches: `xi_arm1_1`, `xi_arm1_2`, `xi_arm2_1`, `xi_arm2_2` (first
proton per arm always filled; missing second proton is $-1$).

**Validation:** `weight/event_weight` must equal the printed acceptance for
every event, and both first-proton branches must be positive.

## 6.4 Signal weight — `sinal.py`

`sinal.py` processes the exclusive 2018 TauTau signal ntuple directly and does
**not** pass through the background Phase 0/1/proton-merge pipeline.

```
signal_normalization = luminosity_pb / generated_events   # 54,900 / 4,000,000 = 0.013725

weight_sample = signal_normalization * weight_sm[0]

event_weight  = weight_sample * tau0_id_sf * tau1_id_sf
                              * tau0_trigger_sf * tau1_trigger_sf

weight        = event_weight * pps_efficiency_weight
```
The `weight` branch is the final nominal weight consumed by `plot_m.py`. The
old fixed prefactor `0.000013725` is **not** used — the correct value
`54900/4000000 = 0.013725` is 1000$\times$ larger, and a fixed prefactor alone
would also discard the event-dependent generator weight `weight_sm[0]`.

The signal already contains reconstructed exclusive protons: it requires
$\geq1$ proton per arm, applies crossing-angle/track-fiducial cuts, and
multiplies by the PPS radiation/matching efficiency from the pixel-efficiency
maps. The measured TauTau pileup-proton acceptance (`0.26384365`) applies only
to DY/ttbar pileup mixing (§6.3) — it is never multiplied into signal, since
that would double-count the signal's own proton acceptance.

Run:
```bash
python3 sinal.py                 # full run -> TauTau_sinal_SM_2018_july.root
python3 sinal.py --max-events 1000 --output /tmp/TauTau_signal_test.root  # validation
```
At completion it prints unweighted/weighted cutflows, sum of input
`weight_sm[0]`, implied preselection cross-section, and final sum of weights.

## 6.5 Reference values

| Parameter | Value |
|---|---|
| Luminosity | 54,900 pb$^{-1}$ |
| $\sigma$(DY) | 6077.22 pb |
| $\sigma$(ttbar) | 831.76 pb |
| Signal generated events | 4,000,000 |
| Signal normalization prefactor | 0.013725 |
| Measured TauTau proton acceptance (bkg pileup mixing) | 0.26384365 (243/921) |
| Legacy TauTau constant (deprecated) | 0.13 |
| MuTau value (not reused for TauTau) | 0.245 |

---

# 7. BDT $\rightarrow$ shapes $\rightarrow$ datacard $\rightarrow$ Combine

1. **Train** (`TMVAClassification.C`, `make TMVAClassification`): trains on
   signal vs. merged DY+ttbar+QCD background chain, builds derived
   proton-matching variables consistently across mixed branch layouts, writes
   `dataset/weights/`.
2. **Apply** (`python3 apply_bdt.py`): applies the existing trained BDT to the
   same selected events and physical weights as `plot_m.py`, writes the five
   `TMVApp_*.root` files, `bdt_yields.json`, and `bdt_output.png/pdf`.
3. **Shapes** (`save_shapes.cpp`, `make save_shapes`): writes `TauTau_shapes.root`
   with `bdt_data`, `bdt_sinal`, `bdt_dy`, `bdt_ttjets`, `bdt_qcd`.
   - Normalization policy: preserve the physical application yield for every
     process. The former DY=72.5, ttjets=6.98, QCD=24.1 overrides are removed.
     Legacy application files are rejected. See `BDT_NORMALIZATION_FIX.md`.
   - Binning policy (fixed before looking at data): scan from the highest BDT
     score downward, merge bins until expected background
     ($DY+ttjets+QCD$) $\geq 0.5$ per bin. Historical baseline: **14 bins**, edges
     `-0.8 -0.72 -0.64 -0.56 -0.48 -0.4 -0.32 -0.24 -0.16 -0.08 0 0.08 0.16 0.32 0.8`.
4. **Datacard** (`datacards/tautau_bdt_shape.txt`): single-channel shape
   analysis, 4 processes (`sinal`, `dy`, `ttjets`, `qcd`). Nuisances:
   `Luminosity`, `tau_idVSjet`, `tau_idVSe`, `tau_idVSmu`, `tau_trig`,
   `xiProton`, `dy_norm`, `ttjets_norm`, `qcd_norm`, `autoMCStats 10`; floating
   background normalizations `beta_dy`, `beta_tt`, `beta_qcd`.
5. **Combine:**
```bash
text2workspace.py datacards/tautau_bdt_shape.txt -o datacards/ws_TauTau.root -m 120
combine -M AsymptoticLimits datacards/ws_TauTau.root -m 120 -n TauTau --cl 0.95
combine -M FitDiagnostics   datacards/ws_TauTau.root -m 120 -n TauTau --saveShapes --saveWithUncertainties --rMin 0 --rMax 1000
combine -M Significance     datacards/ws_TauTau.root -m 120 -n TauTau                      # observed
combine -M Significance     datacards/ws_TauTau.root -m 120 -n TauTau_exp -t -1 --expectSignal=1  # expected
```
Wrapper: `bash run_bdt_combine.sh --through-shapes` (rebuild train/apply/shapes)
or `--combine-only` (reuse existing datacard/shapes).

Interpretation rule: if a bin is filled in data but empty in all backgrounds,
do not trust the observed significance from that shape — fix binning via the
background-driven rule in `save_shapes.cpp` first, then rerun.

---

# 8. Kinematic distributions (post-selection)

![Di-tau invariant mass](plots/hist_sist_mass.png){ width=48% } ![System rapidity](plots/hist_sist_rap.png){ width=48% }

![Leading tau $p_T$](plots/hist_tau0_pt.png){ width=48% } ![Sub-leading tau $p_T$](plots/hist_tau1_pt.png){ width=48% }

![Leading tau $\eta$](plots/hist_tau0_eta.png){ width=48% } ![Sub-leading tau $\eta$](plots/hist_tau1_eta.png){ width=48% }

![BDT output score](normalized_bdt_output.png){ width=60% }

---

# 9. Control regions (DY / QCD / ttbar validation)

Definitions (`control_regions_summary.txt`), all using `tau_mass` for the
selection cut itself, though DY plots `tau_mass` (approx. 70-100 GeV range) while
QCD/TT plot `sist_mass` (approx. 400-1000 GeV range):

- **DY CR:** $M_{\tau_h\tau_h}\in[40,100]$ GeV, acoplanarity $a<0.3$,
  $\lvert\eta\rvert<2.4$, 2 isolated $\tau_h$ opposite sign, $N_{b\text{-jets}}=0$
- **TT CR:** $\geq1$ b-jet, $a>0.5$, $\lvert\eta\rvert<2.4$, 2 isolated
  opposite-sign $\tau_h$, $M_{\tau_h\tau_h}\in[200,650]$ GeV,
  $p_T(\tau_h^+\tau_h^-)<125$ GeV
- **QCD CR:** $M_{\tau_h\tau_h}\in[100,300]$ GeV, $N_{b\text{-jets}}=0$,
  $\lvert\eta\rvert<2.4$, 2 isolated same-sign $\tau_h$, $a>0.8$,
  $p_T(\tau_h^+\tau_h^-)<75$ GeV

![DY CR — mass](output_plots_cr/DY_CR_mass.pdf){ width=48% } ![DY CR — acoplanarity](output_plots_cr/DY_CR_acoplanarity.pdf){ width=48% }

![QCD CR — mass](output_plots_cr/QCD_CR_mass.pdf){ width=48% } ![QCD CR — acoplanarity](output_plots_cr/QCD_CR_acoplanarity.pdf){ width=48% }

![ttbar CR — mass](output_plots_cr/TT_CR_mass.pdf){ width=48% } ![ttbar CR — acoplanarity](output_plots_cr/TT_CR_acoplanarity.pdf){ width=48% }

![Combined control-region summary (3x4 grid, all variables)](output_plots_cr/combined_control_regions.pdf){ width=90% }

The control regions require both OS and SS MC, while the standard DY/ttbar
Phase 1 files are OS-only — dedicated all-sign CR samples are built separately
(`fase1_cr_dy.py`, `fase1_cr_ttjets.py`) before running `plot_cr.py`.

---

# 10. File locations (EOS)

```
/eos/user/m/mblancco/samples_2018_tautau/final_samples/
  - Data_2018_UL_TauTau_TauPD_merged.root
  - QCD_2018_UL_TauTau_TauPD_merged.root
  - DY_2018_UL_TauTau_TauSel_merged_pileup_protons_TauPD.root
  - ttjets_2018_UL_TauTau_merged_pileup_protons_TauPD.root

/eos/home-m/mblancco/tau_analysis/TauTau_Channel/
  - TauTau_sinal_SM_2018_july.root
```

# 11. Script reference

| Script | Purpose |
|---|---|
| `generate_tau_data_filelist.sh` | Resolve one valid 2018 `Tau` NanoAOD dataset per era |
| `fase0_data.py` / `fase0_qcd.py` | Shared Phase 0 skim for data/QCD |
| `fase0_dy.py`, `fase0_ttjets.py` | Phase 0 skims for MC |
| `fase1_data.py`, `fase1_qcd.py`, `fase1_dy.py`, `fase1_ttjets.py` | Phase 1 selection + weights |
| `tautau_rdf_common.py` | Shared cut definitions / RDF helpers |
| `calculate_mc_normalization.py` | Computes `sum_gen_weights` from original NanoAOD |
| `merge_final_samples.sh` | Merge Phase 1 chunks per sample |
| `measure_proton_acceptance_tautau.py` | Measures double-arm pileup-proton acceptance from data |
| `merge_pp_tautau.py` | Mixes pileup protons into DY/ttbar, applies measured acceptance |
| `sinal.py` | Signal processing (full weight/proton chain) |
| `fase1_cr_dy.py`, `fase1_cr_ttjets.py` | All-sign control-region samples |
| `plot_m.py`, `plot_cr.py` | Kinematic and control-region plotting |
| `TMVAClassification.C` / `TMVAClassificationApplication.C` | BDT training / application |
| `save_shapes.cpp` | Build Combine shapes (`TauTau_shapes.root`) |
| `run_bdt_combine.sh` | End-to-end train → apply → shapes → datacard → Combine |

---

# 12. Cross-section references

- DY (NNLO): FEWZ 3.1, Phys.Rev.D 86 (2012) 094034
- ttbar (NNLO+NNLL): TOP++ 2.0, Comput.Phys.Commun. 185 (2014) 2930
- CMS Standard Model cross-sections: https://twiki.cern.ch/twiki/bin/viewauth/CMS/StandardModelCrossSectionsat13TeV
