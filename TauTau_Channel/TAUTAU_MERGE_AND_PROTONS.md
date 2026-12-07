# TauTau phase-1 merge and proton mixing

The post-phase-1 workflow follows the MuTau structure:

1. Merge every phase-1 chunk into one file per sample.
2. Keep data and QCD with their real PPS proton vectors.
3. Add pileup protons from the 2018 proton pool only to DY and TTJets.

## 1. Merge phase-1 chunks

Run from a ROOT environment with `hadd` available:

```bash
cd /eos/home-m/mblancco/tau_analysis/TauTau_Channel
bash merge_final_samples.sh data qcd dy
```

The script checks every expected phase-1 index. Missing or empty chunks are
reported and ignored; all available chunks are merged.
It writes:

```text
/eos/user/m/mblancco/samples_2018_tautau/final_samples/
  Data_2018_UL_TauTau_TauPD_merged.root
  QCD_2018_UL_TauTau_TauPD_merged.root
  DY_2018_UL_TauTau_TauSel_merged.root
```

The merge does not change selections, branches, or weights. It does not modify
the existing `fase0_rdf` or `fase1_rdf` files.

To merge selected samples:

```bash
bash merge_final_samples.sh data qcd
bash merge_final_samples.sh dy
```

Existing merged outputs are protected. Use `--overwrite` only for an intentional
replacement:

```bash
bash merge_final_samples.sh --overwrite dy
```

## 2. Add pileup protons to MC

First measure the TauTau acceptance from the selected data:

```bash
python3 measure_proton_acceptance_tautau.py
```

This counts events with at least one positive-`xi` multiRP proton in each arm
and reports the measured value, its binomial statistical uncertainty, and the
difference from both the legacy TauTau value `0.13` and the MuTau value
`0.245`.

Then run the MC proton mixing:

```bash
python3 merge_pp_tautau.py
```

By default, the mixing script repeats the acceptance measurement from
`Data_2018_UL_TauTau_TauPD_merged.root` and uses that measured result. This prevents
the MuTau value or a stale legacy constant from being applied accidentally.

This creates:

```text
DY_2018_UL_TauTau_TauSel_merged_pileup_protons_TauPD.root
ttjets_2018_UL_TauTau_merged_pileup_protons_TauPD.root
```

The proton pool is:

```text
/eos/cms/store/group/phys_smp/Exclusive_DiTau/proton_pool_2018/proton_pool_2018.root
```

Each MC event receives at least one proton in each arm. The relative topology
rates are the same ones used by the MuTau and legacy TauTau code:

```text
1+1: 0.08
1+2: 0.02
2+1: 0.02
2+2: 0.005
```

The output branches are:

```text
xi_arm1_1
xi_arm1_2
xi_arm2_1
xi_arm2_2
```

The first proton in each arm is always filled. A missing second proton is `-1`.

## 3. Weight behavior

Phase 1 already stores the complete normalized MC event weight:

```text
event_weight =
  generator_weight
  * luminosity * cross_section / sum(generator weights)
  * tau identification scale factors
  * ditau trigger scale factors
```

Proton mixing writes:

```text
weight = event_weight * measured TauTau double-arm proton acceptance
```

The legacy TauTau code used `0.13`, while the current MuTau measurement is
`0.245`. These values are not assumed to be interchangeable because the
acceptance depends on the selected channel data. No additional DY or TTJets
cross-section factor should be applied afterward because phase-1
`event_weight` already contains the proper MC normalization.

An explicit override remains available for a separately approved value:

```bash
python3 merge_pp_tautau.py --proton-acceptance 0.13
```

Data and QCD are not passed through `merge_pp_tautau.py`. Their merged files
retain `proton_multi_xi`, `proton_multi_arm`, and the other measured proton
branches, with unit event weights.

## 4. Basic validation

For an MC output:

```cpp
TFile f("/eos/user/m/mblancco/samples_2018_tautau/final_samples/DY_2018_UL_TauTau_TauSel_merged_pileup_protons_TauPD.root");
tree->GetEntries();
tree->Scan("event_weight:weight:xi_arm1_1:xi_arm2_1", "", "", 10);
tree->Draw("weight/event_weight");
```

`weight/event_weight` should equal the acceptance printed by
`merge_pp_tautau.py` for every event, and both first-proton branches should be
positive.
