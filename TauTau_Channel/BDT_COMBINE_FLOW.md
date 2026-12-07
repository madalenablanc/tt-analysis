# TauTau (tau_h tau_h): BDT -> shapes -> datacard -> Combine flow

This is the current TauTau Combine pipeline in this directory. It reflects the
`save_shapes.cpp` workflow that writes separate signal/DY/ttjets/QCD shapes for
Combine, not the older `Informacao_BDT_2018tautau.cpp` merged-background path.

## 1. Inputs

The current pipeline uses:

| Sample | File |
|---|---|
| Signal | `TauTau_sinal_SM_2018_july.root` |
| DY | `/eos/user/m/mblancco/samples_2018_tautau/final_samples/DY_2018_UL_TauTau_TauSel_merged_pileup_protons_TauPD.root` |
| ttjets | `/eos/user/m/mblancco/samples_2018_tautau/final_samples/ttjets_2018_UL_TauTau_merged_pileup_protons_TauPD.root` |
| QCD | `/eos/user/m/mblancco/samples_2018_tautau/final_samples/QCD_2018_UL_TauTau_TauPD_merged.root` |
| Data | `/eos/user/m/mblancco/samples_2018_tautau/final_samples/Data_2018_UL_TauTau_TauPD_merged.root` |

The signal file is the audited output of `sinal.py`, with event-by-event
normalization already stored in the `weight` branch.

## 2. Train the BDT

```bash
make TMVAClassification
./TMVAClassification
```

`TMVAClassification.C`:
- trains on signal plus a merged DY+ttjets+QCD background chain
- builds derived variables for proton-matching consistently across mixed branch layouts
- writes TMVA weights to `dataset/weights/`

## 3. Apply the BDT to each sample

```bash
python3 apply_bdt.py
```

This produces:
- `TMVApp_DY.root`
- `TMVApp_ttjets.root`
- `TMVApp_QCD.root`
- `TMVApp_sinal.root`
- `TMVApp_dados.root`

Each file contains an `MVA_BDT` histogram and normalization audit metadata.
`apply_bdt.py` shares the event loop with `plot_m.py`: nonnegative central mass,
a positive proton xi in each arm, unit data/QCD weights, and the stored MC weight.
It checks BDT integrals against the selected event sums and mass integrals including
underflow/overflow, writes `bdt_yields.json`, and draws `bdt_output.png/pdf`.
The signal display multiplier is never written into the saved histograms.

For a normalization repair with the existing trained model, start here; retraining
is not required. See [BDT_NORMALIZATION_FIX.md](BDT_NORMALIZATION_FIX.md).

## 4. Build Combine shapes

```bash
make save_shapes
./save_shapes
```

`save_shapes.cpp` writes `TauTau_shapes.root` containing:
- `bdt_data`
- `bdt_sinal`
- `bdt_dy`
- `bdt_ttjets`
- `bdt_qcd`

Current normalization policy:
- all processes retain the physical yields from `apply_bdt.py`
- no fixed background yields or data-based rescaling are applied
- legacy outputs without the shared-selection metadata are rejected; regenerate
  all five samples with `python3 apply_bdt.py` before running `save_shapes`

Current binning policy:
- binning is derived automatically from the total expected background
  `DY + ttjets + QCD`
- the code scans from the highest BDT score downward and merges bins until each
  final bin has expected background at least `0.5`
- this rule is fixed before looking at the observed data and is meant to avoid
  empty-background tail bins in Combine

`save_shapes.cpp` prints the final number of bins and the exact bin edges used.

## 5. Datacard

The active datacard is:

```text
datacards/tautau_bdt_shape.txt
```

It is a single-channel shape analysis with 4 processes:
- `sinal`
- `dy`
- `ttjets`
- `qcd`

Current nuisances:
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

The background normalizations also float through:
- `beta_dy`
- `beta_tt`
- `beta_qcd`

## 6. Run Combine manually

```bash
text2workspace.py datacards/tautau_bdt_shape.txt -o datacards/ws_TauTau.root -m 120
combine -M AsymptoticLimits datacards/ws_TauTau.root -m 120 -n TauTau --cl 0.95
combine -M FitDiagnostics datacards/ws_TauTau.root -m 120 -n TauTau --saveShapes --saveWithUncertainties --rMin 0 --rMax 1000
combine -M Significance datacards/ws_TauTau.root -m 120 -n TauTau
combine -M Significance datacards/ws_TauTau.root -m 120 -n TauTau_exp -t -1 --expectSignal=1
```

## 7. Recommended wrapper

```bash
bash run_bdt_combine.sh --through-shapes
bash run_bdt_combine.sh --combine-only
```

Useful modes:
- `--through-shapes`: rebuild training/application/plots/shapes, then stop
- `--combine-only`: reuse the existing datacard and `TauTau_shapes.root`

## 8. Current interpretation rule

If Combine reports a bin filled in data but empty in all backgrounds, do not
trust the observed significance from that shape. Fix the shape binning first,
using the background-driven rule in `save_shapes.cpp`, then rerun.
