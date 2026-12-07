# TauTau data and QCD correction

The TauTau data-driven chain must use the 2018 `Tau` primary dataset. The old
`QCD_2018_UL.txt` is the ETau `EGamma` list and must not be used for TauTau.

The corrected workflow follows the MuTau structure:

1. Data and QCD share one phase-0 skim of collision data.
2. Phase 1 splits that skim into opposite-sign data and same-sign QCD.
3. Data and QCD retain their measured PPS proton vectors and unit weights.
4. Proton acceptance is measured from selected data.
5. Only DY and TTJets receive mixed pileup protons and the measured acceptance.

All corrected files use `TauData`, `TauPD`, `TauSel`, or `_TauPD` in their
names. Existing EGamma-derived and old-DY-selection outputs are not overwritten.

## Documented TauTau selections

| Sample | Tau ID 1 | Tau ID 2 | Tau ID 3 | Tau pT | Delta R | abs(eta) | Charge |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| Data | > 64 | > 8 | > 2 | both > 100 GeV | > 0.4 | < 2.4 | opposite |
| QCD | > 64 | > 8 | > 2 | both > 100 GeV | > 0.4 | < 2.4 | same |
| TTJets | > 64 | > 8 | > 2 | both > 100 GeV | > 0.4 | < 2.4 | opposite |
| DY | > 64 | > 8 | > 2 | both > 100 GeV | > 0.4 | < 2.3 | opposite |

Phase 0 requires at least two taus and the double-medium hadronic-tau trigger.
Data/QCD use `HLT_DoubleMediumChargedIsoPFTauHPS35_Trk1_eta2p1_Reg`; DY and
TTJets use `HLT_DoubleMediumChargedIsoPFTauHPS40_Trk1_eta2p1_Reg`. The
certified-luminosity filter is applied to collision data, not MC. For DY, the
100 GeV thresholds are evaluated after the nominal tau-energy-scale correction.

## Commands

Run on lxplus from `TauTau_Channel` after setting up CMS DAS and ROOT:

```bash
./generate_tau_data_filelist.sh
```

The generator resolves one valid 2018 Tau NanoAOD dataset for each era A-D,
writes `Tau_2018_UL.txt`, and fails rather than combining duplicate processing
versions. The RDF code independently verifies that the list contains only
`/Tau/` files and all four eras.

Run the shared phase-0 skim once:

```bash
python3 fase0_data.py
```

`fase0_qcd.py` addresses the same shared outputs and is only an alternative
entry point. Both wrappers resume missing chunks and protect completed chunks.

Create the opposite-sign data and same-sign QCD phase-1 chunks:

```bash
python3 fase1_data.py
python3 fase1_qcd.py
python3 fase1_dy.py
```

DY phase 1 must be regenerated because the old chunks used `Delta R > 0.5`;
the documented TauTau selection requires `Delta R > 0.4`. Its existing phase-0
chunks are reused, and the corrected phase-1 chunks use the `DYTauSel` prefix.

Merge only the regenerated samples:

```bash
bash merge_final_samples.sh data qcd dy
```

Measure the corrected acceptance and regenerate only the MC proton outputs:

```bash
python3 measure_proton_acceptance_tautau.py
python3 merge_pp_tautau.py
```

Then make the plots:

```bash
python3 plot_m.py
python3 plot_cr.py
```

`plot_cr.py` writes the 12 DY/TT/QCD control-region distributions and their
ratio panels to `output_plots_cr/`. It also writes a combined 3x4 summary and
`control_region_histograms.root`. Use `--no-combined` if matplotlib is not
available.

The control regions require both OS and SS MC, while the standard DY/TTJets
phase-1 files are OS-only. Build the dedicated all-sign CR samples before
running `plot_cr.py`:

```bash
python3 fase1_cr_dy.py
python3 fase1_cr_ttjets.py
bash merge_final_samples.sh dy_cr ttjets_cr
python3 merge_pp_tautau.py dy_cr ttjets_cr
python3 plot_cr.py
```

These commands reuse the existing MC phase-0 chunks and write only new files
under `fase1_cr_rdf/` and CR-specific names in `final_samples/`.

DY and TTJets phase 0 do not need to be rerun, and TTJets phase 1 remains
valid. The regenerated DY phase 1 recalculates its normalized `event_weight`;
`merge_pp_tautau.py` creates new `_TauPD` outputs using the corrected data
acceptance.
